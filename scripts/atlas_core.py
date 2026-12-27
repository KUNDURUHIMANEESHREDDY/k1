"""ATLAS-01 core model utilities.

Every number used here comes from requirements/atlas01_config.json. This module
only derives what the config states (kinematics, inertias, extents).

Conventions: SI units. Right-handed frames, +X forward, +Y robot-left, +Z up.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = REPO_ROOT / "requirements" / "atlas01_config.json"

GENERATED_BANNER = (
    "GENERATED FILE - DO NOT EDIT. Source: requirements/atlas01_config.json sha256={sha}"
)


# --------------------------------------------------------------------- config

_CONFIG_CACHE = {}


def load_config(path=None):
    path = Path(path) if path else DEFAULT_CONFIG
    key = str(path)
    cached = _CONFIG_CACHE.get(key)
    if cached is not None:
        return cached
    with open(path, encoding="utf-8") as fh:
        config = json.load(fh)
    _CONFIG_CACHE[key] = config
    return config


def config_sha256(path=None):
    path = Path(path) if path else DEFAULT_CONFIG
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ----------------------------------------------------------------- kinematics

def link_map(cfg):
    return {link["name"]: link for link in cfg["links"]}


def joint_map(cfg):
    return {joint["name"]: joint for joint in cfg["joints"]}


def joints_by_parent(cfg):
    out = {}
    for joint in cfg["joints"]:
        out.setdefault(joint["parent"], []).append(joint)
    return out


def topological_joints(cfg):
    """Joints ordered outward from the root link. Raises if the graph is not a tree."""
    children = joints_by_parent(cfg)
    root = cfg["frames"]["root_link"]
    order = []
    seen = {root}
    queue = [root]
    while queue:
        parent = queue.pop(0)
        for joint in children.get(parent, []):
            order.append(joint)
            seen.add(joint["child"])
            queue.append(joint["child"])
    if len(order) != len(cfg["joints"]):
        raise ValueError(
            "kinematic graph is not a single connected tree from root link "
            f"{root!r}: reached {len(order)} of {len(cfg['joints'])} joints"
        )
    return order


def rotation_about_axis(axis, angle):
    a = np.asarray(axis, dtype=float)
    n = np.linalg.norm(a)
    if n == 0.0:
        raise ValueError("rotation axis must be non-zero")
    a = a / n
    k = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
    return np.eye(3) + math.sin(angle) * k + (1.0 - math.cos(angle)) * (k @ k)


def rotation_rpy(rpy):
    """URDF fixed-axis roll-pitch-yaw: R = Rz(yaw) @ Ry(pitch) @ Rx(roll)."""
    roll, pitch, yaw = rpy
    return (
        rotation_about_axis([0, 0, 1], yaw)
        @ rotation_about_axis([0, 1, 0], pitch)
        @ rotation_about_axis([1, 0, 0], roll)
    )


def quat_from_rpy(rpy):
    """Unit quaternion (w, x, y, z) from the same roll-pitch-yaw as rotation_rpy."""
    roll, pitch, yaw = [0.5 * float(v) for v in rpy]
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    return (
        cr * cp * cy + sr * sp * sy,
        sr * cp * cy - cr * sp * sy,
        cr * sp * cy + sr * cp * sy,
        cr * cp * sy - sr * sp * cy,
    )


def _homogeneous(rotation, translation):
    t = np.eye(4)
    t[:3, :3] = rotation
    t[:3, 3] = translation
    return t


def zero_pose_transforms(cfg):
    """World 4x4 transform of every link at the zero configuration, root link at the origin."""
    transforms = {cfg["frames"]["root_link"]: np.eye(4)}
    for joint in topological_joints(cfg):
        local = _homogeneous(
            rotation_rpy(joint.get("rpy_rad", [0.0, 0.0, 0.0])),
            joint["origin_m"],
        )
        transforms[joint["child"]] = transforms[joint["parent"]] @ local
    return transforms


# ----------------------------------------------------------------- primitives

_SUPPORTED_SHAPES = ("box", "cylinder", "sphere")


def primitive_rotation(prim):
    return rotation_rpy(prim.get("rpy", [0.0, 0.0, 0.0]))


def primitive_volume(prim):
    kind = prim["type"]
    if kind == "box":
        return float(np.prod(np.asarray(prim["size"], dtype=float)))
    if kind == "cylinder":
        return math.pi * float(prim["radius"]) ** 2 * float(prim["length"])
    if kind == "sphere":
        return 4.0 / 3.0 * math.pi * float(prim["radius"]) ** 3
    raise ValueError(f"unsupported primitive type {kind!r}; allowed: {_SUPPORTED_SHAPES}")


def primitive_inertia_local(prim, mass):
    """3x3 inertia about the primitive centroid, expressed in the primitive axes."""
    kind = prim["type"]
    if kind == "box":
        sx, sy, sz = [float(v) for v in prim["size"]]
        return mass / 12.0 * np.diag([sy * sy + sz * sz, sx * sx + sz * sz, sx * sx + sy * sy])
    if kind == "cylinder":
        r, length = float(prim["radius"]), float(prim["length"])
        lateral = mass * (3.0 * r * r + length * length) / 12.0
        return np.diag([lateral, lateral, 0.5 * mass * r * r])
    if kind == "sphere":
        r = float(prim["radius"])
        return np.eye(3) * (0.4 * mass * r * r)
    raise ValueError(f"unsupported primitive type {kind!r}")


def primitive_world_aabb(prim, world):
    """Axis-aligned bounding box (min, max) of a primitive in world coordinates."""
    centre = world[:3, :3] @ np.asarray(prim["origin"], dtype=float) + world[:3, 3]
    rot = world[:3, :3] @ primitive_rotation(prim)
    if prim["type"] == "box":
        half = np.abs(rot) @ (np.asarray(prim["size"], dtype=float) / 2.0)
    elif prim["type"] == "cylinder":
        r = float(prim["radius"])
        axis = rot @ np.array([0.0, 0.0, 1.0])
        half = r * np.sqrt(np.clip(1.0 - axis * axis, 0.0, None)) + 0.5 * float(prim["length"]) * np.abs(axis)
    elif prim["type"] == "sphere":
        half = np.full(3, float(prim["radius"]))
    else:
        raise ValueError(f"unsupported primitive type {prim['type']!r}")
    return centre - half, centre + half


# ------------------------------------------------------------------ inertials

def primitive_contains(prim, local_point, tolerance=0.0):
    """True when a point expressed in the link frame lies inside the visual primitive."""
    p = np.asarray(local_point, dtype=float) - np.asarray(prim["origin"], dtype=float)
    q = primitive_rotation(prim).T @ p
    if prim["type"] == "box":
        half = np.asarray(prim["size"], dtype=float) / 2.0
        return bool(np.all(np.abs(q) <= half + tolerance))
    if prim["type"] == "sphere":
        return bool(np.linalg.norm(q) <= float(prim["radius"]) + tolerance)
    if prim["type"] == "cylinder":
        radial = float(np.hypot(q[0], q[1]))
        return bool(radial <= float(prim["radius"]) + tolerance and abs(q[2]) <= float(prim["length"]) / 2.0 + tolerance)
    raise ValueError(f"unsupported primitive type {prim['type']!r}")


def link_inertial(link):
    """Mass, centre of mass and inertia tensor derived from the collision primitives.

    The declared link mass is spread over the link collision primitives in
    proportion to their volume (uniform density). This is an ESTIMATE, never a
    measured property.
    """
    prims = link["collision"]
    volumes = [primitive_volume(p) for p in prims]
    total_volume = sum(volumes)
    if total_volume <= 0.0:
        raise ValueError(f"link {link['name']!r} has zero-volume collision primitives")
    total_mass = float(link["mass_kg"])
    com = np.zeros(3)
    for prim, volume in zip(prims, volumes):
        com += (total_mass * volume / total_volume) * np.asarray(prim["origin"], dtype=float)
    inertia = np.zeros((3, 3))
    for prim, volume in zip(prims, volumes):
        mass = total_mass * volume / total_volume
        centre = np.asarray(prim["origin"], dtype=float)
        rot = primitive_rotation(prim)
        about_centroid = rot @ primitive_inertia_local(prim, mass) @ rot.T
        offset = centre - com
        inertia += about_centroid + mass * (float(offset @ offset) * np.eye(3) - np.outer(offset, offset))
    return {"mass_kg": total_mass, "com_m": com, "inertia_kg_m2": inertia}


# ---------------------------------------------------------------- whole model

def model_metrics(cfg):
    """Totals and extents of the zero-pose model expressed in the root frame."""
    transforms = zero_pose_transforms(cfg)
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    total_mass = 0.0
    weighted = np.zeros(3)
    for link in cfg["links"]:
        world = transforms[link["name"]]
        inertial = link_inertial(link)
        com_world = world[:3, :3] @ inertial["com_m"] + world[:3, 3]
        total_mass += inertial["mass_kg"]
        weighted += inertial["mass_kg"] * com_world
        for prim in link["visual"]:
            prim_lo, prim_hi = primitive_world_aabb(prim, world)
            lo = np.minimum(lo, prim_lo)
            hi = np.maximum(hi, prim_hi)
    return {
        "transforms": transforms,
        "total_mass_kg": total_mass,
        "com_m": weighted / total_mass,
        "min_m": lo,
        "max_m": hi,
        "height_m": float(hi[2] - lo[2]),
    }


def root_height_offset(cfg):
    """Root link height above the ground plane at the zero pose (from geometry, not typed in)."""
    metrics = model_metrics(cfg)
    return float(-metrics["min_m"][2])