# K1 Pilot World Reproducibility Package - M2 Acceptance Gate

Hyderabad pilot real-world digital twin (WORLD-HYD-PILOT-01). This package
pins the exact environment that produced the reconstructed pilot world so it
can be rebuilt identically. It gates Agent 2's M3 work; M3 must not load the
world until this gate passes.

## Manifest

- File: `real_world/reconstruction/pilot_world_manifest.json`
- Manifest version: `1.0.0`
- Manifest id: `MANIFEST-PILOT-WORLD-01`
- World id: `WORLD-HYD-PILOT-01`
- Frame origin (lat/lon/height): `17.385 / 78.4867 / 515.0` m
- Frame: `+X forward, +Y robot-left, +Z up`, right-handed, metres, ground plane z = 0
  (requirements/DESIGN_DECISIONS.md DD-02)
- Coordinate spec: `real_world/world_format/coordinates/coordinate_spec.json` (v1.0.0)
- Reference manifest: `real_world/world_format/coordinates/reference_manifest.json` (v1.0.0)

## Content hashes (immutable for reproducibility)

SHA-256 of each pinned subsystem file. A hash mismatch between validation runs
is hash drift and fails the gate.

| Subsystem | Task | Path | Content hash |
|---|---|---|---|
| terrain | 5 | `real_world/reconstruction/terrain/pilot_terrain.json` | `sha256:19ce968219459377546cf8011b1b7a3bc0f6749b7ce8cc7ec0d5f770d8698ae6` |
| buildings | 6 | `real_world/reconstruction/buildings/generate_buildings.py` | `sha256:f9a8afa12462b297b6878d0c7b94549a587fb3896f45e1e68be2f71e2e5500ab` |
| roads | 6 | `real_world/reconstruction/roads/generate_roads.py` | `sha256:ded86f8bf8cef8b81b2087a6ad1c18ff412b193f1ea41ba0e2fbb0fb1f213069` |
| surfaces | 6 | `real_world/reconstruction/surfaces/surface_properties.json` | `sha256:4ec7f1431c9f1d9b016e99167fb0344f52597993b95bb3b4e85d1613760a19df` |

The manifest also embeds `world_manifest`, a `k1_world_schema.json` (v1.0.0)
conformant world manifest with the frame, inlined terrain, and an obstacles
array (building/road obstacles are produced by the referenced Task 6
generators and loaded by the M3 world loader).

## Provenance

All `source_provenance` blocks carry the nine required keys
(`publisher`, `publication_date`, `document_version`, `original_url`,
`source_type`, `extracted_parameters`, `applicability`,
`confidence_limitations`, `evidence_tier`); unknowns are explicit `null`,
nothing is omitted or invented.

Publisher: K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)
Document version: 1.0.0
Evidence tier: provisional (origin is a placeholder, not surveyed)

Terrain source: NASA SRTM (public domain) via elevation-tiles-prod S3,
Terrarium PNG tile 11/1470/923, elevation 464-635 m.
Buildings/roads source: OpenStreetMap (ODbL 1.0), via Task 4 OSM exports.
Surfaces: authored reference coefficients (not site-measured).

## Prohibited sources

Google Photorealistic 3D Tiles is visualization-only and is prohibited as a
source of physical/collision geometry (schema `not:pattern` on
`collision_geometry.source`, plus explicit check in validate_alignment.py).
No Google Tiles appear anywhere in the manifest.

## Rebuild instructions

1. Regenerate terrain (Task 5):
   `python real_world/reconstruction/terrain/generate_terrain.py`
   -> writes `terrain_mesh.json` and `pilot_terrain.json`
2. Regenerate buildings (Task 6):
   `python real_world/reconstruction/buildings/generate_buildings.py`
   -> writes `buildings_collision.json`
3. Regenerate roads (Task 6):
   `python real_world/reconstruction/roads/generate_roads.py`
   -> writes `roads_paths.json`
4. Surfaces (Task 6): `surface_properties.json` is authored; no regeneration.
5. Re-pin content hashes: re-run the hash step below and update
   `pilot_world_manifest.json` if any file changed.
6. Run the acceptance gate:
   `python real_world/world_format/validation/validate_alignment.py`
   Exit code 0 = gate passed, Agent 2 may begin M3.

Environment: Python 3.11, `jsonschema` (schema validation), `Pillow` (terrain
tile decode). All file writes are UTF-8 without BOM, LF line endings.

## Completion signal

The package is complete when `validate_alignment.py` exits 0 and its output
has been recorded. This follows the `_COMPLETE` sentinel pattern from
`scripts/run_mission002_standing.py`: the gate result (not a sentinel file) is
the release evidence; any run that exits non-zero is incomplete and must not
be consumed by M3.

## Validation checks performed by `validate_alignment.py`

1. Frame origin matches `reference_manifest.json` (single shared transform).
2. Terrain mesh vertex bounds bracketed by forward-transform of DEM source-data
   corners (1 m tolerance).
3. Embedded `world_manifest` conforms to `k1_world_schema.json` via
   `validate_world.py` (9-key provenance, null-block rule, no additional
   properties, Google 3D Tiles prohibition).
4. Collision-vs-visual separation per obstacle.
5. Content-hash immutability: every pinned subsystem file hash matches the
   manifest.
