"""Mission 002 controlled standing simulation runner (evidence generator).

Runs the config-driven joint PD standing controller on the generated MJCF through
control.standing.run_repeated and writes evidence under simulation/results:
  - mission_002_standing.json
  - mission_002_standing.md
  - mission_002_standing_log.csv (nominal run)
  - mission_002_standing.png (nominal run, 4 panels)

Exit code 0 only when every predefined standing criterion and repeatability pass.
Simulated nominal standing hold only; not physical validation.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
from pathlib import Path

import atlas_core as core
import numpy as np

REPO_ROOT = core.REPO_ROOT
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from control import standing

RESULTS_DIR = core.REPO_ROOT / "simulation" / "results"
NON_CLAIMS = (
    "Simulated nominal standing hold only. Not physical validation. "
    "No balance-recovery, disturbance-rejection or walking claim."
)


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
    return str(value)


def write_log_csv(path, log):
    columns = standing.LOG_COLUMNS
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(columns)
        series = (
            [log.get(column, []) for column in columns]
            if log
            else [[] for _ in columns]
        )
        rows = min((len(item) for item in series), default=0)
        for index in range(rows):
            row = []
            for values in series:
                value = values[index]
                if isinstance(value, (bool, np.bool_)):
                    row.append("1" if bool(value) else "0")
                elif isinstance(value, (int, np.integer)):
                    row.append(str(int(value)))
                else:
                    row.append(repr(float(value)))
            writer.writerow(row)


def make_plot(path, log, nominal, criteria):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    log = log or {}
    t = np.asarray(log.get("t_s", []), dtype=float)
    has_data = bool(t.size)

    fig, axes = plt.subplots(4, 1, figsize=(10.0, 12.0), sharex=True)
    window_lo, window_hi = standing.EVALUATION_WINDOW_S

    ax = axes[0]
    if has_data:
        ax.plot(t, np.asarray(log["pelvis_z_m"], dtype=float), label="pelvis z")
    ax.axhline(nominal, color="black", linewidth=1.0, label=f"nominal {nominal:.3f} m")
    band = float(criteria["pelvis_z_mean_tolerance_m"])
    ax.axhline(nominal + band, color="tab:green", linestyle="--", linewidth=0.8)
    ax.axhline(
        nominal - band,
        color="tab:green",
        linestyle="--",
        linewidth=0.8,
        label=f"mean band +/-{band:.3f} m",
    )
    max_dev = float(criteria["pelvis_z_max_deviation_m"])
    ax.axhline(
        nominal + max_dev,
        color="tab:orange",
        linestyle=":",
        linewidth=0.8,
        label=f"max deviation +/-{max_dev:.3f} m",
    )
    ax.axhline(nominal - max_dev, color="tab:orange", linestyle=":", linewidth=0.8)
    ax.set_ylabel("pelvis z (m)")
    ax.set_title("Mission 002 simulated standing: pelvis height vs nominal zero pose")
    ax.legend(loc="best", fontsize=8)

    ax = axes[1]
    tilt_limit = float(criteria["max_tilt_deg"])
    if has_data:
        ax.plot(t, np.asarray(log["pelvis_tilt_deg"], dtype=float), label="pelvis tilt")
        ax.plot(
            t, np.asarray(log["torso_tilt_deg"], dtype=float), label="torso_link tilt"
        )
    ax.axhline(
        tilt_limit,
        color="tab:red",
        linestyle="--",
        linewidth=0.8,
        label=f"limit {tilt_limit:.1f} deg",
    )
    ax.set_ylabel("tilt from +Z (deg)")
    ax.legend(loc="best", fontsize=8)

    ax = axes[2]
    util_limit = float(criteria["max_utilisation"])
    if has_data:
        ax.plot(
            t, np.asarray(log["max_utilisation"], dtype=float), label="max utilisation"
        )
    ax.axhline(
        util_limit,
        color="tab:red",
        linestyle="--",
        linewidth=0.8,
        label=f"limit {util_limit:.2f} of torque_max",
    )
    ax.set_ylabel("max torque utilisation")
    ax.legend(loc="best", fontsize=8)

    ax = axes[3]
    limit_violation = np.asarray(
        log.get("max_joint_limit_violation_rad", []), dtype=float
    )
    if has_data:
        both = np.asarray(log["both_feet_contact"], dtype=float)
        ax.plot(
            t, both, drawstyle="steps-post", color="tab:blue", label="both feet contact"
        )
        ax.set_ylim(-0.05, 1.05)
    ax.set_ylabel("both feet contact (0/1)")
    ax.set_xlabel("time (s)")
    ax.legend(loc="upper left", fontsize=8)
    twin = ax.twinx()
    if has_data:
        twin.plot(
            t,
            limit_violation,
            color="tab:red",
            linewidth=0.8,
            label="joint limit violation",
        )
    twin.axhline(
        float(criteria["joint_limit_violation_rad"]),
        color="tab:red",
        linestyle="--",
        linewidth=0.8,
    )
    twin.set_ylabel("max limit violation (rad)")
    twin.legend(loc="upper right", fontsize=8)

    for axis in axes:
        if window_lo < window_hi:
            axis.axvspan(window_lo, window_hi, color="tab:gray", alpha=0.06)
        if has_data:
            axis.axvline(window_lo, color="tab:gray", linewidth=0.8)
    if has_data:
        axes[0].set_xlim(float(t[0]), float(t[-1]))
    else:
        for axis in axes:
            axis.text(
                0.5,
                0.5,
                "no simulation data",
                ha="center",
                va="center",
                transform=axis.transAxes,
            )
    fig.suptitle("Simulated nominal standing hold only - not physical validation")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def write_markdown(path, payload):
    lines = [
        "# Mission 002 controlled standing evidence",
        "",
        "- generated by: `scripts/run_mission002_standing.py`",
        f"- config sha256: `{payload['config_sha256']}`",
        (
            f"- environment: Python {payload['environment']['python']}, "
            f"MuJoCo {payload['environment']['mujoco']}, NumPy {payload['environment']['numpy']}"
        ),
        (
            f"- simulation: {payload['simulation']['duration_s']} s at "
            f"{payload['simulation']['timestep_s']} s timestep, "
            f"{payload['simulation']['planned_steps']} steps; evaluation window "
            f"{payload['simulation']['evaluation_window_s'][0]} to "
            f"{payload['simulation']['evaluation_window_s'][1]} s"
        ),
        f"- overall result: **{'PASS' if payload['overall_passed'] else 'FAIL'}**",
        f"- non-claims: {payload['non_claims']}",
        "",
        "## Nominal run criteria",
        "",
        "| Criterion | Measured | Threshold | Result |",
        "| --- | --- | --- | --- |",
    ]
    for row in payload["criteria"]:
        lines.append(
            f"| {row['name']} | {_fmt(row['measured'])} | {row['threshold']} | "
            f"{'PASS' if row['passed'] else 'FAIL'} |"
        )
    repeat = payload["repeatability"]
    lines += [
        "",
        "## Repeatability",
        "",
        f"- repeats: {repeat.get('repeats')}",
        f"- all runs passed: {_fmt(repeat.get('all_runs_passed'))}",
        (
            f"- scalar metrics identical within {repeat.get('tolerance')}: "
            f"{_fmt(repeat.get('metrics_identical'))}"
        ),
        f"- max metric difference: {_fmt(repeat.get('max_metric_diff'))}",
        f"- repeatability result: **{'PASS' if repeat.get('passed') else 'FAIL'}**",
        "",
        "## Per-run summary",
        "",
        (
            "| Run | Passed | Finite | Steps | Mean pelvis z (m) | Max tilt (deg) | "
            "Both feet contact | Max utilisation | Max hinge speed (rad/s) |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for run in payload["runs"]:
        metrics = run.get("metrics", {})
        lines.append(
            f"| {run['run']} | {'PASS' if run['passed'] else 'FAIL'} | "
            f"{_fmt(run.get('state_finite'))} | {_fmt(metrics.get('steps_completed'))} | "
            f"{_fmt(metrics.get('pelvis_z_mean_m'))} | "
            f"{_fmt(metrics.get('pelvis_max_tilt_deg'))} | "
            f"{_fmt(metrics.get('both_feet_contact_fraction'))} | "
            f"{_fmt(metrics.get('max_utilisation_window'))} | "
            f"{_fmt(metrics.get('max_hinge_speed_window_rad_s'))} |"
        )
    if payload.get("failure_reasons"):
        lines += ["", "## Failure reasons", ""]
        for reason in payload["failure_reasons"]:
            lines.append(f"- {reason}")
    lines += [
        "",
        "## Evidence files",
        "",
    ]
    for item in payload["evidence_files"]:
        lines.append(f"- `{item}`")
    lines += [
        "",
        "Generated from the results JSON; values are measured simulation outputs only.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(RESULTS_DIR))
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cfg = core.load_config()
    sha = core.config_sha256()
    nominal = float(core.root_height_offset(cfg))
    duration = float(standing.STANDING_CRITERIA["duration_s"])
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    planned_steps = round(duration / dt)

    started = time.perf_counter()
    failure_reasons = []
    try:
        repeated = standing.run_repeated(
            cfg=cfg, repeats=int(standing.STANDING_CRITERIA["repeats"])
        )
    except Exception as exc:  # noqa: BLE001 - keep evidence generation alive on unexpected failure
        repeated = {
            "repeats": 0,
            "runs": [],
            "nominal_log": {column: [] for column in standing.LOG_COLUMNS},
            "repeatability": {
                "repeats": 0,
                "all_runs_passed": False,
                "metrics_identical": False,
                "tolerance": float(
                    standing.STANDING_CRITERIA["repeatability_tolerance"]
                ),
                "max_metric_diff": None,
                "differences": [],
                "scalar_metrics_compared": 0,
                "passed": False,
            },
            "passed": False,
            "wall_time_s": 0.0,
        }
        failure_reasons.append(f"run_repeated failed: {type(exc).__name__}: {exc}")
    wall_time_s = float(time.perf_counter() - started)

    runs = repeated.get("runs", [])
    nominal_criteria = (
        runs[0].get("criteria")
        if runs
        else standing.evaluate_criteria(
            {
                "state_finite": False,
                "steps_planned": planned_steps,
                "steps_completed": 0,
            },
            cfg,
        )
    )
    repeatability = repeated.get("repeatability", {"passed": False})
    overall_passed = bool(repeated.get("passed", False))

    for run in runs:
        for reason in run.get("failure_reasons", []):
            failure_reasons.append(f"run {run['run']}: {reason}")
    if not repeatability.get("all_runs_passed", False):
        failure_reasons.append("repeatability: not all runs passed")
    if not repeatability.get("metrics_identical", False):
        failure_reasons.append("repeatability: scalar metrics differed across repeats")
    if not runs:
        failure_reasons.append("no simulation runs recorded")

    try:
        import mujoco

        mujoco_version = mujoco.__version__
    except Exception as exc:  # noqa: BLE001
        mujoco_version = f"unavailable ({exc})"
    try:
        import matplotlib

        matplotlib_version = matplotlib.__version__
    except Exception as exc:  # noqa: BLE001
        matplotlib_version = f"unavailable ({exc})"

    json_path = out_dir / "mission_002_standing.json"
    md_path = out_dir / "mission_002_standing.md"
    csv_path = out_dir / "mission_002_standing_log.csv"
    png_path = out_dir / "mission_002_standing.png"

    evidence_files = [
        "simulation/results/mission_002_standing.json",
        "simulation/results/mission_002_standing.md",
        "simulation/results/mission_002_standing_log.csv",
        "simulation/results/mission_002_standing.png",
    ]
    if out_dir != RESULTS_DIR:
        evidence_files = [
            str(path) for path in (json_path, md_path, csv_path, png_path)
        ]

    payload = {
        "generated_by": "scripts/run_mission002_standing.py",
        "mission": "Mission 002 Phase 3-4 controlled standing simulation",
        "non_claims": NON_CLAIMS,
        "config_sha256": sha,
        "model_path": "simulation/mujoco/atlas01.xml",
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "mujoco": mujoco_version,
            "numpy": np.__version__,
            "matplotlib": matplotlib_version,
        },
        "simulation": {
            "duration_s": duration,
            "timestep_s": dt,
            "planned_steps": planned_steps,
            "evaluation_window_s": list(standing.EVALUATION_WINDOW_S),
            "nominal_pelvis_height_m": nominal,
            "controller": (
                "joint-space PD standing controller; zero-pose target clamped to limits, "
                "target rate-limited by configured velocity limit, torque clipped to "
                "configured torque_max_nm, velocity-limit torque guard"
            ),
            "gains_source": "requirements/atlas01_config.json actuation.joints (assumed placeholders)",
        },
        "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
        "criteria": nominal_criteria,
        "runs": runs,
        "repeatability": repeatability,
        "overall_passed": overall_passed,
        "failure_reasons": failure_reasons,
        "timing": {
            "wall_time_s": wall_time_s,
            "per_run_wall_time_s": [run.get("wall_time_s") for run in runs],
        },
        "evidence_files": evidence_files,
    }

    nominal_log = repeated.get("nominal_log") or {
        column: [] for column in standing.LOG_COLUMNS
    }
    write_log_csv(csv_path, nominal_log)
    make_plot(png_path, nominal_log, nominal, standing.STANDING_CRITERIA)
    json_path.write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_markdown(md_path, payload)

    for row in nominal_criteria:
        print(
            f"[{'PASS' if row['passed'] else 'FAIL'}] {row['name']}: "
            f"measured={_fmt(row['measured'])} threshold={row['threshold']}"
        )
    print(
        f"repeatability: {'PASS' if repeatability.get('passed') else 'FAIL'} "
        f"(repeats={repeatability.get('repeats')}, "
        f"max_metric_diff={_fmt(repeatability.get('max_metric_diff'))})"
    )
    if failure_reasons:
        for reason in failure_reasons:
            print(f"[REASON] {reason}")
    print(f"overall: {'PASS' if overall_passed else 'FAIL'}")
    print(f"evidence: {json_path}, {md_path}, {csv_path}, {png_path}")
    return 0 if overall_passed else 1


if __name__ == "__main__":
    sys.exit(main())
