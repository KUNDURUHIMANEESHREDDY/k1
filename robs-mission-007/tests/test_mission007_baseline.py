"""Mission 007 baseline standing and disturbance-recovery evidence.

Verifies the evidence produced by scripts/run_mission007_baseline.py:

  * Gate A: 30 s x 5 undisturbed standing runs, all pass the frozen Gate A
    criteria (pelvis height max error <= 10 mm from nominal 0.900 m, horizontal
    drift <= 10 mm, roll/pitch <= 1 deg, zero joint-limit violations beyond
    1e-3 rad, zero non-finite states, zero foot-contact-loss steps).
  * Baseline disturbance: 5 N*s impulse, 100 fixed-foot trials across the six
    frozen azimuths split 17/17/17/17/16/16, pre-registered deterministic seeds,
    >= 95% overall recovery with per-azimuth rates reported.
  * Failure classifications recorded for any non-recovered trial.
  * Same config + same seed reproducibility.

The 5 N*s, 100-trial test is a separate, clearly labeled test: it never
redefines Mission 003's 15 N*s report-only test, and no threshold is tuned
after seeing results.

Simulated results only. A simulation is not physical validation.
"""

import csv
import hashlib
import json
import math

import mujoco
import pytest

import atlas_core
from control import balance

from run_mission007_baseline import _failure_category

REPO_ROOT = atlas_core.REPO_ROOT
RESULTS_DIR = REPO_ROOT / "simulation" / "results"
EVIDENCE_DIR = RESULTS_DIR / "mission_007"
EVIDENCE_JSON = EVIDENCE_DIR / "baseline.json"
EVIDENCE_MD = EVIDENCE_DIR / "baseline.md"
EVIDENCE_CSV = EVIDENCE_DIR / "baseline.csv"
EVIDENCE_PNG = EVIDENCE_DIR / "baseline.png"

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
REPRO_TRIAL_IDS = ("M007_L5_D000_R01", "M007_L5_D060_R01", "M007_L5_D300_R01")
ALLOWED_FAILURE_CATEGORIES = {
    "joint_limit_violation",
    "contact_loss_stepping_required",
    "saturation",
    "numerical_failure",
    "recovery_conditions_not_satisfied",
}


def _derive_seed(trial_id: str) -> int:
    digest = hashlib.sha256(str(trial_id).encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def _spec_from_trial_id(trial_id: str) -> dict:
    parts = trial_id.split("_")
    # M007_L5_D{azimuth:03d}_R{repeat:02d}
    azimuth = float(parts[2][1:])
    repeat = int(parts[3][1:])
    force = balance.disturbance_force(
        BASELINE_IMPULSE_NS, azimuth, BASELINE_DURATION_S
    )
    return {
        "trial_id": trial_id,
        "gate": "B/C",
        "impulse_ns": BASELINE_IMPULSE_NS,
        "azimuth_deg": azimuth,
        "repeat": repeat,
        "seed": _derive_seed(trial_id),
        "onset_s": BASELINE_ONSET_S,
        "duration_s": BASELINE_DURATION_S,
        "trial_duration_s": BASELINE_TRIAL_DURATION_S,
        "force_n": [float(value) for value in force],
    }


@pytest.fixture(scope="module")
def evidence():
    assert EVIDENCE_JSON.exists(), (
        f"missing evidence file: {EVIDENCE_JSON}; "
        "regenerate with scripts/run_mission007_baseline.py"
    )
    try:
        return json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        pytest.fail(f"{EVIDENCE_JSON} is not valid JSON: {exc}")


@pytest.fixture(scope="module")
def balance_model():
    return mujoco.MjModel.from_xml_path(str(REPO_ROOT / balance.MJCF_REL))


# ---------------------------------------------------------------- freshness

def test_evidence_json_is_present_fresh_and_passing(evidence):
    required = (
        "generated_by",
        "config_sha256",
        "simulation",
        "criteria_definitions",
        "gate_a",
        "baseline_disturbance",
        "reproducibility",
        "overall_passed",
        "failure_reasons",
        "evidence_files",
        "non_claims",
    )
    missing = [key for key in required if key not in evidence]
    assert not missing, f"mission_007 baseline evidence missing keys: {missing}"
    assert evidence["generated_by"] == "scripts/run_mission007_baseline.py"
    assert evidence["config_sha256"] == atlas_core.config_sha256(), (
        "stale evidence: config_sha256 differs from current config; "
        "regenerate with scripts/run_mission007_baseline.py"
    )
    assert evidence["overall_passed"] is True, evidence["failure_reasons"]
    assert evidence["failure_reasons"] == [], evidence["failure_reasons"]
    assert "not physical validation" in str(evidence["non_claims"]).lower()


# ---------------------------------------------------------------- Gate A

def test_gate_a_all_five_runs_pass(evidence):
    gate_a = evidence["gate_a"]
    assert gate_a["passed"] is True
    assert gate_a["run_count"] == gate_a["planned_runs"] == balance.GATE_A_RUNS
    assert len(gate_a["runs"]) == balance.GATE_A_RUNS
    assert gate_a["passed_runs"] == balance.GATE_A_RUNS
    assert not gate_a["failure_reasons"], gate_a["failure_reasons"]
    for run in gate_a["runs"]:
        assert run["passed"] is True, f"run {run['run']}: {run['failure_reasons']}"
        assert run["state_finite"] is True
        assert run["failure_reasons"] == []
        assert run["outcome"] == "pass"
        metrics = run["metrics"]
        assert metrics["steps_completed"] == metrics["steps_planned"] == 15000
        assert metrics["non_finite_states"] == 0
        assert metrics["contact_loss_steps"] == 0
        assert metrics["joint_limit_violation_steps"] == 0
        assert metrics["peak_pelvis_height_error_m"] <= balance.GATE_A_PELVIS_HEIGHT_MAX_ERROR_M
        assert metrics["peak_horizontal_displacement_m"] <= balance.GATE_A_HORIZONTAL_DRIFT_M
        assert metrics["peak_base_roll_deg"] <= balance.GATE_A_MAX_ROLL_DEG
        assert metrics["peak_base_pitch_deg"] <= balance.GATE_A_MAX_PITCH_DEG


def test_gate_a_criteria_table_is_frozen_and_all_pass(evidence):
    gate_a = evidence["gate_a"]
    for row in gate_a["criteria_summary"]:
        assert row["passed"] is True, f"Gate A criterion failed: {row['name']}"
        assert row["passed_runs"] == gate_a["run_count"], row["name"]
    # Thresholds are the frozen Mission 003 Gate A constants, never loosened.
    assert balance.GATE_A_PELVIS_HEIGHT_MAX_ERROR_M == 0.010
    assert balance.GATE_A_HORIZONTAL_DRIFT_M == 0.010
    assert balance.GATE_A_MAX_ROLL_DEG == 1.0
    assert balance.GATE_A_MAX_PITCH_DEG == 1.0
    assert balance.JOINT_LIMIT_TOLERANCE_RAD == 1e-3
    assert balance.GATE_A_CONTACT_LOSS_STEPS == 0
    assert balance.GATE_A_NONFINITE_STATES == 0


# ---------------------------------------------------------------- disturbance

def test_baseline_disturbance_plan_and_counts(evidence):
    dist = evidence["baseline_disturbance"]
    assert dist["impulse_ns"] == pytest.approx(BASELINE_IMPULSE_NS, abs=1e-12)
    assert dist["trial_count"] == 100
    assert dist["recovered_count"] == 100
    assert dist["threshold"] == pytest.approx(OVERALL_RECOVERY_THRESHOLD, abs=1e-12)
    assert dist["passed"] is True
    counts = {int(d["azimuth_deg"]): int(d["trial_count"]) for d in dist["per_azimuth"]}
    expected = {int(azimuth): int(count) for azimuth, count in BASELINE_AZIMUTH_PLAN}
    assert counts == expected, f"azimuth split mismatch: {counts} vs {expected}"
    assert sum(counts.values()) == 100


def test_baseline_disturbance_overall_recovery_meets_threshold(evidence):
    dist = evidence["baseline_disturbance"]
    rate = dist["overall_recovery_rate"]
    assert rate is not None
    assert rate >= OVERALL_RECOVERY_THRESHOLD - 1e-12, (
        f"overall recovery {rate} below threshold {OVERALL_RECOVERY_THRESHOLD}"
    )
    assert dist["recovered_count"] >= math.ceil(
        OVERALL_RECOVERY_THRESHOLD * dist["trial_count"]
    )


def test_baseline_disturbance_per_azimuth_rates_reported(evidence):
    dist = evidence["baseline_disturbance"]
    directions = dist["per_azimuth"]
    assert len(directions) == len(BASELINE_AZIMUTH_PLAN)
    for direction, (azimuth, count) in zip(directions, BASELINE_AZIMUTH_PLAN):
        assert float(direction["azimuth_deg"]) == pytest.approx(azimuth, abs=1e-9)
        assert int(direction["trial_count"]) == int(count)
        assert direction["fixed_foot_recovery_rate"] is not None
        assert 0.0 <= direction["fixed_foot_recovery_rate"] <= 1.0
    recovered_total = sum(int(d["recovered_count"]) for d in directions)
    assert recovered_total == dist["recovered_count"] == 100


def test_baseline_disturbance_failure_classifications(evidence):
    dist = evidence["baseline_disturbance"]
    trials = dist["trials"]
    assert len(trials) == 100
    for row in trials:
        assert row["passed"] is True, f"{row['trial_id']}: {row['failure_reasons']}"
        assert row["recovered"] is True
        assert row["outcome"] == "recovered"
        assert row["classification"] == "fixed_foot"
        assert row["failure_reasons"] == []
    # No non-recovered trials: no failure categories recorded.
    assert dist["failure_categories"] == {}
    assert dist["outcome_counts"] == {"recovered": 100}


def test_failure_category_covers_all_mission_007_modes():
    def make_result(outcome, **metrics):
        return {"outcome": outcome, "metrics": metrics}

    assert _failure_category(make_result("numerical_failure")) == "numerical_failure"
    assert _failure_category(make_result("stepping_required")) == "contact_loss_stepping_required"
    assert _failure_category(make_result("recovered")) is None
    assert _failure_category(make_result("recovery_failed", joint_limit_violation_steps=3)) == "joint_limit_violation"
    assert _failure_category(make_result("recovery_failed", saturation_steps=2)) == "saturation"
    assert _failure_category(
        make_result("recovery_failed", peak_utilisation=0.96)
    ) == "saturation"
    assert _failure_category(make_result("recovery_failed")) == "recovery_conditions_not_satisfied"


def test_baseline_disturbance_joint_limit_torque_contact_conditions(evidence):
    dist = evidence["baseline_disturbance"]
    for row in dist["trials"]:
        metrics = row
        assert metrics["joint_limit_violation_steps"] == 0
        assert metrics["contact_loss_steps"] == 0
        assert metrics["foot_contact_loss_steps"] == 0
        assert metrics["non_foot_floor_contact_steps"] == 0
        assert metrics["non_finite_states"] == 0
        assert metrics["steps_completed"] == metrics["steps_planned"] == 5000
        peak_util = metrics["peak_utilisation"]
        assert peak_util is not None
        assert peak_util <= balance.PEAK_UTILISATION_LIMIT


# ---------------------------------------------------------------- reproducibility

def test_same_config_and_seed_reproduces_identical_result(evidence, cfg, balance_model):
    by_id = {row["trial_id"]: row for row in evidence["baseline_disturbance"]["trials"]}
    metric_keys = (
        "recovery_time_s",
        "peak_pelvis_height_error_m",
        "peak_base_orientation_deg",
        "peak_horizontal_displacement_m",
        "peak_utilisation",
        "contact_loss_steps",
        "joint_limit_violation_steps",
        "non_finite_states",
    )
    for trial_id in REPRO_TRIAL_IDS:
        recorded = by_id[trial_id]
        spec = _spec_from_trial_id(trial_id)
        result = balance.run_disturbance_trial(
            spec, cfg=cfg, model=balance_model, collect_log=False
        )
        metrics = result["metrics"]
        assert result["passed"] is bool(recorded["passed"]), trial_id
        assert result["recovered"] is bool(recorded["recovered"]), trial_id
        assert result["outcome"] == recorded["outcome"], trial_id
        for key in metric_keys:
            repeat_value = metrics.get(key)
            recorded_value = recorded.get(key)
            assert repeat_value == recorded_value, (
                f"{trial_id} metric {key} not reproducible: "
                f"recorded={recorded_value} rerun={repeat_value}"
            )


# ---------------------------------------------------------------- evidence files

def test_evidence_files_exist_and_are_consistent(evidence):
    for path in (EVIDENCE_JSON, EVIDENCE_MD, EVIDENCE_CSV, EVIDENCE_PNG):
        assert path.exists(), f"missing evidence file: {path}"
        assert path.stat().st_size > 0, f"evidence file is empty: {path}"
    markdown = EVIDENCE_MD.read_text(encoding="utf-8")
    assert "not physical validation" in markdown.lower()
    assert "PASS" in markdown
    assert "Per-azimuth recovery rates" in markdown
    for azimuth, _count in BASELINE_AZIMUTH_PLAN:
        assert f"{int(azimuth)}" in markdown
    with open(EVIDENCE_CSV, "r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        data_rows = list(reader)
    assert header == list(balance.TRIAL_CSV_COLUMNS), (
        f"evidence CSV header mismatch: {header}"
    )
    assert len(data_rows) == 100, (
        f"evidence CSV has {len(data_rows)} data rows, expected 100"
    )
    records = {row[0]: dict(zip(header, row)) for row in data_rows}
    expected_ids = {
        row["trial_id"] for row in evidence["baseline_disturbance"]["trials"]
    }
    assert set(records) == expected_ids
    for record in records.values():
        assert record["passed"] in {"true", "false"}
        assert record["outcome"] in {"recovered", "recovery_failed", "stepping_required", "numerical_failure"}
        assert record["classification"] in {"fixed_foot", "stepping_required"}


# ---------------------------------------------------------------- frozen inputs untouched

def test_mission_002_003_inputs_and_thresholds_untouched(cfg):
    # Mission 003's frozen acceptance and disturbance constants are read-only.
    assert balance.IMPULSE_LEVELS == (5.0, 10.0, 15.0)
    assert balance.AZIMUTH_DEGREES == (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)
    assert balance.TRIALS_PER_DIRECTION == 10
    assert balance.LEVEL_ACCEPTANCE == {5.0: 1.0, 10.0: 0.8, 15.0: None}
    assert balance.DISTURBANCE_ONSET_S == 5.0
    assert balance.DISTURBANCE_DURATION_S == 0.05
    assert balance.TRIAL_DURATION_S == 10.0
    assert balance.RECOVERY_TIME_LIMIT_S == 2.0
    # Mission 002/003 historical evidence files remain present.
    assert (RESULTS_DIR / "mission_002_standing.json").exists()
    assert (RESULTS_DIR / "mission_003_baseline.json").exists()
    assert (RESULTS_DIR / "mission_003_baseline.md").exists()
    assert (RESULTS_DIR / "mission_003_baseline_trials.csv").exists()
