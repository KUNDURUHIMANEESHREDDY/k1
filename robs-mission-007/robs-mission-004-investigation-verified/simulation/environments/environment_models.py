"""Configurable environment imperfection models for ATLAS-01 (Mission 004, Task 8).

Applies friction, slope, terrain geometry and payload variations to an
in-memory MuJoCo model. The runner's ``terrain_variation`` block flows into
these functions through a bridge hook
(``experiments.runner.controller_bridge.apply_environment_variation``).
Nominal floor friction is read at runtime from
``requirements/atlas01_config.json`` (``simulation_defaults.floor_friction``);
every other value comes from the variation specification at runtime. Nothing is
hard-coded and the generated MJCF file is never edited -- modifications are made
to the loaded model object in memory only.

All environment values are provisional (no supplier data for floor/terrain
characteristics) with an explicit replacement trigger.

Public API:
    FRICTION_NOMINAL
    apply_friction
    apply_slope
    apply_terrain_geometry
    apply_payload
    apply_all_environment_variations
    environment_provenance
    load_config
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

FLOOR_GEOM_NAME = "floor"
_ALLOWED_TERRAIN_TYPES = ("plane", "box", "ramp")


def load_config():
    """Load the canonical robot config (single source of truth)."""
    return core.load_config()


def _nominal_friction(cfg=None):
    """Nominal floor friction [slide, spin, roll] from config simulation_defaults."""
    cfg = cfg if cfg is not None else load_config()
    return tuple(float(v) for v in cfg["simulation_defaults"]["floor_friction"])


# Nominal floor friction derived from config, not hard-coded.
FRICTION_NOMINAL = _nominal_friction()


def _finite_nonnegative(value, name):
    value = float(value)
    if not np.isfinite(value) or value < 0.0:
        raise ValueError(f"{name} must be a finite non-negative number, got {value!r}")
    return value


def _floor_id(model):
    floor_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, FLOOR_GEOM_NAME))
    if floor_id < 0:
        raise ValueError(f"floor geom {FLOOR_GEOM_NAME!r} not found in the model")
    return floor_id


def _body_id(model, link):
    body_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, link))
    if body_id < 0:
        raise ValueError(f"link {link!r} not found in the model")
    return body_id


def _rotation_about_y(angle_rad):
    c = math.cos(angle_rad)
    s = math.sin(angle_rad)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=float)


def _quat_about_y(angle_rad):
    """Unit quaternion (w, x, y, z) for a rotation about +Y by angle_rad."""
    half = 0.5 * angle_rad
    return np.array([math.cos(half), 0.0, math.sin(half), 0.0], dtype=float)


def apply_friction(model, friction_spec=None):
    """Set the floor geom friction [slide, spin, roll] on the loaded model in memory.

    ``friction_spec`` may specify absolute values
    ``{friction_slide, friction_spin, friction_roll}``, per-axis multipliers
    relative to nominal ``{friction_slide_multiplier, friction_spin_multiplier,
    friction_roll_multiplier}``, or a single ``{"multiplier": x}`` applied to
    every nominal axis. Missing axes fall back to nominal. The nominal axis
    values come from ``requirements/atlas01_config.json``
    (``simulation_defaults.floor_friction``).

    Returns the floor geom id and the friction applied. The model is modified in
    place; the MJCF file on disk is not touched.
    """
    friction_spec = dict(friction_spec or {})
    floor_id = _floor_id(model)
    nominal = list(_nominal_friction())
    flat_multiplier = friction_spec.get("multiplier")
    if flat_multiplier is not None:
        flat_multiplier = _finite_nonnegative(flat_multiplier, "friction multiplier")
    applied = []
    for index, key in enumerate(("friction_slide", "friction_spin", "friction_roll")):
        nominal_value = nominal[index]
        if flat_multiplier is not None:
            value = nominal_value * flat_multiplier
        else:
            multiplier_key = f"{key}_multiplier"
            if key in friction_spec:
                value = _finite_nonnegative(friction_spec[key], key)
            elif multiplier_key in friction_spec:
                value = nominal_value * _finite_nonnegative(
                    friction_spec[multiplier_key], multiplier_key
                )
            else:
                value = nominal_value
        applied.append(value)
    model.geom_friction[floor_id] = applied
    return {
        "floor_geom_id": floor_id,
        "friction_applied": [float(v) for v in applied],
        "friction_nominal": [float(v) for v in nominal],
    }


def apply_slope(model, slope_deg):
    """Tilt the floor plane by ``slope_deg`` about the world +Y axis.

    Positive ``slope_deg`` tilts the floor normal toward +X, so the surface
    falls away in the +X (forward) direction. Returns the rotation matrix
    applied and the modified floor geom pose (position + quaternion). The floor
    geom is rotated in place; the MJCF file on disk is not touched.
    """
    slope_deg = float(slope_deg)
    if not np.isfinite(slope_deg):
        raise ValueError(f"slope_deg must be a finite number, got {slope_deg!r}")
    angle_rad = math.radians(slope_deg)
    rotation = _rotation_about_y(angle_rad)
    floor_id = _floor_id(model)
    model.geom_quat[floor_id] = _quat_about_y(angle_rad)
    return {
        "slope_deg": float(slope_deg),
        "rotation_applied": [[float(v) for v in row] for row in rotation],
        "floor_geom_id": floor_id,
        "floor_pos": [float(v) for v in model.geom_pos[floor_id]],
        "floor_quat": [float(v) for v in model.geom_quat[floor_id]],
    }


def apply_terrain_geometry(model, terrain_spec=None):
    """Modify the floor geometry per ``terrain_spec``.

    ``terrain_spec``: ``{"type": "plane"|"box"|"ramp", "size": [x, y, z],
    "height": float}``.
    - ``plane``: flat plane (default). ``size`` is [x_half, y_half, margin].
    - ``box``: box-shaped floor. ``size`` is full [x, y, height] converted to
      half-sizes; ``height`` overrides the z dimension.
    - ``ramp``: planar ramp surface (type stays ``plane``); its inclination is
      set separately with :func:`apply_slope`.

    Returns the floor geom id, type and size applied. Raises ``ValueError`` for
    an unknown terrain type or a missing floor geom -- terrain geometry
    modifications never fail silently.
    """
    terrain_spec = dict(terrain_spec or {})
    terrain_type = str(terrain_spec.get("type", "plane"))
    if terrain_type not in _ALLOWED_TERRAIN_TYPES:
        raise ValueError(
            f"unknown terrain type {terrain_type!r}; allowed: {_ALLOWED_TERRAIN_TYPES}"
        )
    floor_id = _floor_id(model)
    size = terrain_spec.get("size")
    height = terrain_spec.get("height")
    current = [float(v) for v in model.geom_size[floor_id]]
    if terrain_type == "plane":
        model.geom_type[floor_id] = mujoco.mjtGeom.mjGEOM_PLANE
        if size is not None:
            sx, sy = float(size[0]), float(size[1])
            sz = float(size[2]) if len(size) > 2 else current[2]
            model.geom_size[floor_id] = [sx, sy, sz]
    elif terrain_type == "box":
        model.geom_type[floor_id] = mujoco.mjtGeom.mjGEOM_BOX
        if size is not None:
            sx, sy = float(size[0]) / 2.0, float(size[1]) / 2.0
        else:
            sx, sy = current[0], current[1]
        if height is not None:
            sz = float(height) / 2.0
        elif size is not None and len(size) > 2:
            sz = float(size[2]) / 2.0
        else:
            sz = current[2]
        model.geom_size[floor_id] = [sx, sy, sz]
    else:  # ramp
        model.geom_type[floor_id] = mujoco.mjtGeom.mjGEOM_PLANE
        if size is not None:
            sx, sy = float(size[0]), float(size[1])
            sz = float(size[2]) if len(size) > 2 else current[2]
            model.geom_size[floor_id] = [sx, sy, sz]
    return {
        "floor_geom_id": floor_id,
        "terrain_type": terrain_type,
        "geom_type": int(model.geom_type[floor_id]),
        "geom_size": [float(v) for v in model.geom_size[floor_id]],
    }


def apply_payload(model, payload_spec=None):
    """Add payload mass to a specified link by modifying body mass/inertia in memory.

    ``payload_spec``: ``{"mass_kg": float, "link": str}`` (e.g. ``torso_link`` or
    a hand link). The payload is assumed to be concentrated at the link's centre
    of mass, so the link mass increases while the rotational inertia about the
    link COM is unchanged (a point mass at the COM contributes no inertia about
    that COM). No hardware measurement is fabricated.

    Returns the body id, link, mass added and the new total mass. The model is
    modified in place; the MJCF file on disk is not touched.
    """
    payload_spec = dict(payload_spec or {})
    if not payload_spec:
        return {
            "body_id": None,
            "link": None,
            "mass_added_kg": 0.0,
            "previous_mass_kg": None,
            "new_mass_kg": None,
            "inertia_changed": False,
            "applied": False,
        }
    if "mass_kg" not in payload_spec or "link" not in payload_spec:
        raise ValueError('payload_spec must contain "mass_kg" and "link"')
    mass_kg = _finite_nonnegative(payload_spec["mass_kg"], "payload mass_kg")
    link = str(payload_spec["link"])
    body_id = _body_id(model, link)
    previous_mass = float(model.body_mass[body_id])
    model.body_mass[body_id] = previous_mass + mass_kg
    # body_inertia is unchanged: a point mass at the link COM adds no inertia
    # about that COM.
    return {
        "body_id": body_id,
        "link": link,
        "mass_added_kg": float(mass_kg),
        "previous_mass_kg": previous_mass,
        "new_mass_kg": float(model.body_mass[body_id]),
        "inertia_changed": False,
        "applied": True,
    }


def apply_all_environment_variations(model, environment_spec=None):
    """Compose friction -> slope -> terrain -> payload in defined order.

    ``environment_spec`` may contain ``friction``, ``slope_deg``, ``terrain``
    and ``payload`` sub-specs. Each aspect is independently configurable; a
    missing sub-spec leaves that aspect at nominal (no modification). Returns a
    dict of per-stage results.
    """
    environment_spec = dict(environment_spec or {})
    results = {}
    if "friction" in environment_spec:
        results["friction"] = apply_friction(model, environment_spec["friction"])
    if "slope_deg" in environment_spec:
        results["slope"] = apply_slope(model, environment_spec["slope_deg"])
    if "terrain" in environment_spec:
        results["terrain"] = apply_terrain_geometry(model, environment_spec["terrain"])
    if "payload" in environment_spec:
        results["payload"] = apply_payload(model, environment_spec["payload"])
    return results


_PROVENANCE = {
    "classification": "provisional",
    "basis": (
        "assumed floor friction, slope, terrain geometry and payload parameters; "
        "no supplier data, no manufacturer specification, assumed design "
        "placeholders only"
    ),
    "supplier_data": False,
    "replacement_trigger": (
        "Replace with supplier-measured floor/terrain characteristics and "
        "payload inertias once hardware and the operating surface are selected. "
        "Config status is PROVISIONAL_DIGITAL_PROTOTYPE; no manufacturer "
        "specification exists for any environment parameter."
    ),
    "source": (
        "requirements/atlas01_config.json simulation_defaults.floor_friction "
        "(nominal friction) plus the runtime environment_spec (slope, terrain, "
        "payload)"
    ),
}


def environment_provenance():
    """Return the provenance classification for environment values.

    Environment values are provisional: no supplier data exists for floor or
    terrain characteristics, with an explicit replacement trigger.
    """
    return dict(_PROVENANCE)


__all__ = [
    "FRICTION_NOMINAL",
    "apply_all_environment_variations",
    "apply_friction",
    "apply_payload",
    "apply_slope",
    "apply_terrain_geometry",
    "environment_provenance",
    "load_config",
]
