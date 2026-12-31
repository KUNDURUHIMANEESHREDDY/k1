"""Terrain alignment, vertical-extent and invalid-input tests.

Consumes generate_terrain.py (Task 5) and coordinate_transform.py (Task 3),
validates pilot_terrain.json against k1_world_schema.json (Task 1), and
checks terrain bounds against real_world/world_format/coordinates/
reference_manifest.json (Task 3).

Checks:
  * terrain vertex bounds match forward_transform of the DEM lat/lon bounds
    (single shared transform, aligned to the reference manifest origin)
  * terrain z min/max are plausible vs Hyderabad ground truth
    (DEM observed 464–635 m ellipsoid height; origin height 515 m)
  * pilot_terrain.json conforms to k1_world_schema.json
  * every source_provenance block carries all nine keys
  * invalid inputs to generate_terrain are rejected
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest
from jsonschema.validators import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parent.parent
TERRAIN_DIR = REPO_ROOT / "real_world" / "reconstruction" / "terrain"
COORDS_DIR = REPO_ROOT / "real_world" / "world_format" / "coordinates"
SCHEMA_DIR = REPO_ROOT / "real_world" / "world_format" / "schema"
DEM_DIR = REPO_ROOT / "real_world" / "acquisition" / "elevation"

if str(TERRAIN_DIR) not in sys.path:
    sys.path.insert(0, str(TERRAIN_DIR))
if str(COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(COORDS_DIR))

import coordinate_transform
import generate_terrain

SCHEMA_PATH = SCHEMA_DIR / "k1_world_schema.json"
MANIFEST_PATH = TERRAIN_DIR / "pilot_terrain.json"
MESH_PATH = TERRAIN_DIR / "terrain_mesh.json"
DEM_SIDECAR = DEM_DIR / "dem_grid.json"
MANIFEST_PATH_REF = COORDS_DIR / "reference_manifest.json"

SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
REFERENCE = json.loads(MANIFEST_PATH_REF.read_text(encoding="utf-8"))
DEM = json.loads(DEM_SIDECAR.read_text(encoding="utf-8"))

LAT0 = REFERENCE["origin"]["lat_deg"]
LON0 = REFERENCE["origin"]["lon_deg"]
H0 = REFERENCE["origin"]["height_m"]
R = REFERENCE["datum"]["earth_radius_m"]

VALIDATOR = Draft202012Validator(SCHEMA)

PROVENANCE_KEYS = (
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

# Hyderabad ground truth from the DEM sidecar (Task 4).
DEM_ELEV_MIN = DEM["elevation_min_m"]
DEM_ELEV_MAX = DEM["elevation_max_m"]


# ---------------------------------------------------------------- helpers


def _schema_errors(instance) -> list[str]:
    return [err.message for err in VALIDATOR.iter_errors(instance)]


def _provenance_keys(prov) -> tuple[str, ...]:
    return tuple(prov) if isinstance(prov, dict) else ()


# ---------------------------------------------------------------- schema


def test_pilot_terrain_validates_against_schema():
    """pilot_terrain.json conforms to k1_world_schema v1.0.0."""
    assert _schema_errors(MANIFEST) == []


def test_world_id_pattern():
    assert MANIFEST["world_id"] == "WORLD-HYD-PILOT-01"


def test_schema_version():
    assert MANIFEST["schema_version"] == "1.0.0"


# ---------------------------------------------------------------- origin alignment


def test_frame_matches_reference_manifest_origin():
    """The manifest frame uses the reference manifest origin (single shared
    transform), matching coordinate_transform constants."""
    frame = MANIFEST["frame"]
    assert frame["coordinate_spec_ref"] == (
        "real_world/world_format/coordinates/coordinate_spec.json"
    )
    assert frame["origin_lat_deg"] == LAT0
    assert frame["origin_lon_deg"] == LON0
    assert frame["origin_height_m"] == H0
    assert frame["axes"] == "+X forward, +Y robot-left, +Z up"
    assert frame["units"] == "metres"
    assert frame["handedness"] == "right-handed"
    assert frame["ground_plane_z"] == 0
    assert (
        frame["origin_lat_deg"],
        frame["origin_lon_deg"],
        frame["origin_height_m"],
    ) == (
        coordinate_transform.ORIGIN_LAT_DEG,
        coordinate_transform.ORIGIN_LON_DEG,
        coordinate_transform.ORIGIN_HEIGHT_M,
    )


def test_terrain_vertex_bounds_match_forward_transform():
    """Terrain mesh vertex x/y bounds equal the forward transform of the DEM
    tile lat/lon bounds -- aligned to the local origin, not re-projected."""
    mesh = json.loads(MESH_PATH.read_text(encoding="utf-8"))
    vertices = mesh["vertices"]
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]

    # Forward transform of the DEM tile's lat/lon corners at min/max elevation
    # brackets the expected local extent.
    tile = DEM["tiles"][0]
    # Approximate the tile's lat/lon extent from its corners using the inverse
    # web-mercator math (same tiling as download_dem.py).
    n = float(1 << tile["zoom"])
    lat_top = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * tile["y"] / n))))
    lat_bot = math.degrees(
        math.atan(math.sinh(math.pi * (1.0 - 2.0 * (tile["y"] + 1) / n)))
    )
    lon_west = tile["x"] / n * 360.0 - 180.0
    lon_east = (tile["x"] + 1) / n * 360.0 - 180.0

    corner_zs = []
    for lat in (lat_top, lat_bot):
        for lon in (lon_west, lon_east):
            _, _, z = coordinate_transform.forward_transform(lat, lon, DEM_ELEV_MIN)
            corner_zs.append(z)
            _, _, z = coordinate_transform.forward_transform(lat, lon, DEM_ELEV_MAX)
            corner_zs.append(z)

    assert (
        min(xs)
        >= min(
            coordinate_transform.forward_transform(LAT0, lon_west, H0)[0],
            coordinate_transform.forward_transform(LAT0, lon_east, H0)[0],
        )
        - 1.0
    )
    assert (
        max(xs)
        <= max(
            coordinate_transform.forward_transform(LAT0, lon_west, H0)[0],
            coordinate_transform.forward_transform(LAT0, lon_east, H0)[0],
        )
        + 1.0
    )
    assert (
        min(ys)
        >= min(
            coordinate_transform.forward_transform(lat_top, LON0, H0)[1],
            coordinate_transform.forward_transform(lat_bot, LON0, H0)[1],
        )
        - 1.0
    )
    assert (
        max(ys)
        <= max(
            coordinate_transform.forward_transform(lat_top, LON0, H0)[1],
            coordinate_transform.forward_transform(lat_bot, LON0, H0)[1],
        )
        + 1.0
    )
    assert min(zs) >= min(corner_zs) - 1.0
    assert max(zs) <= max(corner_zs) + 1.0


def test_origin_maps_to_zero():
    """The reference manifest origin maps to local (0, 0, 0) -- the terrain
    frame is anchored at the origin."""
    x, y, z = coordinate_transform.forward_transform(LAT0, LON0, H0)
    assert x == 0.0
    assert y == 0.0
    assert z == 0.0


# ---------------------------------------------------------------- vertical extent


def test_terrain_elevation_within_ground_truth():
    """Terrain elevation min/max are within the DEM-observed Hyderabad ground
    truth (464–635 m ellipsoid height)."""
    terrain = MANIFEST["terrain"]
    assert terrain["elevation_min_m"]["value"] == DEM_ELEV_MIN
    assert terrain["elevation_max_m"]["value"] == DEM_ELEV_MAX
    assert 400 <= DEM_ELEV_MIN <= 500, DEM_ELEV_MIN
    assert 600 <= DEM_ELEV_MAX <= 700, DEM_ELEV_MAX


def test_terrain_z_extent_plausible():
    """Local z min/max (elevation minus origin height 515 m) are plausible:
    z_min roughly -51 m (464 - 515), z_max roughly 120 m (635 - 515)."""
    mesh = json.loads(MESH_PATH.read_text(encoding="utf-8"))
    zs = [v[2] for v in mesh["vertices"]]
    assert min(zs) <= -40.0, f"z_min too high: {min(zs)}"
    assert min(zs) >= -70.0, f"z_min too low: {min(zs)}"
    assert max(zs) >= 100.0, f"z_max too low: {max(zs)}"
    assert max(zs) <= 140.0, f"z_max too high: {max(zs)}"


def test_terrain_vertices_finite():
    """All mesh vertices are finite numbers -- no NaN or infinity invented."""
    mesh = json.loads(MESH_PATH.read_text(encoding="utf-8"))
    for v in mesh["vertices"]:
        for c in v:
            assert math.isfinite(c), f"non-finite vertex coordinate: {v}"


# ---------------------------------------------------------------- provenance


def test_terrain_source_provenance_has_nine_keys():
    """The terrain source_provenance block carries all nine keys (nulls
    explicit, nothing omitted)."""
    prov = MANIFEST["terrain"]["source_provenance"]
    assert _provenance_keys(prov) == PROVENANCE_KEYS


def test_frame_source_provenance_has_nine_keys():
    prov = MANIFEST["frame"]["source_provenance"]
    assert _provenance_keys(prov) == PROVENANCE_KEYS


def test_world_source_provenance_has_nine_keys():
    prov = MANIFEST["source_provenance"]
    assert _provenance_keys(prov) == PROVENANCE_KEYS


def test_provenance_evidence_tiers_provisional():
    assert MANIFEST["terrain"]["source_provenance"]["evidence_tier"] == "provisional"
    assert MANIFEST["frame"]["source_provenance"]["evidence_tier"] == "provisional"
    assert MANIFEST["source_provenance"]["evidence_tier"] == "provisional"


def test_no_google_tiles_in_manifest():
    """Google Photorealistic 3D Tiles is prohibited as a physical geometry
    source; it must not appear anywhere in the manifest."""
    text = json.dumps(MANIFEST)
    assert "3d tiles" not in text.lower()
    assert "photorealistic" not in text.lower()
    assert "google" not in text.lower()


# ---------------------------------------------------------------- surface unknowns explicit null


def test_surface_type_null():
    """Surface type is unknown: explicit null, not invented."""
    assert MANIFEST["terrain"]["surface_type"] is None


def test_surface_friction_null_block():
    """Surface friction is unknown: explicit null measurement block per the
    null-block rule."""
    friction = MANIFEST["terrain"]["surface_friction"]
    assert friction["value"] is None
    assert friction["evidence_tier"] is None
    assert friction["source"] is None
    assert friction["confidence"] == "unverified"
    assert friction["applicable"] is False


def test_accuracy_unknown():
    """Elevation accuracy is unknown: uncertainty type 'unknown' with null
    value and range."""
    acc = MANIFEST["terrain"]["accuracy_m"]
    assert acc["type"] == "unknown"
    assert acc["value"] is None
    assert acc["range"] is None


# ---------------------------------------------------------------- elevation measurement blocks


def test_elevation_min_measurement_block():
    block = MANIFEST["terrain"]["elevation_min_m"]
    assert block["value"] == DEM_ELEV_MIN
    assert block["unit"] == "metres"
    assert block["evidence_tier"] == "provisional"
    assert block["confidence"] == "low"
    assert block["applicable"] is True
    assert isinstance(block["source"], str) and len(block["source"]) > 0


def test_elevation_max_measurement_block():
    block = MANIFEST["terrain"]["elevation_max_m"]
    assert block["value"] == DEM_ELEV_MAX
    assert block["unit"] == "metres"
    assert block["evidence_tier"] == "provisional"
    assert block["confidence"] == "low"
    assert block["applicable"] is True
    assert isinstance(block["source"], str) and len(block["source"]) > 0


# ---------------------------------------------------------------- invalid inputs


def test_build_mesh_missing_sidecar(tmp_path):
    """A missing DEM sidecar raises RuntimeError (no fabricated data)."""
    with pytest.raises((RuntimeError, FileNotFoundError)):
        generate_terrain.build_mesh(dem_sidecar=tmp_path / "does_not_exist.json")


def test_build_mesh_no_valid_elevations(tmp_path, monkeypatch):
    """A sidecar with tiles that decode to no valid elevations raises
    RuntimeError."""
    import generate_terrain as gt

    def fake_decode(tile_path):
        return [[gt.NO_DATA_ELEVATION] * 2 for _ in range(2)], 2, 2

    monkeypatch.setattr(gt, "decode_tile_elevations", fake_decode)

    # Write a fake (all-no-data) PNG so the file-exists check passes.
    from PIL import Image

    fake_tile = tmp_path / "fake.png"
    Image.new("RGB", (2, 2), (0, 0, 0)).save(fake_tile)

    fake_sidecar = tmp_path / "fake_dem.json"
    fake_sidecar.write_text(
        json.dumps(
            {
                "tiles": [
                    {
                        "zoom": 11,
                        "x": 1470,
                        "y": 923,
                        "file": str(fake_tile),
                        "width": 2,
                        "height": 2,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(RuntimeError, match="no valid DEM elevations"):
        gt.build_mesh(dem_sidecar=fake_sidecar)


def test_forward_transform_rejects_bad_input():
    """Unknown coordinate inputs are rejected (TypeError / ValueError) --
    callers must keep unknowns explicit nulls, never invented."""
    with pytest.raises(TypeError):
        coordinate_transform.forward_transform(None, LON0, H0)
    with pytest.raises(TypeError):
        coordinate_transform.forward_transform(LAT0, None, H0)
    with pytest.raises(TypeError):
        coordinate_transform.forward_transform(LAT0, LON0, None)
    with pytest.raises(TypeError):
        coordinate_transform.forward_transform(True, LON0, H0)
    with pytest.raises(ValueError):
        coordinate_transform.forward_transform(float("nan"), LON0, H0)
    with pytest.raises(ValueError):
        coordinate_transform.forward_transform(LAT0, LON0, float("inf"))
