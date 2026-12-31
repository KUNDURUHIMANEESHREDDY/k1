"""K1 position sync: MuJoCo pelvis -> visual layer (Google 3D Tiles).

Reads the pelvis (root) body transform from pilot_world.xml (Task 8 scene),
maps sim local metres to lat/lon/height with coordinate_transform.inverse_transform,
round-trips back through forward_transform (identity check), and drives
visual-layer K1 placement through Google3DTilesLayer.local_position_for.

One-way data flow: sim -> visual only. The visual layer never writes back to
physics. Google Photorealistic 3D Tiles is visualization-only; no tile-derived
physics geometry is ever produced here (reference_manifest.json restriction).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import mujoco  # type: ignore[import-untyped]

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PILOT_WORLD = _REPO_ROOT / "simulation" / "mujoco" / "environments" / "pilot_world.xml"
_TILES_DIR = _REPO_ROOT / "real_world" / "visualization" / "google_3d_tiles"
_COORDS_DIR = _REPO_ROOT / "real_world" / "world_format" / "coordinates"

for _dir in (_TILES_DIR, _COORDS_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

import coordinate_transform  # type: ignore[import]
import tiles_layer  # type: ignore[import]

PELVIS_BODY_NAME = "pelvis"
SYNC_TOLERANCE_M = 1e-6  # reference_manifest.json round_trip.tolerance_m


@dataclass(frozen=True)
class PelvisTransform:
    """Observed pelvis state from the sim (read-only)."""

    position_m: tuple[float, float, float]  # (x, y, z) local metres
    quaternion_wxyz: tuple[float, float, float, float]  # (w, x, y, z)


@dataclass(frozen=True)
class SyncResult:
    """One sim -> visual sync step; visual-only outputs."""

    sim_position_m: tuple[float, float, float]
    sim_quaternion_wxyz: tuple[float, float, float, float]
    lat_lon_height_m: tuple[float, float, float]
    round_trip_position_m: tuple[float, float, float]
    visual_position_m: tuple[float, float, float]
    round_trip_error_m: float
    sync_ok: bool


def load_model() -> mujoco.MjModel:
    """Load pilot_world.xml (read-only scene assembly, never edited)."""
    return mujoco.MjModel.from_xml_path(str(_PILOT_WORLD))


def reset_data(model: mujoco.MjModel) -> mujoco.MjData:
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    return data


def pelvis_transform(data: mujoco.MjData) -> PelvisTransform:
    """Read pelvis body position + orientation (quaternion wxyz) from sim data.

    Read-only: data.xpos / data.xquat are observed state, never written.
    """
    bid = int(mujoco.mj_name2id(data.model, mujoco.mjtObj.mjOBJ_BODY, PELVIS_BODY_NAME))
    if bid < 0:
        raise ValueError(f"pelvis body {PELVIS_BODY_NAME!r} missing from pilot world")
    pos = (
        float(data.xpos[bid][0]),
        float(data.xpos[bid][1]),
        float(data.xpos[bid][2]),
    )
    quat = (
        float(data.xquat[bid][0]),
        float(data.xquat[bid][1]),
        float(data.xquat[bid][2]),
        float(data.xquat[bid][3]),
    )
    return PelvisTransform(position_m=pos, quaternion_wxyz=quat)


def sync_k1_position(model: mujoco.MjModel, data: mujoco.MjData) -> SyncResult:
    """Sync visual K1 placement to the sim pelvis transform.

    sim (x,y,z) --inverse_transform--> lat/lon/height --forward_transform-->
    round-trip (x,y,z) ; lat/lon/height --tiles_layer.local_position_for-->
    visual (x,y,z).  Visual position must match sim position within
    SYNC_TOLERANCE_M.

    One-way: only reads sim state; never writes qpos/qvel or steps physics.
    """
    pelvis = pelvis_transform(data)
    x, y, z = pelvis.position_m

    # Sim local metres -> geographic (single shared transform).
    lat, lon, h = coordinate_transform.inverse_transform(x, y, z)

    # Round-trip identity check: geographic -> local metres again.
    rt_x, rt_y, rt_z = coordinate_transform.forward_transform(lat, lon, h)
    round_trip_error_m = max(abs(rt_x - x), abs(rt_y - y), abs(rt_z - z))

    # Visual layer consumes lat/lon and returns local metres for placement.
    visual_x, visual_y, visual_z = tiles_layer.Google3DTilesLayer().local_position_for(
        lat, lon, h
    )
    visual_position_m = (visual_x, visual_y, visual_z)

    placement_error_m = max(abs(visual_x - x), abs(visual_y - y), abs(visual_z - z))

    sync_ok = (
        round_trip_error_m <= SYNC_TOLERANCE_M and placement_error_m <= SYNC_TOLERANCE_M
    )

    return SyncResult(
        sim_position_m=pelvis.position_m,
        sim_quaternion_wxyz=pelvis.quaternion_wxyz,
        lat_lon_height_m=(lat, lon, h),
        round_trip_position_m=(rt_x, rt_y, rt_z),
        visual_position_m=visual_position_m,
        round_trip_error_m=round_trip_error_m,
        sync_ok=sync_ok,
    )


def visual_placement(
    model: mujoco.MjModel, data: mujoco.MjData
) -> tuple[tuple[float, float, float], tuple[float, float, float, float]]:
    """Return (position_m, quaternion_wxyz) for the visual layer to place K1.

    Placement-only: orientation passes straight through from the sim (the
    shared transform is translational; no per-system rotation interpretation).
    Raises if the sync is out of tolerance.
    """
    result = sync_k1_position(model, data)
    if not result.sync_ok:
        raise RuntimeError(
            "K1 position sync out of tolerance: "
            f"round_trip_error_m={result.round_trip_error_m:.3e}"
        )
    return result.visual_position_m, result.sim_quaternion_wxyz


def enforce_one_way_flow() -> None:
    """Assert the visual layer exposes no physics-write surface.

    The tiles layer is visualization-only and refuses to derive collision/
    physics geometry; the sync functions in this module only read sim state.
    """
    layer = tiles_layer.Google3DTilesLayer()
    assert layer.is_visual_only() is True
    assert tiles_layer.PROHIBITED_AS_PHYSICS_SOURCE is True
    try:
        layer.derive_collision_geometry()
    except PermissionError:
        pass
    else:
        raise AssertionError(
            "tiles must refuse physics geometry derivation (visual-only)"
        )
