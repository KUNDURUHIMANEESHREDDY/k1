"""Mission 004 Task 9 robustness experiment entry point.

Runs all six test families (F1-F6) through
:func:`experiments.runner.runner.run_family_experiments`, writes per-family
evidence under ``simulation/results/mission_004/`` and exits 0 only when every
family passes its own acceptance rules.

Results are reported per family (F1-F6 table). There is no single overall
success percentage that could hide weak scenarios.

Simulated standing hold only. A simulation is not physical validation.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from experiments.runner.runner import (
    DEFAULT_OUTPUT_DIR,
    NON_CLAIMS,
    run_family_experiments,
)

SCENARIOS_DIR = _REPO_ROOT / "requirements" / "scenarios"

# One scenario per family, seeds >= 20 and trials >= 100 for each. Thresholds
# are defined in each scenario's acceptance_rules and are fixed before execution.
FAMILIES = [
    {
        "family": "nominal",
        "scenario": "nominal.json",
        "label": "F1 - Nominal",
    },
    {
        "family": "actuator_variation",
        "scenario": "actuator_variation.json",
        "label": "F2 - Actuator (+/-10%)",
    },
    {
        "family": "sensor_variation",
        "scenario": "sensor_variation.json",
        "label": "F3 - Sensors (noise/bias/dropout)",
    },
    {
        "family": "terrain_variation",
        "scenario": "terrain_variation.json",
        "label": "F4 - Terrain (friction/slope/payload)",
    },
    {
        "family": "delay_variation",
        "scenario": "delay_variation.json",
        "label": "F5 - Delay (1/5/10/20 ms)",
    },
    {
        "family": "combined_uncertainty",
        "scenario": "combined_uncertainty.json",
        "label": "F6 - Combined uncertainty",
    },
]

DEFAULT_MIN_TRIALS = 100
DEFAULT_MIN_SEEDS = 20


def _fmt(value):
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not __import__("math").isfinite(value):
            return "non-finite"
        return f"{value:.6g}"
    return str(value)


def write_summary_table(rows, out_path):
    lines = [
        "# Mission 004 Task 9 - per-family results table",
        "",
        f"- non-claims: {NON_CLAIMS}",
        "",
        "| Family | Trials | Seeds | Pass | Fail | Success Rate | Acceptance Rule | Result |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            "| {family} | {trials} | {seeds} | {passed} | {failed} | {rate} | {rule} | {result} |".format(
                family=row["label"],
                trials=row["trials"],
                seeds=row["distinct_seeds"],
                passed=row["passed_trials"],
                failed=row["failed"],
                rate=_fmt(row["success_rate"]),
                rule=row["rule"],
                result="PASS" if row["passed"] else "FAIL",
            )
        )
    lines += [
        "",
        "Results are reported per family. No single overall success percentage is used, so weak scenarios are not masked by strong ones.",
        "",
        NON_CLAIMS,
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--min-trials",
        type=int,
        default=DEFAULT_MIN_TRIALS,
        help="Minimum trials per family (default: %(default)s)",
    )
    parser.add_argument(
        "--min-seeds",
        type=int,
        default=DEFAULT_MIN_SEEDS,
        help="Minimum distinct seeds per family (default: %(default)s)",
    )
    parser.add_argument(
        "--out-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Evidence output directory (default: %(default)s)",
    )
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    all_passed = True
    rows = []
    overall_start = time.perf_counter()

    for entry in FAMILIES:
        family = entry["family"]
        label = entry["label"]
        scenario_path = SCENARIOS_DIR / entry["scenario"]
        if not scenario_path.exists():
            print(f"[FAIL] {label}: scenario not found: {scenario_path}")
            rows.append(
                {
                    "label": label,
                    "family": family,
                    "trials": 0,
                    "distinct_seeds": 0,
                    "passed_trials": 0,
                    "failed": 0,
                    "success_rate": 0.0,
                    "rule": "scenario missing",
                    "passed": False,
                }
            )
            all_passed = False
            continue

        print(f"[RUN] {label}: {scenario_path} (>= {args.min_trials} trials, >= {args.min_seeds} seeds)")
        started = time.perf_counter()
        try:
            aggregate = run_family_experiments(
                family=family,
                scenario_path=str(scenario_path),
                seeds=range(20),
                config_path=None,
                min_trials=args.min_trials,
                min_seeds=args.min_seeds,
            )
        except Exception as exc:  # noqa: BLE001 - keep reporting alive on unexpected failure
            aggregate = {
                "family": family,
                "family_passed": False,
                "failure_reasons": [f"{type(exc).__name__}: {exc}"],
            }
        family_wall = float(time.perf_counter() - started)
        family_passed = bool(aggregate.get("family_passed", False))
        all_passed = all_passed and family_passed

        per_seed = aggregate.get("per_seed", {})
        trials = int(aggregate.get("total_trials", 0))
        distinct_seeds = int(aggregate.get("distinct_seeds", 0))
        passed = sum(v.get("passed", 0) for v in per_seed.values())
        failed = sum(v.get("failed", 0) for v in per_seed.values())
        success_rate = float(passed) / float(trials) if trials else 0.0
        rules = aggregate.get("acceptance_rules") or {}
        rule = "; ".join(f"{k}: {v.get('metric')} {v.get('operator')} {v.get('threshold')}" for k, v in rules.items()) or "standing criteria"

        rows.append(
            {
                "label": label,
                "family": family,
                "trials": trials,
                "distinct_seeds": distinct_seeds,
                "passed_trials": passed,
                "failed": failed,
                "success_rate": success_rate,
                "rule": rule,
                "passed": family_passed,
            }
        )
        print(
            f"[RESULT] {label}: {'PASS' if family_passed else 'FAIL'} "
            f"({passed}/{trials} trials, {distinct_seeds} seeds, "
            f"success rate {success_rate:.0%}, {family_wall:.1f} s)"
        )
        for reason in aggregate.get("failure_reasons", []):
            print(f"       [REASON] {reason}")

    overall_wall_s = float(time.perf_counter() - overall_start)

    # Per-family summary table (no single overall percentage).
    table_path = out_dir / "mission_004_summary.md"
    write_summary_table(rows, table_path)

    print()
    print("=== Mission 004 Task 9 per-family results ===")
    print("| Family | Trials | Seeds | Pass | Fail | Success Rate | Result |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for row in rows:
        print(
            f"| {row['label']} | {row['trials']} | {row['distinct_seeds']} | "
            f"{row['passed']} | {row['failed']} | {row['success_rate']:.0%} | "
            f"{'PASS' if row['passed'] else 'FAIL'} |"
        )
    print()
    for row in rows:
        print(f"- {row['label']}: acceptance rule -> {row['rule']}")
    print()
    print(f"total runtime: {overall_wall_s:.1f} s")
    print(f"evidence dir: {out_dir}")
    print(f"summary table: {table_path}")
    print(f"non-claims: {NON_CLAIMS}")
    print()
    if all_passed:
        print("ALL FAMILIES PASS -> exit 0")
        return 0
    print("ONE OR MORE FAMILIES FAIL -> non-zero exit")
    return 1


if __name__ == "__main__":
    sys.exit(main())
