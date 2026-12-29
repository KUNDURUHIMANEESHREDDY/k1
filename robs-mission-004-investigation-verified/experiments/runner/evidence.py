"""Mission 004 evidence writer.

Writes JSON / MD / CSV / PNG evidence under ``simulation/results/mission_004/``,
mirroring the Mission 002 standing evidence convention
(``simulation/results/mission_002_standing.{json,md,_log.csv,.png}``).

File names: ``mission_004_<family>.{json,md,_log.csv,.png}``.
Every evidence file carries ``"A simulation is not physical validation."`` and makes
no physical-validation claim. Values are measured simulation outputs only.
"""

from __future__ import annotations

import csv
import json
import platform
import sys
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

from control import standing

DEFAULT_OUTPUT_DIR = _REPO_ROOT / "simulation" / "results" / "mission_004"
DEFAULT_MODEL_PATH = Path("simulation") / "mujoco" / "atlas01.xml"
DEFAULT_MODEL_PATH = DEFAULT_MODEL_PATH.as_posix()
NON_CLAIMS = "A simulation is not physical validation."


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
    """Write a nominal-run step log using control/standing.LOG_COLUMNS.

    UTF-8, LF line endings, ``repr(float(value))`` for floats, ``1``/``0`` for booleans.
    """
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
    """Multi-panel plot: pelvis height, tilt, utilisation, contact/limit violation.

    The evaluation window is shaded and the suptitle states "simulated ... not
    physical validation".
    """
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
    ax.set_title("Mission 004 simulated standing: pelvis height vs nominal zero pose")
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
    fig.suptitle("Simulated standing hold only - not physical validation")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def _environment():
    try:
        import mujoco as _mujoco

        mujoco_version = _mujoco.__version__
    except Exception:  # noqa: BLE001
        mujoco_version = "unavailable"
    try:
        import matplotlib

        matplotlib_version = matplotlib.__version__
    except Exception:  # noqa: BLE001
        matplotlib_version = "unavailable"
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "mujoco": mujoco_version,
        "numpy": np.__version__,
        "matplotlib": matplotlib_version,
    }


def write_evidence(run_results, family, output_dir=None):
    """Write JSON/MD/CSV/PNG evidence for one family.

    ``run_results`` is the aggregate returned by ``run_repeated`` or ``run_sweep``.
    Output dir defaults to ``simulation/results/mission_004/``.
    Returns the list of written evidence file paths.
    """
    if output_dir is None:
        output_dir = DEFAULT_OUTPUT_DIR
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    config_sha256 = run_results["config_hash"]
    model_path = run_results.get("model_path", DEFAULT_MODEL_PATH)
    family = run_results.get("family", "experiment")
    simulation = run_results.get("simulation", {})
    nominal = float(
        simulation.get(
            "nominal_pelvis_height_m", core.root_height_offset(core.load_config())
        )
    )
    criteria_definitions = run_results.get(
        "criteria_definitions", json.loads(json.dumps(standing.STANDING_CRITERIA))
    )

    # Representative criteria table from the first run/combination.
    first_run = None
    if run_results.get("runs"):
        first_run = run_results["runs"][0]
    elif run_results.get("combinations"):
        first_run = run_results["combinations"][0]
    criteria = first_run.get("criteria", []) if first_run else []

    runs_payload = run_results.get("runs") or run_results.get("combinations") or []
    repeatability = run_results.get("repeatability", {"passed": False})
    overall_passed = bool(run_results.get("overall_passed", False))
    failure_reasons = list(run_results.get("failure_reasons", []))
    timing = run_results.get("timing", {})

    base = f"mission_004_{family}"
    json_path = output_dir / f"{base}.json"
    md_path = output_dir / f"{base}.md"
    csv_path = output_dir / f"{base}_log.csv"
    png_path = output_dir / f"{base}.png"

    nominal_log = run_results.get("nominal_log")
    if nominal_log is None:
        nominal_log = {column: [] for column in standing.LOG_COLUMNS}

    evidence_files = [
        f"simulation/results/mission_004/{base}.json",
        f"simulation/results/mission_004/{base}.md",
        f"simulation/results/mission_004/{base}_log.csv",
        f"simulation/results/mission_004/{base}.png",
    ]

    payload = {
        "generated_by": "experiments/runner/runner.py",
        "mission": f"Mission 004 Task 5 {family} experiment runner",
        "non_claims": NON_CLAIMS,
        "config_sha256": config_sha256,
        "model_path": model_path,
        "family": family,
        "environment": _environment(),
        "simulation": {
            "duration_s": simulation.get(
                "duration_s", float(standing.STANDING_CRITERIA["duration_s"])
            ),
            "timestep_s": simulation.get(
                "timestep_s",
                float(core.load_config()["simulation_defaults"]["timestep_s"]),
            ),
            "planned_steps": simulation.get(
                "planned_steps",
                round(
                    float(standing.STANDING_CRITERIA["duration_s"])
                    / float(core.load_config()["simulation_defaults"]["timestep_s"])
                ),
            ),
            "evaluation_window_s": list(standing.EVALUATION_WINDOW_S),
            "nominal_pelvis_height_m": nominal,
            "controller": (
                "joint-space PD standing controller; zero-pose target clamped to limits, "
                "target rate-limited by configured velocity limit, torque clipped to "
                "configured torque_max_nm, velocity-limit torque guard"
            ),
            "gains_source": "requirements/atlas01_config.json actuation.joints (assumed placeholders)",
        },
        "criteria_definitions": criteria_definitions,
        "criteria": criteria,
        "runs": runs_payload,
        "repeatability": repeatability,
        "overall_passed": overall_passed,
        "failure_reasons": failure_reasons,
        "timing": timing,
        "evidence_files": evidence_files,
    }

    write_log_csv(csv_path, nominal_log)
    make_plot(png_path, nominal_log, nominal, standing.STANDING_CRITERIA)
    json_path.write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    write_markdown(md_path, payload)
    return [json_path, md_path, csv_path, png_path]


def write_markdown(path, payload):
    lines = [
        f"# Mission 004 {payload['family']} evidence",
        "",
        f"- generated by: `{payload['generated_by']}`",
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
        "## Criteria",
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
    ]

    if payload.get("runs"):
        lines += ["", "## Per-run summary", ""]
        header = (
            "| Run | Passed | Finite | Steps | Mean pelvis z (m) | Max tilt (deg) | "
        )
        header += "Both feet contact | Max utilisation | Max hinge speed (rad/s) |"
        lines.append(header)
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for run in payload["runs"]:
            metrics = run.get("metrics", {})
            label = run.get("trial_id", run.get("run", ""))
            lines.append(
                f"| {label} | {'PASS' if run.get('passed') else 'FAIL'} | "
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

    lines += ["", "## Evidence files", ""]
    for item in payload["evidence_files"]:
        lines.append(f"- `{item}`")
    lines += [
        "",
        "Generated from the results JSON; values are measured simulation outputs only.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
