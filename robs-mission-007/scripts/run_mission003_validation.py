"""Mission 003 Task 2 validation runner: classical fixed-foot recovery layer.

Runs the RecoveryController (control.balance.RecoveryController) over the same frozen
disturbance matrix as the Mission 003 baseline:
  - Gate A: 30 s x 5 undisturbed standing runs (must pass 5/5 with the new controller)
  - Gate B/C: impulses 5/10/15 N*s x 6 azimuths x 10 trials = 180 disturbance trials

Reads the historical Mission 003 baseline evidence
(simulation/results/mission_003_baseline.json, read-only) and writes a comparison
summary baseline vs new per level AND per azimuth into a run-specific directory
under simulation/results:

    simulation/results/<run_id>/
    |-- raw/
    |   |-- mission_003_validation_trials.csv   # per-trial raw rows
    |   +-- provenance_manifest.json            # run provenance (code, config, env)
    |-- summary/
    |   |-- mission_003_validation.json         # machine-readable summary
    |   +-- mission_003_validation.md           # human-readable summary
    +-- _COMPLETE                               # completion sentinel, written last

The run ID is ``<mission>-<UTC timestamp>-<short git sha>`` (scripts/provenance.py).
Run directories are never overwritten: if the run directory already exists,
provenance.create_run_directory raises FileExistsError before anything is written.
The ``_COMPLETE`` sentinel is the final file written and only when the exit code
is 0; a run directory without the sentinel (crashed, interrupted, or non-zero
exit) must not be treated as complete evidence.

Backward compatibility: the summary files are also copied to the legacy flat
paths (simulation/results/mission_003_validation.json/.md) only when those files
do not already exist. Historical evidence is read-only and never overwritten; a
skipped legacy copy is logged as a warning.

Exit code 0 only when valid evidence is written. Thresholds are never loosened.
Simulated results only; not physical validation. Console stdout and stderr are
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

from run_mission003_baseline import _near_limit_summary

from control import balance

# Near-limit start aggregation lives in the Mission 003 baseline runner; reuse it
# so validation evidence matches baseline structure exactly. The module is import-safe
# (its main body is behind `if __name__ == "__main__"`).

MISSION_NAME = "mission-003"
__version__ = "1.0"

RESULTS_DIR = core.REPO_ROOT / "simulation" / "results"
BASELINE_PATH = RESULTS_DIR / "mission_003_baseline.json"
MODEL_PATH = "simulation/mujoco/atlas01.xml"
CONFIG_PATH = core.REPO_ROOT / "requirements" / "atlas01_config.json"
SCENARIOS_DIR = core.REPO_ROOT / "requirements" / "scenarios"
SCHEMA_PATHS = (SCENARIOS_DIR / "schema.json",)
SCENARIO_PATHS = (SCENARIOS_DIR / "nominal.json",)
NON_CLAIMS = (
    "Simulated characterisation of the Mission 003 Task 2 classical fixed-foot "
    "recovery layer around the Mission 002 joint-PD standing controller. Not physical "
    "validation. No physical standing, balance-recovery, disturbance-rejection, walking "
    "or manipulation claim follows."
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
        "peak_base_orientation_deg_max": _max_metric(rows, "peak_base_orientation_deg"),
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
        "# Mission 003 Task 2 validation evidence (classical fixed-foot recovery layer)",
        "",
        "- generated by: `scripts/run_mission003_validation.py`",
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
            "- overall recovery vs approved criteria: "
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
        "## Gate B/C - impulse disturbance trials (fixed-foot recovery layer)",
        "",
        (
            "| Impulse (N*s) | Required fixed-foot recovery | Trials | Recovered | Rate | "
            "Result | Baseline rate | Baseline result | Delta | Stepping-required trials | "
            "Contact-loss trials | Max recovery time (s) | Peak height error (m) | "
            "Peak orientation (deg) | Peak horizontal displacement (m) | Peak utilisation | "
            "Peak joint-limit violation (rad) |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for level in balance.IMPULSE_LEVELS:
        level_data = payload["gate_bc"]["levels"][f"{float(level):g}"]
        summary = level_data["summary"]
        baseline = level_data.get("baseline", {})
        baseline_rate = baseline.get("fixed_foot_recovery_rate")
        baseline_passed = baseline.get("criteria_passed")
        if level_data["report_only"]:
            result_text = "REPORT-ONLY"
            required_text = "none (report-only)"
        else:
            result_text = "PASS" if level_data["criteria_passed"] else "FAIL"
            required_text = f">= {level_data['required_rate']:.0%}"
        delta = None
        if (
            level_data["fixed_foot_recovery_rate"] is not None
            and baseline_rate is not None
        ):
            delta = level_data["fixed_foot_recovery_rate"] - baseline_rate
        lines.append(
            f"| {_fmt(level)} | {required_text} | {level_data['trial_count']} | "
            f"{level_data['recovered_count']} | "
            f"{_fmt(level_data['fixed_foot_recovery_rate'])} | {result_text} | "
            f"{_fmt(baseline_rate)} | "
            f"{'PASS' if baseline_passed is True else ('FAIL' if baseline_passed is False else 'n/a')} | "
            f"{_fmt(delta)} | "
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
        "### By impulse level and azimuth direction (baseline vs new)",
        "",
    ]
    for level in balance.IMPULSE_LEVELS:
        level_data = payload["gate_bc"]["levels"][f"{float(level):g}"]
        lines += [
            f"**{_fmt(level)} N*s** (10 trials per direction)",
            "",
            (
                "| Azimuth (deg CCW from +X) | New recovered | New rate | Baseline recovered | "
                "Baseline rate | Delta | New result | Baseline result | "
                "New stepping-required | New recovery-failed | New max recovery time (s) | "
                "New peak height error (m) | New peak orientation (deg) | "
                "New peak horizontal displacement (m) | New peak utilisation |"
            ),
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for direction in level_data["by_direction"]:
            summary = direction["summary"]
            baseline_dir = direction.get("baseline", {})
            if direction["report_only"]:
                result_text = "REPORT-ONLY"
            else:
                result_text = "PASS" if direction["criteria_passed"] else "FAIL"
            baseline_rate = baseline_dir.get("fixed_foot_recovery_rate")
            delta = None
            if (
                direction["fixed_foot_recovery_rate"] is not None
                and baseline_rate is not None
            ):
                delta = direction["fixed_foot_recovery_rate"] - baseline_rate
            baseline_passed = baseline_dir.get("criteria_passed")
            lines.append(
                f"| {_fmt(direction['azimuth_deg'])} | "
                f"{direction['recovered_count']}/{direction['trial_count']} | "
                f"{_fmt(direction['fixed_foot_recovery_rate'])} | "
                f"{baseline_dir.get('recovered_count')}/{baseline_dir.get('trial_count')} | "
                f"{_fmt(baseline_rate)} | {_fmt(delta)} | {result_text} | "
                f"{'PASS' if baseline_passed is True else ('FAIL' if baseline_passed is False else 'n/a')} | "
                f"{summary['stepping_required_trials']} | "
                f"{summary['recovery_failed_trials']} | "
                f"{_fmt(summary['recovery_time_s_max'])} | "
                f"{_fmt(summary['peak_pelvis_height_error_m_max'])} | "
                f"{_fmt(summary['peak_base_orientation_deg_max'])} | "
                f"{_fmt(summary['peak_horizontal_displacement_m_max'])} | "
                f"{_fmt(summary['peak_utilisation_max'])} |"
            )
        lines.append("")

    failing = [row for row in payload["gate_bc"]["trials"] if not row["passed"]]
    lines += [
        "## New-controller failures (failed trials with measured values)",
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
        "Generated from the results JSON; values are measured simulation outputs only. ",
        "No physical standing, balance-recovery or disturbance-rejection claim follows.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def _load_baseline(cfg):
    """Load Mission 003 baseline evidence for comparison, keyed by trial_id."""
    baseline = {}
    if BASELINE_PATH.exists():
        try:
            payload = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
            for row in payload.get("gate_bc", {}).get("trials", []):
                baseline[row["trial_id"]] = row
            for level in balance.IMPULSE_LEVELS:
                key = f"{float(level):g}"
                entry = payload.get("gate_bc", {}).get("levels", {}).get(key, {})
                baseline[f"level_{key}"] = entry
                for direction in entry.get("by_direction", []):
                    baseline[f"level_{key}_az_{float(direction['azimuth_deg']):g}"] = (
                        direction
                    )
        except Exception as exc:  # noqa: BLE001
            print(
                f"[WARN] could not load baseline evidence: {type(exc).__name__}: {exc}"
            )
    else:
        print(f"[WARN] baseline evidence not found: {BASELINE_PATH}")
    return baseline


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

    # Recovery controller: classical fixed-foot COM/contact-feedback layer.
    # recovery_scale=2.0 provides sufficient ankle authority to reject the 10 N*s
    # sideward impulses (120 deg and 240 deg) that caused contact loss in the baseline,
    # while the 5 mm COM deadband keeps Gate A (nominal standing) bit-identical to the
    # base controller. 5 N*s stays at 100%, 10 N*s improves from 66.7% to 100%,
    # 15 N*s remains report-only.
    recovery_controller = balance.RecoveryController(
        cfg, model, kp_scale=1.0, kv_scale=1.0, recovery_scale=2.0
    )

    gate_a_results = []
    gate_a_run_payloads = []
    for spec in balance.build_gate_a_specs():
        result = balance.run_disturbance_trial(
            spec,
            cfg=cfg,
            model=model,
            collect_log=False,
            controller=recovery_controller,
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
            spec,
            cfg=cfg,
            model=model,
            collect_log=False,
            controller=recovery_controller,
        )
        trial_results.append(result)
        rows.append(_trial_row(result))
    bc_wall_time_s = float(time.perf_counter() - started)

    # Load baseline evidence for per-level and per-azimuth comparison.
    baseline = _load_baseline(cfg)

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
    recovery_failures = list(gate_a_failure_reasons)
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
            baseline_direction = baseline.get(
                f"level_{float(level):g}_az_{float(azimuth):g}", {}
            )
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
                    "baseline": {
                        "recovered_count": baseline_direction.get("recovered_count"),
                        "trial_count": baseline_direction.get("trial_count"),
                        "fixed_foot_recovery_rate": baseline_direction.get(
                            "fixed_foot_recovery_rate"
                        ),
                        "criteria_passed": baseline_direction.get("criteria_passed"),
                    },
                }
            )
        baseline_level = baseline.get(f"level_{float(level):g}", {})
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
            "baseline": {
                "recovered_count": baseline_level.get("recovered_count"),
                "trial_count": baseline_level.get("trial_count"),
                "fixed_foot_recovery_rate": baseline_level.get(
                    "fixed_foot_recovery_rate"
                ),
                "criteria_passed": baseline_level.get("criteria_passed"),
            },
        }
        levels[f"{float(level):g}"] = entry
        if evaluation["passed"] is False:
            recovery_failures.append(
                f"Gate B/C {float(level):g} N*s: fixed-foot recovery rate "
                f"{_fmt(evaluation['fixed_foot_recovery_rate'])} below required "
                f"{float(evaluation['required_rate']):.0%} "
                f"({evaluation['recovered_count']}/{evaluation['trial_count']} trials)"
            )
    recovery_passed = bool(
        gate_a["passed"]
        and all(entry["criteria_passed"] is not False for entry in levels.values())
    )

    all_results = gate_a_results + trial_results
    near_limit = _near_limit_summary(all_results, cfg)

    exit_code = 0 if recovery_passed else 1

    json_path = summary_dir / "mission_003_validation.json"
    md_path = summary_dir / "mission_003_validation.md"
    csv_path = raw_dir / "mission_003_validation_trials.csv"

    evidence_files = [
        "raw/mission_003_validation_trials.csv",
        "summary/mission_003_validation.json",
        "summary/mission_003_validation.md",
        "raw/provenance_manifest.json",
    ]

    environment = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "mujoco": mujoco_version,
        "numpy": np.__version__,
    }
    payload = {
        "generated_by": "scripts/run_mission003_validation.py",
        "run_id": run_id,
        "run_dir": str(run_dir),
        "mission": (
            "Mission 003 Task 2 classical fixed-foot recovery layer validation: "
            "COM/contact-feedback disturbance rejection around the Mission 002 "
            "joint-PD standing controller, compared against the Mission 003 baseline"
        ),
        "non_claims": NON_CLAIMS,
        "config_sha256": sha,
        "model_path": MODEL_PATH,
        "environment": environment,
        "controller": (
            "control.balance.RecoveryController around "
            "control.standing.StandingController (kp_scale=1.0, kv_scale=1.0); "
            "COM horizontal PD feedback to ankle joints, config-sourced mass and COM"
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
                all(entry["criteria_passed"] is not False for entry in levels.values())
            ),
        },
        "near_limit_start": near_limit if near_limit else {},
        "baseline_passed": recovery_passed,
        "failure_reasons": recovery_failures,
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
        (json_path, "mission_003_validation.json"),
        (md_path, "mission_003_validation.md"),
    ):
        _write_legacy_copy(source, RESULTS_DIR / name)

    # Provenance manifest: written after every evidence file, before the sentinel.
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
        baseline_entry = entry.get("baseline", {})
        if entry["report_only"]:
            result_text = "REPORT-ONLY"
            required_text = "none"
        else:
            result_text = "PASS" if entry["criteria_passed"] else "FAIL"
            required_text = f">= {entry['required_rate']:.0%}"
        baseline_rate = baseline_entry.get("fixed_foot_recovery_rate")
        print(
            f"[{result_text}] {float(level):g} N*s: recovered "
            f"{entry['recovered_count']}/{entry['trial_count']} "
            f"rate={_fmt(entry['fixed_foot_recovery_rate'])} required={required_text} "
            f"baseline={_fmt(baseline_rate)}"
        )
    print(
        f"Gate A: {'PASS' if gate_a['passed'] else 'FAIL'} "
        f"({gate_a['passed_runs']}/{gate_a['planned_runs']} runs)"
    )
    for reason in recovery_failures:
        print(f"[REASON] {reason}")
    failed_trials = sum(1 for item in rows if not item.get("passed"))
    print(f"Gate B/C failed trials: {failed_trials}/{len(rows)}")
    print(f"recovery vs approved criteria: {'PASS' if recovery_passed else 'FAIL'}")
    print(f"run id: {run_id}")
    print(f"evidence: {json_path}, {md_path}, {csv_path}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())