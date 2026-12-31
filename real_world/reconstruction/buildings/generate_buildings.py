"""Generate simplified building collision meshes from OSM footprints.

Reads Task 4's OSM building footprints (buildings.geojson), converts each
Polygon footprint to the local metric frame via the single shared
coordinate_transform.forward_transform (Task 3), and simplifies each
footprint to a box (extruded-prism) collision mesh.

Building height is unknown from OSM footprints alone: a default storey
height (3.0 m) is assigned and marked provisional. The actual height is
explicitly null in accuracy/uncertainty -- nothing is invented.

Output: JSON array of building obstacle entries with separate
collision_geometry (simplified box) and visual_geometry (distinct box),
plus surface_friction from surface_properties.json.

No mesh libraries (trimesh, shapely, geopandas) -- pure Python + json.
Google 3D Tiles prohibited as a physical geometry source.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
OSM_DIR = REPO_ROOT / "real_world" / "acquisition" / "osm"
COORDS_DIR = REPO_ROOT / "real_world" / "world_format" / "coordinates"
SURFACES_DIR = HERE.parent / "surfaces"

if str(COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(COORDS_DIR))

# Single shared transform (Task 3) -- imported, never re-implemented.
import coordinate_transform  # type: ignore[import-not-found]

# Default storey height: provisional assumption, not measured.
# Building height is unknown from OSM footprints alone -- explicit null
# in accuracy/uncertainty, but a provisional height is needed for the
# collision mesh box.
DEFAULT_STOREY_HEIGHT_M = 3.0
DEFAULT_BUILDING_HEIGHT_M = DEFAULT_STOREY_HEIGHT_M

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

UNCERTAINTY_UNKNOWN = {
    "type": "unknown",
    "unit": None,
    "method": None,
    "value": None,
    "range": None,
}


def _measurement_block(
    value,
    unit,
    uncertainty,
    measurement_method,
    source,
    evidence_tier,
    confidence,
    applicable,
):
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
):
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


def _null_measurement_block():
    return _measurement_block(
        value=None,
        unit=None,
        uncertainty=UNCERTAINTY_UNKNOWN,
        measurement_method=None,
        source=None,
        evidence_tier=None,
        confidence="unverified",
        applicable=False,
    )


def _provisional_height_block():
    """Provisional building height: default storey height, not measured."""
    return _measurement_block(
        value=DEFAULT_BUILDING_HEIGHT_M,
        unit="metres",
        uncertainty=UNCERTAINTY_UNKNOWN,
        measurement_method=(
            "Default storey height assumption (3.0 m per storey); not "
            "measured from OSM footprints -- building height unknown."
        ),
        source="Provisional assumption (K1 M2 reconstruction)",
        evidence_tier="provisional",
        confidence="low",
        applicable=True,
    )


def load_buildings(geojson_path: Path) -> list[dict]:
    """Load OSM building footprints from a GeoJSON FeatureCollection.

    Returns a list of feature dicts with Polygon geometry and properties.
    Non-polygon geometries are skipped.
    """
    data = json.loads(Path(geojson_path).read_text(encoding="utf-8"))
    if data.get("type") != "FeatureCollection":
        raise ValueError(
            f"{geojson_path}: expected FeatureCollection, got {data.get('type')!r}"
        )
    features = data.get("features", [])
    buildings = []
    for feature in features:
        geom = feature.get("geometry")
        if not isinstance(geom, dict) or geom.get("type") != "Polygon":
            continue  # skip non-polygon geometries
        props = feature.get("properties", {}) or {}
        coords = geom.get("coordinates", [])
        if not coords or not coords[0]:
            continue  # skip empty polygons
        buildings.append(
            {
                "osm_id": props.get("osm_id"),
                "name": props.get("name"),
                "source": props.get("source", "OpenStreetMap"),
                "license": props.get("license"),
                "attribution": props.get("attribution"),
                "coordinates": coords[0],  # exterior ring only
            }
        )
    return buildings


def _footprint_bbox(coords_ll: list[list[float]]) -> tuple[float, float, float, float]:
    """Return (min_x, min_y, max_x, max_y) in local metric metres.

    Every corner is transformed via coordinate_transform.forward_transform
    with height = origin height (z = 0 local) so the footprint sits on the
    ground plane.
    """
    xs: list[float] = []
    ys: list[float] = []
    for lon, lat in coords_ll:
        x, y, _z = coordinate_transform.forward_transform(
            lat, lon, coordinate_transform.ORIGIN_HEIGHT_M
        )
        xs.append(x)
        ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def _footprint_center(coords_ll: list[list[float]]) -> tuple[float, float]:
    """Centre of the footprint bounding box in local metric metres."""
    min_x, min_y, max_x, max_y = _footprint_bbox(coords_ll)
    return (min_x + max_x) / 2.0, (min_y + max_y) / 2.0


def building_to_obstacle(building: dict, surface_props: dict) -> dict:
    """Convert one OSM building footprint to a world-schema obstacle entry.

    Collision geometry is a simplified box (extruded prism) in the local
    metric frame. Visual geometry is a separate box entry -- collision and
    visual are distinct and never conflated.
    """
    osm_id = building["osm_id"]
    obstacle_id = f"OBST-BUILDING-{osm_id}"
    coords = building["coordinates"]
    min_x, min_y, max_x, max_y = _footprint_bbox(coords)
    cx, cy = _footprint_center(coords)

    width = max_x - min_x
    depth = max_y - min_y
    height = DEFAULT_BUILDING_HEIGHT_M

    # Surface friction: buildings default to "other" with explicit null
    # where unknown.
    friction = surface_props.get("other", _null_measurement_block())

    pose = {
        "x_m": round(cx, 6),
        "y_m": round(cy, 6),
        "z_m": round(height / 2.0, 6),  # box sits on ground plane z = 0
        "yaw_rad": 0.0,
        "source": "OSM building footprint centroid (Task 4)",
        "accuracy_m": UNCERTAINTY_UNKNOWN,
    }

    collision_geometry = {
        "kind": "box",
        "size_m": [round(width, 6), round(depth, 6), round(height, 6)],
        "source": "OpenStreetMap building footprint (Task 4), simplified to box",
        "simplification_note": (
            "Polygon footprint extruded to a box with provisional default "
            f"storey height ({DEFAULT_STOREY_HEIGHT_M} m); actual building "
            "height unknown."
        ),
    }

    visual_geometry = {
        "kind": "box",
        "size_m": [round(width, 6), round(depth, 6), round(height, 6)],
        "source": "OpenStreetMap building footprint (Task 4), visual box",
        "simplification_note": (
            "Visual box matches collision footprint for M2; distinct from "
            "collision_geometry -- may be replaced by detailed visual mesh "
            "in M5 without changing physics."
        ),
    }

    prov = _source_provenance(
        publisher=(
            "K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)"
        ),
        publication_date=None,
        document_version="1.0.0",
        original_url=None,
        source_type="OpenStreetMap building footprints (ODbL 1.0)",
        extracted_parameters=(
            f"building footprint Polygon, OSM id {osm_id}, local metric "
            f"bbox [{min_x:.3f}, {min_y:.3f}, {max_x:.3f}, {max_y:.3f}] m, "
            f"provisional height {height} m"
        ),
        applicability=(
            "Hyderabad pilot site building collision meshes for M2 reconstruction"
        ),
        confidence_limitations=(
            "building height unknown from footprints; default storey height "
            f"{DEFAULT_STOREY_HEIGHT_M} m is provisional, not measured; no "
            "per-building height data"
        ),
        evidence_tier="provisional",
    )

    return {
        "obstacle_id": obstacle_id,
        "type": "building",
        "pose": pose,
        "collision_geometry": collision_geometry,
        "visual_geometry": visual_geometry,
        "surface_friction": friction,
        "accuracy_m": UNCERTAINTY_UNKNOWN,
        "source_provenance": prov,
        "notes": None,
    }


def generate_buildings(
    buildings_geojson: Path = OSM_DIR / "buildings.geojson",
    surface_props: dict | None = None,
) -> list[dict]:
    """Generate building collision mesh entries from OSM footprints.

    Returns a list of obstacle dicts conforming to k1_world_schema.json
    obstacle definition.
    """
    if surface_props is None:
        surface_props = {}
    buildings = load_buildings(buildings_geojson)
    return [building_to_obstacle(b, surface_props) for b in buildings]


def _write_json(path: Path, obj) -> None:
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main() -> int:
    surface_path = SURFACES_DIR / "surface_properties.json"
    surface_props: dict = {}
    if surface_path.exists():
        surface_props = json.loads(surface_path.read_text(encoding="utf-8"))

    obstacles = generate_buildings(surface_props=surface_props)

    out_path = HERE / "buildings_collision.json"
    _write_json(out_path, obstacles)
    print(f"Building collision meshes -> {out_path}  {len(obstacles)} buildings")
    print(
        "OSM footprints -> local metric box collision meshes "
        "(provisional height, no Google Tiles)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
