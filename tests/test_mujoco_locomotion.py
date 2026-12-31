"""K1 MuJoCo locomotion scenarios on the pilot world (Task 9 / M3 acceptance gate).

Repeatable pass/fail on standing-hold, basic-walking and obstacle-traversal
criteria. Criteria are pre-registered in locomotion_scenarios.py (fixed before
any run, never tuned after seeing results) and snapshotted here so the test
suite can assert they have not been altered.

Walks on simulation/mujoco/environments/pilot_world.xml (Task 8: reconstructed
Hyderabad world + read-only K1 MJCF). Follows the control/standing.py result
structure and criteria conventions.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import mujoco
import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_ENV_DIR = _REPO_ROOT / "simulation" / "mujoco" / "environments"
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_ENV_DIR) not in sys.path:
    sys.path.insert(0, str(_ENV_DIR))

import atlas_core
import locomotion_scenarios
import run_locomotion

from control import standing

PILOT_WORLD = locomotion_scenarios.PILOT_WORLD

EXPECTED_WALKING_CRITERIA = {
    "duration_s": 10.0,
    "window_s": (2.0, 10.0),
    "forward_progression_m": -0.05,
    "pelvis_z_min_m": 0.80,
    "pelvis_z_max_deviation_m": 0.30,
    "max_tilt_deg": 10.0,
    "joint_limit_violation_rad": 0.005,
    "both_feet_contact_fraction": 0.90,
    "non_foot_floor_contact_steps": 0,
    "foot_slip_m": 0.02,
    "torque_limit_tolerance_nm": 1e-6,
    "max_utilisation": 0.90,
    "max_hinge_speed_rad_s": 3.0,
    "hinge_speed_limit_tolerance_rad_s": 1e-9,
    "repeatability_tolerance": 1e-9,
    "repeats": 5,
}

EXPECTED_OBSTACLE_CRITERIA = {
    "duration_s": 10.0,
    "window_s": (2.0, 10.0),
    "forward_progression_m": -0.05,
    "pelvis_z_min_m": 0.80,
    "pelvis_z_max_deviation_m": 0.35,
    "max_tilt_deg": 12.0,
    "joint_limit_violation_rad": 0.005,
    "both_feet_contact_fraction": 0.85,
    "non_foot_floor_contact_steps": 0,
    "foot_slip_m": 0.03,
    "torque_limit_tolerance_nm": 1e-6,
    "max_utilisation": 0.90,
    "max_hinge_speed_rad_s": 3.0,
    "hinge_speed_limit_tolerance_rad_s": 1e-9,
    "repeatability_tolerance": 1e-9,
    "repeats": 3,
}


@pytest.fixture(scope="session")
def cfg():
    return atlas_core.load_config()


@pytest.fixture(scope="module")
def model():
    return mujoco.MjModel.from_xml_path(str(PILOT_WORLD))


@pytest.fixture(scope="module")
def standing_result(cfg):
    return run_locomotion.run_scenario(
        scenario=locomotion_scenarios.standing_scenario(cfg=cfg), cfg=cfg
    )


@pytest.fixture(scope="module")
def repeated_standing(cfg):
    return run_locomotion.run_repeated(
        scenario=locomotion_scenarios.standing_scenario(cfg=cfg),
        cfg=cfg,
        repeats=2,
    )


@pytest.fixture(scope="module")
def walking_result(cfg):
    return run_locomotion.run_scenario(
        scenario=locomotion_scenarios.walking_scenario(cfg=cfg), cfg=cfg
    )


@pytest.fixture(scope="module")
def repeated_walking(cfg):
    return run_locomotion.run_repeated(
        scenario=locomotion_scenarios.walking_scenario(cfg=cfg),
        cfg=cfg,
        repeats=2,
    )


@pytest.fixture(scope="module")
def obstacle_result(cfg):
    return run_locomotion.run_scenario(
        scenario=locomotion_scenarios.obstacle_scenario(cfg=cfg), cfg=cfg
    )


# 1. Model loading


def test_pilot_world_loads_with_25_actuators(model, cfg):
    assert model.nu == 25
    assert len(cfg["joints"]) == 25
    actuator_names = [
        mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, index)
        for index in range(model.nu)
    ]
    assert actuator_names == [f"{joint['name']}_actuator" for joint in cfg["joints"]]


# 2. Standing hold on the pilot world


def test_standing_scenario_passes_all_criteria(standing_result):
    result = standing_result
    assert result["passed"] is True, (
        f"standing scenario failed: {result['failure_reasons']}"
    )
    assert result["simulation_ok"] is True
    assert result["state_finite"] is True
    assert result["failure_reasons"] == []
    rows = result["criteria"]
    assert isinstance(rows, list) and rows
    assert all(row["passed"] for row in rows), (
        f"standing criteria not all pass: {[row for row in rows if not row['passed']]}"
    )
    metrics = result["metrics"]
    assert metrics["steps_completed"] == metrics["steps_planned"]
    assert metrics["pelvis_z_mean_m"] is not None
    assert metrics["both_feet_contact_fraction"] is not None


def test_standing_criteria_are_single_sourced_from_mission_002():
    # Standing thresholds live in control.standing (Mission 002), not duplicated.
    assert locomotion_scenarios.STANDING_CRITERIA is standing.STANDING_CRITERIA
    assert float(locomotion_scenarios.STANDING_CRITERIA["max_tilt_deg"]) == 5.0
    assert (
        float(locomotion_scenarios.STANDING_CRITERIA["both_feet_contact_fraction"])
        == 0.95
    )


def test_standing_repeatability(repeated_standing):
    result = repeated_standing
    assert result["repeats"] == 2
    assert result["passed"] is True, (
        f"standing repeatability failed: {result['repeatability']}"
    )
    repeat = result["repeatability"]
    assert repeat["passed"] is True
    assert repeat["all_runs_passed"] is True
    assert repeat["metrics_identical"] is True
    assert repeat["max_metric_diff"] is not None
    assert repeat["max_metric_diff"] <= float(
        locomotion_scenarios.STANDING_CRITERIA["repeatability_tolerance"]
    )
    assert repeat["differences"] == []
    for run in result["runs"]:
        assert run["passed"] is True
        assert run["simulation_ok"] is True and run["state_finite"] is True
        assert run["failure_reasons"] == []


# 3. Basic walking


def test_walking_scenario_passes_all_criteria(walking_result):
    result = walking_result
    assert result["passed"] is True, (
        f"walking scenario failed: {result['failure_reasons']}"
    )
    assert result["simulation_ok"] is True
    assert result["state_finite"] is True
    assert result["failure_reasons"] == []
    rows = result["criteria"]
    assert all(row["passed"] for row in rows), (
        f"walking criteria not all pass: {[row for row in rows if not row['passed']]}"
    )
    metrics = result["metrics"]
    assert metrics["steps_completed"] == metrics["steps_planned"]
    assert metrics["forward_progression_m"] is not None
    assert metrics["pelvis_z_min_m"] is not None
    assert metrics["pelvis_max_tilt_deg"] is not None


def test_walking_repeatability(repeated_walking):
    result = repeated_walking
    assert result["repeats"] == 2
    assert result["passed"] is True, (
        f"walking repeatability failed: {result['repeatability']}"
    )
    repeat = result["repeatability"]
    assert repeat["passed"] is True
    assert repeat["all_runs_passed"] is True
    assert repeat["metrics_identical"] is True
    assert repeat["max_metric_diff"] is not None
    assert repeat["max_metric_diff"] <= float(
        locomotion_scenarios.WALKING_CRITERIA["repeatability_tolerance"]
    )
    assert repeat["differences"] == []
    for run in result["runs"]:
        assert run["passed"] is True


# 4. Obstacle traversal


def test_obstacle_traversal_passes_all_criteria(obstacle_result):
    result = obstacle_result
    assert result["passed"] is True, (
        f"obstacle traversal failed: {result['failure_reasons']}"
    )
    assert result["simulation_ok"] is True
    assert result["state_finite"] is True
    assert result["failure_reasons"] == []
    rows = result["criteria"]
    assert all(row["passed"] for row in rows), (
        f"obstacle criteria not all pass: {[row for row in rows if not row['passed']]}"
    )
    metrics = result["metrics"]
    assert metrics["steps_completed"] == metrics["steps_planned"]
    assert metrics["forward_progression_m"] is not None


# 5. Actuator behavior: canonical torque motors, PD on position error


def test_actuators_are_canonical_torque_motors(model, cfg):
    for joint in cfg["joints"]:
        name = joint["name"]
        actuator_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"{name}_actuator"
        )
        assert actuator_id >= 0, name
        assert int(model.actuator_trntype[actuator_id]) == int(
            mujoco.mjtTrn.mjTRN_JOINT
        ), f"{name} is not a joint torque actuator"
        assert int(model.actuator_trnid[actuator_id, 0]) == mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_JOINT, name
        ), f"{name} actuator does not drive its joint"
        torque_max = float(joint["torque_max_nm"])
        ctrl_min, ctrl_max = model.actuator_ctrlrange[actuator_id]
        assert float(ctrl_min) == pytest.approx(-torque_max, abs=1e-9), name
        assert float(ctrl_max) == pytest.approx(torque_max, abs=1e-9), name


def test_walking_holds_non_sagittal_joints_at_zero_target(cfg):
    model = mujoco.MjModel.from_xml_path(str(PILOT_WORLD))
    controller = locomotion_scenarios.LocomotionController(cfg, model)
    held_zero = (
        "right_hip_yaw",
        "right_hip_roll",
        "right_ankle_roll",
        "left_hip_yaw",
        "left_hip_roll",
        "left_ankle_roll",
        "waist_yaw",
        "neck_yaw",
        "neck_pitch",
    )
    for t in (0.0, 0.4, 0.9, 1.7, 3.3, 6.1, 9.9):
        targets = locomotion_scenarios.walking_targets(t, controller)
        for name in held_zero:
            idx = controller.joint_index[name]
            assert targets[idx] == pytest.approx(0.0, abs=1e-12), (name, t)


# 6. Pre-registered criteria are fixed, not tuned after results


def test_walking_criteria_thresholds_are_preregistered():
    assert set(locomotion_scenarios.WALKING_CRITERIA) == set(EXPECTED_WALKING_CRITERIA)
    for key, expected in EXPECTED_WALKING_CRITERIA.items():
        actual = locomotion_scenarios.WALKING_CRITERIA[key]
        if isinstance(expected, tuple):
            assert tuple(actual) == pytest.approx(expected, abs=0.0), key
        else:
            assert isinstance(actual, (int, float)) and not isinstance(actual, bool), (
                key
            )
            assert float(actual) == pytest.approx(float(expected), abs=0.0), key
    assert (
        float(locomotion_scenarios.WALKING_CRITERIA["repeatability_tolerance"]) == 1e-9
    )


def test_obstacle_criteria_thresholds_are_preregistered():
    assert set(locomotion_scenarios.OBSTACLE_CRITERIA) == set(
        EXPECTED_OBSTACLE_CRITERIA
    )
    for key, expected in EXPECTED_OBSTACLE_CRITERIA.items():
        actual = locomotion_scenarios.OBSTACLE_CRITERIA[key]
        if isinstance(expected, tuple):
            assert tuple(actual) == pytest.approx(expected, abs=0.0), key
        else:
            assert isinstance(actual, (int, float)) and not isinstance(actual, bool), (
                key
            )
            assert float(actual) == pytest.approx(float(expected), abs=0.0), key


# 7. Result structure


def test_run_scenario_returns_complete_structure(standing_result):
    result = standing_result
    for key in (
        "simulation_ok",
        "state_finite",
        "passed",
        "failure_reasons",
        "metrics",
        "criteria",
        "controller",
        "scenario",
        "log",
        "wall_time_s",
    ):
        assert key in result, f"run_scenario result missing key {key!r}"
    assert result["scenario"]["name"] == "standing"
    assert result["scenario"]["kind"] == "standing"
    assert math.isfinite(result["wall_time_s"]) and result["wall_time_s"] > 0.0
