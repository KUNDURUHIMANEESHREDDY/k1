"""K1 shared lat/lon <-> local metric transform (Hyderabad pilot).

Single implementation of the geographic-to-local metric transform. Every
subsystem (M2 reconstruction, M3 world loader, M5 viz sync) imports this
module so all simulators place K1 identically; no per-simulator
re-interpretation of lat/lon.

Frame and formulas match real_world/world_format/coordinates/coordinate_spec.json:

  * WGS84 datum, earth radius R = 6378137.0 m
  * Local tangent plane (equirectangular) about the pilot origin
  * +X local east (robot forward), +Y local north (robot-left), +Z up
  * Right-handed, metres, ground plane at z = 0
  * Angles are degrees WGS84 on input/output and radians internally

Forward:
  x = R * cos(lat0) * (lon - lon0)
  y = R * (lat - lat0)
  z = height - height0
Inverse:
  lat = lat0 + y / R
  lon = lon0 + x / (R * cos(lat0))
  height = height0 + z

Unknown coordinate values are not accepted: None, NaN, infinity and bools
raise ValueError -- unknowns stay explicit nulls at the caller, never
invented here.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC_PATH = HERE / "coordinate_spec.json"


def load_spec(path=SPEC_PATH):
    """Load the coordinate spec from *path* (default: next to this module)."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


SPEC = load_spec()
ORIGIN = SPEC["origin"]
DATUM = SPEC["datum"]
FRAME = SPEC["frame"]

EARTH_RADIUS_M = float(DATUM["earth_radius_m"])
ORIGIN_LAT_DEG = float(ORIGIN["lat_deg"])
ORIGIN_LON_DEG = float(ORIGIN["lon_deg"])
ORIGIN_HEIGHT_M = float(ORIGIN["height_m"])
LAT0 = math.radians(ORIGIN_LAT_DEG)
LON0 = math.radians(ORIGIN_LON_DEG)
COS_LAT0 = math.cos(LAT0)

AXES = FRAME["axes"]
HANDEDNESS = FRAME["handedness"]
UNITS = FRAME["units"]
GROUND_PLANE_Z = float(FRAME["ground_plane_z"])

LOCAL_ORIGIN_M = (0.0, 0.0, 0.0)

TOLERANCE_DEG = float(SPEC["round_trip"]["tolerance_deg"])
TOLERANCE_M = float(SPEC["round_trip"]["tolerance_m"])
SPEC_VERSION = SPEC["spec_version"]


def _validate_finite(value, label):
    """Reject non-numeric, boolean, NaN and infinite coordinate values."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} must be a real number, got {type(value).__name__}")
    if not math.isfinite(value):
        raise ValueError(f"{label} must be finite, got {value!r}")
    return float(value)


def forward_transform(lat_deg, lon_deg, height_m, spec=None):
    """Lat/lon/height (degrees WGS84, metres) -> local x/y/z (metres).

    Equirectangular local tangent plane about the spec origin: +X local east
    (robot forward), +Y local north (robot-left), +Z up.
    """
    spec = SPEC if spec is None else spec
    origin = spec["origin"]
    radius = float(spec["datum"]["earth_radius_m"])
    lat0 = math.radians(float(origin["lat_deg"]))
    lon0 = math.radians(float(origin["lon_deg"]))
    h0 = float(origin["height_m"])
    lat = math.radians(_validate_finite(lat_deg, "lat_deg"))
    lon = math.radians(_validate_finite(lon_deg, "lon_deg"))
    h = _validate_finite(height_m, "height_m")
    x = radius * math.cos(lat0) * (lon - lon0)
    y = radius * (lat - lat0)
    z = h - h0
    return x, y, z


def inverse_transform(x, y, z, spec=None):
    """Local x/y/z (metres) -> lat/lon/height (degrees WGS84, metres)."""
    spec = SPEC if spec is None else spec
    origin = spec["origin"]
    radius = float(spec["datum"]["earth_radius_m"])
    lat0 = math.radians(float(origin["lat_deg"]))
    lon0 = math.radians(float(origin["lon_deg"]))
    h0 = float(origin["height_m"])
    x_m = _validate_finite(x, "x")
    y_m = _validate_finite(y, "y")
    z_m = _validate_finite(z, "z")
    lat = lat0 + y_m / radius
    lon = lon0 + x_m / (radius * math.cos(lat0))
    h = h0 + z_m
    return math.degrees(lat), math.degrees(lon), h
