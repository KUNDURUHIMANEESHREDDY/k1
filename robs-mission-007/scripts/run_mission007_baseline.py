"""Mission 007 baseline standing and disturbance-recovery evidence generator.

Runs the unchanged Mission 002 joint-PD standing controller
(control.standing.StandingController) over two gates:

  * Gate A: 30 s x 5 undisturbed standing runs. Every run must pass the frozen
    Gate A criteria in control.balance: pelvis height max error <= 10 mm from
    nominal 0.900 m, horizontal drift <= 10 mm, roll/pitch <= 1 deg, zero
    joint-limit violations beyond 1e-3 rad, zero non-finite states, zero
    foot-contact-loss steps.
  * Baseline disturbance: 5 N*s impulse, 100 fixed-foot trials across the six
    frozen azimuths split 17/17/17/17/16/16, pre-registered deterministic
    seeds, 0.05 s force at the pelvis centre of mass
    (xfrc_applied, zero applied moment), onset t = 5.0 s, 10 s duration.

Writes evidence to simulation/results/mission_007/baseline.{json,md,csv,png}.

The 5 N*s, 100-trial test is a separate, clearly labeled test: it never
redefines Mission 003's 15 N*s report-only test, Mission 002/003 inputs are
never modified, and no threshold is tuned after seeing results. Thresholds
are frozen before any run.

Simulated results only. A simulation is not physical validation. No physical
standing, balance-recovery or disturbance-rejection claim follows.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import atlas_core as core
import numpy as np
import provenance

REPO_ROOT = core.REPO_ROOT
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from control import balance

MISSION_NAME = "mission-007"
__version__ = "1.0"

RESULTS_DIR = core.REPO_ROOT / "simulation" / "results"
EVIDENCE_DIR = RESULTS_DIR / "mission_007"
CONFIG_PATH = core.REPO_ROOT / "requirements" / "atlas01_config.json"
MODEL_PATH = "simulation/mujoco/atlas01.xml"

NON_CLAIMS = (
    "Simulated standing and fixed-foot disturbance-recovery characterization "
    "only. A simulation is not physical validation. No physical standing, "
    "balance-recovery, disturbance-rejection, walking or manipulation claim "
    "follows."
)

# ------------------------------------------------------------------ frozen plan
# Mission 007 disturbance plan: 5 N*s only, 100 trials across the six frozen
# azimuths split 17/17/17/17/16/16. Never reuses Mission 003's 10-trial-per
# direction matrix and never touches Mission 003's frozen LEVEL_ACCEPTANCE.
BASELINE_IMPULSE_NS = 5.0
BASELINE_ONSET_S = balance.DISTURBANCE_ONSET_S
BASELINE_DURATION_S = balance.DISTURBANCE_DURATION_S
BASELINE_TRIAL_DURATION_S = balance.TRIAL_DURATION_S
BASELINE_AZIMUTH_PLAN = (
    (0.0, 17),
    (60.0, 17),
    (120.0, 17),
    (180.0, 17),
    (240.0, 16),
    (300.0, 16),
)
OVERALL_RECOVERY_THRESHOLD = 0.95


def _utc_now_stamp() -> str:
    """Current UTC time formatted as ``YYYYMMDDTHHMMSSZ``."""
    moment = datetime.datetime.now(datetime.timezone.utc)
    return moment.strftime("%Y%m%dT%H%M%SZ")


def _derive_seed(trial_id: str) -> int:
    """Pre-registered deterministic seed: first 4 bytes of sha256(trial_id)."""
    digest = hashlib.sha256(str(trial_id).encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def build_baseline_specs(impulse_ns=BASELINE_IMPULSE_NS):
    """Deterministic 5 N*s trial specs: 100 trials, 17/17/17/17/16/16 azimuths."""
    specs = []
    for azimuth, count in BASELINE_AZIMUTH_PLAN:
        for repeat in range(1, int(count) + 1):
            trial_id = (
                f"M007_L{float(impulse_ns):g}_D{int(round(float(azimuth))):03d}"
                f"_R{repeat:02d}"
            )
            force = balance.disturbance_force(
                float(impulse_ns), float(azimuth), BASELINE_DURATION_S
            )
            specs.append(
                {
                    "trial_id": trial_id,
                    "gate": "B/C",
                    "impulse_ns": float(impulse_ns),
                    "azimuth_deg": float(azimuth),
                    "repeat": int(repeat),
                    "seed": _derive_seed(trial_id),
                    "onset_s": float(BASELINE_ONSET_S),
                    "duration_s": float(BASELINE_DURATION_S),
                    "trial_duration_s": float(BASELINE_TRIAL_DURATION_S),
                    "force_n": [float(value) for value in force],
                }
            )
    return specs


# ------------------------------------------------------- per-trial flattening

def _trial_row(result):
    """Flatten one disturbance trial result into the CSV/JSON per-trial row."""
    spec = result["spec"]
    metrics = result["metrics"]
    disturbance = result["disturbance"]
    force = disturbance.get("force_world_n") or [None, None, None]
    impulse = disturbance.get("integrated_impulse_world_ns") or [None, None, None]
    row = {
        "trial_id": spec["trial_id"],
        "impulse_ns": spec["impulse_ns"],
        "azimuth_deg": spec["azimuth_deg"],
        "repeat": spec["repeat"],
        "seed": spec["seed"],
        "onset_s": spec["onset_s"],
        "duration_s": spec["duration_s"],
        "trial_duration_s": spec["trial_duration_s"],
        "passed": bool(result["passed"]),
        "outcome": result["outcome"],
        "classification": result["classification"],
        "stepping_required": bool(result["stepping_required"]),
        "recovered": bool(result["recovered"]),
        "failure_category": _failure_category(result),
        "failure_reasons": list(result["failure_reasons"]),
        "near_limit_count": metrics.get("near_limit_count"),
        "near_limit_joints": list(metrics.get("near_limit_joints", [])),
        "disturbance_force_x_n": force[0],
        "disturbance_force_y_n": force[1],
        "disturbance_impulse_x_ns": impulse[0],
        "disturbance_impulse_y_ns": impulse[1],
        "disturbance_impulse_magnitude_ns": disturbance.get(
            "integrated_impulse_magnitude_ns"
        ),
    }
    metric_keys = (
        "recovery_time_s",
        "recovery_window_start_s",
        "recovery_window_end_s",
        "recovery_window_sample_count",
        "final_window_passed",
        "final_pelvis_height_error_m",
        "final_base_orientation_deg",
        "final_horizontal_displacement_m",
        "final_com_horizontal_displacement_m",
        "peak_pelvis_height_error_m",
        "peak_base_orientation_deg",
        "peak_base_roll_deg",
        "peak_base_pitch_deg",
        "peak_base_tilt_deg",
        "peak_horizontal_displacement_m",
        "peak_utilisation",
        "peak_joint_limit_violation_rad",
        "peak_applied_torque_excess_nm",
        "peak_com_horizontal_displacement_m",
        "peak_com_height_deviation_m",
        "contact_loss_steps",
        "foot_contact_loss_steps",
        "non_foot_floor_contact_steps",
        "first_contact_loss_time_s",
        "joint_limit_violation_steps",
        "torque_limit_violation_steps",
        "saturation_steps",
        "non_finite_states",
        "steps_completed",
        "steps_planned",
    )
    for key in metric_keys:
        row[key] = metrics.get(key)
    return {column: row.get(column) for column in balance.TRIAL_CSV_COLUMNS}


def _failure_category(result):
    """Map a non-recovered trial to one of the five Mission 007 failure modes."""
    metrics = result["metrics"]
    if result["outcome"] == "numerical_failure":
        return "numerical_failure"
    if result["outcome"] == "stepping_required":
        return "contact_loss_stepping_required"
    if result["outcome"] == "recovered":
        return None
    if metrics.get("joint_limit_violation_steps", 0) > 0:
        return "joint_limit_violation"
    peak_util = metrics.get("peak_utilisation")
    if metrics.get("saturation_steps", 0) > 0 or (
        peak_util is not None and peak_util > balance.PEAK_UTILISATION_LIMIT
    ):
        return "saturation"
    return "recovery_conditions_not_satisfied"


def _csv_cell(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return repr(number) if np.isfinite(number) else ""
    if isinstance(value, (list, tuple)):
        return "; ".join(_csv_cell(item) for item in value)
    return str(value)


def write_trial_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(balance.TRIAL_CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in balance.TRIAL_CSV_COLUMNS])


def _sanitize_for_json(value):
    """Return *value* with every non-finite float (NaN/Inf/-Inf) replaced by None.

    Walks dicts, lists and tuples recursively so a failed trial whose metrics
    contain NaN or Inf still serialises to valid JSON instead of crashing
    ``json.dumps(..., allow_nan=False)``. Evidence is still produced for
    failed trials; non-finite metrics are represented as JSON null.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, np.integer)):
        return value
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return number if np.isfinite(number) else None
    if isinstance(value, dict):
        return {key: _sanitize_for_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize_for_json(item) for item in value]
    return value


# ------------------------------------------------------- Gate A

def run_gate_a(cfg, model):
    runs = []
    for index, spec in enumerate(balance.build_gate_a_specs()):
        result = balance.run_disturbance_trial(
            spec, cfg=cfg, model=model, collect_log=(index == 0)
        )
        gate_a = result["gate_a"] or {}
        metrics = result["metrics"]
        runs.append(
            {
                "run": spec["run"],
                "trial_id": spec["trial_id"],
                "seed": spec["seed"],
                "duration_s": spec["trial_duration_s"],
                "passed": bool(result["passed"]),
                "outcome": result["outcome"],
                "state_finite": bool(result["state_finite"]),
                "failure_reasons": list(result["failure_reasons"]),
                "criteria": list(gate_a.get("criteria", [])),
                "metrics": {
                    "peak_pelvis_height_error_m": metrics.get(
                        "peak_pelvis_height_error_m"
                    ),
                    "peak_horizontal_displacement_m": metrics.get(
                        "peak_horizontal_displacement_m"
                    ),
                    "peak_base_roll_deg": metrics.get("peak_base_roll_deg"),
                    "peak_base_pitch_deg": metrics.get("peak_base_pitch_deg"),
                    "peak_base_tilt_deg": metrics.get("peak_base_tilt_deg"),
                    "joint_limit_violation_steps": metrics.get(
                        "joint_limit_violation_steps"
                    ),
                    "peak_joint_limit_violation_rad": metrics.get(
                        "peak_joint_limit_violation_rad"
                    ),
                    "non_finite_states": metrics.get("non_finite_states"),
                    "contact_loss_steps": metrics.get("contact_loss_steps"),
                    "steps_planned": metrics.get("steps_planned"),
                    "steps_completed": metrics.get("steps_completed"),
                },
                "wall_time_s": result["wall_time_s"],
                "log": result.get("log") if index == 0 else None,
            }
        )
    passed_runs = sum(1 for run in runs if run["passed"])
    failure_reasons = []
    if len(runs) != balance.GATE_A_RUNS or passed_runs != balance.GATE_A_RUNS:
        failure_reasons.append(
            f"Gate A: {passed_runs}/{len(runs)} runs passed, "
            f"required {balance.GATE_A_RUNS}/{balance.GATE_A_RUNS}"
        )
    for run in runs:
        for reason in run["failure_reasons"]:
            failure_reasons.append(f"Gate A run {run['run']}: {reason}")
    return {
        "runs": runs,
        "run_count": len(runs),
        "planned_runs": int(balance.GATE_A_RUNS),
        "passed_runs": int(passed_runs),
        "passed": bool(
            len(runs) == balance.GATE_A_RUNS and passed_runs == balance.GATE_A_RUNS
        ),
        "failure_reasons": failure_reasons,
    }


# ------------------------------------------------------- baseline disturbance

def run_baseline_disturbance(cfg, model, impulse_ns=BASELINE_IMPULSE_NS):
    """Run every baseline disturbance trial plus a same-config/same-seed re-run."""
    specs = build_baseline_specs(impulse_ns)
    primary = []
    for spec in specs:
        result = balance.run_disturbance_trial(
            spec, cfg=cfg, model=model, collect_log=False
        )
        primary.append(result)

    # Reproducibility: re-run every trial with the same config and seed and
    # require bit-identical recovered status and recovery-time-relevant metrics.
    repro = _reproducibility_check(specs, primary, cfg, model)

    rows = [_trial_row(result) for result in primary]
    recovered_count = sum(1 for result in primary if bool(result["recovered"]))
    overall_rate = float(recovered_count) / float(len(primary)) if primary else None
    passed = bool(
        overall_rate is not None and overall_rate >= OVERALL_RECOVERY_THRESHOLD - 1e-12
    )

    per_azimuth = []
    for azimuth, count in BASELINE_AZIMUTH_PLAN:
        azimuth_rows = [
            result for result in primary if result["spec"]["azimuth_deg"] == azimuth
        ]
        azimuth_recovered = sum(
            1 for result in azimuth_rows if bool(result["recovered"])
        )
        rate = (
            float(azimuth_recovered) / float(len(azimuth_rows)) if azimuth_rows else None
        )
        categories = {}
        for result in azimuth_rows:
            category = _failure_category(result)
            if category is None:
                continue
            categories[category] = categories.get(category, 0) + 1
        per_azimuth.append(
            {
                "azimuth_deg": float(azimuth),
                "trial_count": len(azimuth_rows),
                "recovered_count": int(azimuth_recovered),
                "fixed_foot_recovery_rate": rate,
                "failure_categories": categories,
            }
        )

    failure_categories = {}
    outcome_counts = {}
    for result in primary:
        category = _failure_category(result)
        if category is not None:
            failure_categories[category] = failure_categories.get(category, 0) + 1
        outcome = str(result["outcome"])
        outcome_counts[outcome] = outcome_counts.get(outcome, 0) + 1

    return {
        "specs": specs,
        "results": primary,
        "rows": rows,
        "reproducibility": repro,
        "impulse_ns": float(impulse_ns),
        "trial_count": len(primary),
        "recovered_count": int(recovered_count),
        "overall_recovery_rate": overall_rate,
        "threshold": float(OVERALL_RECOVERY_THRESHOLD),
        "passed": passed,
        "per_azimuth": per_azimuth,
        "failure_categories": failure_categories,
        "outcome_counts": outcome_counts,
    }


def _reproducibility_check(specs, primary, cfg, model):
    """Re-run each trial with the same config and seed; results must match."""
    metric_keys = (
        "recovered",
        "recovery_time_s",
        "peak_pelvis_height_error_m",
        "peak_base_orientation_deg",
        "peak_horizontal_displacement_m",
        "peak_utilisation",
        "contact_loss_steps",
        "joint_limit_violation_steps",
        "non_finite_states",
        "outcome",
        "passed",
    )
    checked = 0
    identical = 0
    max_diff = 0.0
    differences = []
    for spec, primary_result in zip(specs, primary):
        repeat_result = balance.run_disturbance_trial(
            spec, cfg=cfg, model=model, collect_log=False
        )
        checked += 1
        trial_diffs = []
        run_identical = True
        for key in metric_keys:
            primary_value = primary_result["metrics"].get(key)
            repeat_value = repeat_result["metrics"].get(key)
            match = primary_value == repeat_value
            if isinstance(primary_value, (int, float, np.integer, np.floating)) and not isinstance(primary_value, bool):
                try:
                    diff = abs(float(primary_value) - float(repeat_value))
                except (TypeError, ValueError):
                    diff = None
                if diff is not None and np.isfinite(diff):
                    max_diff = max(max_diff, float(diff))
                    if diff > 1e-9:
                        match = False
                        trial_diffs.append(
                            {"metric": key, "primary": primary_value, "repeat": repeat_value, "diff": diff}
                        )
            if not match:
                run_identical = False
        if run_identical:
            identical += 1
        if trial_diffs:
            differences.append({"trial_id": spec["trial_id"], "diffs": trial_diffs})
    return {
        "checked_trials": int(checked),
        "identical_trials": int(identical),
        "all_identical": bool(identical == checked and checked == len(specs)),
        "max_metric_diff": float(max_diff) if checked else None,
        "tolerance": 1e-9,
        "differences": differences,
    }


# ------------------------------------------------------- evidence writers

def _fmt(value):
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if not np.isfinite(number):
            return "non-finite"
        return f"{number:.6g}"
    if isinstance(value, (list, tuple)):
        return "; ".join(_fmt(item) for item in value) if value else "none"
    return str(value)


def write_markdown(path, payload):
    lines = [
        "# Mission 007 baseline evidence (standing + 5 N*s disturbance recovery)",
        "",
        "- generated by: `scripts/run_mission007_baseline.py`",
        f"- run id: `{payload['run_id']}`",
        f"- run directory: `{payload['run_dir']}`",
        f"- config sha256: `{payload['config_sha256']}`",
        (
            "- environment: Python {python}, MuJoCo {mujoco}, NumPy {numpy}".format(
                **payload["environment"]
            )
        ),
        f"- non-claims: {payload['non_claims']}",
        "",
        f"- overall result: **{'PASS' if payload['overall_passed'] else 'FAIL'}**",
        "",
    ]

    sim = payload["simulation"]
    azimuth_plan_text = "; ".join(
        f"{int(count)} at {float(azimuth):.0f} deg"
        for azimuth, count in sim["disturbance_azimuth_plan"]
    )
    lines += [
        "## Simulation plan",
        "",
        f"- timestep: {sim['timestep_s']} s",
        f"- Gate A: {sim['gate_a_duration_s']} s x {sim['gate_a_runs']} undisturbed standing runs",
        (
            f"- disturbance: {sim['disturbance_impulse_ns']} N*s impulse, "
            f"{sim['disturbance_duration_s']} s force at pelvis COM, onset "
            f"{sim['disturbance_onset_s']} s, {sim['trial_duration_s']} s trials"
        ),
        f"- disturbance trials: {sim['disturbance_trial_count']} ({azimuth_plan_text})",
        (
            f"- overall recovery threshold: >= {sim['overall_recovery_threshold']:.0%} "
            f"({sim['recovery_threshold_count']} of {sim['disturbance_trial_count']})"
        ),
        (
            f"- nominal pelvis height: {_fmt(sim['nominal_pelvis_height_m'])} m"
        ),
        "",
    ]

    # Gate A
    gate_a = payload["gate_a"]
    lines += [
        "## Gate A - 30 s undisturbed standing, 5 runs (all must pass)",
        "",
        (
            "| Run | Seed | Result | Steps | Peak height error (m) | Peak horizontal "
            "displacement (m) | Roll (deg) | Pitch (deg) | Combined tilt (deg) | "
            "Joint-limit violation steps | Peak limit violation (rad) | Non-finite states | "
            "Contact-loss steps |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for run in gate_a["runs"]:
        metrics = run.get("metrics", {})
        lines.append(
            f"| {run['run']} | {run['seed']} | "
            f"{'PASS' if run['passed'] else 'FAIL'} | "
            f"{_fmt(metrics.get('steps_completed'))}/{_fmt(metrics.get('steps_planned'))} | "
            f"{_fmt(metrics.get('peak_pelvis_height_error_m'))} | "
            f"{_fmt(metrics.get('peak_horizontal_displacement_m'))} | "
            f"{_fmt(metrics.get('peak_base_roll_deg'))} | "
            f"{_fmt(metrics.get('peak_base_pitch_deg'))} | "
            f"{_fmt(metrics.get('peak_base_tilt_deg'))} | "
            f"{_fmt(metrics.get('joint_limit_violation_steps'))} | "
            f"{_fmt(metrics.get('peak_joint_limit_violation_rad'))} | "
            f"{_fmt(metrics.get('non_finite_states'))} | "
            f"{_fmt(metrics.get('contact_loss_steps'))} |"
        )
    lines += [
        "",
        "### Gate A criteria across runs",
        "",
        "| Criterion | Worst measured | Threshold | Passed runs | Result |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in gate_a.get("criteria_summary", []):
        lines.append(
            f"| {row['name']} | {_fmt(row['worst_measured'])} | "
            f"{row['threshold']} | {row['passed_runs']}/{gate_a['run_count']} | "
            f"{'PASS' if row['passed'] else 'FAIL'} |"
        )
    if gate_a["failure_reasons"]:
        lines += ["", "Gate A failure reasons:", ""]
        for reason in gate_a["failure_reasons"]:
            lines.append(f"- {reason}")
    lines += ["", ""]

    # Baseline disturbance
    dist = payload["baseline_disturbance"]
    lines += [
        "## Baseline disturbance - 5 N*s impulse, 100 fixed-foot trials",
        "",
        f"- overall recovery: {dist['recovered_count']}/{dist['trial_count']} "
        f"= {_fmt(dist['overall_recovery_rate'])}",
        f"- threshold: >= {dist['threshold']:.0%} "
        f"({int(dist['threshold'] * dist['trial_count'])} of {dist['trial_count']})",
        f"- result: **{'PASS' if dist['passed'] else 'FAIL'}**",
        "",
        "### Per-azimuth recovery rates",
        "",
        (
            "| Azimuth (deg CCW from +X) | Trials | Recovered | Rate | Failure categories |"
        ),
        "| --- | --- | --- | --- | --- |",
    ]
    for direction in dist["per_azimuth"]:
        categories = direction.get("failure_categories", {})
        cat_text = (
            "; ".join(f"{name}={count}" for name, count in categories.items())
            if categories
            else "none"
        )
        lines.append(
            f"| {_fmt(direction['azimuth_deg'])} | "
            f"{direction['trial_count']} | "
            f"{direction['recovered_count']} | "
            f"{_fmt(direction['fixed_foot_recovery_rate'])} | {cat_text} |"
        )
    lines += ["", ""]

    # Failure classifications
    failing = [row for row in dist["trials"] if not row["passed"]]
    lines += [
        "## Failure classifications (non-recovered trials)",
        "",
        "- outcome counts: " + "; ".join(
            f"{name}={count}" for name, count in dist["outcome_counts"].items()
        ),
        "- failure categories: " + "; ".join(
            f"{name}={count}" for name, count in dist["failure_categories"].items()
        )
        if dist["failure_categories"]
        else "- failure categories: none",
        "",
    ]
    if failing:
        lines += [
            (
                "| Trial | Impulse (N*s) | Azimuth (deg) | Repeat | Outcome | Failure category | "
                "Recovery time (s) | Contact-loss steps | Saturation steps | "
                "Joint-limit violation steps | Peak utilisation | Failure reasons |"
            ),
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in failing:
            reasons = "; ".join(row.get("failure_reasons") or [])
            lines.append(
                f"| {row['trial_id']} | {_fmt(row['impulse_ns'])} | "
                f"{_fmt(row['azimuth_deg'])} | {row['repeat']} | {row['outcome']} | "
                f"{row.get('failure_category')} | "
                f"{_fmt(row.get('recovery_time_s'))} | "
                f"{_fmt(row.get('contact_loss_steps'))} | "
                f"{_fmt(row.get('saturation_steps'))} | "
                f"{_fmt(row.get('joint_limit_violation_steps'))} | "
                f"{_fmt(row.get('peak_utilisation'))} | {reasons} |"
            )
        lines.append("")
    else:
        lines.append("No failed disturbance trials.")
        lines.append("")

    # Reproducibility
    repro = payload["reproducibility"]
    lines += [
        "## Reproducibility (same config + same seed)",
        "",
        f"- trials checked: {repro['checked_trials']}",
        f"- identical trials: {repro['identical_trials']}",
        f"- all identical: **{'true' if repro['all_identical'] else 'false'}**",
        f"- max metric difference: {_fmt(repro['max_metric_diff'])} (tolerance {repro['tolerance']})",
        "",
    ]

    # Reproducibility note
    lines += [
        "",
        "## Evidence files",
        "",
    ]
    for item in payload["evidence_files"]:
        lines.append(f"- `{item}`")
    lines += [
        "",
        "Generated from the results JSON; values are measured simulation outputs only. "
        "A simulation is not physical validation. No physical standing, "
        "balance-recovery or disturbance-rejection claim follows.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def make_plot(path, payload):
    """Optional PNG: per-azimuth recovery rate with threshold and Gate A summary."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dist = payload["baseline_disturbance"]
    gate_a = payload["gate_a"]
    sim = payload["simulation"]

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.5))

    ax = axes[0]
    azimuths = [float(d["azimuth_deg"]) for d in dist["per_azimuth"]]
    rates = [
        float(d["fixed_foot_recovery_rate"]) if d["fixed_foot_recovery_rate"] is not None else 0.0
        for d in dist["per_azimuth"]
    ]
    counts = [int(d["trial_count"]) for d in dist["per_azimuth"]]
    bars = ax.bar([f"{a:.0f}" for a in azimuths], rates, color="tab:blue", alpha=0.85)
    ax.axhline(
        sim["overall_recovery_threshold"],
        color="tab:red",
        linestyle="--",
        linewidth=1.0,
        label=f"threshold {sim['overall_recovery_threshold']:.0%}",
    )
    ax.set_ylim(0.0, 1.05)
    ax.set_ylabel("fixed-foot recovery rate")
    ax.set_xlabel("azimuth (deg CCW from +X)")
    ax.set_title("Baseline disturbance: per-azimuth recovery rate (5 N*s)")
    ax.legend(loc="best", fontsize=8)
    for bar, count, rate in zip(bars, counts, rates):
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            min(height + 0.02, 1.0),
            f"{int(rate * count)}/{count}",
            ha="center",
            va="bottom",
            fontsize=7,
        )

    ax = axes[1]
    passed = [1 if run["passed"] else 0 for run in gate_a["runs"]]
    ax.bar(
        [f"run {run['run']}" for run in gate_a["runs"]],
        passed,
        color=["tab:green" if p else "tab:red" for p in passed],
        alpha=0.85,
    )
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Gate A passed (1/0)")
    ax.set_xlabel("run")
    ax.set_title(f"Gate A: {sum(passed)}/{len(passed)} runs passed")
    fig.suptitle("Simulated standing and fixed-foot recovery only - not physical validation")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


# ------------------------------------------------------- main

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        default=str(RESULTS_DIR),
        help=(
            "base results directory; evidence is written to "
            "<out-dir>/mission_007/baseline.{json,md,csv,png}"
        ),
    )
    args = parser.parse_args(argv)
    base_dir = Path(args.out_dir)
    results_dir_resolved = RESULTS_DIR.resolve()
    try:
        base_dir_resolved = base_dir.resolve()
    except (OSError, RuntimeError) as exc:  # pragma: no cover - defensive
        raise SystemExit(f"--out-dir cannot be resolved: {base_dir}: {exc}") from exc
    try:
        base_dir_resolved.relative_to(results_dir_resolved)
    except ValueError:
        raise SystemExit(
            f"--out-dir must be inside the results tree {results_dir_resolved}; "
            f"got {args.out_dir!r} (resolved: {base_dir_resolved}), "
            f"refusing to write outside {RESULTS_DIR}"
        ) from None
    base_dir = base_dir_resolved
    evidence_dir = base_dir / "mission_007"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    run_id = provenance.generate_run_id(MISSION_NAME)
    started_at = _utc_now_stamp()

    started = time.perf_counter()
    cfg = core.load_config()
    sha = core.config_sha256()
    nominal = float(core.root_height_offset(cfg))

    try:
        import mujoco

        model = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / balance.MJCF_REL))
        mujoco_version = mujoco.__version__
    except Exception as exc:
        raise RuntimeError(f"MuJoCo is required to run the baseline: {exc}") from exc

    dt = float(cfg["simulation_defaults"]["timestep_s"])
    if model is not None:
        dt = float(model.opt.timestep)

    gate_a = run_gate_a(cfg, model)
    disturbance = run_baseline_disturbance(cfg, model, BASELINE_IMPULSE_NS)

    overall_passed = bool(gate_a["passed"] and disturbance["passed"])
    failure_reasons = list(gate_a["failure_reasons"])
    if not disturbance["passed"]:
        failure_reasons.append(
            f"Baseline disturbance: {disturbance['recovered_count']}/"
            f"{disturbance['trial_count']} recovered "
            f"({_fmt(disturbance['overall_recovery_rate'])}), "
            f"threshold >= {OVERALL_RECOVERY_THRESHOLD:.0%}"
        )

    wall_time_s = float(time.perf_counter() - started)

    try:
        import matplotlib

        matplotlib_version = matplotlib.__version__
    except Exception as exc:  # noqa: BLE001
        matplotlib_version = f"unavailable ({exc})"

    environment = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "mujoco": mujoco_version,
        "numpy": np.__version__,
        "matplotlib": matplotlib_version,
    }

    # Gate A criteria summary (worst measured across runs).
    criteria_summary = []
    if gate_a["runs"]:
        for template in gate_a["runs"][0]["criteria"]:
            name = template["name"]
            rows = [
                next(row for row in run["criteria"] if row["name"] == name)
                for run in gate_a["runs"]
            ]
            measured = []
            for row in rows:
                value = row.get("measured")
                if isinstance(value, bool) or not isinstance(
                    value, (int, float, np.integer, np.floating)
                ):
                    measured = None
                    break
                number = float(value)
                if not np.isfinite(number):
                    measured = None
                    break
                measured.append(number)
            worst = float(max(measured)) if measured else None
            criteria_summary.append(
                {
                    "name": name,
                    "threshold": template["threshold"],
                    "worst_measured": worst,
                    "passed": bool(all(row["passed"] for row in rows)),
                    "passed_runs": int(sum(1 for item in rows if item["passed"])),
                }
            )
    gate_a["criteria_summary"] = criteria_summary

    json_path = evidence_dir / "baseline.json"
    md_path = evidence_dir / "baseline.md"
    csv_path = evidence_dir / "baseline.csv"
    png_path = evidence_dir / "baseline.png"
    manifest_path = evidence_dir / "provenance_manifest.json"

    evidence_files = [
        "mission_007/baseline.json",
        "mission_007/baseline.md",
        "mission_007/baseline.csv",
        "mission_007/baseline.png",
    ]

    payload = {
        "generated_by": "scripts/run_mission007_baseline.py",
        "run_id": run_id,
        "run_dir": str(evidence_dir),
        "mission": (
            "Mission 007 baseline: Gate A 30 s x 5 undisturbed standing plus "
            "5 N*s fixed-foot disturbance recovery, 100 trials across six azimuths"
        ),
        "non_claims": NON_CLAIMS,
        "config_sha256": sha,
        "model_path": MODEL_PATH,
        "environment": environment,
        "git": provenance.get_git_fingerprint(core.REPO_ROOT),
        "simulation": {
            "timestep_s": dt,
            "gate_a_duration_s": float(balance.GATE_A_DURATION_S),
            "gate_a_runs": int(balance.GATE_A_RUNS),
            "gate_a_planned_steps_per_run": round(
                float(balance.GATE_A_DURATION_S) / dt
            ),
            "trial_duration_s": float(BASELINE_TRIAL_DURATION_S),
            "disturbance_impulse_ns": float(BASELINE_IMPULSE_NS),
            "disturbance_onset_s": float(BASELINE_ONSET_S),
            "disturbance_duration_s": float(BASELINE_DURATION_S),
            "disturbance_trial_count": int(disturbance["trial_count"]),
            "disturbance_azimuth_plan": [
                [float(azimuth), int(count)] for azimuth, count in BASELINE_AZIMUTH_PLAN
            ],
            "overall_recovery_threshold": float(OVERALL_RECOVERY_THRESHOLD),
            "recovery_threshold_count": int(
                round(OVERALL_RECOVERY_THRESHOLD * disturbance["trial_count"])
            ),
            "nominal_pelvis_height_m": nominal,
            "recovery_window_s": float(balance.RECOVERY_WINDOW_S),
            "final_window_s": float(balance.FINAL_WINDOW_S),
            "recovery_time_limit_s": float(balance.RECOVERY_TIME_LIMIT_S),
            "pelvis_height_tolerance_m": float(balance.PELVIS_HEIGHT_TOLERANCE_M),
            "base_orientation_tolerance_deg": float(balance.ORIENTATION_TOLERANCE_DEG),
            "horizontal_displacement_tolerance_m": float(
                balance.HORIZONTAL_DISPLACEMENT_TOLERANCE_M
            ),
            "controller": (
                "unchanged Mission 002 control.standing.StandingController "
                "(kp_scale=1.0, kv_scale=1.0); config-sourced gains and limits"
            ),
        },
        "criteria_definitions": {
            "gate_a": {
                "max_pelvis_height_error_m": float(balance.GATE_A_PELVIS_HEIGHT_MAX_ERROR_M),
                "max_horizontal_displacement_m": float(balance.GATE_A_HORIZONTAL_DRIFT_M),
                "max_base_roll_deg": float(balance.GATE_A_MAX_ROLL_DEG),
                "max_base_pitch_deg": float(balance.GATE_A_MAX_PITCH_DEG),
                "joint_limit_violations_beyond_tolerance": int(
                    balance.GATE_A_CONTACT_LOSS_STEPS
                ),
                "non_finite_states": int(balance.GATE_A_NONFINITE_STATES),
                "contact_loss_steps": int(balance.GATE_A_CONTACT_LOSS_STEPS),
                "joint_limit_tolerance_rad": float(balance.JOINT_LIMIT_TOLERANCE_RAD),
            },
            "recovery": {
                "recovery_window_s": float(balance.RECOVERY_WINDOW_S),
                "final_window_s": float(balance.FINAL_WINDOW_S),
                "recovery_time_limit_s": float(balance.RECOVERY_TIME_LIMIT_S),
                "pelvis_height_tolerance_m": float(balance.PELVIS_HEIGHT_TOLERANCE_M),
                "base_orientation_tolerance_deg": float(
                    balance.ORIENTATION_TOLERANCE_DEG
                ),
                "horizontal_displacement_tolerance_m": float(
                    balance.HORIZONTAL_DISPLACEMENT_TOLERANCE_M
                ),
                "fixed_foot_contact_required": True,
            },
            "overall_recovery_threshold": float(OVERALL_RECOVERY_THRESHOLD),
        },
        "gate_a": gate_a,
        "baseline_disturbance": {
            "impulse_ns": disturbance["impulse_ns"],
            "trial_count": disturbance["trial_count"],
            "recovered_count": disturbance["recovered_count"],
            "overall_recovery_rate": disturbance["overall_recovery_rate"],
            "threshold": disturbance["threshold"],
            "passed": disturbance["passed"],
            "per_azimuth": disturbance["per_azimuth"],
            "failure_categories": disturbance["failure_categories"],
            "outcome_counts": disturbance["outcome_counts"],
            "trials": disturbance["rows"],
        },
        "reproducibility": disturbance["reproducibility"],
        "overall_passed": overall_passed,
        "failure_reasons": failure_reasons,
        "timing": {
            "wall_time_s": wall_time_s,
        },
        "evidence_files": evidence_files,
    }

    # Overwrite protection: every evidence destination is checked before any
    # file is written; historical evidence is read-only and never silently
    # overwritten. Aborts with FileExistsError telling the operator to use a
    # new run ID or remove the destination manually.
    for destination in (json_path, md_path, csv_path, png_path, manifest_path):
        provenance.check_evidence_destination(destination)

    write_trial_csv(csv_path, disturbance["rows"])
    json_path.write_text(
        json.dumps(_sanitize_for_json(payload), indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_markdown(md_path, payload)
    make_plot(png_path, payload)

    finished_at = _utc_now_stamp()
    manifest = provenance.generate_provenance_manifest(
        run_id=run_id,
        mission_name=MISSION_NAME,
        config_path=CONFIG_PATH,
        schema_paths=[],
        scenario_paths=[],
        runner_version=__version__,
        dependency_versions={
            "python": platform.python_version(),
            "platform": platform.platform(),
            "mujoco": mujoco_version,
            "numpy": np.__version__,
            "matplotlib": matplotlib_version,
        },
        git_fingerprint=provenance.get_git_fingerprint(core.REPO_ROOT),
        exit_code=0 if overall_passed else 1,
        started_at=started_at,
        finished_at=finished_at,
    )
    provenance.write_provenance_manifest(manifest, manifest_path)

    for _level in (BASELINE_IMPULSE_NS,):
        print(
            f"[{'PASS' if disturbance['passed'] else 'FAIL'}] {float(_level):g} N*s: "
            f"recovered {disturbance['recovered_count']}/{disturbance['trial_count']} "
            f"rate={_fmt(disturbance['overall_recovery_rate'])} "
            f"threshold>={OVERALL_RECOVERY_THRESHOLD:.0%}"
        )
    for direction in disturbance["per_azimuth"]:
        print(
            f"  azimuth {direction['azimuth_deg']:.0f} deg: "
            f"{direction['recovered_count']}/{direction['trial_count']} "
            f"rate={_fmt(direction['fixed_foot_recovery_rate'])}"
        )
    print(
        f"Gate A: {'PASS' if gate_a['passed'] else 'FAIL'} "
        f"({gate_a['passed_runs']}/{gate_a['planned_runs']} runs)"
    )
    for reason in failure_reasons:
        print(f"[REASON] {reason}")
    print(
        f"reproducibility: {'PASS' if disturbance['reproducibility']['all_identical'] else 'FAIL'} "
        f"({disturbance['reproducibility']['identical_trials']}/"
        f"{disturbance['reproducibility']['checked_trials']} identical)"
    )
    print(f"overall: {'PASS' if overall_passed else 'FAIL'}")
    print(f"run id: {run_id}")
    print(f"evidence: {json_path}, {md_path}, {csv_path}, {png_path}")
    return 0 if overall_passed else 1


if __name__ == "__main__":
    sys.exit(main())
