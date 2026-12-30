"""Mission 007 variation robustness tests.

These are smoke/structure tests: they run small campaigns (a handful of trials
per scenario) to prove that each terrain / payload / sensor-noise /
actuator-variation scenario reports its own success rate and failure reason,
that the new payload_variation.json validates against schema.json, that actuator
limits stay enforced under variation, and that noisy sensor readings reach the
controller/metrics pipeline. Comprehensive behavioural tests belong to QA.

Additive-only: Mission 004 scenario JSONs, models, the runner and the standing
controller are consumed unchanged; nothing under those directories is modified.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import mujoco

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS = _REPO_ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import atlas_core as core

from experiments.runner.runner import _build_actuator_variation_spec
from scripts import run_mission007_variation as mission007
from simulation.actuators import actuator_models
from simulation.environments import environment_models

SCENARIOS = _REPO_ROOT / "requirements" / "scenarios"
PAYLOAD = SCENARIOS / "payload_variation.json"
actuator_scenario = SCENARIOS / "actuator_variation.json"
SEEDS = [0, 1]


def _load_scenario(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# payload scenario: schema + config
# ---------------------------------------------------------------------------

def test_payload_scenario_validates_against_schema():
    from scripts.validate_scenarios import validate_scenario

    checks = validate_scenario(PAYLOAD, mission007.SCHEMA_PATH, mission007.CONFIG_PATH)
    failed = [check for check in checks if not check["ok"]]
    assert not failed, [check["detail"] for check in failed]
    # config_hash matches the live config (no config drift).
    assert any(check["name"] == "config_hash" and check["ok"] for check in checks)


def test_payload_uses_config_payload_per_hand_kg_not_hard_coded():
    scenario = _load_scenario(PAYLOAD)
    cfg = core.load_config()
    payload_per_hand_kg = float(cfg["design_targets"]["payload_per_hand_kg"])
    expected_total = 2.0 * payload_per_hand_kg  # 3.0 kg per hand x 2 hands
    payload_block = scenario["parameter_ranges"]["terrain_variation"]
    assert payload_block["payload_kg"] == [expected_total, expected_total]
    assert payload_block["geometry"] == "plane"
    assert payload_block["slope_deg"] == [0.0, 0.0]
    assert scenario["family"] == "terrain_variation"


# ---------------------------------------------------------------------------
# every scenario reports success rate + failure reason
# ---------------------------------------------------------------------------

def _run_all_scenarios():
    results = {}
    for key in ("terrain", "payload", "sensor-noise", "actuator-variation"):
        results[key] = mission007.run_scenario(key, seeds=SEEDS, config_path=mission007.CONFIG_PATH)
    return results


def test_each_scenario_reports_success_rate_and_failure_reason():
    results = _run_all_scenarios()
    for key, result in results.items():
        # Explicit per-scenario accounting (no aggregate-only percentage).
        assert "success_rate" in result, key
        assert isinstance(result["success_rate"], float)
        assert result["total_trials"] == len(SEEDS)
        assert result["passed"] + result["failed"] == result["total_trials"]
        assert abs(result["success_rate"] - (result["passed"] / result["total_trials"])) < 1e-12
        assert isinstance(result["failure_reasons"], list)
        # Every failed trial carries at least one explicit failure reason.
        for trial in result["trials"]:
            if not trial["passed"]:
                assert trial["failure_reasons"], f"{key} trial {trial['trial_id']} failed without reason"
        # Per-trial config hash recorded (evidence carries config sha256).
        for trial in result["trials"]:
            assert trial["config_hash"] == result["config_sha256"]


def test_no_aggregate_only_percentage_masks_weak_scenarios():
    results = _run_all_scenarios()
    # Each scenario carries its own rate; there is no single percentage key
    # that could hide a weak scenario behind strong ones.
    for result in results.values():
        for name in result:
            assert "overall_success" not in name.lower()
            assert "percentage" not in name.lower()
        assert "success_rate" in result
        assert "failure_reasons" in result


# ---------------------------------------------------------------------------
# actuator variation: torque and speed limits remain enforced
# ---------------------------------------------------------------------------

def test_actuator_limits_enforced_under_variation():
    scenario = _load_scenario(actuator_scenario)
    block = scenario["parameter_ranges"]["actuator_variation"]
    assert block["torque_limits_enforced"] is True
    assert block["speed_limits_enforced"] is True
    spec, _, _ = _build_actuator_variation_spec(block)
    # +/-10% -> factor 0.9 on every joint's torque_max_nm (no per-target kp/kv here).
    assert abs(block["variation_percent"] - 10.0) < 1e-9
    model_path = str(core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml")
    model = mujoco.MjModel.from_xml_path(model_path)
    limits = actuator_models.verify_limits_enforced(model, spec)
    assert limits["torque_limits_enforced"] is True, limits
    assert limits["speed_limits_enforced"] is True, limits
    assert limits["limits_enforced"] is True
    # Commanded / applied torque never exceeds the (varied) torque max.
    assert limits["max_command_excess_over_torque_max_nm"] <= 1e-9
    assert limits["max_applied_excess_over_varied_torque_max_nm"] <= 1e-9


# ---------------------------------------------------------------------------
# sensor noise: readings reach the controller / metrics pipeline
# ---------------------------------------------------------------------------

def test_sensor_readings_reach_controller_pipeline():
    model_path = str(core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml")
    model = mujoco.MjModel.from_xml_path(model_path)
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    from experiments.runner.controller_bridge import apply_sensor_readings

    raw = apply_sensor_readings(data, None)
    scenario = _load_scenario(SCENARIOS / "sensor_variation.json")
    sensor_block = scenario["parameter_ranges"]["sensor_variation"]
    noisy = apply_sensor_readings(data, sensor_block)

    # Noise/bias/dropout changes at least one numeric reading: imperfect
    # readings are what the runner logs to the step log and feeds to metrics.
    changed = any(
        raw[k] != noisy[k]
        for k in raw
        if k in noisy and isinstance(raw[k], (int, float)) and not isinstance(raw[k], bool)
    )
    assert changed
    # The runner wires these same readings into the per-trial metrics pipeline
    # (pelvis_tilt_deg / torso_tilt_deg / foot contacts), so sensor noise
    # reaches controller/metrics inputs rather than a side file.
    assert "pelvis_tilt_deg" in noisy and "right_foot_contact" in noisy


# ---------------------------------------------------------------------------
# payload variation: mass properties reconcile
# ---------------------------------------------------------------------------

def test_payload_mass_properties_reconcile():
    scenario = _load_scenario(PAYLOAD)
    cfg = core.load_config()
    payload_per_hand_kg = float(cfg["design_targets"]["payload_per_hand_kg"])
    expected_total = 2.0 * payload_per_hand_kg
    payload_block = scenario["parameter_ranges"]["terrain_variation"]
    mass_kg = float(payload_block["payload_kg"][0])

    model_path = str(core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml")
    model = mujoco.MjModel.from_xml_path(model_path)
    torso_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "torso_link"))
    previous_mass = float(model.body_mass[torso_id])

    result = environment_models.apply_payload(model, {"mass_kg": mass_kg, "link": "torso_link"})
    assert result["applied"] is True
    assert result["link"] == "torso_link"
    assert abs(result["mass_added_kg"] - expected_total) < 1e-9
    assert abs(result["new_mass_kg"] - (previous_mass + expected_total)) < 1e-9
    assert result["inertia_changed"] is False  # point mass at the link COM
    # Mass reconciles with the config: total payload = 2 x payload_per_hand_kg.
    assert abs(mass_kg - expected_total) < 1e-9


# ---------------------------------------------------------------------------
# smoke: runner writes evidence files per scenario
# ---------------------------------------------------------------------------

def test_runner_writes_per_scenario_evidence(tmp_path):
    results = {}
    for key in ("terrain", "payload"):
        results[key] = mission007.run_scenario(key, seeds=SEEDS, config_path=mission007.CONFIG_PATH)

    for key, result in results.items():
        base = f"mission_007_variation_{key}"
        mission007.write_json(tmp_path / f"{base}.json", result)
        mission007.write_markdown(tmp_path / f"{base}.md", result)
        mission007.write_csv(tmp_path / f"{base}_log.csv", result)
        assert (tmp_path / f"{base}.json").exists()
        assert (tmp_path / f"{base}.md").exists()
        assert (tmp_path / f"{base}_log.csv").exists()

        payload = json.loads((tmp_path / f"{base}.json").read_text(encoding="utf-8"))
        assert payload["success_rate"] == result["success_rate"]
        assert payload["config_sha256"] == result["config_sha256"]
        assert payload["non_claims"] == "A simulation is not physical validation."
        assert len(payload["trials"]) == len(SEEDS)
