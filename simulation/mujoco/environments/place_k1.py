"""Place K1 at the Hyderabad pilot world origin using the shared transform.

Imports coordinate_transform.py (Task 3) -- the single shared lat/lon -> local
metric transform used by every K1 subsystem (M2 reconstruction, M3 world
loader, M5 viz sync). No per-simulator lat/lon interpretation.

Places the K1 pelvis at the world origin:
forward_transform(Hyderabad origin 17.385/78.4867/515) == local (0, 0, 0),
pelvis at (0, 0, hip_height 0.90 m) so the feet rest on the floor (z = 0).

Loads the additive pilot world (simulation/mujoco/environments/pilot_world.xml),
which assembles the read-only atlas01 robot with pilot terrain/collision
geoms, then verifies the placement.
"""

from __future__ import annotations

import sys
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_COORDS_DIR = _REPO_ROOT / "real_world" / "world_format" / "coordinates"
_PILOT_WORLD = _REPO_ROOT / "simulation" / "mujoco" / "environments" / "pilot_world.xml"

if str(_COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(_COORDS_DIR))

import coordinate_transform  # single shared transform (Task 3)

# Hyderabad pilot origin (reference_manifest.json / coordinate_spec.json).
LAT0 = coordinate_transform.ORIGIN_LAT_DEG
LON0 = coordinate_transform.ORIGIN_LON_DEG
H0 = coordinate_transform.ORIGIN_HEIGHT_M
# DD-02 root hip height (derived from leg geometry, atlas01_config.json).
HIP_HEIGHT_M = 0.90

FOOT_BODY_NAMES = ("right_foot_link", "left_foot_link")


def origin_local_m() -> tuple[float, float, float]:
    """Local metric coordinates of the Hyderabad pilot origin: (0, 0, 0)."""
    return coordinate_transform.forward_transform(LAT0, LON0, H0)


def _body_id(model, name: str) -> int:
    bid = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name))
    if bid < 0:
        raise ValueError(f"body {name!r} missing from the pilot world")
    return bid


def _foot_collision_geoms(model, body_name: str) -> list[int]:
    bid = _body_id(model, body_name)
    start = int(model.body_geomadr[bid])
    count = int(model.body_geomnum[bid])
    geoms = [
        gid
        for gid in range(start, start + count)
        if int(model.geom_contype[gid]) != 0 or int(model.geom_conaffinity[gid]) != 0
    ]
    if not geoms:
        raise ValueError(f"foot body {body_name!r} has no collision geom")
    return geoms


def place_k1_at_origin() -> dict:
    """Load the pilot world, place the K1 pelvis at the world origin, verify.

    The pelvis is placed at forward_transform(origin) + hip height, i.e. at
    (0, 0, 0.90 m), with zero rotation. Returns a placement report dict.
    """
    ox, oy, oz = origin_local_m()
    model = mujoco.MjModel.from_xml_path(str(_PILOT_WORLD))
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)

    pelvis_id = _body_id(model, "pelvis")
    root_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "root"))
    if root_id < 0:
        raise ValueError("root joint missing from the pilot world")
    qpos_adr = int(model.jnt_qposadr[root_id])
    # Freejoint qpos: [x, y, z, qw, qx, qy, qz]. Place the pelvis at the world
    # origin plus hip height, zero rotation.
    data.qpos[qpos_adr] = ox
    data.qpos[qpos_adr + 1] = oy
    data.qpos[qpos_adr + 2] = oz + HIP_HEIGHT_M
    data.qpos[qpos_adr + 3] = 1.0
    data.qpos[qpos_adr + 4] = 0.0
    data.qpos[qpos_adr + 5] = 0.0
    data.qpos[qpos_adr + 6] = 0.0
    mujoco.mj_forward(model, data)

    pelvis_pos = np.asarray(data.xpos[pelvis_id], dtype=float)
    floor_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor"))
    foot_lowest: dict[str, float] = {}
    foot_contact: dict[str, bool] = {}
    for foot_name in FOOT_BODY_NAMES:
        geoms = _foot_collision_geoms(model, foot_name)
        foot_lowest[foot_name] = min(
            float(data.geom_xpos[gid][2] - model.geom_size[gid][2]) for gid in geoms
        )
        contact = False
        for index in range(int(data.ncon)):
            contact_g = data.contact[index]
            g1, g2 = int(contact_g.geom1), int(contact_g.geom2)
            if g1 == floor_id:
                other = g2
            elif g2 == floor_id:
                other = g1
            else:
                continue
            if other in geoms:
                contact = True
                break
        foot_contact[foot_name] = contact

    verified = (
        abs(float(pelvis_pos[0]) - ox) < 1e-9
        and abs(float(pelvis_pos[1]) - oy) < 1e-9
        and abs(float(pelvis_pos[2]) - (oz + HIP_HEIGHT_M)) < 1e-9
        and all(v is not None and abs(v) < 1e-9 for v in foot_lowest.values())
        and all(foot_contact.values())
    )
    return {
        "local_origin_m": [float(ox), float(oy), float(oz)],
        "pelvis_position_m": [float(v) for v in pelvis_pos],
        "hip_height_m": HIP_HEIGHT_M,
        "foot_lowest_z_m": foot_lowest,
        "foot_floor_contact": foot_contact,
        "verified": bool(verified),
    }


def main() -> int:
    report = place_k1_at_origin()
    print("K1 pilot world placement report")
    print(
        "  local origin (forward_transform of Hyderabad origin):",
        report["local_origin_m"],
    )
    print("  pelvis position:", report["pelvis_position_m"])
    print("  foot lowest z:", report["foot_lowest_z_m"])
    print("  foot floor contact:", report["foot_floor_contact"])
    print("  verified:", report["verified"])
    return 0 if report["verified"] else 1


__all__ = ["HIP_HEIGHT_M", "main", "origin_local_m", "place_k1_at_origin"]

if __name__ == "__main__":
    raise SystemExit(main())
