"""K1-M10-A: MuJoCo training-interface wrapper validation tests.

Validates simulation/training/mujoco_env.py against
docs/K1/ai_training_interface_spec.md: reset()/step() contract, observation
and action spaces (section 2), safety clipping (section 6), reward and
termination/truncation (section 4), reproducibility metadata (section 3.3).

These tests verify the interface contract only. They do NOT establish standing,
locomotion, grasping, or physical validation, and they do not modify any
canonical file (config, MJCF, URDF, CAD spec).

Simulation is not physical validation (simulation/README.md).
"""

from __future__ import annotations

import hashlib

import atlas_core
import mujoco
import numpy as np
import pytest

from simulation.training.mujoco_env import (
    NUMERIC_OBS_SIZE,
    OBS_IMU_ACCELEROMETER,
    OBS_IMU_GYRO,
    OBS_JOINT_POSITION,
    OBS_JOINT_VELOCITY,
    OBS_LEFT_FOOT_CONTACT,
    OBS_PELVIS_ANGULAR_VELOCITY,
    OBS_PELVIS_LINEAR_VELOCITY,
    OBS_PELVIS_ORIENTATION,
    OBS_PELVIS_POSITION,
    OBS_RIGHT_FOOT_CONTACT,
    OBS_TORSO_TILT,
    MuJoCoTrainingEnv,
)

CONFIG = atlas_core.REPO_ROOT / "requirements" / "atlas01_config.json"
MJCF = atlas_core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"

ZERO_ACTION = np.zeros(25, dtype=float)


def _config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


@pytest.fixture
def env():
    return MuJoCoTrainingEnv()


@pytest.fixture
def cfg():
    return atlas_core.load_config()


# ------------------------------------------------------------------ model


def test_model_loads_canonical_mjcf_without_modification(env):
    """The wrapper loads the canonical MJCF read-only; 25 joints + 25 actuators."""
    model = env.model
    assert int(model.nu) == 25, f"expected 25 actuators, found {int(model.nu)}"
    assert int(model.njnt) == 26  # 1 root free joint + 25 hinges
    assert int(model.nq) == 32  # root (7) + 25 hinges
    assert int(model.nv) == 31  # root (6) + 25 hinges
    assert float(model.opt.timestep) == pytest.approx(0.002)
    assert float(abs(model.opt.gravity[2])) == pytest.approx(9.81)
    assert (
        mujoco.mjtIntegrator(int(model.opt.integrator))
        .name.lower()
        .removeprefix("mjint_")
        == "implicitfast"
    )
    # Config and MJCF are untouched by construction / reset / step.
    before = _config_hash()
    env.reset()
    env.step(ZERO_ACTION)
    assert _config_hash() == before
    assert atlas_core.config_sha256() == _config_hash()


def test_model_floor_friction_matches_config(env, cfg):
    assert env.repro_info["floor_friction"] == [
        float(v) for v in cfg["simulation_defaults"]["floor_friction"]
    ]


def test_actuator_ctrlrange_matches_torque_max(env, cfg):
    model = env.model
    for index, joint in enumerate(cfg["joints"]):
        actuator_name = f"{joint['name']}_actuator"
        aid = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name))
        lo, hi = model.actuator_ctrlrange[aid]
        torque = float(joint["torque_max_nm"])
        assert lo == pytest.approx(-torque)
        assert hi == pytest.approx(torque)


# ------------------------------------------------------------------ spaces


def test_action_space_shape_and_limits(env, cfg):
    space = env.action_space()
    assert space["shape"] == (25,)
    assert space["dtype"] == "float64"
    assert space["units"] == "N*m"
    expected_low = [-float(j["torque_max_nm"]) for j in cfg["joints"]]
    expected_high = [float(j["torque_max_nm"]) for j in cfg["joints"]]
    assert space["low"] == pytest.approx(expected_low)
    assert space["high"] == pytest.approx(expected_high)
    assert env.joint_names == [j["name"] for j in cfg["joints"]]


def test_observation_space_shapes(env):
    space = env.observation_space()
    assert space["numeric_vector_size"] == NUMERIC_OBS_SIZE == 69
    expected = {
        OBS_JOINT_POSITION: (25,),
        OBS_JOINT_VELOCITY: (25,),
        OBS_PELVIS_POSITION: (3,),
        OBS_PELVIS_ORIENTATION: (4,),
        OBS_PELVIS_LINEAR_VELOCITY: (3,),
        OBS_PELVIS_ANGULAR_VELOCITY: (3,),
        OBS_IMU_ACCELEROMETER: (3,),
        OBS_IMU_GYRO: (3,),
        OBS_TORSO_TILT: (),
        OBS_LEFT_FOOT_CONTACT: (),
        OBS_RIGHT_FOOT_CONTACT: (),
    }
    assert space["fields"] == expected
    assert set(space["numeric_fields"]) == {
        OBS_JOINT_POSITION,
        OBS_JOINT_VELOCITY,
        OBS_PELVIS_POSITION,
        OBS_PELVIS_ORIENTATION,
        OBS_PELVIS_LINEAR_VELOCITY,
        OBS_PELVIS_ANGULAR_VELOCITY,
        OBS_IMU_ACCELEROMETER,
        OBS_IMU_GYRO,
    }


# ------------------------------------------------------------------ reset


def test_reset_returns_zero_configuration(env):
    obs, _info = env.reset()
    # All hinged joints at 0 rad.
    assert np.allclose(obs[OBS_JOINT_POSITION], 0.0, atol=1e-12)
    assert np.allclose(obs[OBS_JOINT_VELOCITY], 0.0, atol=1e-12)
    # Pelvis at zero pose: [0, 0, ~0.9], unit quaternion (w,x,y,z) = (1,0,0,0).
    assert np.allclose(obs[OBS_PELVIS_POSITION][0:2], 0.0, atol=1e-12)
    assert obs[OBS_PELVIS_POSITION][2] == pytest.approx(0.9, abs=1e-6)
    assert np.allclose(obs[OBS_PELVIS_ORIENTATION], [1.0, 0.0, 0.0, 0.0], atol=1e-12)
    assert np.allclose(obs[OBS_PELVIS_LINEAR_VELOCITY], 0.0, atol=1e-12)
    assert np.allclose(obs[OBS_PELVIS_ANGULAR_VELOCITY], 0.0, atol=1e-12)
    # Pelvis orientation is a unit quaternion.
    assert abs(np.linalg.norm(obs[OBS_PELVIS_ORIENTATION]) - 1.0) < 1e-9
    # No contact / no tilt at the zero pose.
    assert obs[OBS_TORSO_TILT] == pytest.approx(0.0, abs=1e-6)
    assert obs[OBS_LEFT_FOOT_CONTACT] is False
    assert obs[OBS_RIGHT_FOOT_CONTACT] is False


def test_reset_reproducible_initial_state(env):
    obs_a, _ = env.reset(options={"seed": 7})
    env.step(ZERO_ACTION)
    obs_b, _ = env.reset(options={"seed": 7})
    for key in obs_a:
        assert np.array_equal(obs_a[key], obs_b[key]), f"field {key} not reproducible"


def test_reset_records_reproducibility_metadata(env):
    _obs, info = env.reset(options={"seed": 42, "scenario_id": "F1"})
    assert info["config_sha256"] == _config_hash()
    assert len(info["config_sha256"]) == 64
    assert all(c in "0123456789abcdef" for c in info["config_sha256"])
    assert info["mujoco_version"] == mujoco.__version__
    assert info["timestep_s"] == pytest.approx(0.002)
    assert info["gravity_m_s2"] == pytest.approx(9.81)
    assert info["integrator"] == "implicitfast"
    assert info["seed"] == 42
    assert info["scenario_id"] == "F1"
    assert info["simulation_only"] is True
    assert info["reset"] is True
    assert "zero configuration" in info["reset_semantics"].lower()


def test_reset_defaults_to_zero_seed_and_no_scenario(env):
    _, info = env.reset()
    assert info["seed"] is None  # no caller-provided seed
    assert info["scenario_id"] is None


def test_reset_accepts_initial_pose(env, cfg):
    hip_index = [j["name"] for j in cfg["joints"]].index("right_hip_pitch")
    pose = np.zeros(25, dtype=float)
    pose[hip_index] = 0.3
    obs, info = env.reset(options={"initial_pose": pose})
    assert obs[OBS_JOINT_POSITION][hip_index] == pytest.approx(0.3)
    assert info["initial_pose"] is True


def test_reset_rejects_out_of_range_initial_pose(env):
    pose = np.zeros(25, dtype=float)
    pose[0] = 999.0
    with pytest.raises(ValueError, match="outside joint position limits"):
        env.reset(options={"initial_pose": pose})


# ------------------------------------------------------------------ step


def test_step_zero_action_returns_valid_transition(env):
    env.reset()
    obs, reward, terminated, truncated, info = env.step(ZERO_ACTION)
    assert isinstance(obs, dict)
    assert isinstance(reward, float)
    assert terminated is False
    assert truncated is False
    assert isinstance(info, dict)
    assert info["step"] == 1
    assert info["time_s"] == pytest.approx(0.002)
    assert info["terminated"] is False
    assert info["truncated"] is False
    assert "reward" in info


def test_step_advances_simulation_time(env):
    env.reset()
    env.step(ZERO_ACTION)
    assert env.data.time == pytest.approx(0.002)
    env.step(ZERO_ACTION)
    assert env.data.time == pytest.approx(0.004)


def test_step_observation_shapes_and_dtypes(env):
    env.reset()
    obs, _, _, _, _ = env.step(ZERO_ACTION)
    assert obs[OBS_JOINT_POSITION].shape == (25,)
    assert obs[OBS_JOINT_VELOCITY].shape == (25,)
    assert obs[OBS_PELVIS_POSITION].shape == (3,)
    assert obs[OBS_PELVIS_ORIENTATION].shape == (4,)
    assert obs[OBS_PELVIS_LINEAR_VELOCITY].shape == (3,)
    assert obs[OBS_PELVIS_ANGULAR_VELOCITY].shape == (3,)
    assert obs[OBS_IMU_ACCELEROMETER].shape == (3,)
    assert obs[OBS_IMU_GYRO].shape == (3,)
    assert np.isscalar(obs[OBS_TORSO_TILT])
    assert isinstance(obs[OBS_LEFT_FOOT_CONTACT], (bool, np.bool_))
    assert isinstance(obs[OBS_RIGHT_FOOT_CONTACT], (bool, np.bool_))


def test_step_returns_finite_state(env):
    env.reset()
    obs, _, terminated, truncated, _ = env.step(ZERO_ACTION)
    assert not terminated
    assert not truncated
    for key in (
        OBS_JOINT_POSITION,
        OBS_JOINT_VELOCITY,
        OBS_PELVIS_POSITION,
        OBS_PELVIS_ORIENTATION,
        OBS_PELVIS_LINEAR_VELOCITY,
        OBS_PELVIS_ANGULAR_VELOCITY,
        OBS_IMU_ACCELEROMETER,
        OBS_IMU_GYRO,
    ):
        assert np.all(np.isfinite(obs[key])), f"{key} non-finite"
    assert np.isfinite(obs[OBS_TORSO_TILT])


# ------------------------------------------------------------------ action validation


def test_step_rejects_wrong_shape_action(env):
    env.reset()
    with pytest.raises(ValueError, match="1-D array of 25"):
        env.step(np.zeros(24))
    with pytest.raises(ValueError, match="1-D array of 25"):
        env.step(np.zeros((5, 5)))


def test_step_rejects_non_finite_action(env):
    env.reset()
    bad = np.zeros(25, dtype=float)
    bad[3] = np.nan
    with pytest.raises(ValueError, match="non-finite"):
        env.step(bad)
    bad = np.zeros(25, dtype=float)
    bad[3] = np.inf
    with pytest.raises(ValueError, match="non-finite"):
        env.step(bad)


def test_step_rejects_out_of_range_action(env):
    env.reset()
    bad = np.zeros(25, dtype=float)
    # neck torque_max_nm == 5.0; command 6.0 is out of range.
    neck_index = [j["name"] for j in atlas_core.load_config()["joints"]].index(
        "neck_yaw"
    )
    bad[neck_index] = 6.0
    with pytest.raises(ValueError, match="exceeds torque_max_nm"):
        env.step(bad)
    # At the exact limit is allowed.
    at_limit = np.zeros(25, dtype=float)
    at_limit[neck_index] = 5.0
    _obs, _reward, terminated, truncated, _ = env.step(at_limit)
    assert not terminated and not truncated


# ------------------------------------------------------------------ termination / truncation


def test_step_not_terminated_at_zero_pose(env):
    env.reset()
    _, _, terminated, truncated, _ = env.step(ZERO_ACTION)
    assert terminated is False
    assert truncated is False


def test_termination_on_fall(env):
    """A pelvis below the fall threshold terminates the episode."""
    env = MuJoCoTrainingEnv(fall_threshold_m=0.95)
    env.reset()
    # Zero pose pelvis z ~0.9 m < 0.95 m threshold -> fall after one step.
    _, _, terminated, truncated, _ = env.step(ZERO_ACTION)
    assert terminated is True
    assert truncated is False


def test_termination_on_joint_limit_violation(env):
    """A joint driven past its configured limit terminates the episode."""
    env.reset()
    cfg = atlas_core.load_config()
    hip_index = [j["name"] for j in cfg["joints"]].index("right_hip_pitch")
    limit_hi = float(cfg["joints"][hip_index]["limit_rad"][1])
    env.data.qpos[env.joint_qpos_adr[hip_index]] = limit_hi + 0.5
    _, _, terminated, truncated, _ = env.step(ZERO_ACTION)
    assert terminated is True
    assert truncated is False


def test_truncation_at_max_episode_steps(env):
    env = MuJoCoTrainingEnv(max_episode_steps=1)
    env.reset()
    _, _, terminated, truncated, _ = env.step(ZERO_ACTION)
    assert terminated is False
    assert truncated is True
    assert env.step_count == 1


def test_info_carries_per_step_metrics(env):
    env.reset()
    _, _, _, _, info = env.step(ZERO_ACTION)
    for key in (
        "pelvis_z_m",
        "torso_tilt_rad",
        "left_foot_contact",
        "right_foot_contact",
        "both_feet_contact",
        "non_foot_floor_contact",
        "max_utilisation",
        "max_commanded_torque_nm",
        "max_applied_torque_nm",
        "max_joint_limit_violation_rad",
        "max_hinge_speed_rad_s",
        "max_command_excess_nm",
        "max_applied_excess_nm",
        "timestep_s",
        "time_s",
    ):
        assert key in info, f"missing info metric {key}"
    assert info["max_command_excess_nm"] == 0.0  # validated actions never exceed limits


# ------------------------------------------------------------------ integrity


def test_config_hash_stable_across_operations(env):
    before = _config_hash()
    env.reset(options={"seed": 3})
    for _ in range(10):
        env.step(ZERO_ACTION)
    assert _config_hash() == before


def test_repro_metadata_matches_mjcf_banner(env):
    assert env.repro_info["timestep_s"] == pytest.approx(float(env.model.opt.timestep))
    assert env.repro_info["config_sha256"] == _config_hash()
