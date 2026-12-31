# K1 Real-World Digital Twin — Licensing Check (Hyderabad Pilot)

**Agent:** Agent 1 (Geospatial Engineer)
**Workstream:** K1 Real-World Digital Twin — M1 Task 2
**Consumer:** Task 4 acquisition (reads inventory to know what/where to download); Agent 2 / M3 (reads licensing to confirm data is physics-safe)

## 1. Determination summary

| Data source | Intended use | Cleared for physics geometry? | License | Attribution required | Share-alike |
|---|---|---|---|---|---|
| OSM roads | navigation graph / walkable paths | YES (pending download) | ODbL 1.0 | Yes | Yes |
| OSM building footprints | collision / visual meshes | YES (pending download) | ODbL 1.0 | Yes | Yes |
| DEM (NASA SRTM / Copernicus) | terrain elevation | YES (pending product confirmation) | public domain / open | per product | per product |
| Google Photorealistic 3D Tiles | visualization backdrop | NO — prohibited | Google Maps Platform | Yes (Google terms) | No |

## 2. Google Photorealistic 3D Tiles — visualization ONLY

- Permitted use: visualization backdrop layer only (real_world/visualization/google_3d_tiles/)
- Required: Google-required attribution when the tiles are displayed
- PROHIBITED: source of physics/collision geometry, roads, building footprints, terrain, or any tile-derived physical data
- Reason: Google Photorealistic 3D Tiles are licensed imagery for visualization; geometry derived from tiles is not licensed for physics use and is not an independently licensed geographic dataset
- No machine interpretation of map tiles: no computer-vision extraction of roads, footprints, or elevation from map tiles; OSM vector data must come from OSM API/exports only
- This determination is mirrored in real_world/world_format/coordinates/coordinate_spec.json (google_3d_tiles.restrictions) and real_world/world_format/schema/k1_world_schema.json

## 3. OpenStreetMap — ODbL compliance

- License: Open Data Commons Open Database License (ODbL) 1.0
- Attribution: required — "© OpenStreetMap contributors" on any use or derivative
- Share-alike: adaptations and derived databases must be shared under ODbL; this obligation carries into any reconstructed meshes derived from OSM data
- Machine interpretation of map tiles: PROHIBITED — OSM vector data must come from OSM API/exports, not from rendered tiles
- Physics-safe determination: YES — OSM vector roads and building footprints may be used for physics/collision geometry provided ODbL attribution and share-alike obligations are met and recorded in the world manifest source_provenance
- Consumer obligation: Agent 2 / M3 must confirm attribution and share-alike handling before loading OSM-derived geometry into MuJoCo

## 4. Independently licensed DEM elevation

- Candidates: NASA SRTM (public domain), Copernicus DEM (free and open license)
- Both are independently licensed — neither is Google, neither is derived from map tiles
- Physics-safe: YES pending product selection and license confirmation
- Attribution: per product license; to be recorded in source_provenance at download (Task 4)

## 5. Boundaries of this check

- No geographical datasets downloaded yet — inventory + licensing only
- No canonical files modified: K1/world_database/environments.schema.json untouched
- No robot files modified (requirements/atlas01_config.json, simulation/mujoco/, control/, CAD untouched)
- Agents 2 and 3 not launched
- No commit or push
