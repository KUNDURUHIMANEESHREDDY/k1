"""Offline URDF <-> MJCF transfer reconciliation for the ATLAS-01 digital body.

Isaac Lab / Isaac Sim are not installed in this environment (both raise
ModuleNotFoundError on import), so full Isaac Lab model transfer is deferred
(see documentation/mission_007_isaac_lab_plan.md). This test is the offline
gate for that deferred transfer: it reconciles the generated URDF and MJCF
against each other and against requirements/atlas01_config.json on joint
count, joint limits, and mass properties.

Nothing here imports isaaclab or isaac_sim, no Isaac Lab transfer is run, and
no transfer is claimed. All expected values are computed from the config;
nothing is hard-coded.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

import atlas_core
import generate_models
import numpy as np
import pytest

URDF = atlas_core.REPO_ROOT / generate_models.URDF_REL
MJCF = atlas_core.REPO_ROOT / generate_models.MJCF_REL

ROOT_JOINT = "root"
WORLD_LINK = "world"
FLOATING = "floating"
FREE = "free"
REVOLUTE = "revolute"
HINGE = "hinge"

TOL = 1e-9


@pytest.fixture(scope="session")
def urdf_root():
    return ET.parse(URDF).getroot()


@pytest.fixture(scope="session")
def mjcf_root():
    return ET.parse(MJCF).getroot()


def _joint_map(root):
    # Hinge/revolute joints are <joint> elements nested inside <body> elements
    # in the MJCF; the floating base is the MuJoCo shorthand <freejoint .../>.
    # Key both by name so URDF and MJCF joint maps line up one-to-one.
    joints = {}
    for el in root.findall(".//joint"):
        joints[el.get("name")] = el
    for el in root.findall(".//freejoint"):
        joints[el.get("name")] = el
    return joints


def _joint_type(el):
    # <freejoint name="..."/> is MuJoCo shorthand for <joint type="free" .../>.
    return el.get("type") or "free"


def _link_masses(root):
    """Mass per link/body that declares an inertial (skips the URDF "world" link)."""
    masses = {}
    for link in root.findall("link"):
        inertial = link.find("inertial")
        if inertial is None or inertial.find("mass") is None:
            continue
        masses[link.get("name")] = float(inertial.find("mass").get("value"))
    return masses


def _body_masses(root):
    masses = {}
    for body in root.findall(".//body"):
        inertial = body.find("inertial")
        if inertial is None or inertial.get("mass") is None:
            continue
        masses[body.get("name")] = float(inertial.get("mass"))
    return masses


def _inertia_matrix(el):  # el is the <inertia> element
    return np.array(
        [
            [float(el.get("ixx")), float(el.get("ixy")), float(el.get("ixz"))],
            [float(el.get("ixy")), float(el.get("iyy")), float(el.get("iyz"))],
            [float(el.get("ixz")), float(el.get("iyz")), float(el.get("izz"))],
        ]
    )


def _mjcf_inertia_matrix(el):
    # fullinertia order: ixx iyy izz ixy ixz iyz
    v = [float(t) for t in el.get("fullinertia").split()]
    return np.array(
        [
            [v[0], v[3], v[4]],
            [v[3], v[1], v[5]],
            [v[4], v[5], v[2]],
        ]
    )


# ------------------------------------------------------------------ joint count


def test_joint_count_equals_config_plus_root(urdf_root, mjcf_root, cfg):
    urdf = _joint_map(urdf_root)
    mjcf = _joint_map(mjcf_root)
    config_names = [spec["name"] for spec in cfg["joints"]]

    assert len(cfg["joints"]) == 25  # design target: 25 actuated DoF
    assert len(urdf) == len(cfg["joints"]) + 1 == 26
    assert len(mjcf) == len(cfg["joints"]) + 1 == 26

    urdf_types = {_joint_type(el) for el in urdf.values()}
    mjcf_types = {_joint_type(el) for el in mjcf.values()}
    assert urdf_types == {REVOLUTE, FLOATING}
    assert mjcf_types == {HINGE, FREE}
    assert sum(1 for el in urdf.values() if _joint_type(el) == REVOLUTE) == 25
    assert sum(1 for el in mjcf.values() if _joint_type(el) == HINGE) == 25
    assert sum(1 for el in urdf.values() if _joint_type(el) == FLOATING) == 1
    assert sum(1 for el in mjcf.values() if _joint_type(el) == FREE) == 1

    assert set(urdf) == set(mjcf) == set(config_names) | {ROOT_JOINT}


def test_root_joint_attaches_pelvis_to_world(urdf_root, mjcf_root, cfg):
    urdf = _joint_map(urdf_root)
    mjcf = _joint_map(mjcf_root)

    root_u = urdf[ROOT_JOINT]
    assert root_u.get("type") == FLOATING
    assert root_u.find("parent").get("link") == WORLD_LINK
    assert root_u.find("child").get("link") == cfg["frames"]["root_link"]

    root_m = mjcf[ROOT_JOINT]
    assert _joint_type(root_m) == FREE
    assert root_m.tag == "freejoint"


# ---------------------------------------------------------------- joint limits


def test_joint_limits_match_config_and_each_other(urdf_root, mjcf_root, cfg):
    urdf = _joint_map(urdf_root)
    mjcf = _joint_map(mjcf_root)

    for spec in cfg["joints"]:
        name = spec["name"]
        lo_cfg, hi_cfg = [float(v) for v in spec["limit_rad"]]

        u = urdf[name]
        assert u.get("type") == REVOLUTE, name
        ulimit = u.find("limit")
        assert ulimit is not None, name
        assert float(ulimit.get("lower")) == pytest.approx(lo_cfg, abs=TOL), name
        assert float(ulimit.get("upper")) == pytest.approx(hi_cfg, abs=TOL), name
        assert float(ulimit.get("effort")) == pytest.approx(
            float(spec["torque_max_nm"]), abs=TOL
        ), name
        assert float(ulimit.get("velocity")) == pytest.approx(
            float(spec["velocity_max_rad_s"]), abs=TOL
        ), name

        m = mjcf[name]
        assert m.get("type") == HINGE, name
        lo_mj, hi_mj = [float(v) for v in m.get("range").split()]
        assert lo_mj == pytest.approx(lo_cfg, abs=TOL), name
        assert hi_mj == pytest.approx(hi_cfg, abs=TOL), name

        assert float(ulimit.get("lower")) == pytest.approx(lo_mj, abs=TOL), name
        assert float(ulimit.get("upper")) == pytest.approx(hi_mj, abs=TOL), name


# ----------------------------------------------------------------- mass properties


def test_link_masses_match_config_and_each_other(urdf_root, mjcf_root, cfg):
    urdf_masses = _link_masses(urdf_root)
    mjcf_masses = _body_masses(mjcf_root)
    config_masses = {link["name"]: float(link["mass_kg"]) for link in cfg["links"]}

    assert set(urdf_masses) == set(mjcf_masses) == set(config_masses)

    total_cfg = 0.0
    total_urdf = 0.0
    total_mjcf = 0.0
    for name, mass_cfg in config_masses.items():
        total_cfg += mass_cfg
        total_urdf += urdf_masses[name]
        total_mjcf += mjcf_masses[name]
        assert urdf_masses[name] == pytest.approx(mass_cfg, abs=TOL), name
        assert mjcf_masses[name] == pytest.approx(mass_cfg, abs=TOL), name
        assert urdf_masses[name] == pytest.approx(mjcf_masses[name], abs=TOL), name

    # Totals reconcile across formats and with the config (computed, never hard-coded).
    assert total_urdf == pytest.approx(total_cfg, abs=TOL)
    assert total_mjcf == pytest.approx(total_cfg, abs=TOL)
    assert total_urdf == pytest.approx(total_mjcf, abs=TOL)


# ---------------------------------------------------------------- inertial validity


def test_inertial_tensors_are_positive_definite(urdf_root, mjcf_root):
    for link in urdf_root.findall("link"):
        inertial = link.find("inertial")
        if inertial is None:
            continue
        eig = np.linalg.eigvalsh(_inertia_matrix(inertial.find("inertia")))
        assert np.all(eig > 0.0), (
            f"{link.get('name')} URDF inertia is not positive definite"
        )

    for body in mjcf_root.findall(".//body"):
        inertial = body.find("inertial")
        if inertial is None or inertial.get("fullinertia") is None:
            continue
        eig = np.linalg.eigvalsh(_mjcf_inertia_matrix(inertial))
        assert np.all(eig > 0.0), (
            f"{body.get('name')} MJCF inertia is not positive definite"
        )


# ------------------------------------------------------------------ no external meshes


def test_urdf_has_no_external_meshes(urdf_root):
    assert not urdf_root.findall(".//mesh"), (
        "URDF must not reference external mesh assets"
    )
    for geom in urdf_root.findall(".//geometry"):
        kinds = {child.tag for child in geom}
        assert kinds <= {"box", "cylinder", "sphere"}, (
            f"non-primitive geometry: {kinds}"
        )
