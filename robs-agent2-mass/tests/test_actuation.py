"""Config-driven simulated actuation: config block, MJCF actuators, joint impedance."""

import copy

import mujoco
import numpy as np
import pytest

import atlas_core
import generate_models
import validate_config

MJCF = atlas_core.REPO_ROOT / generate_models.MJCF_REL


@pytest.fixture(scope="session")
def mjcf_model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


def test_config_actuation_covers_all_joints_with_assumed_labels(cfg):
    actuation = cfg["actuation"]
    assert actuation["status"] == "PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS"
    assert actuation["source"] == "ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA"
    assert actuation["note"].strip()
    assert actuation["note"].isascii()
    assert np.isfinite(actuation["gear_ratio"]) and actuation["gear_ratio"] > 0
    joint_names = [joint["name"] for joint in cfg["joints"]]
    assert len(joint_names) == 25
    assert len(actuation["joints"]) == len(joint_names)
    assert set(actuation["joints"]) == set(joint_names)
    for name in joint_names:
        entry = actuation["joints"][name]
        for key in ("kp_nm_per_rad", "kv_nms_per_rad", "armature_kg_m2", "damping_nms_per_rad"):
            value = entry[key]
            assert isinstance(value, (int, float)) and not isinstance(value, bool), (name, key)
            assert np.isfinite(value) and value > 0, (name, key, value)


def test_mjcf_compiles_with_one_actuator_per_joint_in_config_order(mjcf_model, cfg):
    assert mjcf_model.nu == 25 == len(cfg["joints"])
    names = [
        mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_ACTUATOR, index)
        for index in range(mjcf_model.nu)
    ]
    assert names == [f"{joint['name']}_actuator" for joint in cfg["joints"]]


def test_actuators_map_one_to_one_to_hinge_joints(mjcf_model, cfg):
    hinge_joint_ids = set()
    for joint in cfg["joints"]:
        joint_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT, joint["name"])
        assert joint_id >= 0, joint["name"]
        assert int(mjcf_model.jnt_type[joint_id]) == int(mujoco.mjtJoint.mjJNT_HINGE)
        hinge_joint_ids.add(joint_id)
        actuator_name = f"{joint['name']}_actuator"
        actuator_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name)
        assert actuator_id >= 0, actuator_name
        assert int(mjcf_model.actuator_trntype[actuator_id]) == int(mujoco.mjtTrn.mjTRN_JOINT)
        assert int(mjcf_model.actuator_trnid[actuator_id, 0]) == joint_id
    actuator_joint_ids = {int(mjcf_model.actuator_trnid[index, 0]) for index in range(mjcf_model.nu)}
    assert actuator_joint_ids == hinge_joint_ids
    assert len(actuator_joint_ids) == mjcf_model.nu == 25


def test_actuator_gear_and_limits_come_from_the_config(mjcf_model, cfg):
    gear = float(cfg["actuation"]["gear_ratio"])
    for joint in cfg["joints"]:
        actuator_name = f"{joint['name']}_actuator"
        actuator_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name)
        assert actuator_id >= 0, actuator_name
        torque = float(joint["torque_max_nm"])
        assert mjcf_model.actuator_gear[actuator_id, 0] == pytest.approx(gear, abs=1e-9)
        assert np.allclose(mjcf_model.actuator_ctrlrange[actuator_id], [-torque, torque], atol=1e-9)
        assert np.allclose(mjcf_model.actuator_forcerange[actuator_id], [-torque, torque], atol=1e-9)


def test_hinge_joint_damping_and_armature_come_from_the_config(mjcf_model, cfg):
    for joint in cfg["joints"]:
        entry = cfg["actuation"]["joints"][joint["name"]]
        joint_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT, joint["name"])
        assert joint_id >= 0, joint["name"]
        dof_id = int(mjcf_model.jnt_dofadr[joint_id])
        assert dof_id >= 6, f"{joint['name']} dof index should follow the free joint"
        assert mjcf_model.dof_damping[dof_id] == pytest.approx(entry["damping_nms_per_rad"], abs=1e-12)
        assert mjcf_model.dof_armature[dof_id] == pytest.approx(entry["armature_kg_m2"], abs=1e-12)


def test_validator_rejects_missing_or_unknown_actuation_joint(cfg):
    assert validate_config.check_actuation(cfg)["ok"]
    missing = copy.deepcopy(cfg)
    del missing["actuation"]["joints"]["left_ankle_roll"]
    failed = validate_config.check_actuation(missing)
    assert not failed["ok"] and "left_ankle_roll" in failed["detail"]
    unknown = copy.deepcopy(cfg)
    unknown["actuation"]["joints"]["tail_wag"] = dict(unknown["actuation"]["joints"]["waist_yaw"])
    rejected = validate_config.check_actuation(unknown)
    assert not rejected["ok"] and "tail_wag" in rejected["detail"]
