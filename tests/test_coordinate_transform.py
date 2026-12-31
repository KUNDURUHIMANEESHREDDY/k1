"""Round-trip, origin-stability and manifest-hash tests for coordinate_transform.

Consumes the single shared transform (coordinate_transform.py) and checks it
against real_world/world_format/coordinates/coordinate_spec.json.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
COORDS_DIR = REPO_ROOT / "real_world" / "world_format" / "coordinates"
SPEC_PATH = COORDS_DIR / "coordinate_spec.json"
MANIFEST_PATH = COORDS_DIR / "reference_manifest.json"
TRANSFORM_PATH = COORDS_DIR / "coordinate_transform.py"
if str(COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(COORDS_DIR))

import coordinate_transform

SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

LAT0 = 17.3850
LON0 = 78.4867
H0 = 515.0
R = 6378137.0
COS_LAT0 = math.cos(math.radians(LAT0))
TOL_DEG = 1e-9
TOL_M = 1e-6

EXPECTED_X_PER_1E6_DEG_LON = R * COS_LAT0 * math.radians(1e-6)
EXPECTED_Y_PER_1E6_DEG_LAT = R * math.radians(1e-6)

ROUND_TRIP_POINTS = [
    (LAT0, LON0, H0),
    (
        SPEC["validity_bounds"]["lat_deg"]["min"],
        SPEC["validity_bounds"]["lon_deg"]["min"],
        H0,
    ),
    (
        SPEC["validity_bounds"]["lat_deg"]["min"],
        SPEC["validity_bounds"]["lon_deg"]["max"],
        H0,
    ),
    (
        SPEC["validity_bounds"]["lat_deg"]["max"],
        SPEC["validity_bounds"]["lon_deg"]["min"],
        H0,
    ),
    (
        SPEC["validity_bounds"]["lat_deg"]["max"],
        SPEC["validity_bounds"]["lon_deg"]["max"],
        H0,
    ),
    (LAT0 + 0.001, LON0 - 0.002, H0 + 12.0),
]

LOCAL_ROUND_TRIP_POINTS = [
    (0.0, 0.0, 0.0),
    (
        SPEC["validity_bounds"]["local_x_m"]["min"],
        SPEC["validity_bounds"]["local_y_m"]["min"],
        0.0,
    ),
    (
        SPEC["validity_bounds"]["local_x_m"]["max"],
        SPEC["validity_bounds"]["local_y_m"]["max"],
        0.0,
    ),
    (1234.5, -678.9, 33.3),
]


def test_module_constants_match_spec():
    ct = coordinate_transform
    assert ct.EARTH_RADIUS_M == R
    assert ct.ORIGIN_LAT_DEG == LAT0
    assert ct.ORIGIN_LON_DEG == LON0
    assert ct.ORIGIN_HEIGHT_M == H0
    assert ct.AXES == "+X forward, +Y robot-left, +Z up"
    assert ct.HANDEDNESS == "right-handed"
    assert ct.UNITS == "metres"
    assert ct.GROUND_PLANE_Z == 0.0
    assert ct.LOCAL_ORIGIN_M == (0.0, 0.0, 0.0)
    assert ct.TOLERANCE_DEG == TOL_DEG
    assert ct.TOLERANCE_M == TOL_M
    assert ct.SPEC_VERSION == SPEC["spec_version"]


def test_forward_origin_is_zero():
    """The origin maps to local (0, 0, 0)."""
    x, y, z = coordinate_transform.forward_transform(LAT0, LON0, H0)
    assert x == 0.0
    assert y == 0.0
    assert z == 0.0


def test_forward_known_offsets():
    """1e-6 deg of lat/lon at the origin equals the expected metre offset."""
    x, y, z = coordinate_transform.forward_transform(LAT0, LON0 + 1e-6, H0)
    assert abs(x - EXPECTED_X_PER_1E6_DEG_LON) < 1e-9
    assert y == 0.0
    assert z == 0.0
    x, y, z = coordinate_transform.forward_transform(LAT0 + 1e-6, LON0, H0)
    assert x == 0.0
    assert abs(y - EXPECTED_Y_PER_1E6_DEG_LAT) < 1e-9
    assert z == 0.0


def test_inverse_known_offsets():
    """Inverse of a metre offset recovers the angular offset."""
    lat, lon, h = coordinate_transform.inverse_transform(
        EXPECTED_X_PER_1E6_DEG_LON, 0.0, 0.0
    )
    assert abs(lon - (LON0 + 1e-6)) < 1e-9
    assert abs(lat - LAT0) < 1e-9
    assert h == H0
    lat, lon, h = coordinate_transform.inverse_transform(
        0.0, EXPECTED_Y_PER_1E6_DEG_LAT, 0.0
    )
    assert abs(lat - (LAT0 + 1e-6)) < 1e-9
    assert abs(lon - LON0) < 1e-9
    assert h == H0


def test_lat_lon_round_trip():
    """lat/lon -> local -> lat/lon recovers the input within tolerance."""
    for lat, lon, h in ROUND_TRIP_POINTS:
        x, y, z = coordinate_transform.forward_transform(lat, lon, h)
        lat2, lon2, h2 = coordinate_transform.inverse_transform(x, y, z)
        assert abs(lat2 - lat) <= TOL_DEG, (lat, lon, lat2)
        assert abs(lon2 - lon) <= TOL_DEG, (lat, lon, lon2)
        assert abs(h2 - h) <= TOL_M, (h, h2)


def test_local_round_trip():
    """local -> lat/lon -> local recovers within the metre tolerance."""
    for x, y, z in LOCAL_ROUND_TRIP_POINTS:
        lat, lon, h = coordinate_transform.inverse_transform(x, y, z)
        x2, y2, z2 = coordinate_transform.forward_transform(lat, lon, h)
        assert abs(x2 - x) <= TOL_M, (x, x2)
        assert abs(y2 - y) <= TOL_M, (y, y2)
        assert abs(z2 - z) <= TOL_M, (z, z2)


def test_local_bounds_match_forward_transform():
    """Documented local metre bounds equal the forward transform of the
    lat/lon bounds."""
    bounds = SPEC["validity_bounds"]
    x_min, _, _ = coordinate_transform.forward_transform(
        LAT0, bounds["lon_deg"]["min"], H0
    )
    x_max, _, _ = coordinate_transform.forward_transform(
        LAT0, bounds["lon_deg"]["max"], H0
    )
    _, y_min, _ = coordinate_transform.forward_transform(
        bounds["lat_deg"]["min"], LON0, H0
    )
    _, y_max, _ = coordinate_transform.forward_transform(
        bounds["lat_deg"]["max"], LON0, H0
    )
    assert abs(x_min - bounds["local_x_m"]["min"]) < 1e-6
    assert abs(x_max - bounds["local_x_m"]["max"]) < 1e-6
    assert abs(y_min - bounds["local_y_m"]["min"]) < 1e-6
    assert abs(y_max - bounds["local_y_m"]["max"]) < 1e-6


@pytest.mark.parametrize(
    "call, args",
    [
        (coordinate_transform.forward_transform, (None, LON0, H0)),
        (coordinate_transform.forward_transform, (LAT0, None, H0)),
        (coordinate_transform.forward_transform, (LAT0, LON0, None)),
        (coordinate_transform.forward_transform, (True, LON0, H0)),
        (coordinate_transform.forward_transform, ("17.385", LON0, H0)),
        (coordinate_transform.inverse_transform, (None, 0.0, 0.0)),
        (coordinate_transform.inverse_transform, (0.0, None, 0.0)),
        (coordinate_transform.inverse_transform, (0.0, 0.0, None)),
        (coordinate_transform.inverse_transform, (0.0, 0.0, True)),
        (coordinate_transform.inverse_transform, (0.0, 0.0, "5")),
    ],
)
def test_invalid_types_rejected(call, args):
    """Non-numeric / boolean / string coordinates are rejected (TypeError);
    callers must keep unknowns explicit nulls, never invented."""
    with pytest.raises(TypeError):
        call(*args)


@pytest.mark.parametrize(
    "call, args",
    [
        (coordinate_transform.forward_transform, (LAT0, LON0, float("nan"))),
        (coordinate_transform.forward_transform, (float("inf"), LON0, H0)),
        (coordinate_transform.inverse_transform, (float("nan"), 0.0, 0.0)),
        (coordinate_transform.inverse_transform, (0.0, 0.0, float("inf"))),
    ],
)
def test_invalid_values_rejected(call, args):
    """NaN and infinite coordinates are rejected (ValueError)."""
    with pytest.raises(ValueError):
        call(*args)


def test_forward_returns_floats():
    x, y, z = coordinate_transform.forward_transform(
        LAT0 + 0.0001, LON0 - 0.0001, H0 + 1.5
    )
    assert isinstance(x, float) and isinstance(y, float) and isinstance(z, float)


def test_manifest_versioned():
    assert "manifest_version" in MANIFEST
    assert MANIFEST["manifest_version"] == "1.0.0"


def test_content_hashes_match_manifest():
    """Content hashes pin the spec and transform implementation."""

    def sha256(path):
        return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()

    expected = MANIFEST["content_hashes"]
    assert set(expected) == {"coordinate_spec.json", "coordinate_transform.py"}
    assert sha256(SPEC_PATH) == expected["coordinate_spec.json"]
    assert sha256(TRANSFORM_PATH) == expected["coordinate_transform.py"]


def test_origin_placeholder_marked_provisional():
    origin = MANIFEST["origin"]
    assert "placeholder" in origin["status"].lower()
    assert "not surveyed" in origin["status"].lower()
    assert origin["evidence_tier"] == "provisional"
    assert (origin["lat_deg"], origin["lon_deg"], origin["height_m"]) == (
        LAT0,
        LON0,
        H0,
    )
    assert origin["local_origin_m"] == {"x": 0.0, "y": 0.0, "z": 0.0}
    assert MANIFEST["source_provenance"]["evidence_tier"] == "provisional"


def test_google_3d_tiles_restriction_recorded():
    tiles = MANIFEST["restrictions"]["google_3d_tiles"]
    assert tiles["visualization_only"] is True
    assert tiles["prohibited_as_physical_geometry_source"] is True


def test_source_provenance_has_all_nine_keys():
    prov = MANIFEST["source_provenance"]
    expected_keys = (
        "publisher",
        "publication_date",
        "document_version",
        "original_url",
        "source_type",
        "extracted_parameters",
        "applicability",
        "confidence_limitations",
        "evidence_tier",
    )
    assert tuple(prov) == expected_keys
