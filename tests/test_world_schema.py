"""Tests for the K1 canonical world schema, coordinate spec, and validator.

Covers: schema validity, valid manifest acceptance, invalid-input rejection
(missing required fields, wrong types, extra properties violating
additionalProperties: false, missing/incomplete provenance), the null-block
rule, the Google 3D Tiles physical-geometry prohibition, coordinate transform
forward/inverse and round-trip, and the validator CLI rejecting a malformed
manifest with actionable errors.
"""

from __future__ import annotations

import copy
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema.validators import Draft202012Validator

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = (
    REPO_ROOT / "real_world" / "world_format" / "schema" / "k1_world_schema.json"
)
COORDS_PATH = (
    REPO_ROOT / "real_world" / "world_format" / "coordinates" / "coordinate_spec.json"
)
VALIDATION_DIR = REPO_ROOT / "real_world" / "world_format" / "validation"
VALIDATOR_SCRIPT = VALIDATION_DIR / "validate_world.py"
if str(VALIDATION_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATION_DIR))

import validate_alignment
import validate_world

REQUIRED_TOP_LEVEL = (
    "schema_version",
    "world_id",
    "frame",
    "terrain",
    "obstacles",
    "source_provenance",
)

# Aggregated pilot world manifest (Agent 1, Task 7) and its references.
MANIFEST_PATH = (
    REPO_ROOT / "real_world" / "reconstruction" / "pilot_world_manifest.json"
)
REFERENCE_PATH = (
    REPO_ROOT
    / "real_world"
    / "world_format"
    / "coordinates"
    / "reference_manifest.json"
)
MESH_PATH = (
    REPO_ROOT / "real_world" / "reconstruction" / "terrain" / "terrain_mesh.json"
)
DEM_SIDECAR_PATH = (
    REPO_ROOT / "real_world" / "acquisition" / "elevation" / "dem_grid.json"
)

MANIFEST = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
REFERENCE = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))

# Coordinate-spec origin (Hyderabad pilot placeholder) and independently
# computed expected transform values (R = 6378137.0 m, lat0 = 17.3850 deg).
LAT0 = 17.3850
LON0 = 78.4867
H0 = 515.0
R = 6378137.0
COS_LAT0 = math.cos(math.radians(LAT0))
DEG_TO_M = math.radians(1e-6)  # 1e-6 deg of latitude
EXPECTED_Y_PER_1E6_DEG_LAT = R * DEG_TO_M  # 0.11131949079327356 m
EXPECTED_X_PER_1E6_DEG_LON = R * COS_LAT0 * DEG_TO_M  # 0.10623425888225776 m


# ------------------------------------------------------------------- fixtures


@pytest.fixture(scope="session")
def schema():
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def spec():
    return json.loads(COORDS_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def valid_manifest(spec):
    return _build_valid_manifest(spec)


# ---------------------------------------------------------------- helpers


def valid_provenance(overrides=None):
    prov = {
        "publisher": "K1 Real-World Digital Twin workstream",
        "publication_date": "2026-12-30",
        "document_version": "1.0.0",
        "original_url": None,
        "source_type": "internal_specification",
        "extracted_parameters": None,
        "applicability": "K1 world manifest",
        "confidence_limitations": None,
        "evidence_tier": "provisional",
    }
    if overrides:
        prov.update(overrides)
    return prov


def null_measurement_block():
    """Unknown measurement: every field explicit null except confidence."""
    return {
        "value": None,
        "unit": None,
        "uncertainty": {
            "type": "unknown",
            "unit": None,
            "method": None,
            "value": None,
            "range": None,
        },
        "measurement_method": None,
        "source": None,
        "evidence_tier": None,
        "confidence": "unverified",
        "applicable": "pending",
    }


def measured_block(value, unit=None):
    """Measurement block (for surface_friction, dimensionless unit null)."""
    return {
        "value": value,
        "unit": unit,
        "uncertainty": {
            "type": "absolute",
            "unit": unit,
            "method": "survey",
            "value": 0.05,
            "range": None,
        },
        "measurement_method": "GNSS survey",
        "source": "K1 pilot site survey",
        "evidence_tier": "measured",
        "confidence": "high",
        "applicable": True,
    }


def uncertainty_block(atype="absolute", unit="m", value=0.05):
    """Uncertainty block (for pose/geometry accuracy fields)."""
    return {
        "type": atype,
        "unit": unit,
        "method": "survey",
        "value": value,
        "range": None,
    }


def _build_valid_manifest(spec):
    origin = spec["origin"]
    return {
        "schema_version": "1.0.0",
        "world_id": "WORLD-PILOT-HYDERABAD-001",
        "frame": {
            "coordinate_spec_ref": str(COORDS_PATH),
            "origin_lat_deg": origin["lat_deg"],
            "origin_lon_deg": origin["lon_deg"],
            "origin_height_m": origin["height_m"],
            "axes": "+X forward, +Y robot-left, +Z up",
            "units": "metres",
            "handedness": "right-handed",
            "ground_plane_z": 0,
            "source_provenance": valid_provenance(),
            "notes": None,
        },
        "terrain": {
            "elevation_model": None,
            "elevation_min_m": null_measurement_block(),
            "elevation_max_m": null_measurement_block(),
            "surface_type": None,
            "surface_friction": null_measurement_block(),
            "accuracy_m": {
                "type": "unknown",
                "unit": None,
                "method": None,
                "value": None,
                "range": None,
            },
            "source_provenance": valid_provenance(),
            "notes": None,
        },
        "obstacles": [
            {
                "obstacle_id": "OBST-PILOT-BUILDING-001",
                "type": "building",
                "pose": {
                    "x_m": 12.5,
                    "y_m": -8.0,
                    "z_m": 0.0,
                    "yaw_rad": 0.0,
                    "source": "pilot site survey",
                    "accuracy_m": uncertainty_block(value=0.1),
                },
                "collision_geometry": {
                    "kind": "box",
                    "size_m": [16.0, 9.0, 6.0],
                    "radius_m": None,
                    "length_m": None,
                    "mesh_path": None,
                    "mesh_format": None,
                    "source": "pilot site survey - simplified collision footprint",
                    "simplification_note": "roof and facade detail removed for collision",
                },
                "visual_geometry": {
                    "kind": "mesh",
                    "size_m": None,
                    "radius_m": None,
                    "length_m": None,
                    "mesh_path": "assets/buildings/pilot_001.glb",
                    "mesh_format": "glb",
                    "source": "pilot site survey - visual mesh",
                    "simplification_note": None,
                },
                "surface_friction": measured_block(0.7),
                "accuracy_m": uncertainty_block(value=0.05),
                "source_provenance": valid_provenance(),
                "notes": None,
            }
        ],
        "source_provenance": valid_provenance(),
        "notes": None,
    }


def validate(manifest, schema, spec):
    return validate_world.validate_manifest(manifest, schema, spec)


def write_manifest(tmp_path, manifest, name="manifest.json"):
    path = tmp_path / name
    path.write_text(json.dumps(manifest), encoding="utf-8", newline="\n")
    return path


def run_cli(manifest_path, extra_args=()):
    return subprocess.run(
        [sys.executable, str(VALIDATOR_SCRIPT), str(manifest_path), *extra_args],
        check=False,
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )


# ---------------------------------------------------------------- schema


def test_schema_is_valid_json_schema(schema):
    """The schema file itself parses and is a valid JSON Schema draft 2020-12."""
    Draft202012Validator.check_schema(schema)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["additionalProperties"] is False


def test_valid_manifest_passes(valid_manifest, schema, spec):
    """A complete valid world manifest produces no validation errors."""
    errors = validate(valid_manifest, schema, spec)
    assert errors == [], errors


def test_validator_cli_accepts_valid_manifest(tmp_path, valid_manifest, schema, spec):
    """The validator CLI exits 0 for a valid manifest."""
    assert validate(valid_manifest, schema, spec) == []
    path = write_manifest(tmp_path, valid_manifest)
    result = run_cli(path)
    assert result.returncode == 0, result.stderr
    assert "VALID:" in result.stdout


# ------------------------------------------- missing required fields


@pytest.mark.parametrize("field", REQUIRED_TOP_LEVEL)
def test_missing_required_top_level_field_rejected(field, valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    del broken[field]
    errors = validate(broken, schema, spec)
    assert errors, f"missing {field} was not rejected"
    assert any(field in err for err in errors), errors


def test_missing_frame_subfields_rejected(valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    del broken["frame"]["coordinate_spec_ref"]
    errors = validate(broken, schema, spec)
    assert errors, "missing coordinate_spec_ref was not rejected"
    assert any("coordinate_spec_ref" in err for err in errors), errors


# ------------------------------------------------------------- wrong types


@pytest.mark.parametrize(
    "field, bad_value",
    [
        ("world_id", 12345),
        ("schema_version", None),
        ("obstacles", "not an array"),
        ("frame.origin_height_m", "515"),
        ("terrain.surface_friction", 0.7),
    ],
)
def test_wrong_types_rejected(valid_manifest, schema, spec, field, bad_value):
    broken = copy.deepcopy(valid_manifest)
    target = broken
    parts = field.split(".")
    for part in parts[:-1]:
        target = target[part]
    target[parts[-1]] = bad_value
    errors = validate(broken, schema, spec)
    assert errors, f"{field}={bad_value!r} was not rejected"


# ------------------------------------------------------------- id patterns


@pytest.mark.parametrize(
    "bad_id", ["world-pilot-001", "WORLD pilot", "WORLD-", "OBST-001"]
)
def test_id_pattern_rejected(valid_manifest, schema, spec, bad_id):
    broken = copy.deepcopy(valid_manifest)
    broken["world_id"] = bad_id
    errors = validate(broken, schema, spec)
    assert errors, f"world_id {bad_id!r} was not rejected"


# ------------------------------------------------------------- additionalProperties


def test_extra_top_level_property_rejected(valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    broken["extra_field"] = 1
    errors = validate(broken, schema, spec)
    assert errors, "extra top-level property was not rejected"
    assert any("additional" in err.lower() or "extra_field" in err for err in errors), (
        errors
    )


def test_extra_obstacle_property_rejected(valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    broken["obstacles"][0]["extra_field"] = 1
    errors = validate(broken, schema, spec)
    assert errors, "extra obstacle property was not rejected"


# ------------------------------------------------------------- provenance


def test_missing_top_level_provenance_rejected(valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    del broken["source_provenance"]
    errors = validate(broken, schema, spec)
    assert errors, "missing provenance was not rejected"
    assert any("source_provenance" in err for err in errors), errors


@pytest.mark.parametrize("key", validate_world.SOURCE_PROVENANCE_KEYS)
def test_incomplete_provenance_rejected(key, valid_manifest, schema, spec):
    """Every one of the nine source_provenance keys is required (null allowed)."""
    broken = copy.deepcopy(valid_manifest)
    del broken["source_provenance"][key]
    errors = validate(broken, schema, spec)
    assert errors, f"provenance missing {key} was not rejected"
    assert any(key in err for err in errors), errors


def test_obstacle_incomplete_provenance_rejected(valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    del broken["obstacles"][0]["source_provenance"]["publisher"]
    errors = validate(broken, schema, spec)
    assert errors, "obstacle provenance missing publisher was not rejected"
    assert any("publisher" in err for err in errors), errors


# ---------------------------------------------------------------- null block


def test_null_block_explicit_nulls_accepted(valid_manifest, schema, spec):
    """Unknowns as explicit nulls pass; the schema never invents values."""
    manifest = copy.deepcopy(valid_manifest)
    manifest["terrain"] = {
        "elevation_model": None,
        "elevation_min_m": null_measurement_block(),
        "elevation_max_m": null_measurement_block(),
        "surface_type": None,
        "surface_friction": null_measurement_block(),
        "accuracy_m": {
            "type": "unknown",
            "unit": None,
            "method": None,
            "value": None,
            "range": None,
        },
        "source_provenance": valid_provenance(),
        "notes": None,
    }
    errors = validate(manifest, schema, spec)
    assert errors == [], errors


def test_null_block_null_value_requires_unverified(valid_manifest, schema, spec):
    """A null measurement value forces evidence_tier null / confidence unverified
    (measurement_block null-block rule, mirrored from environments.schema.json)."""
    broken = copy.deepcopy(valid_manifest)
    block = copy.deepcopy(measured_block(0.7))
    block["value"] = None  # unknown value but kept a measured tier: invalid
    block["evidence_tier"] = "measured"
    broken["terrain"]["surface_friction"] = block
    errors = validate(broken, schema, spec)
    assert errors, "null value with measured evidence tier was not rejected"


# --------------------------------------------- Google 3D Tiles prohibition


def test_google_3d_tiles_collision_source_rejected(valid_manifest, schema, spec):
    """Google Photorealistic 3D Tiles is visualization-only, never collision geometry."""
    broken = copy.deepcopy(valid_manifest)
    broken["obstacles"][0]["collision_geometry"]["source"] = (
        "Google Photorealistic 3D Tiles mesh"
    )
    errors = validate(broken, schema, spec)
    assert errors, "3D Tiles collision source was not rejected"
    assert any("collision_geometry" in err and "3D" in err for err in errors), errors


def test_google_3d_tiles_visual_source_allowed(valid_manifest, schema, spec):
    """The same source is allowed on visual geometry (visualization only)."""
    manifest = copy.deepcopy(valid_manifest)
    manifest["obstacles"][0]["visual_geometry"]["source"] = (
        "Google Photorealistic 3D Tiles mesh"
    )
    errors = validate(manifest, schema, spec)
    assert errors == [], errors


# -------------------------------------------- coordinate spec / transforms


def test_coordinate_spec_defines_forward_and_inverse(spec):
    """The spec documents both directions of the lat/lon <-> local transform."""
    assert "formulas_forward" in spec["projection"]
    assert "formulas_inverse" in spec["projection"]
    assert (
        spec["restrictions"]["google_3d_tiles"][
            "prohibited_as_physical_geometry_source"
        ]
        is True
    )
    assert spec["origin"]["lat_deg"] == LAT0
    assert spec["origin"]["lon_deg"] == LON0
    assert spec["origin"]["height_m"] == H0


def test_forward_transform_origin_is_zero(spec):
    """The origin maps to local (0, 0, 0)."""
    x, y, z = validate_world.forward_transform(spec, LAT0, LON0, H0)
    assert x == 0.0
    assert y == 0.0
    assert z == 0.0


def test_forward_transform_known_offsets(spec):
    """1e-6 deg of lat/lon at the origin equals the expected metre offset."""
    x, y, z = validate_world.forward_transform(spec, LAT0, LON0 + 1e-6, H0)
    assert abs(x - EXPECTED_X_PER_1E6_DEG_LON) < 1e-9
    assert y == 0.0
    assert z == 0.0
    x, y, z = validate_world.forward_transform(spec, LAT0 + 1e-6, LON0, H0)
    assert x == 0.0
    assert abs(y - EXPECTED_Y_PER_1E6_DEG_LAT) < 1e-9
    assert z == 0.0


def test_inverse_transform_known_offsets(spec):
    """Inverse of a metre offset recovers the angular offset."""
    lat, lon, h = validate_world.inverse_transform(
        spec, EXPECTED_X_PER_1E6_DEG_LON, 0.0, 0.0
    )
    assert abs(lon - (LON0 + 1e-6)) < 1e-9
    assert abs(lat - LAT0) < 1e-9
    assert h == H0
    lat, lon, h = validate_world.inverse_transform(
        spec, 0.0, EXPECTED_Y_PER_1E6_DEG_LAT, 0.0
    )
    assert abs(lat - (LAT0 + 1e-6)) < 1e-9
    assert abs(lon - LON0) < 1e-9


def test_lat_lon_round_trip(spec):
    """lat/lon -> local -> lat/lon recovers the input within tolerance."""
    points = [
        (LAT0, LON0, H0),
        (
            spec["validity_bounds"]["lat_deg"]["min"],
            spec["validity_bounds"]["lon_deg"]["min"],
            H0,
        ),
        (
            spec["validity_bounds"]["lat_deg"]["min"],
            spec["validity_bounds"]["lon_deg"]["max"],
            H0,
        ),
        (
            spec["validity_bounds"]["lat_deg"]["max"],
            spec["validity_bounds"]["lon_deg"]["min"],
            H0,
        ),
        (
            spec["validity_bounds"]["lat_deg"]["max"],
            spec["validity_bounds"]["lon_deg"]["max"],
            H0,
        ),
        (LAT0 + 0.001, LON0 - 0.002, H0 + 12.0),
    ]
    tolerance = spec["round_trip"]["tolerance_deg"]
    for lat, lon, h in points:
        x, y, z = validate_world.forward_transform(spec, lat, lon, h)
        lat2, lon2, h2 = validate_world.inverse_transform(spec, x, y, z)
        assert abs(lat2 - lat) <= tolerance, (lat, lon, lat2)
        assert abs(lon2 - lon) <= tolerance, (lat, lon, lon2)
        assert abs(h2 - h) <= 1e-6, (h, h2)


def test_local_round_trip(spec):
    """local -> lat/lon -> local recovers within the metre tolerance."""
    points = [
        (0.0, 0.0, 0.0),
        (EXPECTED_X_PER_1E6_DEG_LON, EXPECTED_Y_PER_1E6_DEG_LAT, 5.0),
        (-1000.0, 2000.0, -12.0),
        (
            spec["validity_bounds"]["local_x_m"]["max"],
            spec["validity_bounds"]["local_y_m"]["max"],
            0.0,
        ),
    ]
    tolerance = spec["round_trip"]["tolerance_m"]
    for x, y, z in points:
        lat, lon, h = validate_world.inverse_transform(spec, x, y, z)
        x2, y2, z2 = validate_world.forward_transform(spec, lat, lon, h)
        assert abs(x2 - x) <= tolerance, (x, x2)
        assert abs(y2 - y) <= tolerance, (y, y2)
        assert abs(z2 - z) <= tolerance, (z, z2)


def test_validity_bounds_match_forward_transform(spec):
    """Documented local metre bounds equal the forward transform of the lat/lon bounds."""
    bounds = spec["validity_bounds"]
    x_min, _, _ = validate_world.forward_transform(
        spec, LAT0, bounds["lon_deg"]["min"], H0
    )
    x_max, _, _ = validate_world.forward_transform(
        spec, LAT0, bounds["lon_deg"]["max"], H0
    )
    _, y_min, _ = validate_world.forward_transform(
        spec, bounds["lat_deg"]["min"], LON0, H0
    )
    _, y_max, _ = validate_world.forward_transform(
        spec, bounds["lat_deg"]["max"], LON0, H0
    )
    assert abs(x_min - bounds["local_x_m"]["min"]) < 1e-6
    assert abs(x_max - bounds["local_x_m"]["max"]) < 1e-6
    assert abs(y_min - bounds["local_y_m"]["min"]) < 1e-6
    assert abs(y_max - bounds["local_y_m"]["max"]) < 1e-6


def test_origin_within_validity_bounds(spec):
    bounds = spec["validity_bounds"]
    assert (
        bounds["lat_deg"]["min"]
        <= spec["origin"]["lat_deg"]
        <= bounds["lat_deg"]["max"]
    )
    assert (
        bounds["lon_deg"]["min"]
        <= spec["origin"]["lon_deg"]
        <= bounds["lon_deg"]["max"]
    )


# ------------------------------------------------ manifest/frame consistency


def test_manifest_frame_origin_mismatch_rejected(valid_manifest, schema, spec):
    """One shared transform: manifest frame origin must match the spec origin."""
    broken = copy.deepcopy(valid_manifest)
    broken["frame"]["origin_lat_deg"] = spec["origin"]["lat_deg"] + 0.001
    errors = validate(broken, schema, spec)
    assert errors, "frame origin mismatch was not rejected"
    assert any("shared transform" in err for err in errors), errors


def test_manifest_frame_origin_outside_bounds_rejected(valid_manifest, schema, spec):
    broken = copy.deepcopy(valid_manifest)
    broken["frame"]["origin_lat_deg"] = 48.8566  # Paris, outside Hyderabad bounds
    errors = validate(broken, schema, spec)
    assert errors, "frame origin outside validity bounds was not rejected"
    assert any("validity bounds" in err for err in errors), errors


# ------------------------------------------------------------ CLI rejection


def test_validator_cli_rejects_malformed_manifest(tmp_path, valid_manifest):
    """Independent acceptance evidence: the CLI exits non-zero on a malformed
    manifest and names the missing field in its output."""
    broken = copy.deepcopy(valid_manifest)
    del broken["world_id"]
    path = write_manifest(tmp_path, broken, "malformed.json")
    result = run_cli(path)
    assert result.returncode != 0
    assert "INVALID:" in result.stdout
    assert any("world_id" in err for err in result.stdout.splitlines()), result.stdout


def test_validator_cli_rejects_invalid_json(tmp_path):
    path = tmp_path / "not-json.json"
    path.write_text("{ not valid json", encoding="utf-8", newline="\n")
    result = run_cli(path)
    assert result.returncode != 0
    assert "not valid JSON" in result.stderr


# ------------------------------------------------ pilot world manifest (Task 7)


def test_pilot_world_manifest_loads():
    """The aggregated manifest loads and carries its version and ids."""
    assert MANIFEST["manifest_version"] == "1.0.0"
    assert MANIFEST["manifest_id"] == "MANIFEST-PILOT-WORLD-01"
    assert MANIFEST["world_id"] == "WORLD-HYD-PILOT-01"


def test_subsystems_reference_four_with_content_hashes():
    """Subsystems reference terrain, buildings, roads, surfaces, each with a
    sha256 content hash, and content_hashes keys match the subsystem paths."""
    subsystems = MANIFEST["subsystems"]
    assert set(subsystems) == {"terrain", "buildings", "roads", "surfaces"}
    for key, entry in subsystems.items():
        assert isinstance(entry["path"], str) and entry["path"], key
        assert isinstance(entry["content_hash"], str), key
        assert entry["content_hash"].startswith("sha256:"), key
        assert len(entry["content_hash"]) == len("sha256:") + 64, key
        assert entry.get("task") in (5, 6), key
    recorded = MANIFEST["content_hashes"]
    assert set(recorded) == {entry["path"] for entry in subsystems.values()}


def test_content_hashes_match_actual_files():
    """Recorded content hashes equal the actual file hashes (no hash drift)."""
    import hashlib

    recorded = MANIFEST["content_hashes"]
    for rel_path, expected in recorded.items():
        actual = (
            "sha256:" + hashlib.sha256((REPO_ROOT / rel_path).read_bytes()).hexdigest()
        )
        assert actual == expected, f"content hash drift for {rel_path}"


def test_frame_origin_matches_reference_manifest():
    """Manifest frame origin equals the reference manifest origin (one shared
    transform), per validate_alignment.check_frame_origin."""
    errors = validate_alignment.check_frame_origin(MANIFEST, REFERENCE)
    assert errors == [], errors
    frame = MANIFEST["frame"]
    origin = REFERENCE["origin"]
    assert frame["origin_lat_deg"] == origin["lat_deg"]
    assert frame["origin_lon_deg"] == origin["lon_deg"]
    assert frame["origin_height_m"] == origin["height_m"]


def test_world_manifest_schema_conformance(schema, spec):
    """The embedded world_manifest conforms to k1_world_schema.json via
    validate_world.py."""
    errors = validate_alignment.check_schema_conformance(MANIFEST, schema, spec)
    assert errors == [], errors


def test_mesh_bounds_bracket_source_corners(schema, spec):
    """Terrain mesh vertex bounds are bracketed by the forward-transform of the
    DEM source-data corners (1 m tolerance)."""
    errors = validate_alignment.check_mesh_bounds(
        MANIFEST, spec, MESH_PATH, DEM_SIDECAR_PATH
    )
    assert errors == [], errors


def test_collision_visual_separation():
    """Every obstacle keeps collision_geometry and visual_geometry separate."""
    errors = validate_alignment.check_collision_visual_separation(MANIFEST)
    assert errors == [], errors


# ------------------------------------------------ invalid-input cases


def test_frame_origin_mismatch_rejected():
    """A manifest whose frame origin deviates from the reference is rejected."""
    broken = copy.deepcopy(MANIFEST)
    broken["frame"]["origin_lat_deg"] = REFERENCE["origin"]["lat_deg"] + 0.001
    errors = validate_alignment.check_frame_origin(broken, REFERENCE)
    assert errors, "frame origin mismatch was not rejected"
    assert any("shared transform" in err for err in errors), errors


def test_content_hash_drift_rejected():
    """A tampered content hash is rejected as hash drift."""
    broken = copy.deepcopy(MANIFEST)
    key = "real_world/reconstruction/terrain/pilot_terrain.json"
    broken["content_hashes"][key] = "sha256:" + "0" * 64
    errors = validate_alignment.check_content_hashes(broken)
    assert errors, "content hash drift was not rejected"
    assert any("hash drift" in err for err in errors), errors


def test_google_3d_tiles_collision_rejected():
    """Google Photorealistic 3D Tiles is prohibited as collision geometry."""
    broken = copy.deepcopy(MANIFEST)
    collision = {
        "kind": "box",
        "size_m": [2.0, 2.0, 2.0],
        "source": "Google Photorealistic 3D Tiles mesh",
    }
    broken["world_manifest"]["obstacles"] = [
        {
            "obstacle_id": "OBST-PILOT-BAD-001",
            "type": "building",
            "collision_geometry": collision,
            "visual_geometry": {
                "kind": "box",
                "size_m": [2.0, 2.0, 2.0],
                "source": "visual mesh",
            },
        }
    ]
    errors = validate_alignment.check_collision_visual_separation(broken)
    assert errors, "3D Tiles collision source was not rejected"
    assert any("collision_geometry" in err and "3D" in err for err in errors), errors


def test_collision_visual_conflation_rejected():
    """Identical collision and visual geometry is rejected (must stay separate)."""
    broken = copy.deepcopy(MANIFEST)
    geom = {"kind": "box", "size_m": [2.0, 2.0, 2.0], "source": "survey"}
    broken["world_manifest"]["obstacles"] = [
        {
            "obstacle_id": "OBST-PILOT-BAD-002",
            "type": "building",
            "collision_geometry": geom,
            "visual_geometry": dict(geom),
        }
    ]
    errors = validate_alignment.check_collision_visual_separation(broken)
    assert errors, "collision/visual conflation was not rejected"
    assert any("identical" in err for err in errors), errors


def test_missing_world_provenance_rejected(schema, spec):
    """A missing world source_provenance block fails schema conformance."""
    broken = copy.deepcopy(MANIFEST)
    del broken["world_manifest"]["source_provenance"]
    errors = validate_alignment.check_schema_conformance(broken, schema, spec)
    assert errors, "missing provenance was not rejected"
    assert any("source_provenance" in err for err in errors), errors


def test_validate_missing_manifest_raises():
    """A missing manifest file raises SystemExit (no fabricated data)."""
    with pytest.raises(SystemExit):
        validate_alignment.validate(REPO_ROOT / "does_not_exist.json")


def test_validate_malformed_json_raises(tmp_path):
    """Malformed JSON raises SystemExit."""
    path = tmp_path / "bad.json"
    path.write_text("{ not valid json", encoding="utf-8", newline="\n")
    with pytest.raises(SystemExit):
        validate_alignment.validate(path)
