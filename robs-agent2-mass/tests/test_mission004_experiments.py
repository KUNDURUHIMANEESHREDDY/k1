"""Mission 004 Task 9 tests for the per-family experiment runner.

These are smoke/structure tests: they run small campaigns (a handful of trials)
to prove the runner wires the bridges, records every trial, applies per-family
acceptance rules, records the config hash, and reports per family without a
single overall success percentage. Comprehensive behavioural tests belong to QA.
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

import numpy as np
import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS = _REPO_ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import atlas_core as core

from experiments.runner import runner as runner_mod
from experiments.runner.runner import (
    _build_actuator_variation_spec,
    _run_one_trial,
    run_family_experiments,
)

SCENARIOS = _REPO_ROOT / "requirements" / "scenarios"
NOMINAL = SCENARIOS / "nominal.json"


def _load_scenario(path):
    import json

    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def cfg():
    return core.load_config()


@pytest.fixture(scope="module")
def nominal_scenario():
    return _load_scenario(NOMINAL)


@pytest.fixture(autouse=True)
def _no_evidence_writes(monkeypatch):
    """Keep evidence writer out of the test run (results dir stays clean)."""
    import experiments.runner.evidence as evidence_mod

    monkeypatch.setattr(evidence_mod, "write_evidence", lambda *a, **k: [])


def _run_small(scenario, cfg, seeds, min_trials, min_seeds, family=None):
    return run_family_experiments(
        family or scenario.get("family", "nominal"),
        str(scenario if isinstance(scenario, Path) else NOMINAL),
        seeds,
        config_path=None,
        min_trials=min_trials,
        min_seeds=min_seeds,
    )


# ---------------------------------------------------------------------------
# defaults
# ---------------------------------------------------------------------------

def test_runner_defaults_min_trials_and_min_seeds():
    sig = inspect.signature(run_family_experiments)
    assert sig.parameters["min_trials"].default == 100
    assert sig.parameters["min_seeds"].default == 20


# ---------------------------------------------------------------------------
# trial / seed counts
# ---------------------------------------------------------------------------

def test_family_runner_runs_requested_trials_and_seeds(cfg, nominal_scenario):
    aggregate = run_family_experiments(
        "nominal", str(NOMINAL), seeds=[0, 1, 2, 3],
        min_trials=6, min_seeds=4,
    )
    trials = aggregate["trials"]
    assert len(trials) == 6
    assert aggregate["distinct_seeds"] == 4
    assert aggregate["total_trials"] == 6
    assert aggregate["min_trials"] == 6
    assert aggregate["min_seeds"] == 4


def test_family_runner_repeats_seeds_with_unique_trial_ids(cfg, nominal_scenario):
    # Fewer seeds than min_seeds: seeds repeat with different trial offsets.
    aggregate = run_family_experiments(
        "nominal", str(NOMINAL), seeds=[0, 1], min_trials=6, min_seeds=4,
    )
    trial_ids = [t["trial_id"] for t in aggregate["trials"]]
    assert len(trial_ids) == len(set(trial_ids))  # all unique
    assert aggregate["distinct_seeds"] == 2  # only 2 distinct seeds available


# ---------------------------------------------------------------------------
# per-trial recording
# ---------------------------------------------------------------------------

def test_per_trial_recording_keys(cfg, nominal_scenario):
    aggregate = run_family_experiments(
        "nominal", str(NOMINAL), seeds=[0, 1], min_trials=4, min_seeds=2,
    )
    required = {"trial_id", "seed", "config_hash", "family", "passed",
                "failure_reasons", "simulation_ok", "state_finite"}
    for trial in aggregate["trials"]:
        assert required.issubset(trial.keys()), trial.keys()
        assert isinstance(trial["trial_id"], str)
        assert isinstance(trial["seed"], int)
        assert isinstance(trial["failure_reasons"], list)


def test_config_hash_recorded_in_every_trial(cfg, nominal_scenario):
    expected = core.config_sha256()
    aggregate = run_family_experiments(
        "nominal", str(NOMINAL), seeds=[0, 1], min_trials=4, min_seeds=2,
    )
    assert aggregate["config_hash"] == expected
    for trial in aggregate["trials"]:
        assert trial["config_hash"] == expected


# ---------------------------------------------------------------------------
# per-family acceptance rules
# ---------------------------------------------------------------------------

def test_per_family_acceptance_rules_applied(cfg, nominal_scenario):
    aggregate = run_family_experiments(
        "nominal", str(NOMINAL), seeds=[0, 1], min_trials=4, min_seeds=2,
    )
    # Acceptance rules come from the scenario and are applied per trial.
    assert aggregate["acceptance_rules"]
    for rule in aggregate["acceptance_rules"].values():
        assert set(rule) >= {"metric", "operator", "threshold", "unit"}
    # Each trial has an explicit acceptance pass/fail flag.
    for trial in aggregate["trials"]:
        assert "acceptance_rules_passed" in trial
        assert isinstance(trial["acceptance_rules_passed"], bool)


def test_f1_uses_standing_criteria(cfg, nominal_scenario):
    rules = nominal_scenario["acceptance_rules"]["nominal"]
    expected_metrics = {
        "pelvis_z_mean_deviation_m", "pelvis_max_tilt_deg",
        "both_feet_contact_fraction", "max_joint_limit_violation_rad",
        "max_command_excess_nm", "max_applied_excess_nm",
    }
    assert expected_metrics.issubset(set(rules))
    # Thresholds match STANDING_CRITERIA.
    from control import standing
    assert rules["pelvis_max_tilt_deg"]["threshold"] == standing.STANDING_CRITERIA["max_tilt_deg"]
    assert rules["max_joint_limit_violation_rad"]["threshold"] == standing.STANDING_CRITERIA["joint_limit_violation_rad"]


# ---------------------------------------------------------------------------
# no overall success percentage
# ---------------------------------------------------------------------------

def test_no_overall_success_percentage(cfg, nominal_scenario):
    aggregate = run_family_experiments(
        "nominal", str(NOMINAL), seeds=[0, 1], min_trials=4, min_seeds=2,
    )
    # Results are per family: family_passed + per_seed + trials.
    assert "family_passed" in aggregate
    assert "per_seed" in aggregate
    assert "trials" in aggregate
    # No single overall percentage key that could mask weak scenarios.
    for key in aggregate:
        assert "percentage" not in key.lower()
        assert "overall_success" not in key.lower()


# ---------------------------------------------------------------------------
# bridges wired so variations actually affect trials
# ---------------------------------------------------------------------------

def test_actuator_bridge_changes_ctrl(cfg, nominal_scenario):
    spec, kp_scale, kv_scale = _build_actuator_variation_spec(
        nominal_scenario["parameter_ranges"].get("actuator_variation") or {}
    )
    # Nominal has no actuator variation -> spec None / identity scales.
    assert spec is None
    assert kp_scale == 1.0 and kv_scale == 1.0

    # A real actuator variation scales the torque command.
    actuator_block = {
        "parameters": ["torque_max_nm"],
        "variation_percent": 10.0,
        "targets": [{"joint": "right_hip_pitch", "parameter": "torque_max_nm"}],
        "torque_limits_enforced": True,
        "speed_limits_enforced": True,
    }
    spec, _, _ = _build_actuator_variation_spec(actuator_block)
    command = np.ones(25)
    varied = runner_mod.apply_actuator_variation_to_command(command, spec)
    assert not np.allclose(varied, command)
    # right_hip_pitch is the 7th joint (0-based index 6); scaled by 0.9.
    joint_names = [j["name"] for j in cfg["joints"]]
    idx = joint_names.index("right_hip_pitch")
    assert np.isclose(varied[idx], 0.9)


def test_sensor_bridge_changes_readings(cfg, nominal_scenario):
    from experiments.runner.controller_bridge import apply_sensor_readings
    from simulation.sensors.sensor_models import apply_all_sensor_variations

    # Raw readings (no variation).
    model_path = str(core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml")
    import mujoco
    model = mujoco.MjModel.from_xml_path(model_path)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    raw = apply_sensor_readings(data, None)
    noisy = apply_all_sensor_variations(
        raw, {"noise": {"distribution": "gaussian", "std": 0.5, "units": "rad"}},
        seed=7,
    )
    # Noise changes at least one numeric reading.
    changed = any(
        raw[k] != noisy[k]
        for k in raw
        if k in noisy and isinstance(raw[k], (int, float)) and not isinstance(raw[k], bool)
    )
    assert changed


def test_delay_bridge_documents_requested_vs_actual_timesteps(cfg, nominal_scenario):
    scenario = _load_scenario(NOMINAL)
    config_hash = core.config_sha256()
    # 1 ms at dt=0.002 s quantizes to 0 timesteps.
    r1 = _run_one_trial(scenario, 0, cfg, config_hash, NOMINAL, "t-s1", delay_ms_override=1)
    assert r1["actual_delay_timesteps"] == 0
    assert r1["requested_delay_ms"] == 1.0
    # 10 ms at dt=0.002 s quantizes to 5 timesteps.
    r2 = _run_one_trial(scenario, 0, cfg, config_hash, NOMINAL, "t-s2", delay_ms_override=10)
    assert r2["actual_delay_timesteps"] == 5


def test_environment_bridge_modifies_model(cfg, nominal_scenario):
    import mujoco

    from experiments.runner.controller_bridge import apply_environment_variation

    model_path = str(core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml")
    model = mujoco.MjModel.from_xml_path(model_path)
    nominal_friction = list(model.geom_friction[0])

    env_result = apply_environment_variation(
        model, {"friction": {"friction_slide": 2.0, "friction_spin": 1.0, "friction_roll": 0.5}}
    )
    # Non-empty variation delegates to apply_all_environment_variations which
    # returns per-stage results (e.g. {"friction": {...}}) rather than a flag.
    assert "friction" in env_result
    assert env_result["friction"]["friction_applied"][0] == 2.0
    assert not np.allclose(model.geom_friction[0], nominal_friction)

    # And through the runner path with a terrain block.
    scenario = _load_scenario(NOMINAL)
    config_hash = core.config_sha256()
    terrain_block = {"friction": [0.5, 1.5], "slope_deg": [0.0, 0.0],
                     "geometry": "plane", "payload_kg": [0.0, 0.0]}
    scenario["parameter_ranges"] = {"terrain_variation": terrain_block}
    r = _run_one_trial(scenario, 0, cfg, config_hash, NOMINAL, "t-env")
    assert "friction" in r["environment_check"]


# ---------------------------------------------------------------------------
# exit code behaviour
# ---------------------------------------------------------------------------

def test_exit_code_zero_when_all_families_pass(monkeypatch):
    import scripts.run_mission004_experiments as cli

    fake = {"family_passed": True, "total_trials": 4, "distinct_seeds": 2,
            "per_seed": {}, "failure_reasons": [], "acceptance_rules": {}}
    monkeypatch.setattr(cli, "run_family_experiments", lambda *a, **k: dict(fake))
    assert cli.main(["--min-trials", "4", "--min-seeds", "2"]) == 0


def test_exit_code_nonzero_when_any_family_fails(monkeypatch):
    import scripts.run_mission004_experiments as cli

    fake_fail = {"family_passed": False, "total_trials": 4, "distinct_seeds": 2,
                 "per_seed": {}, "failure_reasons": ["boom"], "acceptance_rules": {}}
    monkeypatch.setattr(cli, "run_family_experiments", lambda *a, **k: dict(fake_fail))
    assert cli.main(["--min-trials", "4", "--min-seeds", "2"]) != 0
