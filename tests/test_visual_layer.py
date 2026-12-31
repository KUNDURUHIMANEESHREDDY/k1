"""Google Photorealistic 3D Tiles visual layer tests.

Checks the tiles layer interface:

  1. Google-required attribution is present.
  2. Tiles are visual-only: deriving physics/collision geometry is refused
     (never a physics source).
  3. The visual layer shares the Hyderabad local origin with physics via
     coordinate_transform.forward_transform (reference_manifest.json).

No live tile download happens here and no API key is used; the tileset URL is
a provisional placeholder supplied by the test.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_TILES_DIR = _REPO_ROOT / "real_world" / "visualization" / "google_3d_tiles"
_COORDS_DIR = _REPO_ROOT / "real_world" / "world_format" / "coordinates"
for _dir in (_TILES_DIR, _COORDS_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

import coordinate_transform
import tiles_layer

_REFERENCE = json.loads(
    (_COORDS_DIR / "reference_manifest.json").read_text(encoding="utf-8")
)

_LAT0 = 17.3850
_LON0 = 78.4867
_H0 = 515.0

# Provisional placeholder only: .invalid is reserved for examples, no key,
# not a live endpoint. Live loading is key-gated and out of scope.
_PROVISIONAL_TILESET_URL = "https://example.invalid/3dtiles/hyderabad-pilot-provisional"


def test_attribution_present():
    """Google-required attribution is present and non-empty."""
    layer = tiles_layer.Google3DTilesLayer()
    attributed = layer.attribution()
    assert isinstance(attributed, str) and attributed
    assert "Google" in attributed
    assert layer.requires_attribution() is True
    assert tiles_layer.ATTRIBUTION == attributed


def test_layer_is_visual_only():
    """The tiles are a visualization backdrop only, never a physics source."""
    layer = tiles_layer.Google3DTilesLayer()
    assert tiles_layer.VISUAL_ONLY is True
    assert tiles_layer.PROHIBITED_AS_PHYSICS_SOURCE is True
    assert layer.is_visual_only() is True
    with pytest.raises(PermissionError):
        layer.derive_collision_geometry()


def test_load_provisional_tileset():
    """With a caller-supplied tileset URL the layer reports itself loaded."""
    layer = tiles_layer.Google3DTilesLayer(tileset_url=_PROVISIONAL_TILESET_URL)
    result = layer.load()
    assert result is None
    assert layer.is_loaded() is True


def test_unprovisioned_layer_stays_empty():
    """No tileset URL: layer stays unloaded, raises explicitly, invents nothing."""
    layer = tiles_layer.Google3DTilesLayer()
    assert layer.is_loaded() is False
    with pytest.raises(tiles_layer.TilesNotProvisioned):
        layer.load()
    assert layer.is_loaded() is False
    assert layer.tileset_url is None


def test_origin_matches_coordinate_transform_and_manifest():
    """Local origin of the visual layer equals the shared transform origin:
    forward_transform(Hyderabad origin) == local (0, 0, 0), matching
    reference_manifest.json (single shared transform, no per-simulator frame)."""
    layer = tiles_layer.Google3DTilesLayer()
    assert layer.local_origin_m() == (0.0, 0.0, 0.0)
    assert layer.local_origin_m() == coordinate_transform.forward_transform(
        _LAT0, _LON0, _H0
    )
    origin = _REFERENCE["origin"]
    assert (origin["lat_deg"], origin["lon_deg"], origin["height_m"]) == (
        _LAT0,
        _LON0,
        _H0,
    )
    assert origin["local_origin_m"] == {"x": 0.0, "y": 0.0, "z": 0.0}
    assert _REFERENCE["manifest_version"] == "1.0.0"


def test_local_position_uses_shared_transform():
    """local_position_for applies coordinate_transform.forward_transform,
    the same transform used to place K1 in MuJoCo (Task 8 at (0, 0, 0))."""
    layer = tiles_layer.Google3DTilesLayer()
    assert layer.local_position_for(_LAT0, _LON0, _H0) == (0.0, 0.0, 0.0)
    assert layer.local_position_for(_LAT0, _LON0, _H0) == (
        coordinate_transform.forward_transform(_LAT0, _LON0, _H0)
    )
    # Offset known from the equirectangular forward transform.
    x, y, z = layer.local_position_for(_LAT0, _LON0 + 1e-6, _H0)
    expected_x = (
        coordinate_transform.EARTH_RADIUS_M
        * coordinate_transform.COS_LAT0
        * __import__("math").radians(1e-6)
    )
    assert abs(x - expected_x) < 1e-9
    assert y == 0.0 and z == 0.0


def test_no_physics_geometry_derived_from_tiles():
    """Tiles are never a source of collision/physics/navigation geometry."""
    tiles = _REFERENCE["restrictions"]["google_3d_tiles"]
    assert tiles["visualization_only"] is True
    assert tiles["prohibited_as_physical_geometry_source"] is True
    layer = tiles_layer.Google3DTilesLayer(tileset_url=_PROVISIONAL_TILESET_URL)
    layer.load()
    assert layer.load() is None  # no geometry object produced by the layer


@pytest.mark.parametrize(
    "args",
    [
        (None, _LON0, _H0),
        (_LAT0, None, _H0),
        (_LAT0, _LON0, None),
        (True, _LON0, _H0),
        ("17.385", _LON0, _H0),
    ],
)
def test_invalid_coordinates_rejected(args):
    """Unknown coordinate values stay explicit nulls at the caller; the
    shared transform rejects them (TypeError/ValueError), never invented."""
    layer = tiles_layer.Google3DTilesLayer()
    with pytest.raises((TypeError, ValueError)):
        layer.local_position_for(*args)
