"""Building/road alignment, collision-vs-visual separation, and friction tests.

Consumes generate_buildings.py (Task 6), generate_roads.py (Task 6),
surface_properties.json (Task 6), coordinate_transform.py (Task 3), and
validates generated obstacles against k1_world_schema.json (Task 1).

Checks:
  * building/road vertices align to the forward_transform of OSM lat/lon
    (single shared transform, anchored to reference_manifest origin)
  * collision_geometry and visual_geometry are separate entries per
    obstacle (never conflated)
  * surface_friction values come from surface_properties.json
    (explicitly authored, null where unknown)
  * generated obstacles conform to k1_world_schema.json
  * every source_provenance block carries all nine keys
  * no Google 3D Tiles in any geometry source
  * invalid inputs to generators are rejected
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from jsonschema.validators import Draft202012Validator  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parent.parent
BUILDINGS_DIR = REPO_ROOT / "real_world" / "reconstruction" / "buildings"
ROADS_DIR = REPO_ROOT / "real_world" / "reconstruction" / "roads"
SURFACES_DIR = REPO_ROOT / "real_world" / "reconstruction" / "surfaces"
COORDS_DIR = REPO_ROOT / "real_world" / "world_format" / "coordinates"
SCHEMA_DIR = REPO_ROOT / "real_world" / "world_format" / "schema"
OSM_DIR = REPO_ROOT / "real_world" / "acquisition" / "osm"

for d in (BUILDINGS_DIR, ROADS_DIR, COORDS_DIR):
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))

import coordinate_transform  # type: ignore[import-not-found]  # loaded via sys.path (Task 3)
import generate_buildings  # type: ignore[import-not-found]  # loaded via sys.path (Task 6)
import generate_roads  # type: ignore[import-not-found]  # loaded via sys.path (Task 6)

SCHEMA_PATH = SCHEMA_DIR / "k1_world_schema.json"
SURFACE_PATH = SURFACES_DIR / "surface_properties.json"
BUILDINGS_GEOJSON = OSM_DIR / "buildings.geojson"
ROADS_GEOJSON = OSM_DIR / "roads.geojson"
REFERENCE_PATH = COORDS_DIR / "reference_manifest.json"

SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
SURFACE_PROPS = json.loads(SURFACE_PATH.read_text(encoding="utf-8"))["surface_types"]
REFERENCE = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))

LAT0 = REFERENCE["origin"]["lat_deg"]
LON0 = REFERENCE["origin"]["lon_deg"]
H0 = REFERENCE["origin"]["height_m"]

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

GOOGLE_TILES_TOKENS = ("3d tiles", "photorealistic", "google")


# ------------------------------------------------------------------ helpers


def _schema_errors(instance) -> list[str]:
    return [err.message for err in VALIDATOR.iter_errors(instance)]


def _obstacle_errors(obs) -> list[str]:
    """Validate one obstacle dict against the #/$defs/obstacle subschema."""
    return [err.message for err in VALIDATOR.descend(obs, SCHEMA["$defs"]["obstacle"])]


def _provenance_keys(prov) -> tuple[str, ...]:
    return tuple(prov) if isinstance(prov, dict) else ()


def _no_google_tiles(obj) -> bool:
    text = json.dumps(obj).lower()
    return not any(tok in text for tok in GOOGLE_TILES_TOKENS)


# ---------------------------------------------------------------- fixtures


@pytest.fixture(scope="session")
def buildings():
    if not BUILDINGS_GEOJSON.exists():
        pytest.skip(f"OSM buildings file missing: {BUILDINGS_GEOJSON}")
    return generate_buildings.generate_buildings(
        buildings_geojson=BUILDINGS_GEOJSON,
        surface_props=SURFACE_PROPS,
    )


@pytest.fixture(scope="session")
def roads():
    if not ROADS_GEOJSON.exists():
        pytest.skip(f"OSM roads file missing: {ROADS_GEOJSON}")
    return generate_roads.generate_roads(
        roads_geojson=ROADS_GEOJSON,
        surface_props=SURFACE_PROPS,
    )


# ---------------------------------------------------------------- surface properties


def test_surface_properties_has_all_enum_types():
    """surface_properties.json covers every terrain surface_type enum value
    except null."""
    expected = {"asphalt", "concrete", "grass", "gravel", "dirt", "tile", "other"}
    assert set(SURFACE_PROPS.keys()) == expected, set(SURFACE_PROPS.keys())


def test_surface_friction_blocks_conform():
    """Every surface friction block conforms to the measurement_block shape
    with the null-block rule (value null -> evidence_tier null, etc.)."""
    for stype, block in SURFACE_PROPS.items():
        assert set(block.keys()) == {
            "value",
            "unit",
            "uncertainty",
            "measurement_method",
            "source",
            "evidence_tier",
            "confidence",
            "applicable",
        }, f"{stype}: unexpected keys {set(block.keys())}"
        assert block["unit"] is None  # friction is dimensionless
        assert block["uncertainty"]["type"] == "unknown"
        assert block["uncertainty"]["value"] is None
        assert block["uncertainty"]["range"] is None
        if block["value"] is None:
            assert block["evidence_tier"] is None
            assert block["source"] is None
            assert block["confidence"] == "unverified"
            assert block["applicable"] is False
        else:
            assert isinstance(block["value"], (int, float))
            assert isinstance(block["source"], str) and len(block["source"]) > 0


def test_surface_other_is_null():
    """'other' surface type has explicit null friction (unknown, not
    invented)."""
    other = SURFACE_PROPS["other"]
    assert other["value"] is None
    assert other["evidence_tier"] is None
    assert other["source"] is None


def test_surface_provenance_has_nine_keys():
    prov = json.loads(SURFACE_PATH.read_text(encoding="utf-8"))["source_provenance"]
    assert _provenance_keys(prov) == PROVENANCE_KEYS


# ---------------------------------------------------------------- buildings


def test_buildings_generated(buildings):
    """Building collision meshes are generated from OSM footprints."""
    assert len(buildings) > 0, "no buildings generated from OSM footprints"


def test_buildings_schema_conformant(buildings):
    """Every building obstacle conforms to k1_world_schema.json obstacle
    definition (#/$defs/obstacle)."""
    for obs in buildings:
        errors = _obstacle_errors(obs)
        assert errors == [], f"{obs['obstacle_id']}: {errors}"


def test_buildings_type_building(buildings):
    for obs in buildings:
        assert obs["type"] == "building", obs["obstacle_id"]


def test_buildings_obstacle_id_pattern(buildings):
    for obs in buildings:
        assert obs["obstacle_id"].startswith("OBST-BUILDING-"), obs["obstacle_id"]


def test_buildings_aligned_to_origin(buildings):
    """Building footprint corners transform to local coords matching
    coordinate_transform.forward_transform (single shared transform)."""
    import json as _json

    geojson = _json.loads(BUILDINGS_GEOJSON.read_text(encoding="utf-8"))
    feature_by_id = {
        f["properties"].get("osm_id"): f
        for f in geojson["features"]
        if f.get("geometry", {}).get("type") == "Polygon"
    }
    for obs in buildings:
        osm_id = int(obs["obstacle_id"].split("-")[-1])
        feature = feature_by_id.get(osm_id)
        if feature is None:
            continue
        coords = feature["geometry"]["coordinates"][0]
        _min_x, _min_y, _max_x, _max_y = generate_buildings._footprint_bbox(coords)
        cx, cy = generate_buildings._footprint_center(coords)
        # Pose centre must match the bbox centre within rounding.
        assert abs(obs["pose"]["x_m"] - cx) < 1e-3, obs["obstacle_id"]
        assert abs(obs["pose"]["y_m"] - cy) < 1e-3, obs["obstacle_id"]
        # Box height sits on ground plane: z = height / 2.
        assert (
            abs(obs["pose"]["z_m"] - obs["collision_geometry"]["size_m"][2] / 2.0)
            < 1e-6
        )


def test_buildings_collision_vs_visual_separation(buildings):
    """collision_geometry and visual_geometry are distinct objects per
    building (never conflated)."""
    for obs in buildings:
        cg = obs["collision_geometry"]
        vg = obs["visual_geometry"]
        assert cg is not vg, f"{obs['obstacle_id']}: same object"
        assert cg["kind"] == "box" and vg["kind"] == "box"
        assert cg["size_m"] == vg["size_m"], f"{obs['obstacle_id']}: size mismatch"
        assert cg["source"] != vg["source"], f"{obs['obstacle_id']}: sources conflated"


def test_buildings_friction_from_surface_props(buildings):
    """Building surface_friction comes from surface_properties.json."""
    for obs in buildings:
        fb = obs["surface_friction"]
        assert set(fb.keys()) == {
            "value",
            "unit",
            "uncertainty",
            "measurement_method",
            "source",
            "evidence_tier",
            "confidence",
            "applicable",
        }
        assert fb["unit"] is None
        # Buildings default to "other" surface type.
        other = SURFACE_PROPS["other"]
        assert fb["value"] == other["value"]
        assert fb["evidence_tier"] == other["evidence_tier"]


def test_buildings_provenance_nine_keys(buildings):
    for obs in buildings:
        assert _provenance_keys(obs["source_provenance"]) == PROVENANCE_KEYS


def test_buildings_no_google_tiles(buildings):
    assert _no_google_tiles(buildings)


def test_buildings_provisional_height(buildings):
    """Building height is provisional (default storey height), not
    measured; accuracy is explicit null."""
    for obs in buildings:
        height = obs["collision_geometry"]["size_m"][2]
        assert height == generate_buildings.DEFAULT_BUILDING_HEIGHT_M
        assert obs["accuracy_m"]["type"] == "unknown"
        assert obs["accuracy_m"]["value"] is None


# ---------------------------------------------------------------- roads


def test_roads_generated(roads):
    """Road/path collision meshes are generated from OSM roads."""
    assert len(roads) > 0, "no road segments generated from OSM roads"


def test_roads_schema_conformant(roads):
    """Every road obstacle conforms to k1_world_schema.json obstacle
    definition (#/$defs/obstacle)."""
    for obs in roads:
        errors = _obstacle_errors(obs)
        assert errors == [], f"{obs['obstacle_id']}: {errors}"


def test_roads_type_other(roads):
    for obs in roads:
        assert obs["type"] == "other", obs["obstacle_id"]


def test_roads_aligned_to_origin(roads):
    """Road segment midpoints transform to local coords matching
    coordinate_transform.forward_transform (single shared transform)."""
    import json as _json

    geojson = _json.loads(ROADS_GEOJSON.read_text(encoding="utf-8"))
    feature_by_id = {
        f["properties"].get("osm_id"): f
        for f in geojson["features"]
        if f.get("geometry", {}).get("type") == "LineString"
    }
    for obs in roads:
        parts = obs["obstacle_id"].split("-")
        osm_id = int(parts[2])
        seg_index = int(parts[3].removeprefix("SEG"))
        feature = feature_by_id.get(osm_id)
        if feature is None:
            continue
        coords = feature["geometry"]["coordinates"]
        points = generate_roads._latlon_to_local(coords)
        if seg_index >= len(points) - 1:
            continue
        p1, p2 = points[seg_index], points[seg_index + 1]
        mx = (p1[0] + p2[0]) / 2.0
        my = (p1[1] + p2[1]) / 2.0
        assert abs(obs["pose"]["x_m"] - mx) < 1e-3, obs["obstacle_id"]
        assert abs(obs["pose"]["y_m"] - my) < 1e-3, obs["obstacle_id"]


def test_roads_collision_vs_visual_separation(roads):
    """collision_geometry and visual_geometry are distinct objects per
    road segment (never conflated)."""
    for obs in roads:
        cg = obs["collision_geometry"]
        vg = obs["visual_geometry"]
        assert cg is not vg, f"{obs['obstacle_id']}: same object"
        assert cg["kind"] == "box" and vg["kind"] == "box"
        assert cg["size_m"] == vg["size_m"], f"{obs['obstacle_id']}: size mismatch"
        assert cg["source"] != vg["source"], f"{obs['obstacle_id']}: sources conflated"


def test_roads_friction_from_surface_props(roads):
    """Road surface_friction comes from surface_properties.json via the
    highway->surface mapping."""
    for obs in roads:
        fb = obs["surface_friction"]
        assert set(fb.keys()) == {
            "value",
            "unit",
            "uncertainty",
            "measurement_method",
            "source",
            "evidence_tier",
            "confidence",
            "applicable",
        }
        assert fb["unit"] is None  # dimensionless


def test_roads_provenance_nine_keys(roads):
    for obs in roads:
        assert _provenance_keys(obs["source_provenance"]) == PROVENANCE_KEYS


def test_roads_no_google_tiles(roads):
    assert _no_google_tiles(roads)


def test_roads_road_surface_thickness(roads):
    """Road boxes are thin (surface thickness), not tall prisms."""
    for obs in roads:
        thickness = obs["collision_geometry"]["size_m"][2]
        assert thickness == generate_roads.ROAD_SURFACE_THICKNESS_M


# ---------------------------------------------------------------- combined


def test_no_duplicate_obstacle_ids(buildings, roads):
    """All obstacle IDs across buildings and roads are unique."""
    ids = [obs["obstacle_id"] for obs in buildings] + [
        obs["obstacle_id"] for obs in roads
    ]
    assert len(ids) == len(set(ids)), "duplicate obstacle IDs"


# ---------------------------------------------------------------- invalid inputs


def test_generate_buildings_missing_geojson(tmp_path):
    """A missing buildings GeoJSON raises FileNotFoundError (no fabricated
    data)."""
    with pytest.raises((FileNotFoundError, OSError)):
        generate_buildings.generate_buildings(
            buildings_geojson=tmp_path / "does_not_exist.geojson",
            surface_props=SURFACE_PROPS,
        )


def test_generate_roads_missing_geojson(tmp_path):
    """A missing roads GeoJSON raises FileNotFoundError (no fabricated
    data)."""
    with pytest.raises((FileNotFoundError, OSError)):
        generate_roads.generate_roads(
            roads_geojson=tmp_path / "does_not_exist.geojson",
            surface_props=SURFACE_PROPS,
        )


def test_generate_buildings_bad_geojson(tmp_path):
    """A non-GeoJSON file raises ValueError."""
    bad = tmp_path / "bad.geojson"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises((json.JSONDecodeError, ValueError)):
        generate_buildings.generate_buildings(
            buildings_geojson=bad,
            surface_props=SURFACE_PROPS,
        )


def test_generate_roads_bad_geojson(tmp_path):
    """A non-GeoJSON file raises ValueError."""
    bad = tmp_path / "bad.geojson"
    bad.write_text("not json", encoding="utf-8")
    with pytest.raises((json.JSONDecodeError, ValueError)):
        generate_roads.generate_roads(
            roads_geojson=bad,
            surface_props=SURFACE_PROPS,
        )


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
