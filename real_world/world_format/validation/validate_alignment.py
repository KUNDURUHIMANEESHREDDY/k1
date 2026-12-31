"""K1 pilot world alignment + reproducibility validation.

Cross-checks real_world/reconstruction/pilot_world_manifest.json against
real_world/world_format/coordinates/reference_manifest.json:

  1. frame origin matches the reference manifest origin (one shared
     lat/lon -> local transform, tolerance 1e-9 deg)
  2. terrain mesh vertex bounds are bracketed by the forward-transform of the
     DEM source-data corners (within 1 m tolerance, same convention as
     tests/test_terrain_alignment.py)
  3. schema conformance via real_world/world_format/validation/validate_world.py
  4. collision-vs-visual separation (separate entries per obstacle; no Google
     3D Tiles in collision geometry)
  5. content hashes of the referenced subsystem files match the manifest
     (no hash drift between validation runs)

Exits non-zero with actionable errors on any violation so the calling
pipeline (M2 acceptance gate, M3 world loader) can name the exact field to
fix. Unknown values stay explicit nulls; nothing is invented.

Default paths are resolved relative to this file (same convention as
validate_world.py).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

# Single shared validator (Task 1/2) -- imported, never re-implemented.
import validate_world  # type: ignore[import-not-found]

HERE = Path(__file__).resolve()
WORLD_FORMAT = HERE.parent.parent
REPO_ROOT = HERE.parent.parent.parent.parent

DEFAULT_MANIFEST = (
    REPO_ROOT / "real_world" / "reconstruction" / "pilot_world_manifest.json"
)
DEFAULT_REFERENCE = WORLD_FORMAT / "coordinates" / "reference_manifest.json"
DEFAULT_SCHEMA = WORLD_FORMAT / "schema" / "k1_world_schema.json"
DEFAULT_COORDS = WORLD_FORMAT / "coordinates" / "coordinate_spec.json"
DEFAULT_TERRAIN_MESH = (
    REPO_ROOT / "real_world" / "reconstruction" / "terrain" / "terrain_mesh.json"
)
DEFAULT_DEM_SIDECAR = (
    REPO_ROOT / "real_world" / "acquisition" / "elevation" / "dem_grid.json"
)

ORIGIN_TOLERANCE_DEG = 1e-9  # manifest frame origin must match the reference origin
BOUNDS_TOLERANCE_M = 1.0  # mesh bounds vs source-corner transform tolerance

SUBSYSTEM_KEYS = ("terrain", "buildings", "roads", "surfaces")


# ---------------------------------------------------------------- loading


def load_json(path):
    """Load a JSON file, or exit with an actionable error."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"cannot read {path}: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path} is not valid JSON: {exc}") from exc


def content_hash(path) -> str:
    """Return ``sha256:<hex>`` for *path*."""
    path = Path(path)
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


# ------------------------------------------------------------- checks


def check_frame_origin(manifest, reference):
    """Manifest frame origin must equal the reference manifest origin."""
    errors = []
    frame = manifest.get("frame")
    origin = reference.get("origin", {})
    if not isinstance(frame, dict):
        errors.append("frame: must be an object defining the local metric frame")
        return errors
    checks = (
        ("origin_lat_deg", "lat_deg"),
        ("origin_lon_deg", "lon_deg"),
        ("origin_height_m", "height_m"),
    )
    for field, skey in checks:
        frame_value = frame.get(field)
        origin_value = origin.get(skey)
        if frame_value is None or origin_value is None:
            continue
        if isinstance(frame_value, bool) or isinstance(origin_value, bool):
            continue
        if not (
            isinstance(frame_value, (int, float))
            and isinstance(origin_value, (int, float))
        ):
            continue
        if abs(frame_value - origin_value) > ORIGIN_TOLERANCE_DEG:
            errors.append(
                f"frame: {field} ({frame_value}) does not match reference_manifest "
                f"origin {skey} ({origin_value}); one shared transform required"
            )
    return errors


def _tile_corners(dem_sidecar):
    """Lat/lon corners of the DEM tile (inverse web-mercator tiling math)."""
    tile = dem_sidecar["tiles"][0]
    zoom = int(tile["zoom"])
    tx = int(tile["x"])
    ty = int(tile["y"])
    n = float(1 << zoom)
    lat_top = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * ty / n))))
    lat_bot = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * (ty + 1) / n))))
    lon_west = tx / n * 360.0 - 180.0
    lon_east = (tx + 1) / n * 360.0 - 180.0
    return [
        (lat_top, lon_west),
        (lat_top, lon_east),
        (lat_bot, lon_west),
        (lat_bot, lon_east),
    ]


def check_mesh_bounds(manifest, spec, terrain_mesh_path, dem_sidecar_path):
    """Terrain mesh vertex bounds are bracketed by the forward-transform of
    the DEM source-data corners (within BOUNDS_TOLERANCE_M)."""
    errors = []
    mesh = load_json(terrain_mesh_path)
    vertices = mesh.get("vertices", [])
    if not isinstance(vertices, list) or not vertices:
        errors.append("terrain mesh: no vertices to bounds-check")
        return errors
    xs = [v[0] for v in vertices]
    ys = [v[1] for v in vertices]
    zs = [v[2] for v in vertices]

    dem = load_json(dem_sidecar_path)
    elev_min = dem["elevation_min_m"]
    elev_max = dem["elevation_max_m"]
    corners = _tile_corners(dem)
    h0 = spec["origin"]["height_m"]

    corner_xs = []
    corner_ys = []
    corner_zs = []
    for lat, lon in corners:
        cx, cy, _ = validate_world.forward_transform(spec, lat, lon, h0)
        corner_xs.append(cx)
        corner_ys.append(cy)
        _, _, z_lo = validate_world.forward_transform(spec, lat, lon, elev_min)
        _, _, z_hi = validate_world.forward_transform(spec, lat, lon, elev_max)
        corner_zs.extend([z_lo, z_hi])

    checks = (
        ("x", min(xs), max(xs), min(corner_xs), max(corner_xs)),
        ("y", min(ys), max(ys), min(corner_ys), max(corner_ys)),
        ("z", min(zs), max(zs), min(corner_zs), max(corner_zs)),
    )
    for axis, v_lo, v_hi, c_lo, c_hi in checks:
        if v_lo < c_lo - BOUNDS_TOLERANCE_M:
            errors.append(
                f"terrain mesh: {axis} min ({v_lo:.3f} m) extends below the "
                f"source-corner transform min ({c_lo:.3f} m) by more than "
                f"{BOUNDS_TOLERANCE_M} m -- mesh not bracketed by source data"
            )
        if v_hi > c_hi + BOUNDS_TOLERANCE_M:
            errors.append(
                f"terrain mesh: {axis} max ({v_hi:.3f} m) extends above the "
                f"source-corner transform max ({c_hi:.3f} m) by more than "
                f"{BOUNDS_TOLERANCE_M} m -- mesh not bracketed by source data"
            )
    return errors


def check_schema_conformance(manifest, schema, spec):
    """The embedded world_manifest must conform to k1_world_schema.json via
    validate_world.py."""
    world_manifest = manifest.get("world_manifest")
    if not isinstance(world_manifest, dict):
        return ["world_manifest: missing or not an object"]
    return validate_world.validate_manifest(world_manifest, schema, spec)


def check_collision_visual_separation(manifest):
    """Every obstacle keeps collision_geometry and visual_geometry as
    separate entries; collision geometry never references Google 3D Tiles."""
    errors = []
    world_manifest = manifest.get("world_manifest")
    obstacles = (
        world_manifest.get("obstacles", []) if isinstance(world_manifest, dict) else []
    )
    if not isinstance(obstacles, list):
        errors.append("world_manifest.obstacles: must be an array")
        return errors
    for i, obstacle in enumerate(obstacles):
        label = f"world_manifest.obstacles[{i}]"
        if not isinstance(obstacle, dict):
            errors.append(f"{label}: must be an object")
            continue
        collision = obstacle.get("collision_geometry")
        visual = obstacle.get("visual_geometry")
        if not isinstance(collision, dict) or not isinstance(visual, dict):
            errors.append(
                f"{label}: collision_geometry and visual_geometry must both be objects"
            )
            continue
        if collision == visual:
            errors.append(
                f"{label}: collision_geometry and visual_geometry are identical; "
                "collision and visual geometry must remain separate entries"
            )
        source = collision.get("source")
        if isinstance(source, str) and validate_world.GOOGLE_3D_TILES_PATTERN.search(
            source
        ):
            errors.append(
                f"{label}: collision_geometry.source references Google 3D Tiles / "
                f"photorealistic imagery ({source!r}); prohibited as a source of "
                "physical/collision geometry - visualization only"
            )
    return errors


def check_content_hashes(manifest):
    """Content hashes recorded in the manifest must match the actual files
    (immutable for reproducibility)."""
    errors = []
    subsystems = manifest.get("subsystems", {})
    recorded = manifest.get("content_hashes", {})
    if not isinstance(subsystems, dict):
        errors.append("subsystems: must be an object")
        return errors
    if not isinstance(recorded, dict):
        errors.append("content_hashes: must be an object")
        return errors

    recorded_paths = set(recorded)
    subsystem_paths = {
        entry.get("path") for entry in subsystems.values() if isinstance(entry, dict)
    }
    subsystem_paths.discard(None)
    if recorded_paths != subsystem_paths:
        errors.append(
            "content_hashes keys do not match subsystem paths: "
            f"recorded={sorted(recorded_paths)}, subsystems={sorted(subsystem_paths)}"
        )

    # Every pinned path (from subsystems and from content_hashes) must hash to
    # the value recorded for it -- immutable for reproducibility.
    pinned_paths: dict[str, str] = {}
    for key in SUBSYSTEM_KEYS:
        entry = subsystems.get(key)
        if not isinstance(entry, dict):
            errors.append(f"subsystems.{key}: missing subsystem entry")
            continue
        rel_path = entry.get("path")
        recorded_hash = entry.get("content_hash")
        if not isinstance(rel_path, str) or not rel_path:
            errors.append(f"subsystems.{key}: missing path")
            continue
        if not isinstance(recorded_hash, str) or not recorded_hash.startswith(
            "sha256:"
        ):
            errors.append(f"subsystems.{key}: content_hash must be sha256:<hex>")
            continue
        pinned_paths[rel_path] = recorded_hash
    for rel_path, recorded_hash in recorded.items():
        if not isinstance(recorded_hash, str) or not recorded_hash.startswith(
            "sha256:"
        ):
            errors.append(f"content_hashes[{rel_path!r}]: must be sha256:<hex>")
            continue
        pinned_paths[rel_path] = recorded_hash

    for rel_path, recorded_hash in pinned_paths.items():
        abs_path = REPO_ROOT / rel_path
        if not abs_path.is_file():
            errors.append(f"content hash: referenced file not found: {rel_path}")
            continue
        actual_hash = content_hash(abs_path)
        if actual_hash != recorded_hash:
            errors.append(
                f"content hash drift for {rel_path}: manifest records "
                f"{recorded_hash}, actual {actual_hash} -- file changed since "
                "the manifest was pinned"
            )
    return errors


def check_manifest(
    manifest,
    schema,
    spec,
    reference,
    terrain_mesh_path=DEFAULT_TERRAIN_MESH,
    dem_sidecar_path=DEFAULT_DEM_SIDECAR,
):
    """Run every alignment + reproducibility check on *manifest*.

    Returns a list of human-readable error messages. Empty list means the
    manifest is aligned, schema-conformant, and reproducible.
    """
    errors = []
    errors.extend(check_frame_origin(manifest, reference))
    errors.extend(
        check_mesh_bounds(manifest, spec, terrain_mesh_path, dem_sidecar_path)
    )
    errors.extend(check_schema_conformance(manifest, schema, spec))
    errors.extend(check_collision_visual_separation(manifest))
    errors.extend(check_content_hashes(manifest))
    return errors


def validate(
    manifest_path=DEFAULT_MANIFEST,
    *,
    reference_path=DEFAULT_REFERENCE,
    schema_path=DEFAULT_SCHEMA,
    coords_path=DEFAULT_COORDS,
    terrain_mesh_path=DEFAULT_TERRAIN_MESH,
    dem_sidecar_path=DEFAULT_DEM_SIDECAR,
):
    """Load every input and run all checks; return the error list.

    Raises FileNotFoundError / json.JSONDecodeError for missing or
    malformed inputs (invalid-input cases).
    """
    manifest_path = Path(manifest_path)
    reference_path = Path(reference_path)
    schema_path = Path(schema_path)
    coords_path = Path(coords_path)
    terrain_mesh_path = Path(terrain_mesh_path)
    dem_sidecar_path = Path(dem_sidecar_path)

    manifest = load_json(manifest_path)
    reference = load_json(reference_path)
    schema = validate_world.load_schema(schema_path)
    spec = validate_world.load_coordinate_spec(coords_path)
    return check_manifest(
        manifest, schema, spec, reference, terrain_mesh_path, dem_sidecar_path
    )


# ---------------------------------------------------------------- reporting


def report(errors):
    """Print errors and return the process exit code (0 valid, 1 invalid)."""
    if not errors:
        print(
            "VALID: pilot world manifest aligned with reference_manifest, "
            "schema-conformant, collision/visual separated, content hashes pinned"
        )
        return 0
    print(f"INVALID: {len(errors)} error(s):")
    for i, err in enumerate(errors, 1):
        print(f"  {i}. {err}")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate the K1 pilot world manifest: frame alignment, "
        "mesh bounds vs source-data corners, schema conformance, "
        "collision/visual separation, and content-hash immutability."
    )
    parser.add_argument(
        "manifest",
        nargs="?",
        default=str(DEFAULT_MANIFEST),
        help="Path to the pilot world manifest JSON (default: "
        "real_world/reconstruction/pilot_world_manifest.json).",
    )
    parser.add_argument(
        "--reference",
        default=str(DEFAULT_REFERENCE),
        help="Path to the reference manifest JSON.",
    )
    parser.add_argument(
        "--schema",
        default=str(DEFAULT_SCHEMA),
        help="Path to the canonical world schema JSON.",
    )
    parser.add_argument(
        "--coords",
        default=str(DEFAULT_COORDS),
        help="Path to the coordinate spec JSON.",
    )
    parser.add_argument(
        "--terrain-mesh",
        default=str(DEFAULT_TERRAIN_MESH),
        help="Path to the terrain mesh JSON.",
    )
    parser.add_argument(
        "--dem-sidecar",
        default=str(DEFAULT_DEM_SIDECAR),
        help="Path to the DEM sidecar JSON (source-data corners).",
    )
    args = parser.parse_args(argv)

    try:
        errors = validate(
            args.manifest,
            reference_path=args.reference,
            schema_path=args.schema,
            coords_path=args.coords,
            terrain_mesh_path=args.terrain_mesh,
            dem_sidecar_path=args.dem_sidecar,
        )
    except SystemExit:
        raise
    except Exception as exc:
        raise SystemExit(f"validation failed before checks: {exc}") from exc
    return report(errors)


if __name__ == "__main__":
    sys.exit(main())
