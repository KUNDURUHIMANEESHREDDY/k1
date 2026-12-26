"""Generated robot descriptions: URDF structure, MuJoCo compilation, cross-model agreement."""

import xml.etree.ElementTree as ET

import mujoco
import numpy as np
import pytest

import atlas_core
import generate_models

URDF = atlas_core.REPO_ROOT / generate_models.URDF_REL
MJCF = atlas_core.REPO_ROOT / generate_models.MJCF_REL


@pytest.fixture(scope="session")
def urdf_root():
    return ET.parse(URDF).getroot()


@pytest.fixture(scope="session")
def mjcf_model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


@pytest.fixture(scope="session")
def urdf_model():
    return mujoco.MjModel.from_xml_path(str(URDF))


def test_generated_files_are_in_sync_with_the_config(cfg):
    outputs = generate_models.generate_all(cfg, atlas_core.config_sha256())
    stale = [
        str(rel) for rel, text in outputs.items()
        if (atlas_core.REPO_ROOT / rel).read_text(encoding="utf-8") != text
    ]
    assert not stale, f"regenerate with scripts/generate_models.py: {stale}"


def test_urdf_has_one_link_per_config_link_plus_world(urdf_root, cfg):
    links = [el.get("name") for el in urdf_root.findall("link")]
    assert len(links) == len(cfg["links"]) + 1
    assert "world" in links
    assert set(links) - {"world"} == {link["name"] for link in cfg["links"]}


def test_urdf_floating_joint_attaches_pelvis_to_world(urdf_root, cfg):
    joints = urdf_root.findall("joint")
    root_joints = [j for j in joints if j.get("type") == "floating"]
    assert len(root_joints) == 1
    assert root_joints[0].find("parent").get("link") == "world"
    assert root_joints[0].find("child").get("link") == cfg["frames"]["root_link"]
    assert len(joints) == len(cfg["joints"]) + 1


def test_urdf_revolute_joints_match_config(urdf_root, cfg):
    joints = {j.get("name"): j for j in urdf_root.findall("joint") if j.get("type") == "revolute"}
    assert len(joints) == 25
    for spec in cfg["joints"]:
        node = joints[spec["name"]]
        assert node.find("parent").get("link") == spec["parent"]
        assert node.find("child").get("link") == spec["child"]
        assert np.allclose([float(v) for v in node.find("axis").get("xyz").split()], spec["axis"])
        limit = node.find("limit")
        assert float(limit.get("lower")) == pytest.approx(spec["limit_rad"][0])
        assert float(limit.get("upper")) == pytest.approx(spec["limit_rad"][1])
        assert float(limit.get("effort")) == pytest.approx(spec["torque_max_nm"])
        assert float(limit.get("velocity")) == pytest.approx(spec["velocity_max_rad_s"])


def test_urdf_keeps_visual_collision_and_inertial_distinct(urdf_root, cfg):
    for el in urdf_root.findall("link"):
        if el.get("name") == "world":
            continue
        assert len(el.findall("inertial")) == 1, el.get("name")
        assert len(el.findall("visual")) >= 1 and len(el.findall("collision")) >= 1, el.get("name")
        assert not el.findall(".//mesh"), "URDF must not reference external mesh assets"
        inertia = el.find("inertial/inertia")
        tensor = np.array([
            [float(inertia.get("ixx")), float(inertia.get("ixy")), float(inertia.get("ixz"))],
            [float(inertia.get("ixy")), float(inertia.get("iyy")), float(inertia.get("iyz"))],
            [float(inertia.get("ixz")), float(inertia.get("iyz")), float(inertia.get("izz"))],
        ])
        assert np.all(np.linalg.eigvalsh(tensor) > 0), f"{el.get('name')} inertia is not positive definite"


def test_mjcf_compiles_with_expected_topology(mjcf_model, cfg):
    hinges = [i for i in range(mjcf_model.njnt) if mjcf_model.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE]
    frees = [i for i in range(mjcf_model.njnt) if mjcf_model.jnt_type[i] == mujoco.mjtJoint.mjJNT_FREE]
    assert len(hinges) == 25 and len(frees) == 1
    assert mjcf_model.nq == 32 and mjcf_model.nv == 31
    assert mjcf_model.body_mass[1:].sum() == pytest.approx(47.3, abs=1e-9)


def test_urdf_compiles_in_mujoco_to_the_same_mechanism(mjcf_model, urdf_model):
    assert (urdf_model.nq, urdf_model.nv, urdf_model.njnt, urdf_model.nbody) == (
        mjcf_model.nq, mjcf_model.nv, mjcf_model.njnt, mjcf_model.nbody)
    assert urdf_model.body_mass[1:].sum() == pytest.approx(mjcf_model.body_mass[1:].sum(), abs=1e-9)


@pytest.mark.parametrize("which", ["mjcf", "urdf"])
def test_forward_kinematics_agrees_with_atlas_core(which, cfg, mjcf_model, urdf_model):
    model = mjcf_model if which == "mjcf" else urdf_model
    data = mujoco.MjData(model)
    transforms = atlas_core.zero_pose_transforms(cfg)
    root = cfg["frames"]["root_link"]
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    anchor = data.xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, root)] - transforms[root][:3, 3]
    for link in cfg["links"]:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, link["name"])
        assert body_id >= 0, link["name"]
        assert np.allclose(data.xpos[body_id], transforms[link["name"]][:3, 3] + anchor, atol=1e-9), link["name"]


@pytest.mark.parametrize("which", ["mjcf", "urdf"])
def test_joint_limits_in_the_model_equal_the_config(which, cfg, mjcf_model, urdf_model):
    model = mjcf_model if which == "mjcf" else urdf_model
    for spec in cfg["joints"]:
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, spec["name"])
        assert joint_id >= 0, spec["name"]
        assert np.allclose(model.jnt_range[joint_id], spec["limit_rad"], atol=1e-9), spec["name"]


def test_standing_pose_uses_zero_angle_inside_every_limit(mjcf_model):
    hinges = [i for i in range(mjcf_model.njnt) if mjcf_model.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE]
    assert len(hinges) == 25
    for joint_id in hinges:
        lo, hi = mjcf_model.jnt_range[joint_id]
        assert lo <= 0.0 <= hi, mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT, joint_id)
    data = mujoco.MjData(mjcf_model)
    mujoco.mj_resetData(mjcf_model, data)
    mujoco.mj_forward(mjcf_model, data)
    pelvis = data.xpos[mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")]
    assert pelvis[2] == pytest.approx(0.90, abs=1e-9)
    foot = data.xpos[mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_BODY, "right_foot_link")]
    assert foot[2] == pytest.approx(0.06, abs=1e-9)


def test_model_steps_without_numerical_failure(mjcf_model):
    data = mujoco.MjData(mjcf_model)
    mujoco.mj_resetData(mjcf_model, data)
    for _ in range(250):
        mujoco.mj_step(mjcf_model, data)
    assert np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))

def test_head_cameras_look_forward_and_sit_in_front_of_the_head(mjcf_model):
    """MuJoCo cameras look along their own -Z; the config says +X in the head frame."""
    data = mujoco.MjData(mjcf_model)
    mujoco.mj_resetData(mjcf_model, data)
    mujoco.mj_forward(mjcf_model, data)
    cameras = [i for i in range(mjcf_model.ncam)]
    assert len(cameras) == 2
    look = []
    for cam in cameras:
        direction = data.cam_xmat[cam].reshape(3, 3) @ np.array([0.0, 0.0, -1.0])
        assert np.allclose(direction, [1.0, 0.0, 0.0], atol=1e-9), mujoco.mj_id2name(
            mjcf_model, mujoco.mjtObj.mjOBJ_CAMERA, cam)
        look.append(data.cam_xpos[cam])
    assert look[0][2] == pytest.approx(look[1][2], abs=1e-9), "stereo pair is not level"
    assert abs(look[0][1] - look[1][1]) == pytest.approx(0.070, abs=1e-9), "stereo baseline drifted"
    # head sphere centre x = 0.01 m, radius 0.12 m -> shell at x = 0.13 m in world coordinates
    assert look[0][0] > 0.13 + 0.005, "cameras sit inside the head sphere"


def test_sensors_are_present_in_the_mjcf_and_not_the_urdf(mjcf_model, urdf_model):
    assert mjcf_model.ncam == 2
    assert mjcf_model.nsensor == 4, "expected acc, gyro and two foot contact sensors"
    assert urdf_model.ncam == 0 and urdf_model.nsensor == 0
