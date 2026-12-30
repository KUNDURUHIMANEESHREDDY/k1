"""Mission 007 variation robustness runner.

Runs terrain, payload, sensor-noise and actuator-variation scenarios through
Mission 004's experiment runner (:mod:`experiments.runner.runner`) and the
Mission 004 simulation models (:mod:`simulation.actuators.actuator_models`,
:mod:`simulation.sensors.sensor_models`, :mod:`simulation.environments.
environment_models`), consuming :class:`control.standing.StandingController`
unchanged as the control base.

Per-scenario evidence (JSON / MD / CSV) is written under
``simulation/results/mission_007/variation/``. Every scenario reports its own
success rate (pass/total) and failure reason; there is no single aggregate
percentage that could hide a weak scenario.

Additive-only: Mission 004 scenario JSONs, models, the runner and the standing
controller are read only. Nothing under ``experiments/runner/``,
``simulation/actuators/``, ``simulation/sensors/``,
``simulation/environments/`` or ``control/standing.py`` is modified.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

from control import standing  # consumed unchanged (Mission 002)
from experiments.runner import runner
from experiments.runner.runner import run_trial

CONFIG_PATH = _REPO_ROOT / "requirements" / "atlas01_config.json"
SCHEMA_PATH = _REPO_ROOT / "requirements" / "scenarios" / "schema.json"
SCENARIOS_DIR = _REPO_ROOT / "requirements" / "scenarios"
OUTPUT_DIR = _REPO_ROOT / "simulation" / "results" / "mission_007" / "variation"

NON_CLAIMS = "A simulation is not physical validation."

# One entry per variation scenario: terrain, payload, sensor-noise, actuator.
# The Mission 004 scenario JSONs are read-only; payload_variation.json is the
# only additive scenario (created alongside this runner).
SCENARIOS = [
    {
        "key": "terrain",
        "file": "terrain_variation.json",
        "label": "Terrain (friction / slope / geometry)",
    },
    {
        "key": "payload",
        "file": "payload_variation.json",
        "label": "Payload (payload_per_hand_kg per hand)",
    },
    {
        "key": "sensor-noise",
        "file": "sensor_variation.json",
        "label": "Sensors (noise / bias / dropout)",
    },
    {
        "key": "actuator-variation",
        "file": "actuator_variation.json",
        "label": "Actuator (+/-10% torque/speed/kp/kv/damping/armature)",
    },
]

DEFAULT_SEEDS = [0, 1, 2, 3]


def _config_hash(config_path: Path) -> str:
    return core.config_sha256(config_path)


def run_scenario(key: str, seeds=None, config_path=None) -> dict:
    """Run one variation scenario through Mission 004's runner.

    Returns a per-scenario result dict with explicit ``success_rate``
    (pass/total) and per-trial ``failure_reasons``. No aggregate-only
    percentage.
    """
    config_path = Path(config_path) if config_path else CONFIG_PATH
    config_hash = _config_hash(config_path)
    entry = next((e for e in SCENARIOS if e["key"] == key), None)
    if entry is None:
        raise KeyError(f"unknown scenario key {key!r}; known: {[e['key'] for e in SCENARIOS]}")
    scenario_path = SCENARIOS_DIR / entry["file"]
    if not scenario_path.exists():
        raise FileNotFoundError(f"scenario not found: {scenario_path}")
    scenario = runner._load_json_file(scenario_path)
    family = scenario.get("family", "unknown")
    seeds = [int(s) for s in (seeds or DEFAULT_SEEDS)]

    trials = []
    failure_reasons = []
    wall_start = time.perf_counter()
    for seed in seeds:
        result = run_trial(str(scenario_path), seed, config_path=config_path)
        trial = {
            "trial_id": result["trial_id"],
            "seed": result["seed"],
            "config_hash": result["config_hash"],
            "family": result["family"],
            "passed": bool(result["passed"]),
            "simulation_ok": bool(result["simulation_ok"]),
            "state_finite": bool(result["state_finite"]),
            "failure_reasons": list(result.get("failure_reasons", [])),
            "wall_time_s": float(result["wall_time_s"]),
            "metrics": result.get("metrics", {}),
            "criteria": result.get("criteria", []),
            "requested_delay_ms": float(result.get("requested_delay_ms", 0.0)),
            "actual_delay_timesteps": int(result.get("actual_delay_timesteps", 0)),
        }
        trials.append(trial)
        for reason in trial["failure_reasons"]:
            failure_reasons.append(f"seed {seed} ({trial['trial_id']}): {reason}")

    wall_time_s = float(time.perf_counter() - wall_start)
    passed = sum(1 for t in trials if t["passed"])
    failed = len(trials) - passed
    success_rate = float(passed) / float(len(trials)) if trials else 0.0
    overall_passed = bool(trials) and all(t["passed"] for t in trials)

    return {
        "scenario": scenario.get("scenario_id"),
        "key": key,
        "label": entry["label"],
        "family": family,
        "file": entry["file"],
        "config_hash": config_hash,
        "config_sha256": config_hash,
        "seeds": seeds,
        "total_trials": len(trials),
        "passed": int(passed),
        "failed": int(failed),
        "success_rate": success_rate,
        "overall_passed": bool(overall_passed),
        "failure_reasons": list(failure_reasons),
        "trials": trials,
        "model_path": runner.MJCF_PATH,
        "non_claims": NON_CLAIMS,
        "wall_time_s": wall_time_s,
        "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
    }


def _fmt(value) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        number = float(value)
        if not __import__("math").isfinite(number):
            return "non-finite"
        return f"{number:.6g}"
    return str(value)


def write_json(path: Path, result: dict) -> None:
    payload = {
        "generated_by": "scripts/run_mission007_variation.py",
        "mission": "Mission 007 variation robustness",
        "non_claims": NON_CLAIMS,
        "config_sha256": result["config_sha256"],
        "model_path": result["model_path"],
        "scenario": result["scenario"],
        "key": result["key"],
        "family": result["family"],
        "label": result["label"],
        "seeds": result["seeds"],
        "total_trials": result["total_trials"],
        "passed": result["passed"],
        "failed": result["failed"],
        "success_rate": result["success_rate"],
        "overall_passed": result["overall_passed"],
        "failure_reasons": result["failure_reasons"],
        "wall_time_s": result["wall_time_s"],
        "trials": result["trials"],
        "criteria_definitions": result["criteria_definitions"],
    }
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def write_markdown(path: Path, result: dict) -> None:
    lines = [
        f"# Mission 007 {result['label']} evidence",
        "",
        f"- scenario: `{result['scenario']}` ({result['file']})",
        f"- family: {result['family']}",
        "- generated by: `scripts/run_mission007_variation.py`",
        f"- config sha256: `{result['config_sha256']}`",
        f"- non-claims: {NON_CLAIMS}",
        "",
        "## Per-scenario result",
        "",
        "| trials | pass | fail | success rate | overall |",
        "| --- | --- | --- | --- | --- |",
        (
            f"| {result['total_trials']} | {result['passed']} | {result['failed']} | "
            f"{result['success_rate']:.6%} ({result['passed']}/{result['total_trials']}) | "
            f"{'PASS' if result['overall_passed'] else 'FAIL'} |"
        ),
        "",
        "## Failure reasons",
        "",
    ]
    if result["failure_reasons"]:
        for reason in result["failure_reasons"]:
            lines.append(f"- {reason}")
    else:
        lines.append("- none (all trials passed)")
    lines += [
        "",
        "## Per-trial detail",
        "",
        "| Trial | Seed | Passed | Config hash | Failure reason |",
        "| --- | --- | --- | --- | --- |",
    ]
    for trial in result["trials"]:
        reason = "; ".join(trial["failure_reasons"]) if trial["failure_reasons"] else "—"
        lines.append(
            f"| {trial['trial_id']} | {trial['seed']} | "
            f"{'PASS' if trial['passed'] else 'FAIL'} | {trial['config_hash'][:12]}... | {reason} |"
        )
    lines += [
        "",
        "## Evidence files",
        "",
        f"- `{path.name}`",
        "",
        "Generated from Mission 004's runner + simulation models; values are measured simulation outputs only.",
        "",
        NON_CLAIMS,
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def write_csv(path: Path, result: dict) -> None:
    columns = [
        "trial_id",
        "seed",
        "passed",
        "simulation_ok",
        "state_finite",
        "failure_reasons",
        "wall_time_s",
        "steps_completed",
        "pelvis_max_tilt_deg",
        "max_utilisation_window",
        "max_command_excess_nm",
        "max_applied_excess_nm",
    ]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(columns)
        for trial in result["trials"]:
            metrics = trial.get("metrics", {})
            writer.writerow(
                [
                    trial["trial_id"],
                    trial["seed"],
                    int(trial["passed"]),
                    int(trial["simulation_ok"]),
                    int(trial["state_finite"]),
                    " || ".join(trial["failure_reasons"]),
                    f'{trial["wall_time_s"]:.6f}',
                    _fmt(metrics.get("steps_completed")),
                    _fmt(metrics.get("pelvis_max_tilt_deg")),
                    _fmt(metrics.get("max_utilisation_window")),
                    _fmt(metrics.get("max_command_excess_nm")),
                    _fmt(metrics.get("max_applied_excess_nm")),
                ]
            )


def write_summary(summary_path: Path, results: list[dict]) -> None:
    """Single consolidated summary: one row per scenario, no aggregate-only percentage."""
    lines = [
        "# Mission 007 variation - per-scenario summary",
        "",
        "- generated by: `scripts/run_mission007_variation.py`",
        f"- config sha256: `{results[0]['config_sha256'] if results else 'n/a'}`",
        f"- non-claims: {NON_CLAIMS}",
        "",
        "Results are reported per scenario. No single overall success percentage is used, so a weak scenario is not masked by strong ones.",
        "",
        "| Scenario | Family | Trials | Pass | Fail | Success rate | Failure reasons |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for result in results:
        reasons = " | ".join(result["failure_reasons"]) if result["failure_reasons"] else "none"
        lines.append(
            f"| {result['label']} ({result['key']}) | {result['family']} | "
            f"{result['total_trials']} | {result['passed']} | {result['failed']} | "
            f"{result['success_rate']:.6%} | {reasons} |"
        )
    lines += [
        "",
        "## Per-scenario evidence files",
        "",
    ]
    for result in results:
        base = f"mission_007_variation_{result['key']}"
        lines.append(
            f"- {result['label']}: `{base}.json`, `{base}.md`, `{base}_log.csv`"
        )
    lines += [
        "",
        "Each scenario reports its own success rate and failure reason.",
        "",
        NON_CLAIMS,
        "",
    ]
    summary_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="*",
        default=DEFAULT_SEEDS,
        help="Seeds per scenario (default: %(default)s)",
    )
    parser.add_argument(
        "--out-dir",
        default=str(OUTPUT_DIR),
        help="Evidence output directory (default: %(default)s)",
    )
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    seeds = args.seeds or DEFAULT_SEEDS
    results = []
    for entry in SCENARIOS:
        print(f"[RUN] {entry['label']}: {entry['file']} (seeds={seeds})")
        try:
            result = run_scenario(entry["key"], seeds=seeds, config_path=CONFIG_PATH)
        except Exception as exc:  # noqa: BLE001 - keep reporting alive on unexpected failure
            result = {
                "scenario": None,
                "key": entry["key"],
                "label": entry["label"],
                "family": entry["file"],
                "file": entry["file"],
                "config_hash": _config_hash(CONFIG_PATH),
                "config_sha256": _config_hash(CONFIG_PATH),
                "seeds": seeds,
                "total_trials": 0,
                "passed": 0,
                "failed": 0,
                "success_rate": 0.0,
                "overall_passed": False,
                "failure_reasons": [f"{type(exc).__name__}: {exc}"],
                "trials": [],
                "model_path": runner.MJCF_PATH,
                "non_claims": NON_CLAIMS,
                "wall_time_s": 0.0,
                "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
            }
        results.append(result)

        base = f"mission_007_variation_{result['key']}"
        write_json(out_dir / f"{base}.json", result)
        write_markdown(out_dir / f"{base}.md", result)
        write_csv(out_dir / f"{base}_log.csv", result)
        print(
            f"[RESULT] {entry['label']}: {'PASS' if result['overall_passed'] else 'FAIL'} "
            f"({result['passed']}/{result['total_trials']} trials, "
            f"success rate {result['success_rate']:.0%})"
        )
        for reason in result["failure_reasons"]:
            print(f"       [REASON] {reason}")

    write_summary(out_dir / "mission_007_variation_summary.md", results)

    print()
    print("=== Mission 007 per-scenario variation results ===")
    print("| Scenario | Trials | Pass | Fail | Success rate | Result |")
    print("| --- | --- | --- | --- | --- | --- |")
    for result in results:
        print(
            f"| {result['label']} | {result['total_trials']} | {result['passed']} | "
            f"{result['failed']} | {result['success_rate']:.0%} | "
            f"{'PASS' if result['overall_passed'] else 'FAIL'} |"
        )
    print()
    print(f"evidence dir: {out_dir}")
    print(f"summary: {out_dir / 'mission_007_variation_summary.md'}")
    print(f"non-claims: {NON_CLAIMS}")
    print()
    # Reporting only: exit 0 when every scenario was executed and evidence written,
    # regardless of per-scenario pass/fail (fixing failures is out of scope).
    return 0


if __name__ == "__main__":
    sys.exit(main())
