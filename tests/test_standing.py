"""Mission 002 controlled standing simulation: model wiring, policy, limits, results, evidence."""

import csv
import json
import math

import mujoco
import numpy as np
import pytest

import atlas_core
from control import standing

MJCF = atlas_core.REPO_ROOT / standing.MJCF_REL
RESULTS_DIR = atlas_core.REPO_ROOT / "simulation" / "results"
EVIDENCE_JSON = RESULTS_DIR / "mission_002_standing.json"
EVIDENCE_MD = RESULTS_DIR / "mission_002_standing.md"
EVIDENCE_CSV = RESULTS_DIR / "mission_002_standing_log.csv"
EVIDENCE_PNG = RESULTS_DIR / "mission_002_standing.png"

EXPECTED_CRITERIA = {
    "finite_simulation_state",
    "steps_completed",
    "pelvis_z_mean_m",
    "pelvis_z_max_deviation_m",
    "pelvis_vertical_drift_m",
    "pelvis_horizontal_drift_m",
    "pelvis_max_tilt_deg",
    "torso_max_tilt_deg",
    "max_joint_limit_violation_rad",
    "both_feet_contact_fraction",
    "non_foot_floor_contact_steps_window",
    "right_foot_slip_m",
    "left_foot_slip_m",
    "max_command_excess_nm",
    "max_applied_excess_nm",
    "max_utilisation_window",
    "max_hinge_speed_window_rad_s",
    "max_hinge_speed_excess_over_velocity_max_rad_s",
}

BOOL_LOG_COLUMNS = (
    "right_foot_contact",
    "left_foot_contact",
    "both_feet_contact",
    "non_foot_floor_contact",
    "saturation",
    "velocity_limited",
)

PREREGISTERED_CRITERIA = {
    "duration_s": 10.0,
    "window_s": (2.0, 10.0),
    "pelvis_z_mean_tolerance_m": 0.020,
    "pelvis_z_max_deviation_m": 0.050,
    "pelvis_vertical_drift_m": 0.010,
    "pelvis_vertical_drift_reference_window_s": (2.0, 3.0),
    "pelvis_vertical_drift_last_window_s": 1.0,
    "pelvis_horizontal_drift_m": 0.050,
    "max_tilt_deg": 5.0,
    "joint_limit_violation_rad": 0.001,
    "both_feet_contact_fraction": 0.95,
    "non_foot_floor_contact_steps": 0,
    "foot_slip_m": 0.020,
    "torque_limit_tolerance_nm": 1e-6,
    "max_utilisation": 0.80,
    "max_hinge_speed_rad_s": 0.10,
    "hinge_speed_limit_tolerance_rad_s": 1e-9,
    "repeatability_tolerance": 1e-9,
    "repeats": 5,
}


@pytest.fixture(scope="module")
def standing_model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


@pytest.fixture(scope="module")
def nominal_run(cfg):
    return standing.run_standing(cfg=cfg)


@pytest.fixture(scope="module")
def repeated_run(cfg):
    return standing.run_repeated(cfg=cfg, repeats=2)


@pytest.fixture(scope="module")
def zero_gain_run(cfg):
    return standing.run_standing(cfg=cfg, kp_scale=0.0, kv_scale=0.0)


def _fresh_data(model):
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    return data


def _joint_index(controller, name):
    return controller.joint_names.index(name)


def _can_contact(model, g1, g2):
    return bool(
        (int(model.geom_contype[g1]) & int(model.geom_conaffinity[g2]))
        or (int(model.geom_contype[g2]) & int(model.geom_conaffinity[g1]))
    )


def _floor_geom_id(model):
    return mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")


def _robot_collision_geoms(model):
    return sorted(
        gid
        for gid in range(model.ngeom)
        if gid != _floor_geom_id(model)
        and (int(model.geom_contype[gid]) != 0 or int(model.geom_conaffinity[gid]) != 0)
    )


def _foot_collision_geoms(model, body_name):
    body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body_name)
    assert body_id >= 0, f"body {body_name!r} missing from the generated model"
    start = int(model.body_geomadr[body_id])
    count = int(model.body_geomnum[body_id])
    geoms = {
        gid
        for gid in range(start, start + count)
        if int(model.geom_contype[gid]) != 0 or int(model.geom_conaffinity[gid]) != 0
    }
    assert geoms, f"foot body {body_name!r} has no collision geom"
    return geoms


# 1. Model loading and config-driven controller wiring


def test_standing_mjcf_compiles_with_25_actuators(standing_model, cfg):
    assert standing_model.nu == 25
    assert len(cfg["joints"]) == 25
    actuator_names = [
        mujoco.mj_id2name(standing_model, mujoco.mjtObj.mjOBJ_ACTUATOR, index)
        for index in range(standing_model.nu)
    ]
    assert actuator_names == [f"{joint['name']}_actuator" for joint in cfg["joints"]]


def test_standing_zero_pose_has_pelvis_at_0900_m_and_feet_on_the_floor(standing_model):
    data = _fresh_data(standing_model)
    pelvis_id = mujoco.mj_name2id(standing_model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
    assert pelvis_id >= 0
    assert float(data.xpos[pelvis_id][2]) == pytest.approx(0.900, abs=1e-9)
    for foot_name in standing.FOOT_BODY_NAMES:
        foot_id = mujoco.mj_name2id(standing_model, mujoco.mjtObj.mjOBJ_BODY, foot_name)
        assert foot_id >= 0, foot_name
        assert float(data.xpos[foot_id][2]) == pytest.approx(0.060, abs=1e-9), foot_name
        foot_geoms = _foot_collision_geoms(standing_model, foot_name)
        for gid in foot_geoms:
            assert standing_model.geom_type[gid] == int(mujoco.mjtGeom.mjGEOM_BOX)
            lowest = float(data.geom_xpos[gid][2] - standing_model.geom_size[gid][2])
            assert lowest == pytest.approx(0.0, abs=1e-9), f"{foot_name} geom {gid} not on floor"


def test_controller_resolves_all_25_joint_and_actuator_mappings_from_config(
    cfg, standing_model
):
    controller = standing.StandingController(cfg, standing_model)
    joints = cfg["joints"]
    assert len(controller.joint_names) == 25
    assert controller.joint_names == [joint["name"] for joint in joints]
    assert len(controller.act_ids) == 25

    for index, spec in enumerate(joints):
        name = spec["name"]
        entry = cfg["actuation"]["joints"][name]
        joint_id = int(controller.joint_ids[index])
        actuator_id = int(controller.act_ids[index])
        assert joint_id == mujoco.mj_name2id(
            standing_model, mujoco.mjtObj.mjOBJ_JOINT, name
        ), name
        assert actuator_id == mujoco.mj_name2id(
            standing_model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"{name}_actuator"
        ), name
        assert int(standing_model.actuator_trnid[actuator_id, 0]) == joint_id, name
        assert controller.qpos_adr[index] == standing_model.jnt_qposadr[joint_id], name
        assert controller.dof_adr[index] == standing_model.jnt_dofadr[joint_id], name
        assert controller.kp[index] == pytest.approx(
            float(entry["kp_nm_per_rad"]), abs=1e-12
        ), name
        assert controller.kv[index] == pytest.approx(
            float(entry["kv_nms_per_rad"]), abs=1e-12
        ), name
        assert controller.torque_max[index] == pytest.approx(
            float(spec["torque_max_nm"]), abs=1e-12
        ), name
        assert controller.velocity_max[index] == pytest.approx(
            float(spec["velocity_max_rad_s"]), abs=1e-12
        ), name
        lo, hi = [float(value) for value in spec["limit_rad"]]
        assert controller.limit_lo[index] == pytest.approx(lo, abs=1e-12), name
        assert controller.limit_hi[index] == pytest.approx(hi, abs=1e-12), name

    assert len(set(int(v) for v in controller.act_ids)) == 25
    assert len(set(int(v) for v in controller.joint_ids)) == 25

    scaled = standing.StandingController(cfg, standing_model, kp_scale=0.5, kv_scale=0.25)
    assert np.allclose(scaled.kp, controller.kp * 0.5, atol=1e-12)
    assert np.allclose(scaled.kv, controller.kv * 0.25, atol=1e-12)


# 2. Floor-only collision policy (user-approved decision)


def test_collision_filter_allows_floor_contact_and_forbids_robot_robot_contact(
    standing_model,
):
    floor_id = _floor_geom_id(standing_model)
    assert floor_id >= 0, "floor geom missing"
    robot_geoms = _robot_collision_geoms(standing_model)
    assert len(robot_geoms) >= 25, "expected collision geoms on the robot links"

    robot_robot_pairs = [
        (g1, g2)
        for i, g1 in enumerate(robot_geoms)
        for g2 in robot_geoms[i + 1 :]
        if _can_contact(standing_model, g1, g2)
    ]
    assert not robot_robot_pairs, (
        "robot-robot collision filtering must be off; enabled pairs: "
        f"{robot_robot_pairs[:5]}"
    )

    for foot_name in standing.FOOT_BODY_NAMES:
        for gid in _foot_collision_geoms(standing_model, foot_name):
            assert _can_contact(standing_model, floor_id, gid), (
                f"{foot_name} collision geom {gid} cannot contact the floor"
            )

    data = _fresh_data(standing_model)
    offending = []
    for index in range(int(data.ncon)):
        contact = data.contact[index]
        g1, g2 = int(contact.geom1), int(contact.geom2)
        if g1 != floor_id and g2 != floor_id:
            offending.append((g1, g2))
    assert not offending, f"zero-pose mj_forward produced robot-robot contacts: {offending}"


def test_zero_pose_contacts_only_involve_floor_and_feet(standing_model):
    floor_id = _floor_geom_id(standing_model)
    foot_geoms = set()
    for foot_name in standing.FOOT_BODY_NAMES:
        foot_geoms |= _foot_collision_geoms(standing_model, foot_name)
    data = _fresh_data(standing_model)
    for index in range(int(data.ncon)):
        contact = data.contact[index]
        g1, g2 = int(contact.geom1), int(contact.geom2)
        assert g1 == floor_id or g2 == floor_id, (g1, g2)
        other = g2 if g1 == floor_id else g1
        assert other in foot_geoms, (g1, g2)


def test_settled_standing_run_has_foot_floor_contact_and_no_non_foot_floor_contact(
    nominal_run,
):
    log = nominal_run["log"]
    assert log is not None
    t = np.asarray(log["t_s"], dtype=float)
    lo, hi = standing.EVALUATION_WINDOW_S
    window = (t >= lo - 1e-9) & (t <= hi + 1e-9)
    both = np.asarray(log["both_feet_contact"], dtype=bool)
    right = np.asarray(log["right_foot_contact"], dtype=bool)
    left = np.asarray(log["left_foot_contact"], dtype=bool)
    non_foot = np.asarray(log["non_foot_floor_contact"], dtype=bool)
    assert right[window].any(), "right foot never contacted the floor"
    assert left[window].any(), "left foot never contacted the floor"
    fraction = float(np.mean(both[window]))
    assert fraction >= float(standing.STANDING_CRITERIA["both_feet_contact_fraction"]), (
        f"both-feet contact fraction {fraction} below criterion"
    )
    assert not non_foot[window].any(), "non-foot floor contact in the evaluation window"


# 3. Joint-limit enforcement


def test_controller_clamps_standing_target_inside_configured_joint_limits(cfg, standing_model):
    controller = standing.StandingController(cfg, standing_model)
    lo = np.array([float(joint["limit_rad"][0]) for joint in cfg["joints"]])
    hi = np.array([float(joint["limit_rad"][1]) for joint in cfg["joints"]])
    assert np.all(controller.target_rad >= controller.limit_lo)
    assert np.all(controller.target_rad <= controller.limit_hi)
    assert np.allclose(controller.target_rad, np.clip(0.0, lo, hi), atol=1e-12)
    assert np.allclose(controller.limit_lo, lo, atol=1e-12)
    assert np.allclose(controller.limit_hi, hi, atol=1e-12)

    index = _joint_index(controller, "right_knee_pitch")
    qpos = np.zeros(standing_model.nq)
    qpos[controller.qpos_adr[index]] = controller.limit_hi[index] + 0.5
    controller.reset(qpos)
    assert controller.q_cmd[index] <= controller.limit_hi[index] + 1e-12


def test_standing_run_respects_configured_joint_limits(nominal_run):
    criteria = standing.STANDING_CRITERIA
    tolerance = float(criteria["joint_limit_violation_rad"])
    metrics = nominal_run["metrics"]
    assert metrics["max_joint_limit_violation_rad"] is not None
    assert metrics["max_joint_limit_violation_rad"] <= tolerance + 1e-12
    log = nominal_run["log"]
    log_violation = np.asarray(log["max_joint_limit_violation_rad"], dtype=float)
    assert np.all(np.isfinite(log_violation))
    assert float(np.max(log_violation)) <= tolerance + 1e-12
    row = next(
        row
        for row in nominal_run["criteria"]
        if row["name"] == "max_joint_limit_violation_rad"
    )
    assert row["passed"] is True
    assert row["measured"] is not None and row["measured"] <= tolerance + 1e-12


def test_controller_drives_a_joint_beyond_a_limit_back_toward_the_target(cfg, standing_model):
    controller = standing.StandingController(cfg, standing_model)
    dt = float(cfg["simulation_defaults"]["timestep_s"])

    for name, offset in (("right_knee_pitch", 0.01), ("right_ankle_pitch", -0.01)):
        index = _joint_index(controller, name)
        limit_value = (
            controller.limit_hi[index] + offset
            if offset > 0
            else controller.limit_lo[index] + offset
        )
        data = _fresh_data(standing_model)
        data.qpos[controller.qpos_adr[index]] = limit_value
        data.qvel[controller.dof_adr[index]] = 0.0
        controller.reset(data.qpos)
        info = controller.compute(data, dt)
        torque = float(info["tau"][index])
        error_sign = 1.0 if limit_value > controller.target_rad[index] else -1.0
        assert torque * error_sign < 0.0, (
            f"{name}: torque {torque} drives further out of the limit instead of back"
        )
        assert abs(torque) <= controller.torque_max[index] + 1e-12
        assert float(data.ctrl[controller.act_ids[index]]) == pytest.approx(torque)


# 4. Actuator saturation and velocity limit


def test_controller_clips_commanded_torque_to_configured_torque_limits(cfg, standing_model):
    controller = standing.StandingController(cfg, standing_model)
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    index = _joint_index(controller, "right_hip_pitch")
    data = _fresh_data(standing_model)
    data.qpos[controller.qpos_adr[index]] = controller.limit_lo[index] - 0.5
    data.qvel[controller.dof_adr[index]] = 0.0
    controller.reset()
    info = controller.compute(data, dt)
    assert info["tau_unclipped"][index] > controller.torque_max[index]
    assert bool(info["saturated"][index]) is True
    assert info["tau"][index] == pytest.approx(controller.torque_max[index], abs=1e-12)
    ctrl = np.asarray(data.ctrl, dtype=float)[controller.act_ids]
    assert np.all(np.abs(ctrl) <= controller.torque_max + 1e-12)
    assert np.all(np.abs(info["tau"]) <= controller.torque_max + 1e-12)
    # Saturated joints report utilisation of exactly 1.0, never above.
    assert float(np.max(np.abs(ctrl) / controller.torque_max)) <= 1.0 + 1e-12


def test_controller_removes_torque_pushing_a_joint_at_its_velocity_limit(cfg, standing_model):
    controller = standing.StandingController(cfg, standing_model)
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    index = _joint_index(controller, "right_ankle_pitch")

    data = _fresh_data(standing_model)
    data.qpos[controller.qpos_adr[index]] = controller.limit_lo[index]
    data.qvel[controller.dof_adr[index]] = 0.0
    controller.reset()
    info_still = controller.compute(data, dt)
    assert not bool(info_still["velocity_limited"][index])
    assert info_still["tau_unclipped"][index] > controller.torque_max[index], (
        "test setup must produce a torque that would push further in the positive direction"
    )

    # Same state but already moving at the configured velocity limit in the torque direction.
    data.qvel[controller.dof_adr[index]] = controller.velocity_max[index]
    controller.reset()
    info_fast = controller.compute(data, dt)
    assert bool(info_fast["velocity_limited"][index]) is True
    assert info_fast["tau"][index] == pytest.approx(0.0, abs=0.0)
    assert float(data.ctrl[controller.act_ids[index]]) == pytest.approx(0.0, abs=0.0)

    # Moving at the same speed opposite to the torque is allowed (torque opposes motion).
    data.qvel[controller.dof_adr[index]] = -controller.velocity_max[index]
    controller.reset()
    info_brake = controller.compute(data, dt)
    assert not bool(info_brake["velocity_limited"][index])
    assert info_brake["tau"][index] > 0.0
    assert abs(info_brake["tau"][index]) <= controller.torque_max[index] + 1e-12


def test_standing_run_enforces_torque_and_velocity_limits(cfg, nominal_run):
    criteria = standing.STANDING_CRITERIA
    torque_tol = float(criteria["torque_limit_tolerance_nm"])
    speed_tol = float(criteria["hinge_speed_limit_tolerance_rad_s"])
    metrics = nominal_run["metrics"]
    log = nominal_run["log"]

    max_torque = max(float(joint["torque_max_nm"]) for joint in cfg["joints"])
    commanded = np.asarray(log["max_commanded_torque_nm"], dtype=float)
    applied = np.asarray(log["max_applied_torque_nm"], dtype=float)
    assert np.all(np.isfinite(commanded)) and np.all(np.isfinite(applied))
    assert float(np.max(commanded)) <= max_torque + torque_tol
    assert float(np.max(applied)) <= max_torque + torque_tol
    assert metrics["max_command_excess_nm"] is not None
    assert metrics["max_command_excess_nm"] <= torque_tol
    assert metrics["max_applied_excess_nm"] is not None
    assert metrics["max_applied_excess_nm"] <= torque_tol

    utilisation = np.asarray(log["max_utilisation"], dtype=float)
    assert np.all(np.isfinite(utilisation))
    assert float(np.max(utilisation)) <= 1.0 + 1e-12
    assert metrics["max_utilisation_window"] is not None
    assert metrics["max_utilisation_window"] <= float(criteria["max_utilisation"]) + 1e-12

    max_velocity = max(float(joint["velocity_max_rad_s"]) for joint in cfg["joints"])
    speeds = np.asarray(log["max_hinge_speed_rad_s"], dtype=float)
    assert np.all(np.isfinite(speeds))
    assert float(np.max(speeds)) <= max_velocity + speed_tol
    assert metrics["max_hinge_speed_excess_over_velocity_max_rad_s"] is not None
    assert metrics["max_hinge_speed_excess_over_velocity_max_rad_s"] <= speed_tol
    assert metrics["max_hinge_speed_window_rad_s"] is not None
    assert metrics["max_hinge_speed_window_rad_s"] <= float(
        criteria["max_hinge_speed_rad_s"]
    ) + 1e-12


# 5. Controller execution, result structure and metrics


def test_run_standing_returns_complete_passing_result_for_nominal_gains(cfg, nominal_run):
    result = nominal_run
    for key in (
        "simulation_ok",
        "state_finite",
        "passed",
        "failure_reasons",
        "metrics",
        "criteria",
        "controller",
        "log",
        "wall_time_s",
    ):
        assert key in result, f"run_standing result missing key {key!r}"
    assert result["passed"] is True, f"nominal standing run failed: {result['failure_reasons']}"
    assert result["simulation_ok"] is True
    assert result["state_finite"] is True
    assert result["failure_reasons"] == []
    assert result["controller"] == {"kp_scale": 1.0, "kv_scale": 1.0}
    assert math.isfinite(result["wall_time_s"]) and result["wall_time_s"] > 0.0

    metrics = result["metrics"]
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    planned_steps = round(float(standing.STANDING_CRITERIA["duration_s"]) / dt)
    assert planned_steps == 5000
    assert metrics["steps_planned"] == planned_steps
    assert metrics["steps_completed"] == planned_steps
    assert metrics["duration_s"] == pytest.approx(10.0, abs=1e-12)
    assert metrics["timestep_s"] == pytest.approx(dt, abs=1e-12)
    assert metrics["nominal_pelvis_height_m"] == pytest.approx(0.900, abs=1e-9)
    window_lo, window_hi = standing.EVALUATION_WINDOW_S
    expected_window_samples = round((window_hi - window_lo) / dt) + 1
    assert metrics["window_sample_count"] == expected_window_samples
    assert metrics["state_finite"] is True
    assert metrics["failure_reasons"] == []

    required_numeric_metrics = (
        "pelvis_z_mean_m",
        "pelvis_z_mean_deviation_m",
        "pelvis_z_max_deviation_m",
        "pelvis_vertical_drift_m",
        "pelvis_horizontal_drift_m",
        "pelvis_max_tilt_deg",
        "torso_max_tilt_deg",
        "both_feet_contact_fraction",
        "max_utilisation_window",
        "max_hinge_speed_window_rad_s",
        "max_joint_limit_violation_rad",
        "right_foot_slip_m",
        "left_foot_slip_m",
        "max_command_excess_nm",
        "max_applied_excess_nm",
        "max_commanded_applied_torque_diff_nm",
        "max_command_utilisation_overall",
        "max_applied_utilisation_overall",
        "max_hinge_speed_excess_over_velocity_max_rad_s",
    )
    for key in required_numeric_metrics:
        assert key in metrics, f"metrics missing {key!r}"
        assert metrics[key] is not None, f"{key!r} is None in a passing run"
        assert math.isfinite(float(metrics[key])), f"{key!r} is not finite: {metrics[key]}"


def test_standing_criteria_thresholds_are_the_preregistered_values():
    assert set(standing.STANDING_CRITERIA) == set(PREREGISTERED_CRITERIA)
    for key, expected in PREREGISTERED_CRITERIA.items():
        actual = standing.STANDING_CRITERIA[key]
        if isinstance(expected, tuple):
            assert tuple(actual) == pytest.approx(expected, abs=0.0), key
        else:
            assert isinstance(actual, (int, float)) and not isinstance(actual, bool), key
            assert float(actual) == pytest.approx(float(expected), abs=0.0), key
    assert float(standing.STANDING_CRITERIA["repeatability_tolerance"]) == 1e-9
    assert int(standing.STANDING_CRITERIA["repeats"]) == 5
    assert tuple(standing.STANDING_CRITERIA["window_s"]) == (2.0, 10.0)


def test_standing_criteria_table_is_complete_and_all_pass(nominal_run):
    rows = nominal_run["criteria"]
    assert isinstance(rows, list) and rows
    names = [row["name"] for row in rows]
    assert len(names) == len(set(names)), "duplicate criteria rows"
    assert set(names) == EXPECTED_CRITERIA, (
        f"criteria table incomplete: missing={sorted(EXPECTED_CRITERIA - set(names))} "
        f"unexpected={sorted(set(names) - EXPECTED_CRITERIA)}"
    )
    for row in rows:
        assert set(row) >= {"name", "measured", "threshold", "passed"}, row
        assert isinstance(row["threshold"], str) and row["threshold"].strip(), row["name"]
        assert row["measured"] is not None, f"{row['name']} has no measured value"
        assert row["passed"] is True, (
            f"criterion {row['name']} failed: measured={row['measured']} "
            f"threshold={row['threshold']}"
        )
    # Criteria must be the fixed pre-registered table, not a subset or altered threshold.
    assert float(standing.STANDING_CRITERIA["repeatability_tolerance"]) == 1e-9
    assert int(standing.STANDING_CRITERIA["repeats"]) == 5
    assert tuple(standing.STANDING_CRITERIA["window_s"]) == (2.0, 10.0)


def test_standing_run_log_columns_lengths_and_timing_are_consistent(cfg, nominal_run):
    log = nominal_run["log"]
    metrics = nominal_run["metrics"]
    assert log is not None
    assert set(log) == set(standing.LOG_COLUMNS)
    steps = metrics["steps_completed"]
    assert steps == 5000
    for column in standing.LOG_COLUMNS:
        assert len(log[column]) == steps, (
            f"log column {column!r} has {len(log[column])} samples, expected {steps}"
        )

    t = np.asarray(log["t_s"], dtype=float)
    dt = float(metrics["timestep_s"])
    assert t[0] == pytest.approx(dt, abs=1e-12)
    assert t[-1] == pytest.approx(dt * steps, abs=1e-9)
    assert np.allclose(np.diff(t), dt, atol=1e-9)

    for column in standing.LOG_COLUMNS:
        if column in BOOL_LOG_COLUMNS:
            assert all(isinstance(value, bool) for value in log[column]), column
        else:
            values = np.asarray(log[column], dtype=float)
            assert np.all(np.isfinite(values)), f"non-finite samples in {column!r}"

    # Log-derived maxima must agree with the reported metrics.
    assert float(np.max(log["max_joint_limit_violation_rad"])) == pytest.approx(
        metrics["max_joint_limit_violation_rad"], abs=1e-15
    )
    assert float(np.max(log["max_hinge_speed_rad_s"])) >= float(
        metrics["max_hinge_speed_window_rad_s"]
    ) - 1e-15


# 6. Repeated standing


def test_repeated_standing_passes_all_runs_and_repeatability(repeated_run):
    result = repeated_run
    assert result["repeats"] == 2
    assert result["passed"] is True, (
        f"repeated standing failed: {result['repeatability']}"
    )
    assert len(result["runs"]) == 2
    for run in result["runs"]:
        assert run["passed"] is True, (
            f"run {run['run']} failed: {run['failure_reasons']}"
        )
        assert run["simulation_ok"] is True and run["state_finite"] is True
        assert run["failure_reasons"] == []
        names = [row["name"] for row in run["criteria"]]
        assert set(names) == EXPECTED_CRITERIA
        assert all(row["passed"] for row in run["criteria"])

    repeat = result["repeatability"]
    tolerance = float(standing.STANDING_CRITERIA["repeatability_tolerance"])
    assert repeat["repeats"] == 2
    assert repeat["passed"] is True
    assert repeat["all_runs_passed"] is True
    assert repeat["metrics_identical"] is True
    assert repeat["tolerance"] == pytest.approx(tolerance, abs=0.0)
    assert repeat["max_metric_diff"] is not None
    assert repeat["max_metric_diff"] <= tolerance
    assert repeat["differences"] == []
    assert repeat["scalar_metrics_compared"] > 0

    # Directly verify every shared scalar metric is identical within 1e-9.
    first = result["runs"][0]["metrics"]
    for run in result["runs"][1:]:
        for key, value in first.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            assert key in run["metrics"], f"metric {key!r} missing in repeat run"
            other = run["metrics"][key]
            assert isinstance(other, (int, float)) and not isinstance(other, bool), key
            assert abs(float(other) - float(value)) <= tolerance, (
                f"metric {key!r} differs across repeats by "
                f"{abs(float(other) - float(value))}"
            )

    nominal_log = result["nominal_log"]
    assert nominal_log is not None
    assert set(nominal_log) == set(standing.LOG_COLUMNS)
    assert len(nominal_log["t_s"]) == 5000


# 7. Failure handling


def test_zero_gain_standing_run_reports_explicit_failure_without_raising(zero_gain_run):
    result = zero_gain_run
    for key in (
        "simulation_ok",
        "state_finite",
        "passed",
        "failure_reasons",
        "metrics",
        "criteria",
        "controller",
        "log",
        "wall_time_s",
    ):
        assert key in result, f"failed run result missing key {key!r}"
    assert result["passed"] is False, "zero-gain controller must not be reported as passed"
    assert isinstance(result["failure_reasons"], list)
    assert result["failure_reasons"], "failed result must carry explicit failure reasons"
    for reason in result["failure_reasons"]:
        assert isinstance(reason, str) and reason.strip(), reason
    assert result["controller"] == {"kp_scale": 0.0, "kv_scale": 0.0}
    assert isinstance(result["state_finite"], bool)
    assert result["metrics"]["state_finite"] is result["state_finite"]
    assert result["metrics"]["failure_reasons"] == result["failure_reasons"]

    # Criteria table is complete and honestly reflects at least one failure.
    rows = result["criteria"]
    names = [row["name"] for row in rows]
    assert set(names) == EXPECTED_CRITERIA and len(names) == len(EXPECTED_CRITERIA)
    finite_row = next(row for row in rows if row["name"] == "finite_simulation_state")
    assert bool(finite_row["passed"]) is bool(result["state_finite"])
    assert any(row["passed"] is False for row in rows), (
        "degraded run evaluated every criterion as passed"
    )

    log = result["log"]
    assert log is not None
    assert set(log) == set(standing.LOG_COLUMNS)
    completed = int(result["metrics"]["steps_completed"])
    planned = int(result["metrics"]["steps_planned"])
    assert 0 <= completed <= planned
    lengths = {len(log[column]) for column in standing.LOG_COLUMNS}
    assert len(lengths) == 1, f"log columns have mismatched lengths: {lengths}"
    length = lengths.pop()
    assert 0 <= length <= completed, (length, completed)
    if result["state_finite"]:
        assert length == completed

    if not result["state_finite"]:
        assert any(
            "non-finite" in reason or "Error" in reason or "stopped" in reason
            for reason in result["failure_reasons"]
        ), f"non-finite state lacks explanatory failure reason: {result['failure_reasons']}"

    assert math.isfinite(result["wall_time_s"]) and result["wall_time_s"] > 0.0


# 8. Evidence freshness


def test_mission_002_evidence_json_is_present_fresh_and_passing():
    assert EVIDENCE_JSON.exists(), f"missing evidence file: {EVIDENCE_JSON}"
    assert EVIDENCE_JSON.stat().st_size > 0
    try:
        payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        pytest.fail(f"{EVIDENCE_JSON} is not valid JSON: {exc}")

    required = (
        "generated_by",
        "config_sha256",
        "simulation",
        "criteria_definitions",
        "criteria",
        "runs",
        "repeatability",
        "overall_passed",
        "failure_reasons",
        "evidence_files",
        "non_claims",
    )
    missing = [key for key in required if key not in payload]
    assert not missing, (
        f"mission_002_standing.json missing required keys: {missing}; "
        "regenerate with scripts/run_mission002_standing.py"
    )
    assert payload["overall_passed"] is True, (
        f"evidence reports a failed standing result: {payload['failure_reasons']}"
    )
    assert payload["failure_reasons"] == []
    assert payload["config_sha256"] == atlas_core.config_sha256(), (
        "stale evidence: config_sha256 differs from current config; "
        "regenerate with scripts/run_mission002_standing.py"
    )
    assert json.loads(json.dumps(standing.STANDING_CRITERIA)) == payload[
        "criteria_definitions"
    ], "evidence criteria definitions do not match STANDING_CRITERIA"
    assert "not physical validation" in str(payload["non_claims"]).lower()

    simulation = payload["simulation"]
    for key in ("duration_s", "timestep_s", "planned_steps", "evaluation_window_s"):
        assert key in simulation, f"simulation block missing {key!r}"
    assert simulation["duration_s"] == pytest.approx(
        float(standing.STANDING_CRITERIA["duration_s"]), abs=1e-12
    )
    assert simulation["planned_steps"] == 5000
    assert list(simulation["evaluation_window_s"]) == list(standing.EVALUATION_WINDOW_S)

    criteria_names = [row["name"] for row in payload["criteria"]]
    assert set(criteria_names) == EXPECTED_CRITERIA
    assert all(row["passed"] is True for row in payload["criteria"]), (
        "evidence nominal criteria include a failed row"
    )

    runs = payload["runs"]
    expected_repeats = int(standing.STANDING_CRITERIA["repeats"])
    assert expected_repeats == 5
    assert len(runs) == expected_repeats, (
        f"evidence has {len(runs)} runs, expected {expected_repeats}"
    )
    required_metrics = (
        "steps_planned",
        "steps_completed",
        "duration_s",
        "timestep_s",
        "pelvis_z_mean_m",
        "max_joint_limit_violation_rad",
        "both_feet_contact_fraction",
        "max_utilisation_window",
        "max_hinge_speed_window_rad_s",
    )
    for run in runs:
        assert run.get("passed") is True, f"evidence run {run.get('run')} failed"
        assert run.get("state_finite") is True, f"evidence run {run.get('run')} non-finite"
        assert run.get("failure_reasons") == []
        assert {row["name"] for row in run["criteria"]} == EXPECTED_CRITERIA
        assert all(row["passed"] is True for row in run["criteria"])
        metrics = run["metrics"]
        for key in required_metrics:
            assert key in metrics, f"run {run.get('run')} metrics missing {key!r}"
            value = metrics[key]
            assert isinstance(value, (int, float)) and not isinstance(value, bool), key
            assert math.isfinite(float(value)), (run.get("run"), key, value)
        assert metrics["steps_completed"] == metrics["steps_planned"] == 5000

    repeat = payload["repeatability"]
    assert repeat.get("passed") is True
    assert repeat.get("all_runs_passed") is True
    assert repeat.get("metrics_identical") is True
    assert repeat.get("repeats") == expected_repeats
    assert repeat.get("tolerance") == pytest.approx(
        float(standing.STANDING_CRITERIA["repeatability_tolerance"]), abs=0.0
    )


def test_mission_002_evidence_files_exist_and_are_consistent():
    sizes = {}
    for path in (EVIDENCE_JSON, EVIDENCE_MD, EVIDENCE_CSV, EVIDENCE_PNG):
        assert path.exists(), f"missing evidence file: {path}"
        size = path.stat().st_size
        assert size > 0, f"evidence file is empty: {path}"
        sizes[path.name] = size

    markdown = EVIDENCE_MD.read_text(encoding="utf-8")
    assert markdown.strip(), "evidence markdown is empty"
    assert "not physical validation" in markdown.lower()
    assert "PASS" in markdown, "evidence markdown does not report a passing result"

    with open(EVIDENCE_CSV, "r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        row_count = sum(1 for _ in reader)
    assert header == list(standing.LOG_COLUMNS), (
        f"evidence CSV header mismatch: {header}"
    )
    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    planned = int(payload["simulation"]["planned_steps"])
    assert row_count == planned, (
        f"evidence CSV has {row_count} data rows, expected {planned}"
    )

    with open(EVIDENCE_PNG, "rb") as handle:
        signature = handle.read(8)
    assert signature == b"\x89PNG\r\n\x1a\n", "evidence PNG is not a valid PNG file"
