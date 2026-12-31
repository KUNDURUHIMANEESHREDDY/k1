"""K1 position synchronization: MuJoCo pelvis <-> visual layer.

Checks:

  1. visual K1 position matches sim pelvis within tolerance (1e-6 m) after the
     transform round-trip (single shared coordinate_transform).
  2. forward/inverse round-trip is the identity within tolerance_m.
  3. visual_placement drives the visual layer to the sim pelvis position.
  4. pelvis orientation passes through unchanged.
  5. one-way flow enforced: sync only reads sim state (qpos unchanged), the
     visual layer is visualization-only and refuses physics geometry.

No live tile download happens here and no API key is used; the tiles layer is
a provisional stub keyed by a caller-supplied tileset URL.
"""

from __future__ import annotations

import sys
from pathlib import Path

import mujoco  # type: ignore[import-untyped]
import numpy as np
import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_COORDS_DIR = _REPO_ROOT / "real_world" / "world_format" / "coordinates"
_RENDERER_DIR = _REPO_ROOT / "real_world" / "visualization" / "renderer"
_TILES_DIR = _REPO_ROOT / "real_world" / "visualization" / "google_3d_tiles"
_PILOT_WORLD = _REPO_ROOT / "simulation" / "mujoco" / "environments" / "pilot_world.xml"

for _dir in (_COORDS_DIR, _RENDERER_DIR, _TILES_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

import camera_controls
import coordinate_transform  # type: ignore[import]
import sync_k1_position
import tiles_layer  # type: ignore[import]

SYNC_TOLERANCE_M = 1e-6  # reference_manifest.json round_trip.tolerance_m


@pytest.fixture(scope="module")
def model():
    return mujoco.MjModel.from_xml_path(str(_PILOT_WORLD))


@pytest.fixture(scope="module")
def data(model):
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    return data


def _body_id(model, name: str) -> int:
    bid = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name))
    assert bid >= 0, f"body {name!r} missing from the pilot world"
    return bid


def test_sync_matches_sim_pelvis_within_tolerance(model, data):
    """Visual K1 position matches sim pelvis within 1e-6 m after transform."""
    pelvis_id = _body_id(model, "pelvis")
    sim_pos = tuple(float(v) for v in data.xpos[pelvis_id])

    result = sync_k1_position.sync_k1_position(model, data)

    assert result.sync_ok is True
    assert result.round_trip_error_m <= SYNC_TOLERANCE_M
    for sim_v, visual_v in zip(sim_pos, result.visual_position_m):
        assert abs(sim_v - visual_v) <= SYNC_TOLERANCE_M, (
            f"visual K1 drifted from sim pelvis: sim={sim_pos} "
            f"visual={result.visual_position_m}"
        )


def test_round_trip_is_identity_within_tolerance(model, data):
    """sim (x,y,z) -> inverse_transform -> forward_transform is the identity."""
    pelvis_id = _body_id(model, "pelvis")
    x, y, z = (float(v) for v in data.xpos[pelvis_id])

    result = sync_k1_position.sync_k1_position(model, data)

    assert result.round_trip_error_m <= SYNC_TOLERANCE_M
    for sim_v, rt_v in zip((x, y, z), result.round_trip_position_m):
        assert abs(sim_v - rt_v) <= SYNC_TOLERANCE_M


def test_visual_placement_matches_sim(model, data):
    """visual_placement returns the sim pelvis position for visual placement."""
    pelvis_id = _body_id(model, "pelvis")
    sim_pos = tuple(float(v) for v in data.xpos[pelvis_id])

    position, _quat = sync_k1_position.visual_placement(model, data)

    for sim_v, visual_v in zip(sim_pos, position):
        assert abs(sim_v - visual_v) <= SYNC_TOLERANCE_M
    # placement consumes lat/lon via the shared transform (tiles_layer hook).
    lat, lon, h = coordinate_transform.inverse_transform(*sim_pos)
    expected = tiles_layer.Google3DTilesLayer().local_position_for(lat, lon, h)
    for visual_v, expected_v in zip(position, expected):
        assert abs(visual_v - expected_v) <= SYNC_TOLERANCE_M


def test_orientation_preserved_through_sync(model, data):
    """Pelvis quaternion passes straight through (transform is translational)."""
    pelvis_id = _body_id(model, "pelvis")
    sim_quat = tuple(float(v) for v in data.xquat[pelvis_id])

    result = sync_k1_position.sync_k1_position(model, data)

    assert result.sim_quaternion_wxyz == sim_quat
    _, placement_quat = sync_k1_position.visual_placement(model, data)
    assert placement_quat == sim_quat


def test_one_way_flow_enforced(model, data):
    """Sync reads sim state only (qpos unchanged); tiles stay visual-only."""
    qpos_before = np.array(data.qpos, dtype=float).copy()

    sync_k1_position.sync_k1_position(model, data)
    sync_k1_position.visual_placement(model, data)

    qpos_after = np.array(data.qpos, dtype=float)
    assert np.array_equal(qpos_before, qpos_after), (
        "sync wrote back into sim state (one-way flow violated)"
    )

    sync_k1_position.enforce_one_way_flow()
    layer = tiles_layer.Google3DTilesLayer()
    assert layer.is_visual_only() is True
    assert tiles_layer.PROHIBITED_AS_PHYSICS_SOURCE is True
    with pytest.raises(PermissionError):
        layer.derive_collision_geometry()


def test_origin_round_trip_exact():
    """Hyderabad pilot origin round-trips exactly through the shared transform."""
    lat0 = coordinate_transform.ORIGIN_LAT_DEG
    lon0 = coordinate_transform.ORIGIN_LON_DEG
    h0 = coordinate_transform.ORIGIN_HEIGHT_M
    x, y, z = coordinate_transform.forward_transform(lat0, lon0, h0)
    assert (x, y, z) == (0.0, 0.0, 0.0)
    lat, lon, h = coordinate_transform.inverse_transform(x, y, z)
    assert abs(lat - lat0) <= 1e-9
    assert abs(lon - lon0) <= 1e-9
    assert abs(h - h0) <= SYNC_TOLERANCE_M


# -- camera controls -------------------------------------------------------


def test_camera_controls_defaults():
    cam = camera_controls.CameraControls()
    assert cam.params.position_m == camera_controls.DEFAULT_EYE_M
    assert cam.params.target_m == camera_controls.DEFAULT_TARGET_M
    assert cam.params.up_m == camera_controls.DEFAULT_UP_M
    assert cam.params.fov_deg == camera_controls.DEFAULT_FOV_DEG


def test_camera_controls_setters_and_reset():
    cam = (
        camera_controls.CameraControls()
        .set_position(1.0, 2.0, 3.0)
        .set_target(0.0, 0.0, 0.0)
        .set_fov(45.0)
        .set_clips(0.1, 100.0)
    )
    assert cam.params.position_m == (1.0, 2.0, 3.0)
    assert cam.params.target_m == (0.0, 0.0, 0.0)
    assert cam.params.fov_deg == 45.0
    assert cam.params.near_clip_m == 0.1
    assert cam.params.far_clip_m == 100.0
    cam.reset()
    assert cam.params.position_m == camera_controls.DEFAULT_EYE_M
    assert cam.params.target_m == camera_controls.DEFAULT_TARGET_M


def test_camera_controls_look_at_orbit_dolly_pan():
    cam = camera_controls.CameraControls().look_at((5.0, 0.0, 2.0), (0.0, 0.0, 0.9))
    assert cam.params.position_m == (5.0, 0.0, 2.0)
    assert cam.params.target_m == (0.0, 0.0, 0.9)

    cam = camera_controls.CameraControls().orbit(10.0, 5.0)
    assert cam.params.target_m == camera_controls.DEFAULT_TARGET_M

    eye0 = camera_controls.DEFAULT_EYE_M
    target0 = camera_controls.DEFAULT_TARGET_M
    dist0 = sum((a - b) ** 2 for a, b in zip(eye0, target0)) ** 0.5
    cam = camera_controls.CameraControls().dolly(0.5)
    dist1 = sum((a - b) ** 2 for a, b in zip(cam.params.position_m, target0)) ** 0.5
    assert abs(dist1 - 0.5 * dist0) < 1e-9

    cam = camera_controls.CameraControls().pan(1.0, 2.0, 3.0)
    assert cam.params.position_m == (
        eye0[0] + 1.0,
        eye0[1] + 2.0,
        eye0[2] + 3.0,
    )
    assert cam.params.target_m == (
        target0[0] + 1.0,
        target0[1] + 2.0,
        target0[2] + 3.0,
    )


def test_camera_controls_view_matrix_shape():
    cam = camera_controls.CameraControls()
    matrix = cam.view_matrix()
    assert len(matrix) == 2 + 2
    assert all(len(row) == 2 + 2 for row in matrix)
    assert matrix[3] == [0.0, 0.0, 0.0, 1.0]


def test_camera_controls_as_dict():
    cam = camera_controls.CameraControls()
    d = cam.as_dict()
    for key in (
        "position_m",
        "target_m",
        "up_m",
        "fov_deg",
        "near_clip_m",
        "far_clip_m",
    ):
        assert key in d


# -- environment selection -------------------------------------------------


def test_environment_selector_default_is_pilot():
    sel = camera_controls.EnvironmentSelector()
    env = sel.selected()
    assert env.id == "hyderabad-pilot"
    assert env.lat_deg == coordinate_transform.ORIGIN_LAT_DEG
    assert env.lon_deg == coordinate_transform.ORIGIN_LON_DEG
    assert env.height_m == coordinate_transform.ORIGIN_HEIGHT_M


def test_environment_selector_select_and_local_position():
    sel = camera_controls.EnvironmentSelector()
    env = sel.select("hyderabad-pilot")
    assert env.id == "hyderabad-pilot"
    x, y, z = env.local_position_m()
    assert (x, y, z) == (0.0, 0.0, 0.0)  # pilot origin is the local origin
    assert "hyderabad-pilot" in sel.ids()

    with pytest.raises(ValueError):
        sel.select("does-not-exist")
