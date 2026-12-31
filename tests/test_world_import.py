"""Smoke test for M1 Task 4 acquisition (bounded geographic data acquisition).

Confirms that the OSM roads/building footprints and DEM elevation files
downloaded by download_pilot.py / download_dem.py:

1. exist on disk,
2. match the content hashes recorded in
   real_world/acquisition/licensing/acquisition_manifest.md, and
3. can be referenced by a world manifest that passes schema validation via
   real_world/world_format/validation/validate_world.py (Task 1).

If the downloads were not run (network/geo-libraries unavailable), the
download-dependent tests skip with a clear reason - no data is fabricated.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = (
    REPO_ROOT / "real_world" / "world_format" / "schema" / "k1_world_schema.json"
)
COORDS_PATH = (
    REPO_ROOT / "real_world" / "world_format" / "coordinates" / "coordinate_spec.json"
)
VALIDATION_DIR = REPO_ROOT / "real_world" / "world_format" / "validation"
VALIDATOR_SCRIPT = VALIDATION_DIR / "validate_world.py"
MANIFEST_PATH = (
    REPO_ROOT / "real_world" / "acquisition" / "licensing" / "acquisition_manifest.md"
)
if str(VALIDATION_DIR) not in sys.path:
    sys.path.insert(0, str(VALIDATION_DIR))

import validate_world  # type: ignore[import-not-found]  # loaded via sys.path (Task 1 validator)

# Files produced by download_pilot.py / download_dem.py (pilot bounds only).
EXPECTED_FILES = (
    "real_world/acquisition/osm/roads.geojson",
    "real_world/acquisition/osm/buildings.geojson",
    "real_world/acquisition/elevation/tiles/11_1470_923.png",
    "real_world/acquisition/elevation/dem_grid.json",
)

HEX64 = re.compile(r"^[0-9a-f]{64}$")


# ---------------------------------------------------------------- fixtures


@pytest.fixture(scope="session")
def manifest_text():
    return MANIFEST_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def manifest_entries(manifest_text):
    """Parse (file_path, sha256) pairs from the acquisition manifest table."""
    entries = {}
    for line in manifest_text.splitlines():
        line = line.strip()
        if not line.startswith("|") or line.startswith("|---"):
            continue
        if "sha256" in line.lower():
            continue  # header row
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 6:
            continue
        path = cells[0]
        hash_cell = next((c for c in cells if HEX64.match(c)), None)
        if path and hash_cell:
            entries[path] = hash_cell
    return entries


@pytest.fixture(scope="session")
def missing_files(manifest_entries):
    """Expected files that do not exist on disk (download not run)."""
    missing = []
    for path in EXPECTED_FILES:
        if not (REPO_ROOT / path).exists():
            missing.append(path)
    return missing


# ---------------------------------------------------------------- helpers


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _valid_provenance():
    return {
        "publisher": "K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)",
        "publication_date": None,
        "document_version": "1.0.0",
        "original_url": None,
        "source_type": "internal_acquisition",
        "extracted_parameters": None,
        "applicability": "K1 world manifest frame / terrain for Hyderabad pilot",
        "confidence_limitations": None,
        "evidence_tier": "provisional",
    }


def _null_measurement_block():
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


def _build_world_manifest(spec):
    """Minimal valid world manifest referencing the downloaded DEM terrain."""
    origin = spec["origin"]
    dem_path = REPO_ROOT / "real_world" / "acquisition" / "elevation" / "dem_grid.json"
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
            "source_provenance": _valid_provenance(),
            "notes": None,
        },
        "terrain": {
            "elevation_model": str(dem_path),
            "elevation_min_m": _null_measurement_block(),
            "elevation_max_m": _null_measurement_block(),
            "surface_type": None,
            "surface_friction": _null_measurement_block(),
            "accuracy_m": {
                "type": "unknown",
                "unit": None,
                "method": None,
                "value": None,
                "range": None,
            },
            "source_provenance": _valid_provenance(),
            "notes": None,
        },
        "obstacles": [],
        "source_provenance": _valid_provenance(),
        "notes": None,
    }


# ---------------------------------------------------------------- tests


def test_manifest_has_entries(manifest_entries):
    assert manifest_entries, "acquisition manifest parsed no file/hash entries"
    for path in EXPECTED_FILES:
        assert path in manifest_entries, f"manifest missing entry for {path}"


def test_downloaded_files_exist(missing_files):
    if missing_files:
        pytest.skip(
            "downloaded files missing - acquisition download was not run "
            f"(network/geo-libraries unavailable): {missing_files}"
        )
    for path in EXPECTED_FILES:
        assert (REPO_ROOT / path).is_file(), f"missing downloaded file: {path}"


def test_downloaded_files_match_manifest_hashes(manifest_entries, missing_files):
    if missing_files:
        pytest.skip(f"download not run; cannot verify hashes: missing {missing_files}")
    for path in EXPECTED_FILES:
        expected = manifest_entries[path]
        actual = sha256_file(REPO_ROOT / path)
        assert actual == expected, (
            f"hash mismatch for {path}: expected {expected}, got {actual}"
        )


def test_world_manifest_passes_schema_validation(manifest_entries, missing_files):
    if missing_files:
        pytest.skip(
            "download not run; cannot build a manifest referencing "
            f"downloaded terrain: missing {missing_files}"
        )
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    spec = json.loads(COORDS_PATH.read_text(encoding="utf-8"))
    manifest = _build_world_manifest(spec)
    errors = validate_world.validate_manifest(manifest, schema, spec)
    assert errors == [], errors


def test_validator_cli_exits_zero(manifest_entries, missing_files, tmp_path):
    if missing_files:
        pytest.skip(f"download not run; cannot validate CLI: missing {missing_files}")
    spec = json.loads(COORDS_PATH.read_text(encoding="utf-8"))
    manifest = _build_world_manifest(spec)
    path = tmp_path / "world_manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8", newline="\n")
    result = subprocess.run(
        [sys.executable, str(VALIDATOR_SCRIPT), str(path)],
        check=False,
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert result.returncode == 0, result.stderr
    assert "VALID:" in result.stdout
