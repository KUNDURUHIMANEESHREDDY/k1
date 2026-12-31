# Google Photorealistic 3D Tiles — licensing and usage notice

## Attribution

The Hyderabad pilot area visual layer uses Google Photorealistic 3D Tiles.
Google-required attribution ("Google Photorealistic 3D Tiles") must be
displayed whenever the tiles are shown. This layer provides it via
`Google3DTilesLayer.attribution()` (see `tiles_layer.py`, constant `ATTRIBUTION`).

## Visual-only boundary

Google Photorealistic 3D Tiles is licensed imagery for visualization. In this
repository the tiles are a visualization backdrop only and are explicitly NOT:

* a source of physics geometry,
* a source of collision geometry,
* a source of navigation geometry.

Enforcement:
* `Google3DTilesLayer.derive_collision_geometry()` raises `PermissionError`.
* `reference_manifest.json` records
  `restrictions.google_3d_tiles.prohibited_as_physical_geometry_source = true`.
* `coordinate_spec.json` records the same restriction under
  `restrictions.google_3d_tiles`.

## Coordinate frame

The layer positions tiles with the single shared transform in
`real_world/world_format/coordinates/coordinate_transform.py` (Task 3), so the
visual layer shares the Hyderabad pilot local origin with MuJoCo physics
(local `(0, 0, 0)` at placeholder origin 17.3850 / 78.4867 / 515.0 m). There
is no per-simulator lat/lon interpretation.

## Evidence tier

Provisional: live tile loading awaits a Google API key and acceptance of
Google's terms. No credentials or API keys are stored in this repository, and
no live tile download happens here.
