"""Mission 004 Task 6: configurable actuator imperfection models.

Tests that +/-10% (or sweep) actuator variation on torque_max_nm,
velocity_max_rad_s, kp/kv gains, damping and armature is applied to the
in-memory MJCF model and to control commands, that torque and speed limits
remain enforced under variation, that actuator values are classified
provisional with a replacement trigger, that application is deterministic,
that the canonical config file is never modified, and that unknown joints are
rejected with a clear error.

The generated MJCF file on disk is never edited; variation is applied to the
loaded model object in memory only.
"""

from __future__ import annotations

import hashlib

import atlas_core
import mujoco
import numpy as np
import pytest

from simulation.actuators import actuator_models
from simulation.actuators.actuator_models import ACTUATION_VARIATION_PARAMETERS

MJCF = atlas_core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"
CONFIG = atlas_core.REPO_ROOT / "requirements" / "atlas01_config.json"


@pytest.fixture
def fresh_model():
    """A freshly loaded MJCF model (tests mutate the model in place)."""
    return mujoco.MjModel.from_xml_path(str(MJCF))


@pytest.fixture
def cfg():
    return atlas_core.load_config()


def _joint_index(cfg, name):
    return [joint["name"] for joint in cfg["joints"]].index(name)


def _config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def _spec(factors_by_joint):
    """Build a variation spec mapping joint -> {parameter: factor}."""
    return {name: dict(factors) for name, factors in factors_by_joint.items()}


# ---------------------------------------------------------------- variation


def test_all_six_variation_parameters_are_defined():
    assert ACTUATION_VARIATION_PARAMETERS == (
        "torque_max_nm",
        "velocity_max_rad_s",
        "kp_nm_per_rad",
        "kv_nms_per_rad",
        "damping_nms_per_rad",
        "armature_kg_m2",
    )


def test_variation_applied_to_all_six_parameters_per_joint(fresh_model, cfg):
    spec = _spec(
        {
            "right_hip_pitch": {
                "torque_max_nm": 0.9,
                "velocity_max_rad_s": 1.1,
                "kp_nm_per_rad": 0.9,
                "kv_nms_per_rad": 1.1,
                "damping_nms_per_rad": 1.1,
                "armature_kg_m2": 0.9,
            }
        }
    )
    model, report = actuator_models.apply_actuator_variation_to_model(fresh_model, spec)

    cfg["joints"][_joint_index(cfg, "right_hip_pitch")]
    actuator_name = "right_hip_pitch_actuator"
    actuator_id = int(
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name)
    )
    dof_id = int(
        model.jnt_dofadr[
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "right_hip_pitch")
        ]
    )

    # Torque limits stored on the model actuator are varied in memory.
    assert model.actuator_ctrlrange[actuator_id, 0] == pytest.approx(-150.0 * 0.9)
    assert model.actuator_ctrlrange[actuator_id, 1] == pytest.approx(150.0 * 0.9)
    assert model.actuator_forcerange[actuator_id, 1] == pytest.approx(150.0 * 0.9)
    # Damping and armature stored on the model dof are varied in memory.
    assert model.dof_damping[dof_id] == pytest.approx(2.0 * 1.1)
    assert model.dof_armature[dof_id] == pytest.approx(0.10 * 0.9)

    entry = report["joints"]["right_hip_pitch"]
    assert set(entry) == set(ACTUATION_VARIATION_PARAMETERS)

    torque = entry["torque_max_nm"]
    assert torque["before"] == pytest.approx(150.0)
    assert torque["after"] == pytest.approx(150.0 * 0.9)
    assert torque["factor"] == pytest.approx(0.9)
    assert torque["applied_to_model"] is True

    velocity = entry["velocity_max_rad_s"]
    assert velocity["before"] == pytest.approx(12.0)
    assert velocity["after"] == pytest.approx(12.0 * 1.1)
    assert velocity["factor"] == pytest.approx(1.1)
    assert velocity["applied_to_model"] is False

    kp = entry["kp_nm_per_rad"]
    assert kp["before"] == pytest.approx(1500.0)
    assert kp["after"] == pytest.approx(1500.0 * 0.9)
    assert kp["factor"] == pytest.approx(0.9)
    assert kp["applied_to_model"] is False

    kv = entry["kv_nms_per_rad"]
    assert kv["before"] == pytest.approx(90.0)
    assert kv["after"] == pytest.approx(90.0 * 1.1)
    assert kv["factor"] == pytest.approx(1.1)
    assert kv["applied_to_model"] is False

    damping = entry["damping_nms_per_rad"]
    assert damping["before"] == pytest.approx(2.0)
    assert damping["after"] == pytest.approx(2.0 * 1.1)
    assert damping["factor"] == pytest.approx(1.1)
    assert damping["applied_to_model"] is True

    armature = entry["armature_kg_m2"]
    assert armature["before"] == pytest.approx(0.10)
    assert armature["after"] == pytest.approx(0.10 * 0.9)
    assert armature["factor"] == pytest.approx(0.9)
    assert armature["applied_to_model"] is True

    # Joints absent from the spec keep nominal values (factor 1.0).
    other = report["joints"]["neck_yaw"]
    for parameter in ACTUATION_VARIATION_PARAMETERS:
        assert other[parameter]["factor"] == pytest.approx(1.0)
        assert other[parameter]["before"] == pytest.approx(other[parameter]["after"])
        assert other[parameter]["applied_to_model"] is False


def test_variation_covers_every_config_joint_in_report(fresh_model):
    _, report = actuator_models.apply_actuator_variation_to_model(fresh_model, {})
    cfg = atlas_core.load_config()
    assert set(report["joints"]) == {joint["name"] for joint in cfg["joints"]}
    assert len(report["joints"]) == 25
    for entry in report["joints"].values():
        assert set(entry) == set(ACTUATION_VARIATION_PARAMETERS)
        for parameter in ACTUATION_VARIATION_PARAMETERS:
            assert entry[parameter]["factor"] == pytest.approx(1.0)
            assert entry[parameter]["before"] == pytest.approx(
                entry[parameter]["after"]
            )


# ---------------------------------------------------------------- limits


def test_limits_remain_enforced_under_reduced_variation(fresh_model, cfg):
    spec = _spec({"right_hip_pitch": {"torque_max_nm": 0.9}})
    result = actuator_models.verify_limits_enforced(fresh_model, spec)

    assert result["limits_enforced"] is True
    assert result["torque_limits_enforced"] is True
    assert result["speed_limits_enforced"] is True
    assert result["max_command_excess_over_torque_max_nm"] <= 1e-9
    assert result["max_applied_excess_over_varied_torque_max_nm"] <= 1e-9
    assert result["max_speed_excess_over_velocity_max_rad_s"] <= 1e-9
    # The varied torque limit is reflected in the verification output.
    assert result["varied_torque_max_nm"]["right_hip_pitch"] == pytest.approx(
        150.0 * 0.9
    )


def test_limits_remain_enforced_under_increased_variation(fresh_model, cfg):
    spec = _spec(
        {"right_hip_pitch": {"torque_max_nm": 1.1, "damping_nms_per_rad": 1.1}}
    )
    result = actuator_models.verify_limits_enforced(fresh_model, spec)

    assert result["limits_enforced"] is True
    assert result["torque_limits_enforced"] is True
    assert result["speed_limits_enforced"] is True
    assert result["varied_torque_max_nm"]["right_hip_pitch"] == pytest.approx(
        150.0 * 1.1
    )


# ---------------------------------------------------------------- command pipeline


def test_actuator_varation_changes_ctrl_command_and_reaches_data_ctrl(fresh_model, cfg):
    """+/-10% variation changes the torque command written to data.ctrl."""
    index = _joint_index(cfg, "right_hip_pitch")
    nominal_command = np.full(25, 100.0, dtype=float)
    nominal_command[index] = 150.0  # at the configured torque limit

    spec = _spec({"right_hip_pitch": {"torque_max_nm": 0.9}})
    modified = actuator_models.apply_actuator_variation_to_command(
        nominal_command, spec
    )

    # The input command is not mutated.
    assert nominal_command[index] == pytest.approx(150.0)
    # The varied command reaches data.ctrl: effective torque reduction.
    assert modified[index] == pytest.approx(150.0 * 0.9)
    # Other joints are unchanged.
    for other in range(25):
        if other != index:
            assert modified[other] == pytest.approx(100.0)


def test_actuator_variation_to_command_unknown_joint_rejected():
    command = np.zeros(25, dtype=float)
    with pytest.raises(ValueError, match="unknown joint"):
        actuator_models.apply_actuator_variation_to_command(
            command, {"nonexistent_joint": {"torque_max_nm": 0.9}}
        )


# ---------------------------------------------------------------- provenance


def test_provenance_classification_is_provisional_with_replacement_trigger(fresh_model):
    spec = _spec({"right_hip_pitch": {"torque_max_nm": 0.9}})
    _, report = actuator_models.apply_actuator_variation_to_model(fresh_model, spec)

    provenance = report["provenance"]
    assert provenance["classification"] == "provisional"
    assert provenance["supplier_data"] is False
    assert isinstance(provenance["replacement_trigger"], str)
    assert provenance["replacement_trigger"].strip()
    assert "supplier" in provenance["replacement_trigger"].lower()
    assert "static-load-case" in provenance["basis"].lower()

    # Every joint's report carries the same provenance.
    for entry in report["joints"].values():
        assert entry["torque_max_nm"]["stored_in"].startswith("model.actuator")
        assert entry["velocity_max_rad_s"]["stored_in"].startswith("config")


# ---------------------------------------------------------------- determinism


def test_variation_is_deterministic(fresh_model, cfg):
    spec = _spec(
        {
            "right_hip_pitch": {
                "torque_max_nm": 0.9,
                "damping_nms_per_rad": 1.1,
                "armature_kg_m2": 0.9,
            },
            "neck_yaw": {"kp_nm_per_rad": 1.1, "kv_nms_per_rad": 0.9},
        }
    )

    model_a, report_a = actuator_models.apply_actuator_variation_to_model(
        mujoco.MjModel.from_xml_path(str(MJCF)), spec
    )
    model_b, report_b = actuator_models.apply_actuator_variation_to_model(
        mujoco.MjModel.from_xml_path(str(MJCF)), spec
    )

    aid_a = int(
        mujoco.mj_name2id(
            model_a, mujoco.mjtObj.mjOBJ_ACTUATOR, "right_hip_pitch_actuator"
        )
    )
    aid_b = int(
        mujoco.mj_name2id(
            model_b, mujoco.mjtObj.mjOBJ_ACTUATOR, "right_hip_pitch_actuator"
        )
    )
    did_a = int(
        model_a.jnt_dofadr[
            mujoco.mj_name2id(model_a, mujoco.mjtObj.mjOBJ_JOINT, "right_hip_pitch")
        ]
    )
    did_b = int(
        model_b.jnt_dofadr[
            mujoco.mj_name2id(model_b, mujoco.mjtObj.mjOBJ_JOINT, "right_hip_pitch")
        ]
    )

    assert np.allclose(
        model_a.actuator_ctrlrange[aid_a], model_b.actuator_ctrlrange[aid_b], atol=1e-12
    )
    assert model_a.dof_damping[did_a] == pytest.approx(model_b.dof_damping[did_b])
    assert model_a.dof_armature[did_a] == pytest.approx(model_b.dof_armature[did_b])
    assert report_a == report_b

    command = np.full(25, 50.0, dtype=float)
    cmd_a = actuator_models.apply_actuator_variation_to_command(command, spec)
    cmd_b = actuator_models.apply_actuator_variation_to_command(command, spec)
    assert np.array_equal(cmd_a, cmd_b)


# ---------------------------------------------------------------- config not modified


def test_atlas01_config_unchanged_before_and_after_variation(fresh_model, cfg):
    before = _config_hash()
    spec = _spec(
        {"right_hip_pitch": {"torque_max_nm": 0.9, "damping_nms_per_rad": 1.1}}
    )
    actuator_models.apply_actuator_variation_to_model(fresh_model, spec)
    actuator_models.apply_actuator_variation_to_command(np.zeros(25), spec)
    actuator_models.verify_limits_enforced(
        mujoco.MjModel.from_xml_path(str(MJCF)), spec
    )
    after = _config_hash()
    assert before == after
    assert atlas_core.config_sha256() == _config_hash()


# ---------------------------------------------------------------- unknown joint


def test_unknown_joint_rejected_with_clear_error(fresh_model, cfg):
    with pytest.raises(ValueError, match="unknown joint"):
        actuator_models.apply_actuator_variation_to_model(
            fresh_model, {"nonexistent_joint": {"torque_max_nm": 0.9}}
        )


def test_unknown_parameter_rejected_with_clear_error(fresh_model, cfg):
    with pytest.raises(ValueError, match="unknown actuator parameter"):
        actuator_models.apply_actuator_variation_to_model(
            fresh_model, {"right_hip_pitch": {"not_a_parameter": 0.9}}
        )


def test_non_positive_factor_rejected(fresh_model, cfg):
    with pytest.raises(ValueError, match="finite positive number"):
        actuator_models.apply_actuator_variation_to_model(
            fresh_model, {"right_hip_pitch": {"torque_max_nm": 0.0}}
        )
