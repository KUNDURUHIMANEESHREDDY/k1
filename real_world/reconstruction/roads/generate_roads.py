"""Generate road and walkable path meshes from OSM roads.

Reads Task 4's OSM roads (roads.geojson), converts each LineString to
local metric coords via coordinate_transform.forward_transform (Task 3),
and builds path strips (per-segment boxes) as separate collision/visual
entries.

Road surface type is mapped from the OSM highway classification using an
authored table (not inferred from imagery). Friction values come from
surface_properties.json.

Output: JSON array of road/path obstacle entries with separate
collision_geometry (box per road segment) and visual_geometry (separate
box).

No mesh libraries (trimesh, shapely, geopandas) -- pure Python + json.
Google 3D Tiles prohibited as a physical geometry source.
"""

from __future__ import annotations

import json
import math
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

# Road half-width in metres (centreline -> edge). Provisional assumption;
# OSM centreline geometries do not carry width.
ROAD_HALF_WIDTH_M = 3.5
PATH_HALF_WIDTH_M = 1.5  # walkable path (footway, path, pedestrian)
ROAD_SURFACE_THICKNESS_M = 0.1  # thin road surface above ground plane

# OSM highway -> surface type mapping. Authored reference values, not
# inferred from imagery. Walkable paths (footway, path, pedestrian) use
# the same surface table but are flagged walkable via surface type.
HIGHWAY_SURFACE = {
    "motorway": "asphalt",
    "trunk": "asphalt",
    "primary": "asphalt",
    "secondary": "asphalt",
    "tertiary": "asphalt",
    "residential": "asphalt",
    "service": "asphalt",
    "track": "dirt",
    "footway": "concrete",
    "path": "concrete",
    "pedestrian": "concrete",
    "steps": "concrete",
    "living_street": "asphalt",
    "unclassified": "asphalt",
}

# Highway types treated as walkable paths.
WALKABLE_HIGHWAYS = {"footway", "path", "pedestrian", "steps"}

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


def load_roads(geojson_path: Path) -> list[dict]:
    """Load OSM roads from a GeoJSON FeatureCollection.

    Returns a list of feature dicts with LineString geometry and properties.
    Non-linestring geometries are skipped.
    """
    data = json.loads(Path(geojson_path).read_text(encoding="utf-8"))
    if data.get("type") != "FeatureCollection":
        raise ValueError(
            f"{geojson_path}: expected FeatureCollection, got {data.get('type')!r}"
        )
    features = data.get("features", [])
    roads = []
    for feature in features:
        geom = feature.get("geometry")
        if not isinstance(geom, dict) or geom.get("type") != "LineString":
            continue  # skip non-linestring geometries
        props = feature.get("properties", {}) or {}
        coords = geom.get("coordinates", [])
        if len(coords) < 2:
            continue  # skip degenerate lines
        roads.append(
            {
                "osm_id": props.get("osm_id"),
                "name": props.get("name"),
                "highway": props.get("highway"),
                "source": props.get("source", "OpenStreetMap"),
                "license": props.get("license"),
                "attribution": props.get("attribution"),
                "coordinates": coords,
            }
        )
    return roads


def _latlon_to_local(coords_ll: list[list[float]]) -> list[tuple[float, float]]:
    """Transform a list of [lon, lat] pairs to local (x, y) metres.

    Height is the origin height so z = 0 local (ground plane).
    """
    points: list[tuple[float, float]] = []
    for lon, lat in coords_ll:
        x, y, _z = coordinate_transform.forward_transform(
            lat, lon, coordinate_transform.ORIGIN_HEIGHT_M
        )
        points.append((x, y))
    return points


def _segment_box(
    p1: tuple[float, float], p2: tuple[float, float], half_width: float
) -> dict | None:
    """Build a box obstacle dict for one road segment p1->p2.

    Box lies flat on the ground plane (z = 0), centred on the segment
    midpoint, with length = segment length, width = 2 * half_width,
    height = ROAD_SURFACE_THICKNESS_M, yaw = segment heading.
    """
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy)
    if length <= 0.0:
        return None  # degenerate segment
    mx = (x1 + x2) / 2.0
    my = (y1 + y2) / 2.0
    yaw = math.atan2(dy, dx)

    return {
        "pose": {
            "x_m": round(mx, 6),
            "y_m": round(my, 6),
            "z_m": round(ROAD_SURFACE_THICKNESS_M / 2.0, 6),
            "yaw_rad": round(yaw, 6),
            "source": "OSM road segment midpoint (Task 4)",
            "accuracy_m": UNCERTAINTY_UNKNOWN,
        },
        "collision_geometry": {
            "kind": "box",
            "size_m": [
                round(length, 6),
                round(2.0 * half_width, 6),
                round(ROAD_SURFACE_THICKNESS_M, 6),
            ],
            "source": "OpenStreetMap road LineString (Task 4), per-segment box",
            "simplification_note": (
                "LineString centreline approximated by a thin box per "
                "segment; road width is a provisional assumption, not "
                "measured from OSM."
            ),
        },
        "visual_geometry": {
            "kind": "box",
            "size_m": [
                round(length, 6),
                round(2.0 * half_width, 6),
                round(ROAD_SURFACE_THICKNESS_M, 6),
            ],
            "source": "OpenStreetMap road LineString (Task 4), visual box",
            "simplification_note": (
                "Visual box matches collision footprint for M2; distinct "
                "from collision_geometry -- may be replaced by detailed "
                "visual mesh in M5 without changing physics."
            ),
        },
    }


def road_to_obstacles(road: dict, surface_props: dict) -> list[dict]:
    """Convert one OSM road LineString to a list of world-schema obstacle
    entries (one per segment).

    Collision and visual geometry are separate boxes -- never conflated.
    Surface friction is looked up from surface_properties.json by the
    highway->surface mapping; explicit null where unknown.
    """
    osm_id = road["osm_id"]
    highway = road.get("highway") or ""
    surface_type = HIGHWAY_SURFACE.get(highway, "other")
    friction = surface_props.get(surface_type, _null_measurement_block())
    walkable = highway in WALKABLE_HIGHWAYS

    half_width = PATH_HALF_WIDTH_M if walkable else ROAD_HALF_WIDTH_M

    points = _latlon_to_local(road["coordinates"])
    obstacles = []
    for i in range(len(points) - 1):
        seg = _segment_box(points[i], points[i + 1], half_width)
        if seg is None:
            continue
        obstacle_id = f"OBST-ROAD-{osm_id}-SEG{i}"

        prov = _source_provenance(
            publisher=(
                "K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)"
            ),
            publication_date=None,
            document_version="1.0.0",
            original_url=None,
            source_type="OpenStreetMap roads (ODbL 1.0)",
            extracted_parameters=(
                f"road LineString, OSM id {osm_id}, highway={highway}, "
                f"segment {i} of {len(points) - 1}, surface={surface_type}, "
                f"walkable={walkable}"
            ),
            applicability=(
                "Hyderabad pilot site road/path collision meshes for M2 reconstruction"
            ),
            confidence_limitations=(
                "road width is a provisional assumption, not measured from "
                "OSM centreline; surface friction from authored "
                "surface_properties.json, not site-measured"
            ),
            evidence_tier="provisional",
        )

        obstacles.append(
            {
                "obstacle_id": obstacle_id,
                "type": "other",
                "pose": seg["pose"],
                "collision_geometry": seg["collision_geometry"],
                "visual_geometry": seg["visual_geometry"],
                "surface_friction": friction,
                "accuracy_m": UNCERTAINTY_UNKNOWN,
                "source_provenance": prov,
                "notes": None,
            }
        )
    return obstacles


def generate_roads(
    roads_geojson: Path = OSM_DIR / "roads.geojson",
    surface_props: dict | None = None,
) -> list[dict]:
    """Generate road/path collision mesh entries from OSM roads.

    Returns a list of obstacle dicts conforming to k1_world_schema.json
    obstacle definition.
    """
    if surface_props is None:
        surface_props = {}
    roads = load_roads(roads_geojson)
    obstacles: list[dict] = []
    for road in roads:
        obstacles.extend(road_to_obstacles(road, surface_props))
    return obstacles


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

    obstacles = generate_roads(surface_props=surface_props)

    out_path = HERE / "roads_paths.json"
    _write_json(out_path, obstacles)
    print(f"Road/path collision meshes -> {out_path}  {len(obstacles)} segments")
    print(
        "OSM road LineStrings -> local metric per-segment boxes "
        "(provisional width, no Google Tiles)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
