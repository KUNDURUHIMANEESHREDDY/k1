"""K1 world manifest validator.

Validates a world manifest against the canonical world schema
(real_world/world_format/schema/k1_world_schema.json), and checks
coordinate-spec / frame consistency. Exits non-zero with actionable
errors on any violation so the calling pipeline can name the exact
field to fix.

Default schema and coordinate spec paths are resolved relative to this
file (repo-root-relative layout, same convention as scripts/atlas_core.py).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

try:
    import jsonschema
except ImportError as exc:  # pragma: no cover - environment dependency
    raise SystemExit(
        f"validate_world.py requires the jsonschema package: {exc}"
    ) from exc
from jsonschema.validators import Draft202012Validator

HERE = Path(__file__).resolve()
WORLD_FORMAT = HERE.parent.parent
# Outermost allowed root for command-line path arguments. WORLD_FORMAT is
# nested within it and is named explicitly because the default schema and
# coordinate spec live there.
REPO_ROOT = HERE.parent.parent.parent.parent
ALLOWED_ROOTS = (REPO_ROOT, WORLD_FORMAT)
DEFAULT_SCHEMA = WORLD_FORMAT / "schema" / "k1_world_schema.json"
DEFAULT_COORDS = WORLD_FORMAT / "coordinates" / "coordinate_spec.json"

SOURCE_PROVENANCE_KEYS = (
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

# Google Photorealistic 3D Tiles is visualization-only: never a source of
# physical/collision geometry. Match common spellings, case-insensitive.
GOOGLE_3D_TILES_PATTERN = re.compile(
    r"(?i)(3d\s*tiles|photorealistic|google photorealistic)"
)

ORIGIN_TOLERANCE_DEG = 1e-9  # manifest frame origin must match the spec origin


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


def load_schema(path):
    """Load the canonical world schema and prove it is a valid JSON Schema."""
    schema = load_json(path)
    try:
        Draft202012Validator.check_schema(schema)
    except jsonschema.exceptions.SchemaError as exc:
        raise SystemExit(
            f"schema {path} is not a valid JSON Schema: {exc.message}"
        ) from exc
    return schema


def load_coordinate_spec(path):
    """Load the coordinate spec and require the sections the validator needs."""
    spec = load_json(path)
    for key in ("origin", "projection", "validity_bounds", "source_provenance"):
        if key not in spec:
            raise SystemExit(
                f"coordinate spec {path} is missing required section: {key}"
            )
    origin = spec["origin"]
    for key in ("lat_deg", "lon_deg", "height_m"):
        if key not in origin:
            raise SystemExit(
                f"coordinate spec {path} origin is missing required field: {key}"
            )
    return spec


# ------------------------------------------------- coordinate transforms


def forward_transform(spec, lat_deg, lon_deg, height_m):
    """Lat/lon/height (degrees WGS84, metres) -> local x/y/z (metres).

    Implements the equirectangular local tangent plane defined by the
    coordinate spec: +X local east, +Y local north, +Z up about the origin.
    """
    origin = spec["origin"]
    radius = spec["datum"]["earth_radius_m"]
    lat0 = math.radians(origin["lat_deg"])
    lon0 = math.radians(origin["lon_deg"])
    h0 = origin["height_m"]
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    x = radius * math.cos(lat0) * (lon - lon0)
    y = radius * (lat - lat0)
    z = height_m - h0
    return x, y, z


def inverse_transform(spec, x, y, z):
    """Local x/y/z (metres) -> lat/lon/height (degrees WGS84, metres)."""
    origin = spec["origin"]
    radius = spec["datum"]["earth_radius_m"]
    lat0 = math.radians(origin["lat_deg"])
    lon0 = math.radians(origin["lon_deg"])
    h0 = origin["height_m"]
    lat = lat0 + y / radius
    lon = lon0 + x / (radius * math.cos(lat0))
    h = h0 + z
    return math.degrees(lat), math.degrees(lon), h


# ------------------------------------------------------------- validation


def _provenance_errors(prov, label):
    """Return completeness errors for one 9-key source_provenance block."""
    errors = []
    if not isinstance(prov, dict):
        errors.append(
            f"{label}: source_provenance must be an object, got {type(prov).__name__}"
        )
        return errors
    for key in SOURCE_PROVENANCE_KEYS:
        if key not in prov:
            errors.append(f"{label}: missing source_provenance key: {key}")
    return errors


def _json_path(err):
    path = err.json_path
    return path if path else "$"


def validate_manifest(manifest, schema, spec):
    """Return a list of human-readable error messages for *manifest*.

    Empty list means the manifest is valid against the schema and the
    coordinate-spec consistency rules.
    """
    errors = []

    # 1. Structural validation against the canonical world schema
    #    (additionalProperties: false, required fields, types, patterns,
    #    null-block rule, provenance completeness, 3D-tile prohibition).
    validator = Draft202012Validator(schema)
    schema_errors = sorted(validator.iter_errors(manifest), key=_json_path)
    for err in schema_errors:
        errors.append(f"schema: {err.message} (instance: {_json_path(err)})")

    # Semantic checks only make sense on a roughly structured manifest.
    if not isinstance(manifest, dict):
        return errors

    # 2. One shared transform: the manifest frame must reference the
    #    coordinate spec and its origin must match the spec origin.
    frame = manifest.get("frame")
    if isinstance(frame, dict):
        ref = frame.get("coordinate_spec_ref")
        if not ref:
            errors.append(
                "frame: missing coordinate_spec_ref - the shared lat/lon -> local "
                "transform reference is required"
            )
        origin = spec["origin"]
        checks = (
            ("origin_lat_deg", "lat_deg"),
            ("origin_lon_deg", "lon_deg"),
            ("origin_height_m", "height_m"),
        )
        for field, skey in checks:
            if field in frame and skey in origin:
                frame_value = frame[field]
                origin_value = origin[skey]
                if isinstance(frame_value, bool) or isinstance(origin_value, bool):
                    continue
                if not (
                    isinstance(frame_value, (int, float))
                    and isinstance(origin_value, (int, float))
                ):
                    continue  # type errors are reported by the schema check
                if abs(frame_value - origin_value) > ORIGIN_TOLERANCE_DEG:
                    errors.append(
                        f"frame: {field} ({frame[field]}) does not match coordinate "
                        f"spec origin {skey} ({origin[skey]}); one shared transform "
                        "is required"
                    )

        # Manifest frame origin must lie within the coordinate spec validity bounds.
        bounds = spec.get("validity_bounds", {})
        lat_bounds = bounds.get("lat_deg", {})
        lon_bounds = bounds.get("lon_deg", {})
        if (
            "origin_lat_deg" in frame
            and "min" in lat_bounds
            and "max" in lat_bounds
            and not (lat_bounds["min"] <= frame["origin_lat_deg"] <= lat_bounds["max"])
        ):
            errors.append(
                f"frame: origin_lat_deg ({frame['origin_lat_deg']}) outside "
                f"coordinate spec validity bounds lat_deg "
                f"[{lat_bounds['min']}, {lat_bounds['max']}]"
            )
        if (
            "origin_lon_deg" in frame
            and "min" in lon_bounds
            and "max" in lon_bounds
            and not (lon_bounds["min"] <= frame["origin_lon_deg"] <= lon_bounds["max"])
        ):
            errors.append(
                f"frame: origin_lon_deg ({frame['origin_lon_deg']}) outside "
                f"coordinate spec validity bounds lon_deg "
                f"[{lon_bounds['min']}, {lon_bounds['max']}]"
            )
    else:
        errors.append("frame: must be an object defining the local metric frame")

    # 3. Provenance completeness: every source_provenance block carries all
    #    nine keys (null values are allowed - unknowns are explicit nulls).
    provenance_blocks = [
        ("world", manifest.get("source_provenance")),
    ]
    if isinstance(frame, dict):
        provenance_blocks.append(("frame", frame.get("source_provenance")))
    terrain = manifest.get("terrain")
    if isinstance(terrain, dict):
        provenance_blocks.append(("terrain", terrain.get("source_provenance")))
    obstacles = manifest.get("obstacles")
    if isinstance(obstacles, list):
        for i, obstacle in enumerate(obstacles):
            label = f"obstacles[{i}]"
            if isinstance(obstacle, dict):
                provenance_blocks.append(
                    (f"{label}", obstacle.get("source_provenance"))
                )
    for label, prov in provenance_blocks:
        errors.extend(_provenance_errors(prov, label))

    # 4. Google 3D Tiles prohibition on physical (collision) geometry.
    #    The schema enforces this via not:pattern; this check names the
    #    offending obstacle and source with an actionable message.
    if isinstance(obstacles, list):
        for i, obstacle in enumerate(obstacles):
            if not isinstance(obstacle, dict):
                continue
            label = f"obstacles[{i}]"
            geom = obstacle.get("collision_geometry")
            if isinstance(geom, dict):
                source = geom.get("source")
                if isinstance(source, str) and GOOGLE_3D_TILES_PATTERN.search(source):
                    errors.append(
                        f"{label}: collision_geometry.source references Google "
                        f"3D Tiles / photorealistic imagery ({source!r}); prohibited "
                        "as a source of physical/collision geometry - visualization only"
                    )

    # 5. Coordinate spec self-check: forward then inverse round-trips at the
    #    origin and at the validity-bounds corners, within spec tolerances.
    rt = spec.get("round_trip", {})
    tol_deg = rt.get("tolerance_deg", 1e-9)
    tol_m = rt.get("tolerance_m", 1e-6)
    origin = spec["origin"]
    lat0, lon0, h0 = origin["lat_deg"], origin["lon_deg"], origin["height_m"]
    samples = [(lat0, lon0, h0)]
    lat_bounds = spec.get("validity_bounds", {}).get("lat_deg", {})
    lon_bounds = spec.get("validity_bounds", {}).get("lon_deg", {})
    if (
        "min" in lat_bounds
        and "max" in lat_bounds
        and "min" in lon_bounds
        and "max" in lon_bounds
    ):
        samples += [
            (lat_bounds["min"], lon_bounds["min"], h0),
            (lat_bounds["min"], lon_bounds["max"], h0),
            (lat_bounds["max"], lon_bounds["min"], h0),
            (lat_bounds["max"], lon_bounds["max"], h0),
        ]
    for lat, lon, h in samples:
        x, y, z = forward_transform(spec, lat, lon, h)
        lat2, lon2, h2 = inverse_transform(spec, x, y, z)
        if max(abs(lat2 - lat), abs(lon2 - lon)) > tol_deg:
            errors.append(
                f"coordinate spec: lat/lon round-trip failed at ({lat}, {lon}): "
                f"recovered ({lat2}, {lon2}), tolerance {tol_deg} deg"
            )
        x2, y2, z2 = forward_transform(spec, lat2, lon2, h2)
        if max(abs(x2 - x), abs(y2 - y), abs(z2 - z)) > tol_m:
            errors.append(
                f"coordinate spec: local round-trip failed at ({x}, {y}, {z}): "
                f"recovered ({x2}, {y2}, {z2}), tolerance {tol_m} m"
            )

    return errors


def report(errors):
    """Print errors and return the process exit code (0 valid, 1 invalid)."""
    if not errors:
        print("VALID: world manifest conforms to k1_world_schema v1.0.0")
        return 0
    print(f"INVALID: {len(errors)} error(s):")
    for i, err in enumerate(errors, 1):
        print(f"  {i}. {err}")
    return 1


def _is_within_roots(path: Path, roots) -> bool:
    """True if *path* is *root* itself or lives beneath any of *roots*."""
    for root in roots:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            continue
    return False


def _confine_path(path, label, *, allow_absolute=False):
    """Resolve *path* and require it to live within an allowed root.

    Rejects directory traversal (``..``) and absolute paths outside the
    allowed root(s) with a uniform error, before any file is read. The
    message does not disclose whether the referenced file exists or is
    readable, so it cannot be used as an existence oracle.
    """
    original = Path(path)
    resolved = original.resolve()
    if _is_within_roots(resolved, ALLOWED_ROOTS):
        return resolved
    if allow_absolute and original.is_absolute():
        # A manifest is a caller-supplied input: an explicitly absolute path
        # is accepted as given (the caller chooses where their manifest
        # lives, e.g. a temporary build directory). Only relative paths are
        # confined, which blocks ``..`` traversal out of the repo while
        # keeping legitimate out-of-repo manifests loading exactly as before.
        return resolved
    roots = " or ".join(str(root) for root in ALLOWED_ROOTS)
    raise SystemExit(
        f"error: {label} path is outside the allowed root(s) ({roots}): {original}"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate a K1 world manifest against the canonical world schema."
    )
    parser.add_argument("manifest", help="Path to the world manifest JSON file.")
    parser.add_argument(
        "--schema",
        default=str(DEFAULT_SCHEMA),
        help="Path to the canonical world schema JSON (default: next to this tool).",
    )
    parser.add_argument(
        "--coords",
        default=str(DEFAULT_COORDS),
        help="Path to the coordinate spec JSON (default: next to this tool).",
    )
    args = parser.parse_args(argv)

    # Confine all path arguments before any file is read, so traversal or
    # absolute paths outside the allowed root(s) cannot disclose files or
    # probe existence outside the repo.
    schema_path = _confine_path(args.schema, "--schema")
    coords_path = _confine_path(args.coords, "--coords")
    manifest_path = _confine_path(
        args.manifest, "manifest", allow_absolute=True
    )

    try:
        schema = load_schema(schema_path)
        spec = load_coordinate_spec(coords_path)
        manifest = load_json(manifest_path)
    except SystemExit:
        raise
    except Exception as exc:  # unexpected failures are actionable too
        raise SystemExit(f"validation failed before checks: {exc}") from exc

    errors = validate_manifest(manifest, schema, spec)
    return report(errors)


if __name__ == "__main__":
    sys.exit(main())
