"""Residential worldbody environment tests (Mission 004, Task 9).

Loads the worldbody fragment from simulation.environments.residential through
mujoco and asserts geometry presence, world-DB-traced dimensions,
materials/collision geoms, provisional labels and assumption completeness.

The MJCF file on disk (simulation/mujoco/atlas01.xml) is never edited: the
worldbody is loaded as an in-memory model only, and the file hash is checked
before and after loading.

Geometric tolerance: world-DB-traced linear dimensions are compared within
DIM_TOLERANCE_M = 0.01 m (1 cm; modelling / rounding tolerance). World DB
values are exact printed code requirements, so this tolerance only absorbs
fragment modelling, not source deviation.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

import mujoco
import numpy as np
import pytest

from simulation.environments.residential import (
    RESIDENTIAL_ASSUMPTIONS,
    build_residential_worldbody,
    load_residential_environment,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
APARTMENT_DB = REPO_ROOT / "K1" / "world_database" / "residential" / "apartment.json"
MJCF = REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"

DIM_TOLERANCE_M = 0.01
ANGLE_TOLERANCE_DEG = 0.2

# Robot-number keys that must NOT appear in the residential env module.
_ROBOT_NUMBER_KEYS = (
    "height_m",
    "robot_height",
    "foot_length_m",
    "foot_width_m",
    "foot",
    "torso",
    "pelvis",
)


def _load_json(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _wrap(fragment: str) -> str:
    return (
        '<mujoco model="residential">\n'
        '  <compiler angle="radian"/>\n'
        '  <option timestep="0.002" gravity="0 0 -9.81"/>\n'
        + fragment
        + "\n</mujoco>\n"
    )


def _load_model(fragment: str) -> mujoco.MjModel:
    with tempfile.NamedTemporaryFile(
        "w", suffix=".xml", delete=False, encoding="utf-8"
    ) as fh:
        fh.write(_wrap(fragment))
        path = fh.name
    try:
        return mujoco.MjModel.from_xml_path(path)
    finally:
        os.unlink(path)


@pytest.fixture
def residential_model(cfg):
    """A freshly loaded mujoco model from the residential worldbody fragment."""
    return _load_model(build_residential_worldbody(cfg))


def _geom_id(model, name: str) -> int:
    gid = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name))
    assert gid >= 0, f"geom {name!r} not found in the residential worldbody"
    return gid


def _rotate_vector_by_quat(vector, quat):
    """Rotate a 3-vector by a unit quaternion (w, x, y, z)."""
    v = np.asarray(vector, dtype=float)
    w = float(quat[0])
    xyz = np.asarray(quat[1:], dtype=float)
    return v + 2.0 * np.cross(xyz, np.cross(xyz, v) + w * v)


def _tilt_from_up(quat) -> float:
    """Degrees the local +Z axis is tilted from world +Z."""
    normal = _rotate_vector_by_quat(np.array([0.0, 0.0, 1.0]), quat)
    normal = normal / np.linalg.norm(normal)
    cos_angle = float(np.clip(normal[2], -1.0, 1.0))
    return float(math.degrees(math.acos(cos_angle)))


# ---------------------------------------------------------------- loading


def test_worldbody_parses_and_loads_via_mujoco(residential_model):
    model = residential_model
    assert model is not None
    assert model.ngeom > 0
    assert model.nbody > 0
    for name in (
        "res_wall_west",
        "res_wall_north",
        "res_wall_south",
        "res_wall_east_north",
        "res_wall_east_south",
        "res_door_01_panel",
        "res_corridor_floor",
        "res_corridor_turning",
        "res_ramp",
        "res_furniture_table",
        "res_furniture_chair",
        "res_furniture_sofa",
        "res_obstacle_box",
        "res_obstacle_rug",
    ):
        assert _geom_id(model, name) >= 0
    for i in range(3):
        assert _geom_id(model, f"res_stair_step_{i}") >= 0


# ------------------------------------------------- world-DB-traced dims


def test_door_dimensions_match_world_db(residential_model):
    db = _load_json(APARTMENT_DB)
    door = db["properties"]["doors"]
    width_db = float(door["width"]["value"])  # 0.9 m
    height_db = float(door["height"]["value"])  # 2.0 m
    gid = _geom_id(residential_model, "res_door_01_panel")
    size = [float(v) for v in residential_model.geom_size[gid]]
    width = 2.0 * size[1]  # door swings about Z; leaf width runs along Y
    height = 2.0 * size[2]
    assert width == pytest.approx(width_db, abs=DIM_TOLERANCE_M)
    assert height == pytest.approx(height_db, abs=DIM_TOLERANCE_M)


def test_corridor_dimensions_match_world_db(residential_model):
    db = _load_json(APARTMENT_DB)
    corridors = db["properties"]["corridors"]
    width_db = float(corridors["width"]["value"])  # 1.5 m
    turning_db = float(corridors["turning_clearance"]["value"])  # 1.5 m
    gid = _geom_id(residential_model, "res_corridor_floor")
    width = 2.0 * float(residential_model.geom_size[gid][1])
    assert width == pytest.approx(width_db, abs=DIM_TOLERANCE_M)
    gid = _geom_id(residential_model, "res_corridor_turning")
    size = [float(v) for v in residential_model.geom_size[gid]]
    assert 2.0 * size[0] == pytest.approx(turning_db, abs=DIM_TOLERANCE_M)
    assert 2.0 * size[1] == pytest.approx(turning_db, abs=DIM_TOLERANCE_M)


def test_stair_dimensions_match_world_db(residential_model):
    db = _load_json(APARTMENT_DB)
    stairs = db["properties"]["stairs"]
    rise_db = float(stairs["rise"]["value"])  # 0.15 m
    tread_db = float(stairs["tread"]["value"])  # 0.30 m
    width_db = float(stairs["width"]["value"])  # 1.25 m
    for i in range(3):
        gid = _geom_id(residential_model, f"res_stair_step_{i}")
        sx, sy, sz = (float(v) for v in residential_model.geom_size[gid])
        assert 2.0 * sz == pytest.approx(rise_db, abs=DIM_TOLERANCE_M)
        assert 2.0 * sx == pytest.approx(tread_db, abs=DIM_TOLERANCE_M)
        assert 2.0 * sy == pytest.approx(width_db, abs=DIM_TOLERANCE_M)
    # no fourth step: the step count is a fixed synthetic choice
    gid = int(
        mujoco.mj_name2id(
            residential_model, mujoco.mjtObj.mjOBJ_GEOM, "res_stair_step_3"
        )
    )
    assert gid < 0


def test_ramp_gradient_matches_world_db(residential_model):
    db = _load_json(APARTMENT_DB)
    gradient = str(db["properties"]["ramps"]["gradient"]["value"])  # "1:12"
    num, den = (float(v) for v in gradient.split(":"))
    expected_tan = num / den
    expected_deg = math.degrees(math.atan(expected_tan))
    gid = _geom_id(residential_model, "res_ramp")
    tilt = _tilt_from_up(residential_model.geom_quat[gid])
    assert tilt == pytest.approx(expected_deg, abs=ANGLE_TOLERANCE_DEG)
    assert abs(math.tan(math.radians(tilt)) - expected_tan) < 1e-3


# ---------------------------------------------------------------- materials


def test_floor_material_named_and_collision_geoms_present(residential_model):
    model = residential_model
    mat_id = int(
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_MATERIAL, "res_clay_tile")
    )
    assert mat_id >= 0, "floor material res_clay_tile is not named in the model"
    # res_floor removed: floor is provided by canonical atlas01.xml
    # Verify a fragment geom still uses res_clay_tile material and is a collision geom
    corridor_id = _geom_id(model, "res_corridor_floor")
    assert int(model.geom_matid[corridor_id]) == mat_id
    assert int(model.geom_conaffinity[corridor_id]) == 1
    assert bool(np.any(model.geom_conaffinity[:] == 1))
    assert bool(np.any(model.geom_contype[:] == 1))


def test_residential_assumptions_non_empty():
    assert RESIDENTIAL_ASSUMPTIONS
    assumptions = RESIDENTIAL_ASSUMPTIONS["assumptions"]
    assert assumptions
    for key, value in assumptions.items():
        assert value.get("provenance"), f"{key}: missing provenance"
        assert value.get("replacement_trigger", "").strip(), (
            f"{key}: missing replacement trigger"
        )


def test_residential_assumptions_flag_synthetic_items():
    assumptions = RESIDENTIAL_ASSUMPTIONS["assumptions"]
    assert assumptions["floor_friction"]["synthetic"] is True
    assert assumptions["floor_roughness"]["synthetic"] is True
    assert assumptions["furniture"]["synthetic"] is True
    assert assumptions["obstacles"]["synthetic"] is True


# ------------------------------------------------------------ no robot keys


def test_no_robot_number_keys_in_env_module():
    import simulation.environments.residential as mod

    namespace = vars(mod)
    for key in _ROBOT_NUMBER_KEYS:
        assert key not in namespace, f"robot-number key {key!r} in env module"
    for key in RESIDENTIAL_ASSUMPTIONS["assumptions"]:
        assert "robot" not in key.lower(), f"robot-number assumption key {key!r}"


# ------------------------------------------------------- MJCF untouched on disk


def test_loading_environment_leaves_mjcf_on_disk_untouched():
    before = hashlib.sha256(MJCF.read_bytes()).hexdigest()
    for _ in range(3):
        fragment = build_residential_worldbody({})
        _load_model(fragment)
    after = hashlib.sha256(MJCF.read_bytes()).hexdigest()
    assert before == after


# ---------------------------------------------------------------- determinism


def test_build_residential_worldbody_is_deterministic():
    first = build_residential_worldbody({})
    second = build_residential_worldbody({})
    assert first == second
    assert "<worldbody>" in first and "</worldbody>" in first
    assert "<asset>" in first and "</asset>" in first


# ----------------------------------------------- composite integration tests

# Canonical robot geometry present in the composite (from atlas01.xml).
_ROBOT_GEOM_NAMES = (
    "floor",
    "pelvis_collision",
    "torso_link_collision",
    "head_collision",
    "right_foot_link_collision",
    "left_foot_link_collision",
)

# Residential environment geometry contributed by the fragment.
_ENVIRONMENT_GEOM_NAMES = (
    "res_wall_west",
    "res_wall_north",
    "res_wall_south",
    "res_wall_east_north",
    "res_wall_east_south",
    "res_door_01_panel",
    "res_corridor_floor",
    "res_corridor_turning",
    "res_ramp",
    "res_furniture_table",
    "res_furniture_chair",
    "res_furniture_sofa",
    "res_obstacle_box",
    "res_obstacle_rug",
) + tuple(f"res_stair_step_{i}" for i in range(3))


def test_composite_model_loads_and_compiles(cfg):
    """The composite (canonical robot + residential worldbody) loads and
    compiles via mujoco with no error."""
    model = load_residential_environment(cfg)
    assert model is not None
    assert model.ngeom > 0
    assert model.nbody > 0


def test_composite_preserves_robot_joint_and_actuator_counts(cfg):
    """Robot joint count matches the canonical model (25 hinge + 1 free) and
    robot actuator count matches the canonical model (25 motors).

    The composite carries one extra environment joint (the residential door
    hinge), so robot joints are compared by name against the canonical model
    rather than by total njnt."""
    composite = load_residential_environment(cfg)
    canonical = mujoco.MjModel.from_xml_path(str(MJCF))

    def object_names(model, objtype, count):
        return {mujoco.mj_id2name(model, objtype, i) for i in range(count)}

    composite_joints = object_names(
        composite, mujoco.mjtObj.mjOBJ_JOINT, composite.njnt
    )
    canonical_joints = object_names(
        canonical, mujoco.mjtObj.mjOBJ_JOINT, canonical.njnt
    )
    assert canonical_joints <= composite_joints
    assert (
        len(composite_joints & canonical_joints) == canonical.njnt
    )  # 25 hinge + 1 free
    assert composite.nu == canonical.nu  # 25 motors; environment adds none


def test_composite_has_no_duplicate_names(cfg):
    """No duplicate names across geoms, bodies, joints or sensors in the
    composite model (MuJoCo requires unique names per object type)."""
    model = load_residential_environment(cfg)

    def object_names(objtype, count):
        return [mujoco.mj_id2name(model, objtype, i) for i in range(count)]

    for objtype, count in (
        (mujoco.mjtObj.mjOBJ_GEOM, model.ngeom),
        (mujoco.mjtObj.mjOBJ_BODY, model.nbody),
        (mujoco.mjtObj.mjOBJ_JOINT, model.njnt),
        (mujoco.mjtObj.mjOBJ_SENSOR, model.nsensor),
    ):
        observed = object_names(objtype, count)
        assert all(name is not None for name in observed)
        assert len(set(observed)) == len(observed), f"duplicate {objtype} names"


def test_robot_and_environment_geoms_coexist(cfg):
    """Robot geometry and environment geometry are both present in the
    composite model."""
    model = load_residential_environment(cfg)
    for name in _ROBOT_GEOM_NAMES + _ENVIRONMENT_GEOM_NAMES:
        assert int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name)) >= 0, (
            f"geom {name!r} missing from composite"
        )


def test_zero_control_stepping_advances_time_without_nan(cfg):
    """Zero-control simulation: mj_step advances data.time and produces no
    NaN in qpos/qvel/qacc over 100 steps with no control applied."""
    model = load_residential_environment(cfg)
    data = mujoco.MjData(model)
    n_steps = 100
    for _ in range(n_steps):
        mujoco.mj_step(model, data)
    assert data.time == pytest.approx(n_steps * model.opt.timestep, rel=1e-6)
    assert not np.any(np.isnan(data.qpos))
    assert not np.any(np.isnan(data.qvel))
    assert not np.any(np.isnan(data.qacc))
    # No control was applied at any step.
    assert np.all(data.ctrl == 0.0)


def test_zero_control_stepping_is_not_balance_validation(cfg):
    """Successful zero-control stepping is NOT standing or balance validation.

    It only verifies the composite runs cleanly: no control is applied, so the
    robot falls under gravity and settles onto the floor. Passing says nothing
    about balance."""
    model = load_residential_environment(cfg)
    data = mujoco.MjData(model)
    mujoco.mj_step(model, data)
    assert data.time == pytest.approx(model.opt.timestep)


def test_composite_loading_is_deterministic(cfg):
    """Two composites built from the same inputs produce equal model
    geometry (counts and per-geom rows)."""

    def geom_rows(model):
        rows = []
        for i in range(model.ngeom):
            name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, i)
            rows.append(
                (
                    name,
                    [float(v) for v in model.geom_size[i]],
                    [float(v) for v in model.geom_pos[i]],
                )
            )
        return rows

    first = load_residential_environment(cfg)
    second = load_residential_environment(cfg)
    assert first.ngeom == second.ngeom
    assert first.nbody == second.nbody
    assert first.njnt == second.njnt
    assert first.nu == second.nu
    assert first.nmat == second.nmat
    assert first.nsensor == second.nsensor
    assert geom_rows(first) == geom_rows(second)


def test_composite_construction_leaves_atlas01_xml_byte_identical(cfg):
    """atlas01.xml is read-only: its hash is unchanged before and after
    composite construction (byte-for-byte identical on disk)."""
    before = hashlib.sha256(MJCF.read_bytes()).hexdigest()
    load_residential_environment(cfg)
    load_residential_environment(cfg)
    after = hashlib.sha256(MJCF.read_bytes()).hexdigest()
    assert before == after
