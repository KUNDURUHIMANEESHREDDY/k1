"""Mission 003 baseline evidence runner (existing Mission 002 joint-PD controller).

Characterises the existing config-gain joint-PD standing controller over the frozen
Mission 003 disturbance matrix:
  - Gate A: 30 s x 5 undisturbed standing runs
  - Gate B/C: impulses 5/10/15 N*s x 6 azimuths x 10 trials = 180 disturbance trials

Writes evidence into a run-specific directory under simulation/results:

    simulation/results/<run_id>/
    |-- raw/
    |   |-- mission_003_baseline_trials.csv   # per-trial raw rows
    |   +-- provenance_manifest.json          # run provenance (code, config, env)
    |-- summary/
    |   |-- mission_003_baseline.json         # machine-readable summary
    |   +-- mission_003_baseline.md           # human-readable summary
    +-- _COMPLETE                             # completion sentinel, written last

The run ID is ``<mission>-<UTC timestamp>-<short git sha>`` (scripts/provenance.py).
Run directories are never overwritten: if the run directory already exists,
provenance.create_run_directory raises FileExistsError before anything is written.
The ``_COMPLETE`` sentinel is the final file written and only when the exit code
is 0; a run directory without the sentinel (crashed, interrupted, or non-zero
exit) must not be treated as complete evidence. Summary files are also copied to
the legacy flat paths (simulation/results/mission_003_baseline.json/.md) only when
those files do not already exist; historical evidence is read-only and never
overwritten, and a skipped legacy copy is logged as a warning.

Exit 0 when valid baseline evidence is produced, reporting pass/fail against the
approved criteria even when the baseline fails. No recovery controller is run.
Simulated baseline only; not physical validation. Console stdout and stderr are
not captured; the evidence files are the run record.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import platform
import shutil
import sys
import time
from pathlib import Path

import atlas_core as core
import numpy as np
import provenance

REPO_ROOT = core.REPO_ROOT
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from control import balance  # noqa: E402

MISSION_NAME = "mission-003"
__version__ = "1.0"

RESULTS_DIR = core.REPO_ROOT / "simulation" / "results"
MODEL_PATH = "simulation/mujoco/atlas01.xml"
CONFIG_PATH = core.REPO_ROOT / "requirements" / "atlas01_config.json"
SCENARIOS_DIR = core.REPO_ROOT / "requirements" / "scenarios"
SCHEMA_PATHS = (SCENARIOS_DIR / "schema.json",)
SCENARIO_PATHS = (SCENARIOS_DIR / "nominal.json",)
NON_CLAIMS = (
    "Simulated baseline characterisation of the existing Mission 002 joint-PD "
    "standing controller only. Not physical validation. No physical standing, "
    "balance-recovery, disturbance-rejection, walking or manipulation claim follows."
)


# ------------------------------------------------- evidence integrity helpers


def _utc_now_stamp() -> str:
    """Current UTC time formatted as ``YYYYMMDDTHHMMSSZ``."""
    moment = datetime.datetime.now(datetime.timezone.utc)
    return moment.strftime("%Y%m%dT%H%M%SZ")


def _existing_paths(paths: tuple[Path, ...]) -> list[Path]:
    """Keep only the candidate paths that exist on disk.

    Scenario/schema files are optional inputs; absent files are simply not
    hashed into the provenance manifest.
    """
    return [Path(path) for path in paths if Path(path).is_file()]


def _write_legacy_copy(source: Path, legacy_path: Path) -> bool:
    """Copy a freshly written summary file to the legacy flat path when free.

    Backward compatibility for tooling that reads ``simulation/results/<name>``.
    Historical evidence is read-only: if the legacy destination already exists
    the copy is skipped with a warning and the existing file is never
    overwritten. Returns True when the copy was written.
    """
    try:
        provenance.check_evidence_destination(legacy_path)
    except FileExistsError:
        print(
            f"[WARN] legacy evidence destination exists; skipping legacy copy "
            f"(historical evidence is read-only): {legacy_path}"
        )
        return False
    shutil.copyfile(source, legacy_path)
    return True


def _write_completion_sentinel(
    run_dir: Path, finished_at: str, exit_code: int
) -> None:
    """Write the ``_COMPLETE`` sentinel as the final action of a successful run.

    Written only after every raw file, summary file and the provenance manifest
    have been flushed, and only when the exit code is 0. The write is atomic
    (staging file plus ``os.replace``) so an observer never sees a partial
    sentinel. A run directory without ``_COMPLETE`` is incomplete or failed.
    """
    staging = run_dir / "_COMPLETE.tmp"
    sentinel = run_dir / "_COMPLETE"
    payload = json.dumps(
        {"finished_at": finished_at, "exit_code": exit_code},
        indent=2,
        sort_keys=True,
    ) + "\n"
    staging.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(staging, sentinel)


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


def _max_metric(rows, key):
    values = []
    for row in rows:
        value = row.get(key)
        if value is None or isinstance(value, bool):
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if np.isfinite(number):
            values.append(number)
    return float(max(values)) if values else None


def _mean_or_none(values):
    values = [float(value) for value in values if value is not None]
    values = [value for value in values if np.isfinite(value)]
    return float(sum(values) / len(values)) if values else None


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
            writer.writerow(
                [_csv_cell(row.get(column)) for column in balance.TRIAL_CSV_COLUMNS]
            )


def _summarize_group(rows):
    rows = list(rows)
    count = len(rows)
    recovered = sum(item.get("passed") for item in rows)
    outcomes = {}
    for row in rows:
        outcome = str(row.get("outcome"))
        outcomes[outcome] = outcomes.get(outcome, 0) + 1
    recovery_times = [
        row.get("recovery_time_s")
        for row in rows
        if row.get("recovery_time_s") is not None
    ]
    return {
        "trial_count": count,
        "recovered": recovered,
        "fixed_foot_recovery_rate": (float(recovered) / float(count))
        if count
        else None,
        "stepping_required_trials": sum(
            item.get("classification") == "stepping_required" for item in rows
        ),
        "recovery_failed_trials": sum(
            item.get("outcome") == "recovery_failed" for item in rows
        ),
        "numerical_failure_trials": sum(
            item.get("outcome") == "numerical_failure" for item in rows
        ),
        "outcome_counts": outcomes,
        "recovery_time_s_mean": _mean_or_none(recovery_times),
        "recovery_time_s_max": _max_metric(rows, "recovery_time_s"),
        "peak_pelvis_height_error_m_max": _max_metric(
            rows, "peak_pelvis_height_error_m"
        ),
        "peak_base_orientation_deg_max": _max_metric(
            rows, "peak_base_orientation_deg"
        ),
        "peak_horizontal_displacement_m_max": _max_metric(
            rows, "peak_horizontal_displacement_m"
        ),
        "peak_utilisation_max": _max_metric(rows, "peak_utilisation"),
        "peak_joint_limit_violation_rad_max": _max_metric(
            rows, "peak_joint_limit_violation_rad"
        ),
        "peak_com_horizontal_displacement_m_max": _max_metric(
            rows, "peak_com_horizontal_displacement_m"
        ),
        "contact_loss_trials": sum(
            (item.get("contact_loss_steps") or 0) != 0 for item in rows
        ),
        "contact_loss_steps_total": int(
            sum(int(row.get("contact_loss_steps") or 0) for row in rows)
        ),
        "saturation_trials": sum(
            (item.get("saturation_steps") or 0) != 0 for item in rows
        ),
        "saturation_steps_total": int(
            sum(int(row.get("saturation_steps") or 0) for row in rows)
        ),
        "joint_limit_violation_trials": sum(
            (item.get("joint_limit_violation_steps") or 0) != 0 for item in rows
        ),
        "torque_limit_violation_trials": sum(
            (item.get("torque_limit_violation_steps") or 0) != 0 for item in rows
        ),
    }


def _near_limit_summary(results, cfg):
    joints_order = [joint["name"] for joint in cfg["joints"]]
    stats = {
        name: {
            "name": name,
            "start_rad": None,
            "limit_lo_rad": None,
            "limit_hi_rad": None,
            "lower_margin_rad": None,
            "upper_margin_rad": None,
            "margin_rad": None,
            "nearest_limit": None,
            "near_limit": None,
            "trials_at_or_near_limit": 0,
        }
        for name in joints_order
    }
    trials_measured = 0
    trials_with_any = 0
    for result in results:
        near = result["near_limit_start"]
        trials_measured += 1
        if int(near["near_limit_count"]) > 0:
            trials_with_any += 1
        for row in near["joints"]:
            entry = stats[row["name"]]
            if entry["start_rad"] is None:
                entry["start_rad"] = row["start_rad"]
                entry["limit_lo_rad"] = row["limit_lo_rad"]
                entry["limit_hi_rad"] = row["limit_hi_rad"]
                entry["lower_margin_rad"] = row["lower_margin_rad"]
                entry["upper_margin_rad"] = row["upper_margin_rad"]
                entry["margin_rad"] = row["margin_rad"]
                entry["nearest_limit"] = row["nearest_limit"]
                entry["near_limit"] = bool(row["near_limit"])
            if row["near_limit"]:
                entry["trials_at_or_near_limit"] += 1
    joints = []
    for name in joints_order:
        entry = stats[name]
        entry["trial_fraction"] = (
            float(entry["trials_at_or_near_limit"]) / float(trials_measured)
            if trials_measured
            else None
        )
        joints.append(entry)
    return {
        "tolerance_rad": float(balance.JOINT_LIMIT_TOLERANCE_RAD),
        "start_pose": "zero pose after incoming reset and mj_forward",
        "trials_measured": int(trials_measured),
        "trials_with_any_near_limit": int(trials_with_any),
        "near_limit_joints": [
            entry["name"]
            for entry in joints
            if entry["trials_at_or_near_limit"] > 0
        ],
        "joints": joints,
    }


def _gate_a_summary(runs):
    if runs:
        criteria_summary = []
        for template in runs[0]["criteria"]:
            name = template["name"]
            rows = [
                next(row for row in run["criteria"] if row["name"] == name)
                for run in runs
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
    else:
        criteria_summary = []
    passed_runs = sum(1 for run in runs if run["passed"])
    return {
        "runs": runs,
        "run_count": len(runs),
        "planned_runs": int(balance.GATE_A_RUNS),
        "passed_runs": int(passed_runs),
        "criteria_summary": criteria_summary,
        "passed": bool(len(runs) == balance.GATE_A_RUNS and passed_runs == len(runs)),
    }


def write_markdown(path, payload):
    lines = [
        "# Mission 003 baseline evidence (existing Mission 002 PD controller)",
        "",
        "- generated by: `scripts/run_mission003_baseline.py`",
        f"- run id: `{payload['run_id']}`",
        f"- run directory: `{payload['run_dir']}`",
        f"- controller: {payload['controller']}",
        f"- model: `{payload['model_path']}`",
        f"- config sha256: `{payload['config_sha256']}`",
        (
            f"- environment: Python {payload['environment']['python']}, "
            f"MuJoCo {payload['environment']['mujoco']}, "
            f"NumPy {payload['environment']['numpy']}"
        ),
        (
            f"- timestep: {payload['simulation']['timestep_s']} s; Gate A "
            f"{payload['simulation']['gate_a_duration_s']} s x "
            f"{payload['simulation']['gate_a_runs']} runs; disturbance trials "
            f"{payload['simulation']['trial_duration_s']} s, impulse onset "
            f"{payload['simulation']['disturbance_onset_s']} s for "
            f"{payload['simulation']['disturbance_duration_s']} s"
        ),
        (
            "- nominal pelvis height: "
            f"{_fmt(payload['simulation']['nominal_pelvis_height_m'])} m"
        ),
        (
            "- overall baseline vs approved criteria: "
            f"**{'PASS' if payload['baseline_passed'] else 'FAIL'}** "
            "(15 N*s level is report-only)"
        ),
        f"- non-claims: {payload['non_claims']}",
        "",
        "## Gate A - 30 s undisturbed standing, 5 runs",
        "",
        (
            "| Run | Seed | Result | Steps | Peak height error (m) | "
            "Peak horizontal displacement (m) | Roll (deg) | Pitch (deg) | "
            "Combined tilt (deg) | Joint-limit violation steps | "
            "Peak limit violation (rad) | Non-finite states | Contact-loss steps |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for run in payload["gate_a"]["runs"]:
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
    for row in payload["gate_a"]["criteria_summary"]:
        lines.append(
            f"| {row['name']} | {_fmt(row['worst_measured'])} | "
            f"{row['threshold']} | {row['passed_runs']}/{payload['gate_a']['run_count']} | "
            f"{'PASS' if row['passed'] else 'FAIL'} |"
        )
    if payload["gate_a"]["failure_reasons"]:
        lines += ["", "Gate A failure reasons:", ""]
        for reason in payload["gate_a"]["failure_reasons"]:
            lines.append(f"- {reason}")

    lines += [
        "",
        "## Gate B/C - impulse disturbance trials (existing Mission 002 PD)",
        "",
        (
            "| Impulse (N*s) | Required fixed-foot recovery | Trials | Recovered | Rate | "
            "Result | Stepping-required trials | Contact-loss trials | "
            "Max recovery time (s) | Peak height error (m) | Peak orientation (deg) | "
            "Peak horizontal displacement (m) | Peak utilisation | "
            "Peak joint-limit violation (rad) |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for level in balance.IMPULSE_LEVELS:
        level_data = payload["gate_bc"]["levels"][f"{float(level):g}"]
        summary = level_data["summary"]
        if level_data["report_only"]:
            result_text = "REPORT-ONLY"
            required_text = "none (report-only)"
        else:
            result_text = "PASS" if level_data["criteria_passed"] else "FAIL"
            required_text = f">= {level_data['required_rate']:.0%}"
        lines.append(
            f"| {_fmt(level)} | {required_text} | {level_data['trial_count']} | "
            f"{level_data['recovered_count']} | "
            f"{_fmt(level_data['fixed_foot_recovery_rate'])} | {result_text} | "
            f"{summary['stepping_required_trials']} | "
            f"{summary['contact_loss_trials']} | "
            f"{_fmt(summary['recovery_time_s_max'])} | "
            f"{_fmt(summary['peak_pelvis_height_error_m_max'])} | "
            f"{_fmt(summary['peak_base_orientation_deg_max'])} | "
            f"{_fmt(summary['peak_horizontal_displacement_m_max'])} | "
            f"{_fmt(summary['peak_utilisation_max'])} | "
            f"{_fmt(summary['peak_joint_limit_violation_rad_max'])} |"
        )

    lines += [
        "",
        "### By impulse level and azimuth direction",
        "",
    ]
    for level in balance.IMPULSE_LEVELS:
        level_data = payload["gate_bc"]["levels"][f"{float(level):g}"]
        lines += [
            f"**{_fmt(level)} N*s** (10 trials per direction)",
            "",
            (
                "| Azimuth (deg CCW from +X) | Recovered | Rate | Result | "
                "Stepping-required | Recovery-failed | Max recovery time (s) | "
                "Peak height error (m) | Peak orientation (deg) | "
                "Peak horizontal displacement (m) | Peak utilisation | "
                "Contact-loss steps |"
            ),
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for direction in level_data["by_direction"]:
            summary = direction["summary"]
            if direction["report_only"]:
                result_text = "REPORT-ONLY"
            else:
                result_text = "PASS" if direction["criteria_passed"] else "FAIL"
            lines.append(
                f"| {_fmt(direction['azimuth_deg'])} | "
                f"{direction['recovered_count']}/{direction['trial_count']} | "
                f"{_fmt(direction['fixed_foot_recovery_rate'])} | {result_text} | "
                f"{summary['stepping_required_trials']} | "
                f"{summary['recovery_failed_trials']} | "
                f"{_fmt(summary['recovery_time_s_max'])} | "
                f"{_fmt(summary['peak_pelvis_height_error_m_max'])} | "
                f"{_fmt(summary['peak_base_orientation_deg_max'])} | "
                f"{_fmt(summary['peak_horizontal_displacement_m_max'])} | "
                f"{_fmt(summary['peak_utilisation_max'])} | "
                f"{summary['contact_loss_steps_total']} |"
            )
        lines.append("")

    failing = [row for row in payload["gate_bc"]["trials"] if not row["passed"]]
    lines += [
        "## Baseline failures (failed trials with measured values)",
        "",
    ]
    if payload["failure_reasons"]:
        for reason in payload["failure_reasons"]:
            lines.append(f"- {reason}")
        lines.append("")
    if not failing:
        lines.append("No failed disturbance trials.")
        lines.append("")
    else:
        lines += [
            (
                "| Trial | Impulse (N*s) | Azimuth (deg) | Repeat | Outcome | "
                "Recovery time (s) | Final height error (m) | Final orientation (deg) | "
                "Final horizontal displacement (m) | Contact-loss steps | "
                "Stepping required | Saturation steps | Peak utilisation | "
                "Peak joint-limit violation (rad) | Failure reasons |"
            ),
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in failing:
            reasons = "; ".join(row.get("failure_reasons") or [])
            lines.append(
                f"| {row['trial_id']} | {_fmt(row['impulse_ns'])} | "
                f"{_fmt(row['azimuth_deg'])} | {row['repeat']} | {row['outcome']} | "
                f"{_fmt(row.get('recovery_time_s'))} | "
                f"{_fmt(row.get('final_pelvis_height_error_m'))} | "
                f"{_fmt(row.get('final_base_orientation_deg'))} | "
                f"{_fmt(row.get('final_horizontal_displacement_m'))} | "
                f"{_fmt(row.get('contact_loss_steps'))} | "
                f"{_fmt(row.get('stepping_required'))} | "
                f"{_fmt(row.get('saturation_steps'))} | "
                f"{_fmt(row.get('peak_utilisation'))} | "
                f"{_fmt(row.get('peak_joint_limit_violation_rad'))} | {reasons} |"
            )
        lines.append("")

    lines += [
        "## Neutral-pose start near joint limits",
        "",
        (
            f"- tolerance: {_fmt(payload['near_limit_start']['tolerance_rad'])} rad; "
            f"trials measured: {payload['near_limit_start']['trials_measured']}; "
            "trials with any joint at/near a limit: "
            f"{payload['near_limit_start']['trials_with_any_near_limit']}"
        ),
        "",
        (
            "| Joint | Start (rad) | Lower limit (rad) | Upper limit (rad) | "
            "Nearest margin (rad) | Nearest limit | Start near limit | "
            "Trials at/near limit | Fraction of trials |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in payload["near_limit_start"]["joints"]:
        lines.append(
            f"| {row['name']} | {_fmt(row['start_rad'])} | "
            f"{_fmt(row['limit_lo_rad'])} | {_fmt(row['limit_hi_rad'])} | "
            f"{_fmt(row['margin_rad'])} | {row['nearest_limit']} | "
            f"{_fmt(row['near_limit'])} | {row['trials_at_or_near_limit']} | "
            f"{_fmt(row['trial_fraction'])} |"
        )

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
        "No physical standing, balance-recovery or disturbance-rejection claim follows.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        default=str(RESULTS_DIR),
        help=(
            "base directory for the run-specific evidence directory "
            "(default: simulation/results). A unique run-ID subdirectory is "
            "created inside it; an existing run directory is never overwritten."
        ),
    )
    args = parser.parse_args(argv)
    base_dir = Path(args.out_dir)

    # Run identity and destination are fixed before any simulation or write so
    # a destination collision fails fast. FileExistsError propagates by design.
    run_id = provenance.generate_run_id(MISSION_NAME)
    run_dir = provenance.create_run_directory(base_dir, run_id)
    raw_dir = run_dir / "raw"
    summary_dir = run_dir / "summary"
    started_at = _utc_now_stamp()

    started = time.perf_counter()
    cfg = core.load_config()
    sha = core.config_sha256()
    nominal = float(core.root_height_offset(cfg))

    try:
        import mujoco

        model = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / balance.MJCF_REL))
        mujoco_version = mujoco.__version__
    except Exception as exc:  # noqa: BLE001
        model = None
        mujoco_version = f"unavailable ({exc})"

    dt = float(cfg["simulation_defaults"]["timestep_s"])
    if model is not None:
        dt = float(model.opt.timestep)

    gate_a_results = []
    gate_a_run_payloads = []
    for spec in balance.build_gate_a_specs():
        result = balance.run_disturbance_trial(
            spec, cfg=cfg, model=model, collect_log=False
        )
        gate_a_results.append(result)
        metrics = result["metrics"]
        gate_a_run_payloads.append(
            {
                "run": spec["run"],
                "trial_id": spec["trial_id"],
                "seed": spec["seed"],
                "duration_s": spec["trial_duration_s"],
                "passed": result["passed"],
                "state_finite": result["state_finite"],
                "failure_reasons": result["failure_reasons"],
                "criteria": result["gate_a"]["criteria"] if result["gate_a"] else [],
                "metrics": metrics,
                "near_limit_count": metrics.get("near_limit_count"),
                "near_limit_joints": metrics.get("near_limit_joints"),
                "wall_time_s": result["wall_time_s"],
            }
        )

    trial_results = []
    rows = []
    for spec in balance.build_trial_specs():
        result = balance.run_disturbance_trial(
            spec, cfg=cfg, model=model, collect_log=False
        )
        trial_results.append(result)
        rows.append(_trial_row(result))
    bc_wall_time_s = float(time.perf_counter() - started)

    gate_a = _gate_a_summary(gate_a_run_payloads)
    gate_a_failure_reasons = []
    if not gate_a["passed"]:
        gate_a_failure_reasons.append(
            f"Gate A: {gate_a['passed_runs']}/{gate_a['planned_runs']} runs passed, "
            f"required {gate_a['planned_runs']}/{gate_a['planned_runs']}"
        )
    for run in gate_a_run_payloads:
        for reason in run["failure_reasons"]:
            gate_a_failure_reasons.append(f"Gate A run {run['run']}: {reason}")
    gate_a["failure_reasons"] = gate_a_failure_reasons

    levels = {}
    baseline_failures = list(gate_a_failure_reasons)
    for level in balance.IMPULSE_LEVELS:
        level_rows = [row for row in rows if row["impulse_ns"] == float(level)]
        evaluation = balance.evaluate_level(level, level_rows)
        summary = _summarize_group(level_rows)
        by_direction = []
        for azimuth in balance.AZIMUTH_DEGREES:
            direction_rows = [
                row for row in level_rows if row["azimuth_deg"] == float(azimuth)
            ]
            direction_evaluation = balance.evaluate_level(level, direction_rows)
            by_direction.append(
                {
                    "impulse_ns": float(level),
                    "azimuth_deg": float(azimuth),
                    "trial_count": direction_evaluation["trial_count"],
                    "recovered_count": direction_evaluation["recovered_count"],
                    "fixed_foot_recovery_rate": direction_evaluation[
                        "fixed_foot_recovery_rate"
                    ],
                    "required_rate": direction_evaluation["required_rate"],
                    "report_only": direction_evaluation["report_only"],
                    "criteria_passed": direction_evaluation["passed"],
                    "summary": _summarize_group(direction_rows),
                }
            )
        entry = {
            "impulse_ns": float(level),
            "trial_count": evaluation["trial_count"],
            "recovered_count": evaluation["recovered_count"],
            "fixed_foot_recovery_rate": evaluation["fixed_foot_recovery_rate"],
            "required_rate": evaluation["required_rate"],
            "report_only": evaluation["report_only"],
            "criteria_passed": evaluation["passed"],
            "summary": summary,
            "by_direction": by_direction,
        }
        levels[f"{float(level):g}"] = entry
        if evaluation["passed"] is False:
            baseline_failures.append(
                f"Gate B/C {float(level):g} N*s: fixed-foot recovery rate "
                f"{_fmt(evaluation['fixed_foot_recovery_rate'])} below required "
                f"{float(evaluation['required_rate']):.0%} "
                f"({evaluation['recovered_count']}/{evaluation['trial_count']} trials)"
            )
    baseline_passed = bool(
        gate_a["passed"]
        and all(
            entry["criteria_passed"] is not False for entry in levels.values()
        )
    )

    all_results = gate_a_results + trial_results
    near_limit = _near_limit_summary(all_results, cfg)

    json_path = summary_dir / "mission_003_baseline.json"
    md_path = summary_dir / "mission_003_baseline.md"
    csv_path = raw_dir / "mission_003_baseline_trials.csv"

    evidence_files = [
        "raw/mission_003_baseline_trials.csv",
        "summary/mission_003_baseline.json",
        "summary/mission_003_baseline.md",
        "raw/provenance_manifest.json",
    ]

    environment = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "mujoco": mujoco_version,
        "numpy": np.__version__,
    }
    payload = {
        "generated_by": "scripts/run_mission003_baseline.py",
        "run_id": run_id,
        "run_dir": str(run_dir),
        "mission": (
            "Mission 003 Task 1 baseline characterisation of the existing Mission 002 "
            "joint-PD standing controller"
        ),
        "non_claims": NON_CLAIMS,
        "config_sha256": sha,
        "model_path": MODEL_PATH,
        "environment": environment,
        "controller": (
            "existing Mission 002 control.standing.StandingController with "
            "kp_scale=1.0, kv_scale=1.0; config-sourced gains and limits"
        ),
        "simulation": {
            "timestep_s": dt,
            "gate_a_duration_s": float(balance.GATE_A_DURATION_S),
            "gate_a_runs": int(balance.GATE_A_RUNS),
            "gate_a_planned_steps_per_run": round(
                float(balance.GATE_A_DURATION_S) / dt
            ),
            "trial_duration_s": float(balance.TRIAL_DURATION_S),
            "trial_planned_steps": round(float(balance.TRIAL_DURATION_S) / dt),
            "disturbance_onset_s": float(balance.DISTURBANCE_ONSET_S),
            "disturbance_duration_s": float(balance.DISTURBANCE_DURATION_S),
            "disturbance_sequence": (
                "impulses 5/10/15 N*s x azimuths 0/60/120/180/240/300 deg CCW from "
                "+X x 10 deterministic repeats = 180 trials"
            ),
            "nominal_pelvis_height_m": nominal,
        },
        "criteria_definitions": balance.frozen_criteria_definitions(),
        "gate_a": gate_a,
        "gate_bc": {
            "trial_count": len(rows),
            "planned_trial_count": (
                len(balance.IMPULSE_LEVELS)
                * len(balance.AZIMUTH_DEGREES)
                * int(balance.TRIALS_PER_DIRECTION)
            ),
            "levels": levels,
            "trials": rows,
            "criteria_passed": bool(
                all(
                    entry["criteria_passed"] is not False
                    for entry in levels.values()
                )
            ),
        },
        "near_limit_start": near_limit,
        "baseline_passed": baseline_passed,
        "failure_reasons": baseline_failures,
        "timing": {
            "wall_time_s": float(time.perf_counter() - started),
            "gate_a_plus_bc_wall_time_s": bc_wall_time_s,
        },
        "evidence_files": evidence_files,
    }

    write_trial_csv(csv_path, rows)
    json_path.write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_markdown(md_path, payload)

    # Backward-compatible legacy copies; skipped when the historical flat
    # evidence already exists (it is read-only).
    for source, name in (
        (json_path, "mission_003_baseline.json"),
        (md_path, "mission_003_baseline.md"),
    ):
        _write_legacy_copy(source, RESULTS_DIR / name)

    issues = []
    try:
        loaded = json.loads(json_path.read_text(encoding="utf-8"))
        issues.extend(balance.baseline_evidence_issues(loaded, cfg))
    except Exception as exc:  # noqa: BLE001
        issues.append(f"could not re-read evidence JSON: {type(exc).__name__}: {exc}")
    for path in (json_path, md_path, csv_path):
        if not path.exists() or path.stat().st_size <= 0:
            issues.append(f"evidence file missing or empty: {path}")

    # Exit 0 only when valid evidence was produced, even when the baseline
    # itself fails the approved criteria.
    exit_code = 1 if issues else 0
    finished_at = _utc_now_stamp()
    manifest = provenance.generate_provenance_manifest(
        run_id=run_id,
        mission_name=MISSION_NAME,
        config_path=CONFIG_PATH,
        schema_paths=_existing_paths(SCHEMA_PATHS),
        scenario_paths=_existing_paths(SCENARIO_PATHS),
        runner_version=__version__,
        dependency_versions={
            "python": platform.python_version(),
            "platform": platform.platform(),
            "mujoco": mujoco_version,
            "numpy": np.__version__,
        },
        git_fingerprint=provenance.get_git_fingerprint(core.REPO_ROOT),
        exit_code=exit_code,
        started_at=started_at,
        finished_at=finished_at,
    )
    provenance.write_provenance_manifest(
        manifest, raw_dir / "provenance_manifest.json"
    )

    # Completion sentinel: the final file written, only for a zero exit code.
    if exit_code == 0:
        _write_completion_sentinel(run_dir, finished_at, exit_code)

    for level in balance.IMPULSE_LEVELS:
        entry = levels[f"{float(level):g}"]
        if entry["report_only"]:
            result_text = "REPORT-ONLY"
            required_text = "none"
        else:
            result_text = "PASS" if entry["criteria_passed"] else "FAIL"
            required_text = f">= {entry['required_rate']:.0%}"
        print(
            f"[{result_text}] {float(level):g} N*s: recovered "
            f"{entry['recovered_count']}/{entry['trial_count']} "
            f"rate={_fmt(entry['fixed_foot_recovery_rate'])} required={required_text}"
        )
    print(
        f"Gate A: {'PASS' if gate_a['passed'] else 'FAIL'} "
        f"({gate_a['passed_runs']}/{gate_a['planned_runs']} runs)"
    )
    for reason in baseline_failures:
        print(f"[BASELINE REASON] {reason}")
    failed_trials = sum(1 for item in rows if not item.get("passed"))
    print(f"Gate B/C failed trials: {failed_trials}/{len(rows)}")
    print(
        "near-limit start joints: "
        + (", ".join(near_limit["near_limit_joints"]) or "none")
        + f" across {near_limit['trials_with_any_near_limit']}/"
        f"{near_limit['trials_measured']} trials"
    )
    print(f"baseline vs approved criteria: {'PASS' if baseline_passed else 'FAIL'}")
    print(f"run id: {run_id}")
    print(f"evidence: {json_path}, {md_path}, {csv_path}")
    if issues:
        for issue in issues:
            print(f"[EVIDENCE ISSUE] {issue}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
