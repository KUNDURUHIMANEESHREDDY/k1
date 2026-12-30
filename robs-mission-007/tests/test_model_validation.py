"""Canonical ATLAS-01 MuJoCo MJCF validation.

Read-only: loads the MJCF and requirements/atlas01_config.json and asserts the
compilation, topology, mass, joint, actuator and contact invariants of the
canonical model. Also verifies no generated-file drift. Writes nothing.
"""

import mujoco
import numpy as np
import pytest

import atlas_core
import generate_models

MJCF = atlas_core.REPO_ROOT / generate_models.MJCF_REL


@pytest.fixture(scope="session")
def mjcf_model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


def test_mjcf_compiles_and_instantiates_repeatedly(mjcf_model):
    """The MJCF must compile and instantiate identically, repeat after repeat."""
    again = mujoco.MjModel.from_xml_path(str(MJCF))
    assert again.nbody == mjcf_model.nbody
    assert again.njnt == mjcf_model.njnt
    assert again.nq == mjcf_model.nq
    assert again.nv == mjcf_model.nv
    assert again.nu == mjcf_model.nu
    assert np.array_equal(again.body_mass, mjcf_model.body_mass)
    assert np.array_equal(again.jnt_range, mjcf_model.jnt_range)


def test_mjcf_topology_matches_config(mjcf_model, cfg):
    """Body/joint/DoF inventory: 27 bodies incl. world, 26 joints, nq=32/nv=31."""
    assert mjcf_model.nbody == len(cfg["links"]) + 1
    assert mjcf_model.njnt == len(cfg["joints"]) + 1
    assert mjcf_model.nq == len(cfg["joints"]) + 7
    assert mjcf_model.nv == len(cfg["joints"]) + 6
    assert mjcf_model.nu == len(cfg["joints"])

    hinges = [i for i in range(mjcf_model.njnt)
              if mjcf_model.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE]
    frees = [i for i in range(mjcf_model.njnt)
             if mjcf_model.jnt_type[i] == mujoco.mjtJoint.mjJNT_FREE]
    assert len(hinges) == len(cfg["joints"])
    assert len(frees) == 1

    root_joint_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT,
                                      cfg["frames"]["root_joint"])
    assert root_joint_id in frees

    body_names = {mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_BODY, i)
                  for i in range(mjcf_model.nbody)}
    assert body_names == {"world"} | {link["name"] for link in cfg["links"]}

    joint_names = {mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT, i)
                   for i in range(mjcf_model.njnt)}
    assert joint_names == ({cfg["frames"]["root_joint"]}
                           | {spec["name"] for spec in cfg["joints"]})


def test_mjcf_link_masses_match_config(mjcf_model, cfg):
    """Per-link masses match the config; world body mass is 0; total is 47.30 kg."""
    world_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_BODY, "world")
    assert mjcf_model.body_mass[world_id] == pytest.approx(0.0, abs=1e-9)

    expected_total_mass = 0.0
    for link in cfg["links"]:
        body_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_BODY, link["name"])
        assert body_id >= 0, link["name"]
        assert mjcf_model.body_mass[body_id] == pytest.approx(
            float(link["mass_kg"]), abs=1e-9), link["name"]
        expected_total_mass += float(link["mass_kg"])

    assert mjcf_model.body_mass[1:].sum() == pytest.approx(expected_total_mass, abs=1e-9)
    assert expected_total_mass == pytest.approx(47.3, abs=1e-9)


def test_mjcf_joints_match_config(mjcf_model, cfg):
    """Joint names, parents, axes and limits match the config."""
    body_by_name = {link["name"]: mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_BODY,
                                                    link["name"]) for link in cfg["links"]}
    for spec in cfg["joints"]:
        joint_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT, spec["name"])
        assert joint_id >= 0, spec["name"]
        assert mjcf_model.jnt_type[joint_id] == mujoco.mjtJoint.mjJNT_HINGE, spec["name"]

        assert mjcf_model.jnt_bodyid[joint_id] == body_by_name[spec["child"]], spec["name"]
        assert mjcf_model.body_parentid[body_by_name[spec["child"]]] == body_by_name[spec["parent"]], spec["name"]

        assert np.allclose(mjcf_model.jnt_axis[joint_id], spec["axis"], atol=1e-9), spec["name"]
        assert np.allclose(mjcf_model.jnt_range[joint_id], spec["limit_rad"], atol=1e-9), spec["name"]


def test_mjcf_zero_pose_respects_limits_with_pelvis_at_0_90(mjcf_model):
    """Zero angle lies inside every hinge limit; pelvis stands at z = 0.900 m."""
    data = mujoco.MjData(mjcf_model)
    mujoco.mj_resetData(mjcf_model, data)
    mujoco.mj_forward(mjcf_model, data)

    for i in range(mjcf_model.njnt):
        if mjcf_model.jnt_type[i] != mujoco.mjtJoint.mjJNT_HINGE:
            continue
        name = mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT, i)
        lo, hi = mjcf_model.jnt_range[i]
        assert lo <= 0.0 <= hi, name
        assert data.qpos[mjcf_model.jnt_qposadr[i]] == pytest.approx(0.0, abs=1e-9), name

    pelvis_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
    pelvis = data.xpos[pelvis_id]
    assert pelvis[2] == pytest.approx(0.90, abs=1e-9)


def test_mjcf_actuators_map_one_to_one_to_config_joints(mjcf_model, cfg):
    """25 torque actuators: one per config joint, gear 1.0, ctrlrange/forcerange +/-torque_max_nm."""
    assert mjcf_model.nu == len(cfg["joints"])

    actuator_by_name = {mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_ACTUATOR, i): i
                        for i in range(mjcf_model.nu)}
    assert set(actuator_by_name) == {f'{spec["name"]}_actuator' for spec in cfg["joints"]}

    joint_by_name = {spec["name"]: mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_JOINT,
                                                     spec["name"]) for spec in cfg["joints"]}
    for spec in cfg["joints"]:
        actuator_id = actuator_by_name[f'{spec["name"]}_actuator']
        assert mjcf_model.actuator_trntype[actuator_id] == mujoco.mjtTrn.mjTRN_JOINT, spec["name"]
        assert mjcf_model.actuator_trnid[actuator_id, 0] == joint_by_name[spec["name"]], spec["name"]
        assert mjcf_model.actuator_gear[actuator_id, 0] == pytest.approx(1.0, abs=1e-9), spec["name"]

        torque = float(spec["torque_max_nm"])
        assert np.allclose(mjcf_model.actuator_ctrlrange[actuator_id], [-torque, torque], atol=1e-9), spec["name"]
        assert np.allclose(mjcf_model.actuator_forcerange[actuator_id], [-torque, torque], atol=1e-9), spec["name"]


def test_mjcf_floor_friction_matches_config(mjcf_model, cfg):
    """Floor friction is [1.0, 0.5, 0.1] from simulation_defaults."""
    floor_id = mujoco.mj_name2id(mjcf_model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    assert floor_id >= 0
    assert np.allclose(mjcf_model.geom_friction[floor_id],
                       cfg["simulation_defaults"]["floor_friction"], atol=1e-9)


def test_mjcf_contact_is_floor_only(mjcf_model):
    """Robot geoms collide with the floor plane and never with each other."""
    floor_ids = [i for i in range(mjcf_model.ngeom)
                 if mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_GEOM, i) == "floor"]
    assert len(floor_ids) == 1
    floor_id = floor_ids[0]
    assert int(mjcf_model.geom_contype[floor_id]) & 0x1
    assert int(mjcf_model.geom_conaffinity[floor_id]) & 0x1

    for geom_id in range(mjcf_model.ngeom):
        if geom_id == floor_id:
            continue
        name = mujoco.mj_id2name(mjcf_model, mujoco.mjtObj.mjOBJ_GEOM, geom_id)
        contype = int(mjcf_model.geom_contype[geom_id])
        conaffinity = int(mjcf_model.geom_conaffinity[geom_id])
        if name.endswith("_collision"):
            assert contype == 0x2 and conaffinity == 0x1, name
        elif name.endswith("_visual"):
            assert contype == 0x0 and conaffinity == 0x0, name
        else:
            assert False, f"unexpected geom {name!r}; contact whitelist needs review"


def test_no_generated_file_drift(cfg):
    """scripts/generate_models.py --check must report no generated-file drift."""
    outputs = generate_models.generate_all(cfg, atlas_core.config_sha256())
    stale = [str(rel) for rel, text in outputs.items()
             if (atlas_core.REPO_ROOT / rel).read_text(encoding="utf-8") != text]
    assert not stale, f"regenerate with scripts/generate_models.py --check: {stale}"
