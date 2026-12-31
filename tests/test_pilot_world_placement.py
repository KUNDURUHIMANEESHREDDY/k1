"""K1 pilot world placement verification.

Loads simulation/mujoco/environments/pilot_world.xml, which assembles the
read-only atlas01 robot (via include) with pilot terrain/collision geoms, and
checks:

  1. pelvis at the world origin at hip height 0.90 m (DD-02)
  2. feet on the floor (z = 0) under the floor-only collision policy (DD-14)
  3. coordinate alignment with reference_manifest.json (single shared transform)

coordinate_transform.py (Task 3) provides the single shared lat/lon -> local
metric transform; forward_transform(Hyderabad origin) == local (0, 0, 0).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_COORDS_DIR = _REPO_ROOT / "real_world" / "world_format" / "coordinates"
_PILOT_WORLD = _REPO_ROOT / "simulation" / "mujoco" / "environments" / "pilot_world.xml"

if str(_COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(_COORDS_DIR))

import coordinate_transform  # single shared transform (Task 3)

_REFERENCE = json.loads(
    (_COORDS_DIR / "reference_manifest.json").read_text(encoding="utf-8")
)

_LAT0 = _REFERENCE["origin"]["lat_deg"]
_LON0 = _REFERENCE["origin"]["lon_deg"]
_H0 = _REFERENCE["origin"]["height_m"]
_HIP_HEIGHT_M = 0.900
_FOOT_BODY_NAMES = ("right_foot_link", "left_foot_link")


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


def _foot_collision_geoms(model, body_name: str) -> set[int]:
    bid = _body_id(model, body_name)
    start = int(model.body_geomadr[bid])
    count = int(model.body_geomnum[bid])
    geoms = {
        gid
        for gid in range(start, start + count)
        if int(model.geom_contype[gid]) != 0 or int(model.geom_conaffinity[gid]) != 0
    }
    assert geoms, f"foot body {body_name!r} has no collision geom"
    return geoms


def test_pelvis_at_world_origin_hip_height(model, data):
    """Pelvis at the world origin (local (0, 0, 0) from the shared transform)
    at hip height 0.90 m (DD-02)."""
    ox, oy, oz = coordinate_transform.forward_transform(_LAT0, _LON0, _H0)
    assert (ox, oy, oz) == (0.0, 0.0, 0.0)
    pelvis_id = _body_id(model, "pelvis")
    pelvis_pos = np.asarray(data.xpos[pelvis_id], dtype=float)
    assert pelvis_pos[0] == pytest.approx(ox, abs=1e-9)
    assert pelvis_pos[1] == pytest.approx(oy, abs=1e-9)
    assert pelvis_pos[2] == pytest.approx(oz + _HIP_HEIGHT_M, abs=1e-9)


def test_feet_on_floor(model, data):
    """Both feet rest on the floor (z = 0) at the zero pose under the
    floor-only collision policy (DD-14): floor contype=1, robot collision
    geoms contype=2/conaffinity=1, robot self-collision disabled."""
    floor_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor"))
    assert floor_id >= 0
    assert int(model.geom_contype[floor_id]) == 1
    assert int(model.geom_conaffinity[floor_id]) == 1

    def _geom_name(gid: int) -> str:
        return mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, gid) or ""

    # Robot collision geoms = contact-capable geoms, excluding the floor and
    # the pilot terrain/collision geoms (environment, not robot).
    robot_geoms = []
    for gid in range(model.ngeom):
        if gid == floor_id:
            continue
        if int(model.geom_contype[gid]) == 0 and int(model.geom_conaffinity[gid]) == 0:
            continue
        if _geom_name(gid).startswith("pilot_terrain"):
            continue
        robot_geoms.append(gid)
        assert int(model.geom_contype[gid]) == 2, (
            f"robot geom {_geom_name(gid)} contype != 2"
        )
        assert int(model.geom_conaffinity[gid]) == 1, (
            f"robot geom {_geom_name(gid)} conaffinity != 1"
        )

    # DD-14: robot self-collision disabled.
    for i, g1 in enumerate(robot_geoms):
        for g2 in robot_geoms[i + 1 :]:
            assert not (
                (int(model.geom_contype[g1]) & int(model.geom_conaffinity[g2]))
                or (int(model.geom_contype[g2]) & int(model.geom_conaffinity[g1]))
            ), f"robot self-contact possible: {_geom_name(g1)} vs {_geom_name(g2)}"

    right_geoms = _foot_collision_geoms(model, "right_foot_link")
    left_geoms = _foot_collision_geoms(model, "left_foot_link")
    for foot_name, geoms in (
        ("right_foot_link", right_geoms),
        ("left_foot_link", left_geoms),
    ):
        for gid in geoms:
            lowest = float(data.geom_xpos[gid][2] - model.geom_size[gid][2])
            assert lowest == pytest.approx(0.0, abs=1e-9), (
                f"{foot_name} collision geom {gid} not on the floor"
            )

    right_contact = left_contact = False
    for index in range(int(data.ncon)):
        contact = data.contact[index]
        g1, g2 = int(contact.geom1), int(contact.geom2)
        if g1 == floor_id:
            other = g2
        elif g2 == floor_id:
            other = g1
        else:
            continue
        if other in right_geoms:
            right_contact = True
        elif other in left_geoms:
            left_contact = True
    assert right_contact, "right foot does not contact the floor"
    assert left_contact, "left foot does not contact the floor"


def test_coordinate_alignment_with_reference_manifest(model, data):
    """Single shared transform anchors the pilot frame to reference_manifest:
    origin maps to local (0, 0, 0), frame convention and ground plane match,
    and forward/inverse round-trip is exact."""
    frame = _REFERENCE["frame"]
    assert _REFERENCE["coordinate_spec_ref"] == (
        "real_world/world_format/coordinates/coordinate_spec.json"
    )
    assert frame["axes"] == "+X forward/east, +Y robot-left/north, +Z up"
    assert frame["units"] == "metres"
    assert frame["handedness"] == "right-handed"
    assert frame["ground_plane_z"] == 0
    origin = _REFERENCE["origin"]
    assert origin["lat_deg"] == _LAT0
    assert origin["lon_deg"] == _LON0
    assert origin["height_m"] == _H0
    x, y, z = coordinate_transform.forward_transform(_LAT0, _LON0, _H0)
    assert (x, y, z) == (0.0, 0.0, 0.0)
    lat, lon, h = coordinate_transform.inverse_transform(x, y, z)
    assert lat == pytest.approx(_LAT0, abs=1e-9)
    assert lon == pytest.approx(_LON0, abs=1e-9)
    assert h == pytest.approx(_H0, abs=1e-6)
