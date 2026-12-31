"""Build a terrain mesh from the K1 Hyderabad pilot DEM.

Reads the SRTM-derived DEM tile (downloaded in Task 4), decodes elevations
from the Terrarium PNG, and expresses every vertex in the local metric frame
via the single shared coordinate_transform.forward_transform (Task 3) --
never a per-simulator lat/lon interpretation.

Outputs a JSON vertex/face mesh plus a world manifest fragment
(pilot_terrain.json) conforming to real_world/world_format/schema/k1_world_schema.json.

No third-party mesh libraries (trimesh, meshio, numpy-stl, ...) are available
in this environment, so the mesh is plain JSON arrays of [x, y, z] vertices
and [i, j, k] triangular faces, reproducible from dem_grid.json. Units are
metres per requirements/DESIGN_DECISIONS.md DD-02.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - environment dependency
    raise SystemExit(f"generate_terrain.py requires the Pillow package: {exc}") from exc

# ------------------------------------------------------------------ paths

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
COORDS_DIR = HERE.parents[1] / "world_format" / "coordinates"
DEM_DIR = HERE.parents[1] / "acquisition" / "elevation"
DEM_SIDECAR = DEM_DIR / "dem_grid.json"
TILES_DIR = DEM_DIR / "tiles"
MESH_OUT = HERE / "terrain_mesh.json"
MANIFEST_OUT = HERE / "pilot_terrain.json"

if str(COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(COORDS_DIR))

# Single shared transform (Task 3) -- imported, never re-implemented.
import coordinate_transform

NO_DATA_ELEVATION = -32768.0

# ------------------------------------------------------------------ DEM decode


def decode_tile_elevations(tile_path: Path) -> tuple[list[list[float]], int, int]:
    """Decode a Terrarium PNG tile to a row-major 2D elevation grid (metres).

    Encoding observed from the bucket: elevation_m = R * 256 + G - 32768
    (the B byte is unused). -32768 marks no-data. Same decoder as
    real_world/acquisition/elevation/download_dem.py (Task 4).
    """
    with Image.open(tile_path) as src:
        img = src.convert("RGB")
        width, height = img.size
        raw = img.tobytes()
    flat: list[float] = []
    for i in range(0, len(raw), 3):
        r = raw[i]
        g = raw[i + 1]
        flat.append(r * 256 + g - 32768)
    grid: list[list[float]] = []
    for row in range(height):
        grid.append(flat[row * width : (row + 1) * width])
    return grid, width, height


def _pixel_to_latlon(
    z: int, x: int, y: int, col: int, row: int, tile_size: int = 256
) -> tuple[float, float]:
    """Web-mercator tile pixel center -> (lat_deg, lon_deg).

    Inverse of the tiling math in download_dem.py (Task 4).
    """
    n = float(1 << z)
    xt = (x + (col + 0.5) / tile_size) / n
    yt = (y + (row + 0.5) / tile_size) / n
    lon_deg = xt * 360.0 - 180.0
    lat_deg = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * yt))))
    return lat_deg, lon_deg


# ------------------------------------------------------------------ mesh build


def build_mesh(dem_sidecar: Path = DEM_SIDECAR, tiles_dir: Path = TILES_DIR) -> dict:
    """Build a triangulated terrain mesh from the DEM sidecar + tile(s).

    Every vertex is expressed in the local metric frame via
    coordinate_transform.forward_transform. Returns a dict with vertices,
    faces, and extent stats.
    """
    sidecar = json.loads(Path(dem_sidecar).read_text(encoding="utf-8"))
    tiles = sidecar["tiles"]
    if not tiles:
        raise RuntimeError("no DEM tiles in sidecar: cannot build terrain mesh")

    vertices: list[list[float]] = []
    faces: list[list[int]] = []
    elevations: list[float] = []

    for tile in tiles:
        tile_path = Path(tile["file"])
        if not tile_path.exists():
            raise RuntimeError(f"DEM tile not found: {tile_path}")
        zoom = int(tile["zoom"])
        tx = int(tile["x"])
        ty = int(tile["y"])
        width = int(tile["width"])
        height = int(tile["height"])

        grid, w, h = decode_tile_elevations(tile_path)
        if w != width or h != height:
            raise RuntimeError(
                f"tile {zoom}/{tx}/{ty}: decoded {w}x{h}, sidecar says {width}x{height}"
            )

        # vid[row][col] = global vertex index, or -1 for no-data / skipped.
        vid = [[-1] * w for _ in range(h)]
        for row in range(h):
            for col in range(w):
                elev = grid[row][col]
                if elev == NO_DATA_ELEVATION:
                    continue
                lat, lon = _pixel_to_latlon(zoom, tx, ty, col, row, w)
                x, y, z = coordinate_transform.forward_transform(lat, lon, elev)
                vertices.append([x, y, z])
                elevations.append(elev)
                vid[row][col] = len(vertices) - 1

        # Triangulate each 2x2 cell with all four corners valid.
        for row in range(h - 1):
            for col in range(w - 1):
                v00 = vid[row][col]
                v01 = vid[row][col + 1]
                v10 = vid[row + 1][col]
                v11 = vid[row + 1][col + 1]
                if v00 < 0 or v01 < 0 or v10 < 0 or v11 < 0:
                    continue
                faces.append([v00, v01, v11])
                faces.append([v00, v11, v10])

    if not vertices:
        raise RuntimeError("no valid DEM elevations: cannot build terrain mesh")

    zs = [v[2] for v in vertices]
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]

    return {
        "format": "k1_terrain_mesh_v1",
        "vertex_count": len(vertices),
        "face_count": len(faces),
        "vertices": vertices,
        "faces": faces,
        "elevation_min_m": min(elevations),
        "elevation_max_m": max(elevations),
        "z_min_m": min(zs),
        "z_max_m": max(zs),
        "x_min_m": min(xs),
        "x_max_m": max(xs),
        "y_min_m": min(ys),
        "y_max_m": max(ys),
        "source": "NASA SRTM (public domain) via elevation-tiles-prod",
        "encoding": "elevation_m = R * 256 + G - 32768",
        "tiles": tiles,
    }


# ------------------------------------------------------------------ manifest fragment


def _measurement_block(
    value,
    unit,
    uncertainty,
    measurement_method,
    source,
    evidence_tier,
    confidence,
    applicable,
) -> dict:
    return {
        "value": value,
        "unit": unit,
        "uncertainty": uncertainty,
        "measurement_method": measurement_method,
        "source": source,
        "evidence_tier": evidence_tier,
        "confidence": confidence,
        "applicable": applicable,
    }


def _uncertainty_block(u_type, unit, method, value, value_range) -> dict:
    return {
        "type": u_type,
        "unit": unit,
        "method": method,
        "value": value,
        "range": value_range,
    }


def _source_provenance(
    publisher,
    publication_date,
    document_version,
    original_url,
    source_type,
    extracted_parameters,
    applicability,
    confidence_limitations,
    evidence_tier,
) -> dict:
    return {
        "publisher": publisher,
        "publication_date": publication_date,
        "document_version": document_version,
        "original_url": original_url,
        "source_type": source_type,
        "extracted_parameters": extracted_parameters,
        "applicability": applicability,
        "confidence_limitations": confidence_limitations,
        "evidence_tier": evidence_tier,
    }


UNCERTAINTY_UNKNOWN = _uncertainty_block("unknown", None, None, None, None)


def build_manifest(mesh: dict, sidecar: dict) -> dict:
    """Build the pilot_terrain.json world manifest fragment.

    Conforms to k1_world_schema.json: terrain block with elevation_model,
    elevation_min_m / elevation_max_m measurement blocks, surface_type,
    surface_friction, accuracy_m uncertainty, and a 9-key source_provenance.
    Unknown values are explicit nulls -- nothing is invented.
    """
    elev_min = sidecar["elevation_min_m"]
    elev_max = sidecar["elevation_max_m"]
    tile = sidecar["tiles"][0]

    elev_min_block = _measurement_block(
        value=elev_min,
        unit="metres",
        uncertainty=UNCERTAINTY_UNKNOWN,
        measurement_method=(
            "SRTM-derived elevation tile decoded from Terrarium PNG "
            "(elevation_m = R * 256 + G - 32768)"
        ),
        source="NASA SRTM (public domain) via elevation-tiles-prod S3",
        evidence_tier="provisional",
        confidence="low",
        applicable=True,
    )
    elev_max_block = _measurement_block(
        value=elev_max,
        unit="metres",
        uncertainty=UNCERTAINTY_UNKNOWN,
        measurement_method=(
            "SRTM-derived elevation tile decoded from Terrarium PNG "
            "(elevation_m = R * 256 + G - 32768)"
        ),
        source="NASA SRTM (public domain) via elevation-tiles-prod S3",
        evidence_tier="provisional",
        confidence="low",
        applicable=True,
    )
    # Surface friction is unknown: explicit null block per the null-block rule.
    friction_block = _measurement_block(
        value=None,
        unit=None,
        uncertainty=UNCERTAINTY_UNKNOWN,
        measurement_method=None,
        source=None,
        evidence_tier=None,
        confidence="unverified",
        applicable=False,
    )

    terrain_prov = _source_provenance(
        publisher="NASA / USGS",
        publication_date=None,
        document_version=None,
        original_url="https://elevation-tiles-prod.s3.amazonaws.com",
        source_type="SRTM-derived elevation tile (Terrarium PNG)",
        extracted_parameters=(
            f"elevation grid tile {sidecar['zoom']}/{tile['x']}/{tile['y']}, "
            f"{tile['width']}x{tile['height']} pixels, "
            f"elevation_min {elev_min} m, elevation_max {elev_max} m"
        ),
        applicability="Hyderabad pilot site terrain elevation",
        confidence_limitations=(
            "provisional frame origin, SRTM ~3 arc-second resolution, "
            "elevation accuracy not quantified"
        ),
        evidence_tier="provisional",
    )

    frame_prov = _source_provenance(
        publisher="K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)",
        publication_date=None,
        document_version="1.0.0",
        original_url=None,
        source_type="reference_manifest",
        extracted_parameters=(
            "pilot bounds, origin lat/lon/height, local origin, content hashes, "
            "projection formulas, validity bounds, restrictions"
        ),
        applicability=(
            "Hyderabad pilot site frame; pinned reference for the shared "
            "lat/lon -> local transform consumed by M2, M3 and M5"
        ),
        confidence_limitations=(
            "origin is a placeholder, not surveyed; content hashes pin the "
            "transform implementation and spec revision"
        ),
        evidence_tier="provisional",
    )

    world_prov = _source_provenance(
        publisher="K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)",
        publication_date=None,
        document_version="1.0.0",
        original_url=None,
        source_type="terrain_manifest_fragment",
        extracted_parameters=(
            "terrain elevation model, min/max elevation, elevation accuracy, "
            "surface properties, source provenance"
        ),
        applicability=(
            "Hyderabad pilot site terrain for M2 reconstruction, M3 world "
            "loader, M5 viz"
        ),
        confidence_limitations=(
            "elevation from provisional SRTM-derived DEM; surface type and "
            "friction unknown; origin not surveyed"
        ),
        evidence_tier="provisional",
    )

    return {
        "schema_version": "1.0.0",
        "world_id": "WORLD-HYD-PILOT-01",
        "frame": {
            "coordinate_spec_ref": (
                "real_world/world_format/coordinates/coordinate_spec.json"
            ),
            "origin_lat_deg": coordinate_transform.ORIGIN_LAT_DEG,
            "origin_lon_deg": coordinate_transform.ORIGIN_LON_DEG,
            "origin_height_m": coordinate_transform.ORIGIN_HEIGHT_M,
            "axes": "+X forward, +Y robot-left, +Z up",
            "units": "metres",
            "handedness": "right-handed",
            "ground_plane_z": 0,
            "source_provenance": frame_prov,
            "notes": None,
        },
        "terrain": {
            "elevation_model": (
                f"SRTM-derived Terrarium PNG tile "
                f"{sidecar['zoom']}/{tile['x']}/{tile['y']}"
            ),
            "elevation_min_m": elev_min_block,
            "elevation_max_m": elev_max_block,
            "surface_type": None,
            "surface_friction": friction_block,
            "accuracy_m": UNCERTAINTY_UNKNOWN,
            "source_provenance": terrain_prov,
            "notes": (
                "Mesh: real_world/reconstruction/terrain/terrain_mesh.json "
                "(vertex/face arrays, local metric frame, SRTM-derived)"
            ),
        },
        "obstacles": [],
        "source_provenance": world_prov,
        "notes": None,
    }


# ------------------------------------------------------------------ output


def _write_json(path: Path, obj: dict, indent: int | None = 1) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=indent) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    sidecar = json.loads(DEM_SIDECAR.read_text(encoding="utf-8"))

    mesh = build_mesh()
    _write_json(MESH_OUT, mesh, indent=None)  # compact: machine-readable data
    print(
        f"Terrain mesh -> {MESH_OUT}  "
        f"{mesh['vertex_count']} vertices, {mesh['face_count']} faces  "
        f"elevation {mesh['elevation_min_m']}–{mesh['elevation_max_m']} m  "
        f"local z {mesh['z_min_m']:.1f}–{mesh['z_max_m']:.1f} m"
    )

    manifest = build_manifest(mesh, sidecar)
    _write_json(MANIFEST_OUT, manifest, indent=1)
    print(f"Manifest fragment -> {MANIFEST_OUT}")
    print("DEM -> local metric terrain complete (SRTM public domain, no Google Tiles).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
