"""Environment imperfection models: friction, slope, terrain geometry and payload.

Covers friction application, slope application, terrain geometry application,
payload application, independent configurability, provenance classification,
determinism and config-unchanged.

The generated MJCF file on disk is never edited; variation is applied to the
loaded model object in memory only.
"""

from __future__ import annotations

import hashlib
import math

import atlas_core
import mujoco
import numpy as np
import pytest

from simulation.environments import (
    FRICTION_NOMINAL,
    apply_all_environment_variations,
    apply_friction,
    apply_payload,
    apply_slope,
    apply_terrain_geometry,
    environment_provenance,
)

MJCF = atlas_core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"
CONFIG = atlas_core.REPO_ROOT / "requirements" / "atlas01_config.json"
FLOOR_GEOM_NAME = "floor"


@pytest.fixture
def fresh_model():
    """A freshly loaded MJCF model (tests mutate the model in place)."""
    return mujoco.MjModel.from_xml_path(str(MJCF))


def _config_hash():
    return hashlib.sha256(CONFIG.read_bytes()).hexdigest()


def _floor_id(model):
    return int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, FLOOR_GEOM_NAME))


def _body_id(model, link):
    return int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, link))


def _rotate_vector_by_quat(vector, quat):
    """Rotate a 3-vector by a unit quaternion (w, x, y, z)."""
    v = np.asarray(vector, dtype=float)
    w = float(quat[0])
    xyz = np.asarray(quat[1:], dtype=float)
    return v + 2.0 * np.cross(xyz, np.cross(xyz, v) + w * v)


def _tilt_of_floor_normal_from_up(model):
    """Degrees the floor plane normal is tilted from +Z."""
    quat = model.geom_quat[_floor_id(model)]
    normal = _rotate_vector_by_quat(np.array([0.0, 0.0, 1.0]), quat)
    normal = normal / np.linalg.norm(normal)
    cos_angle = float(np.clip(normal[2], -1.0, 1.0))
    return float(math.degrees(math.acos(cos_angle)))


# ---------------------------------------------------------------- friction


def test_friction_nominal_is_derived_from_config():
    assert FRICTION_NOMINAL == tuple(float(v) for v in [1.0, 0.5, 0.1])
    assert FRICTION_NOMINAL == (1.0, 0.5, 0.1)


def test_friction_applied_absolutely_to_floor_geom(fresh_model):
    model = fresh_model
    floor_id = _floor_id(model)
    before = model.geom_friction[floor_id].copy()
    applied = apply_friction(
        model, {"friction_slide": 0.8, "friction_spin": 0.25, "friction_roll": 0.05}
    )
    after = model.geom_friction[floor_id]
    assert np.allclose(after, [0.8, 0.25, 0.05])
    assert not np.allclose(after, before)
    assert applied["friction_applied"] == [0.8, 0.25, 0.05]
    assert applied["friction_nominal"] == [1.0, 0.5, 0.1]
    assert applied["floor_geom_id"] == floor_id


def test_friction_multiplier_references_nominal(fresh_model):
    model = fresh_model
    apply_friction(model, {"multiplier": 2.0})
    assert np.allclose(model.geom_friction[_floor_id(model)], [2.0, 1.0, 0.2])


def test_friction_per_axis_multiplier_leaves_other_axes_nominal(fresh_model):
    model = fresh_model
    apply_friction(model, {"friction_spin_multiplier": 3.0})
    friction = model.geom_friction[_floor_id(model)]
    assert friction[0] == 1.0  # slide nominal
    assert friction[1] == 1.5  # spin 0.5 * 3
    assert friction[2] == 0.1  # roll nominal


# ---------------------------------------------------------------- slope


def test_slope_tilts_ground_plane_by_specified_degrees(fresh_model):
    model = fresh_model
    assert _tilt_of_floor_normal_from_up(model) == pytest.approx(0.0, abs=1e-6)
    result = apply_slope(model, 12.0)
    tilt = _tilt_of_floor_normal_from_up(model)
    assert tilt == pytest.approx(12.0, abs=1e-6)
    assert result["slope_deg"] == 12.0
    assert result["floor_geom_id"] == _floor_id(model)
    assert result["rotation_applied"]  # rotation matrix returned
    assert not np.allclose(model.geom_quat[_floor_id(model)], [1.0, 0.0, 0.0, 0.0])


def test_slope_negative_and_zero(fresh_model):
    model = fresh_model
    apply_slope(model, -8.0)
    assert _tilt_of_floor_normal_from_up(model) == pytest.approx(8.0, abs=1e-6)
    other = mujoco.MjModel.from_xml_path(str(MJCF))
    apply_slope(other, 0.0)
    assert _tilt_of_floor_normal_from_up(other) == pytest.approx(0.0, abs=1e-6)


# ---------------------------------------------------------------- terrain


def test_terrain_geometry_box_modifies_floor_type_and_size(fresh_model):
    model = fresh_model
    floor_id = _floor_id(model)
    before_size = model.geom_size[floor_id].copy()
    result = apply_terrain_geometry(
        model, {"type": "box", "size": [4.0, 4.0, 0.4], "height": 0.4}
    )
    assert result["terrain_type"] == "box"
    assert int(model.geom_type[floor_id]) == int(mujoco.mjtGeom.mjGEOM_BOX)
    # size is full [x, y, height] converted to half-sizes; height overrides z
    assert np.allclose(model.geom_size[floor_id], [2.0, 2.0, 0.2])
    assert not np.allclose(model.geom_size[floor_id], before_size)
    assert result["geom_type"] == int(mujoco.mjtGeom.mjGEOM_BOX)


def test_terrain_geometry_plane_default(fresh_model):
    model = fresh_model
    result = apply_terrain_geometry(model, {"type": "plane"})
    assert result["terrain_type"] == "plane"
    assert int(model.geom_type[_floor_id(model)]) == int(mujoco.mjtGeom.mjGEOM_PLANE)


def test_terrain_geometry_height_only_converts_to_half_size(fresh_model):
    model = fresh_model
    apply_terrain_geometry(model, {"type": "box", "height": 0.6})
    assert np.allclose(model.geom_size[_floor_id(model)][2], 0.3)


def test_terrain_geometry_unknown_type_raises(fresh_model):
    model = fresh_model
    with pytest.raises(ValueError, match="unknown terrain type"):
        apply_terrain_geometry(model, {"type": "volcano"})


# ---------------------------------------------------------------- payload


def test_payload_adds_mass_to_specified_link(fresh_model):
    model = fresh_model
    torso_id = _body_id(model, "torso_link")
    before = float(model.body_mass[torso_id])
    result = apply_payload(model, {"mass_kg": 2.0, "link": "torso_link"})
    assert result["applied"] is True
    assert result["body_id"] == torso_id
    assert result["link"] == "torso_link"
    assert result["mass_added_kg"] == 2.0
    assert result["previous_mass_kg"] == before
    assert result["new_mass_kg"] == pytest.approx(before + 2.0)
    assert float(model.body_mass[torso_id]) == pytest.approx(before + 2.0)
    # point mass at the link COM adds no inertia about that COM
    assert result["inertia_changed"] is False


def test_payload_hand_link(fresh_model):
    model = fresh_model
    hand_id = _body_id(model, "right_hand_link")
    before = float(model.body_mass[hand_id])
    apply_payload(model, {"mass_kg": 3.0, "link": "right_hand_link"})
    assert float(model.body_mass[hand_id]) == pytest.approx(before + 3.0)


def test_payload_unknown_link_raises(fresh_model):
    model = fresh_model
    with pytest.raises(ValueError, match="not found in the model"):
        apply_payload(model, {"mass_kg": 1.0, "link": "does_not_exist"})


def test_payload_missing_keys_raises(fresh_model):
    model = fresh_model
    with pytest.raises(ValueError, match="must contain"):
        apply_payload(model, {"mass_kg": 1.0})


def test_payload_negative_mass_raises(fresh_model):
    model = fresh_model
    with pytest.raises(ValueError):
        apply_payload(model, {"mass_kg": -1.0, "link": "torso_link"})


# ---------------------------------------------------------------- independent configurability


def test_environment_variations_are_independently_configurable(fresh_model):
    model = fresh_model
    floor_id = _floor_id(model)
    torso_id = _body_id(model, "torso_link")
    before = {
        "friction": model.geom_friction[floor_id].copy(),
        "quat": model.geom_quat[floor_id].copy(),
        "type": int(model.geom_type[floor_id]),
        "size": model.geom_size[floor_id].copy(),
        "mass": float(model.body_mass[torso_id]),
    }

    # friction only: slope/terrain/payload untouched
    apply_friction(model, {"friction_slide": 0.3})
    assert model.geom_friction[floor_id][0] == 0.3
    assert np.allclose(model.geom_quat[floor_id], before["quat"])
    assert int(model.geom_type[floor_id]) == before["type"]
    assert float(model.body_mass[torso_id]) == before["mass"]

    # all-together: each aspect applied independently
    model2 = mujoco.MjModel.from_xml_path(str(MJCF))
    floor_id2 = _floor_id(model2)
    torso_id2 = _body_id(model2, "torso_link")
    mass_before2 = float(model2.body_mass[torso_id2])
    out = apply_all_environment_variations(
        model2,
        {
            "friction": {"multiplier": 2.0},
            "slope_deg": 10.0,
            "terrain": {"type": "box", "height": 0.4},
            "payload": {"mass_kg": 1.5, "link": "torso_link"},
        },
    )
    assert set(out) == {"friction", "slope", "terrain", "payload"}
    assert np.allclose(model2.geom_friction[floor_id2], [2.0, 1.0, 0.2])
    assert _tilt_of_floor_normal_from_up(model2) == pytest.approx(10.0, abs=1e-6)
    assert int(model2.geom_type[floor_id2]) == int(mujoco.mjtGeom.mjGEOM_BOX)
    assert float(model2.body_mass[torso_id2]) == pytest.approx(mass_before2 + 1.5)


def test_apply_all_empty_spec_is_noop(fresh_model):
    model = fresh_model
    floor_id = _floor_id(model)
    torso_id = _body_id(model, "torso_link")
    before = {
        "friction": model.geom_friction[floor_id].copy(),
        "quat": model.geom_quat[floor_id].copy(),
        "size": model.geom_size[floor_id].copy(),
        "mass": float(model.body_mass[torso_id]),
    }
    out = apply_all_environment_variations(model, {})
    assert out == {}
    assert np.allclose(model.geom_friction[floor_id], before["friction"])
    assert np.allclose(model.geom_quat[floor_id], before["quat"])
    assert np.allclose(model.geom_size[floor_id], before["size"])
    assert float(model.body_mass[torso_id]) == before["mass"]


# ---------------------------------------------------------------- provenance


def test_environment_provenance_is_provisional_with_replacement_trigger():
    prov = environment_provenance()
    assert prov["classification"] == "provisional"
    assert prov["supplier_data"] is False
    assert prov["replacement_trigger"].strip()
    assert "supplier-measured" in prov["replacement_trigger"]
    assert prov["source"].strip()


# ---------------------------------------------------------------- determinism


def test_determinism_same_spec_same_model_modifications():
    spec = {
        "friction": {"multiplier": 1.5},
        "slope_deg": 7.0,
        "terrain": {"type": "box", "height": 0.3},
        "payload": {"mass_kg": 2.0, "link": "torso_link"},
    }
    first = mujoco.MjModel.from_xml_path(str(MJCF))
    second = mujoco.MjModel.from_xml_path(str(MJCF))
    apply_all_environment_variations(first, spec)
    apply_all_environment_variations(second, spec)
    fid1, fid2 = _floor_id(first), _floor_id(second)
    assert np.allclose(first.geom_friction[fid1], second.geom_friction[fid2])
    assert np.allclose(first.geom_quat[fid1], second.geom_quat[fid2])
    assert np.allclose(first.geom_size[fid1], second.geom_size[fid2])
    assert int(first.geom_type[fid1]) == int(second.geom_type[fid2])
    assert float(first.body_mass[_body_id(first, "torso_link")]) == float(
        second.body_mass[_body_id(second, "torso_link")]
    )


# ---------------------------------------------------------------- config-unchanged


def test_config_unchanged(fresh_model):
    before = _config_hash()
    apply_all_environment_variations(
        fresh_model,
        {
            "friction": {"multiplier": 2.0},
            "slope_deg": 10.0,
            "terrain": {"type": "box", "height": 0.4},
            "payload": {"mass_kg": 2.0, "link": "torso_link"},
        },
    )
    apply_friction(fresh_model, {"multiplier": 3.0})
    after = _config_hash()
    assert before == after
