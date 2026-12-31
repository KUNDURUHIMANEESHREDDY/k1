# K1 Real-World Digital Twin — Pilot Data Inventory (Hyderabad)

**Agent:** Agent 1 (Geospatial Engineer)
**Workstream:** K1 Real-World Digital Twin — M1 Task 2
**Status:** Inventory + licensing only. No geographical datasets downloaded.
**Produced:** pilot_inventory.md + licensing_check.md
**Consumers:** Task 4 acquisition (reads inventory to know what/where to download); Agent 2 / M3 (reads licensing to confirm data is physics-safe)

## Conventions applied

- Frame/units: SI units, metres; +X forward / +Y robot-left / +Z up; ground plane at z = 0 (requirements/DESIGN_DECISIONS.md DD-02)
- Provenance: 9-key `source_provenance` (publisher, publication_date, document_version, original_url, source_type, extracted_parameters, applicability, confidence_limitations, evidence_tier)
- evidence_tier enum: measured / published / derived / provisional / null. Every non-null evidence_tier carries a value and a source — no tier recorded without both
- Null-block rule: unknowns are explicit `null`; no terrain, friction, or accuracy values are invented
- Google Photorealistic 3D Tiles: visualization-only backdrop, never a source of physical geometry

## 1. Pilot area (placeholder — configurable)

The exact site is a placeholder until data availability and licensing are confirmed. Do not treat these bounds as surveyed; they remain configurable.

| Field | Value |
|---|---|
| City | Hyderabad, Telangana, India |
| Placeholder origin | lat 17.3850 deg, lon 78.4867 deg, height 515.0 m (WGS84) |
| Origin status | placeholder — not surveyed; replace with surveyed origin before physical integration |
| Frame | +X forward / +Y robot-left / +Z up, metres, ground z = 0 (DD-02) |
| Provisional pilot bounds | lat 17.3805–17.3895 deg; lon 78.4820–78.4914 deg (approximately 500 m x 500 m around the placeholder origin) |
| Local bounds (approx) | local_x -250 to +250 m; local_y -250 to +250 m; local_z from DEM (null until DEM acquired) |
| Bounds status | configurable placeholder — confirm against OSM/DEM coverage before download |

source_provenance (9-key):

- publisher: K1 Real-World Digital Twin workstream (Agent 1: Geospatial Engineer)
- publication_date: null
- document_version: 1.0.0
- original_url: null
- source_type: internal_placeholder
- extracted_parameters: pilot centre lat/lon/height; provisional bounding box; local metric frame convention
- applicability: candidate pilot site for OSM roads/footprints + DEM inventory; not yet confirmed
- confidence_limitations: origin and bounds are placeholders, not surveyed; no field verification performed
- evidence_tier: provisional — value = stated placeholder bounds; source = real_world/world_format/coordinates/coordinate_spec.json placeholder origin

## 2. Candidate independently licensed data sources

### 2.1 OpenStreetMap — roads

| Field | Value |
|---|---|
| Data layer | OSM roads (highway=*) within the provisional pilot bounds |
| Publisher | OpenStreetMap Foundation / OpenStreetMap contributors |
| original_url | https://www.openstreetmap.org |
| document_version | ODbL 1.0 |
| source_type | open_geodatabase_vector |
| License | Open Data Commons Open Database License (ODbL) 1.0 |
| Attribution | © OpenStreetMap contributors (required) |
| Share-alike | adaptations and derived databases must be shared under ODbL |
| Resolution | null (vector data; no fixed raster resolution; vertex precision not guaranteed) |
| Uncertainty | null (no published formal horizontal accuracy specification for OSM features; position accuracy varies by contributor and source) |
| extracted_parameters | road centreline geometry, highway classification, names within pilot bounds |
| applicability | roads for walkable paths / navigation graph; candidate only until download + verification |
| confidence_limitations | contributor-sourced; completeness and positional accuracy not verified for pilot |
| evidence_tier: provisional — value = "candidate source; pilot extract not yet verified"; source = openstreetmap.org + ODbL 1.0 license text |
| Physics-safe for geometry | pending (ODbL-compliant use allowed with attribution + share-alike) |

source_provenance (9-key):

- publisher: OpenStreetMap Foundation / OpenStreetMap contributors
- publication_date: null (live database; continuous updates)
- document_version: ODbL 1.0
- original_url: https://www.openstreetmap.org
- source_type: open_geodatabase_vector
- extracted_parameters: road centreline geometry, highway classification, names within pilot bounds
- applicability: roads for navigation graph; candidate until download + verification
- confidence_limitations: contributor-sourced; completeness and positional accuracy not verified for pilot
- evidence_tier: provisional — value = "candidate source; pilot extract not yet verified"; source = openstreetmap.org + ODbL 1.0 license text

### 2.2 OpenStreetMap — building footprints

| Field | Value |
|---|---|
| Data layer | OSM building footprints (building=*) within the provisional pilot bounds |
| Publisher | OpenStreetMap Foundation / OpenStreetMap contributors |
| original_url | https://www.openstreetmap.org |
| document_version | ODbL 1.0 |
| source_type | open_geodatabase_vector |
| License | Open Data Commons Open Database License (ODbL) 1.0 |
| Attribution | © OpenStreetMap contributors (required) |
| Share-alike | adaptations and derived databases must be shared under ODbL |
| Resolution | null (vector data; no fixed raster resolution; vertex precision not guaranteed) |
| Uncertainty | null (no published formal horizontal accuracy specification for OSM footprints; position accuracy varies by contributor and source) |
| extracted_parameters | building polygon footprints, building type, height (where tagged) |
| applicability | building collision / visual meshes; candidate only until download + verification |
| confidence_limitations | contributor-sourced; completeness, footprint accuracy, and tag coverage not verified for pilot |
| evidence_tier: provisional — value = "candidate source; pilot extract not yet verified"; source = openstreetmap.org + ODbL 1.0 license text |
| Physics-safe for geometry | pending (ODbL-compliant use allowed with attribution + share-alike) |

source_provenance (9-key):

- publisher: OpenStreetMap Foundation / OpenStreetMap contributors
- publication_date: null (live database; continuous updates)
- document_version: ODbL 1.0
- original_url: https://www.openstreetmap.org
- source_type: open_geodatabase_vector
- extracted_parameters: building polygon footprints, building type, height (where tagged)
- applicability: building collision / visual meshes; candidate until download + verification
- confidence_limitations: contributor-sourced; completeness, footprint accuracy, and tag coverage not verified for pilot
- evidence_tier: provisional — value = "candidate source; pilot extract not yet verified"; source = openstreetmap.org + ODbL 1.0 license text

### 2.3 DEM elevation — independently licensed candidates

#### 2.3.1 NASA SRTM

| Field | Value |
|---|---|
| Data layer | SRTM elevation (terrain) covering the provisional pilot bounds |
| Publisher | NASA / USGS |
| original_url | https://earthexplorer.usgs.gov (SRTM) |
| document_version | null (product version not yet selected) |
| source_type | public_domain_raster_dem |
| License | public domain (US government work) |
| Attribution | credit NASA/USGS per product documentation |
| Share-alike | none (public domain) |
| Resolution | null (not verified against extract; nominal published spec ~3 arc-second / ~90 m not extracted from primary documentation) |
| Uncertainty | null (published vertical accuracy not yet extracted; not invented for the pilot) |
| extracted_parameters | elevation postings within pilot bounds |
| applicability | terrain elevation for pilot site; candidate only until download + verification |
| confidence_limitations | resolution and accuracy not extracted from primary documentation; coverage over pilot not yet confirmed |
| evidence_tier: provisional — value = "candidate source; not downloaded; accuracy not extracted"; source = USGS Earth Explorer (SRTM) |
| Physics-safe for geometry | yes (public domain), pending product confirmation and download |

source_provenance (9-key):

- publisher: NASA / USGS
- publication_date: null
- document_version: null
- original_url: https://earthexplorer.usgs.gov
- source_type: public_domain_raster_dem
- extracted_parameters: elevation postings within pilot bounds
- applicability: terrain elevation for pilot site; candidate until download + verification
- confidence_limitations: resolution and accuracy not extracted from primary documentation; coverage over pilot not yet confirmed
- evidence_tier: provisional — value = "candidate source; not downloaded; accuracy not extracted"; source = USGS Earth Explorer (SRTM)

#### 2.3.2 Copernicus DEM

| Field | Value |
|---|---|
| Data layer | Copernicus DEM elevation (terrain) covering the provisional pilot bounds |
| Publisher | ESA / Copernicus |
| original_url | https://spacedata.copernicus.eu |
| document_version | null (product version not yet selected) |
| source_type | open_raster_dem |
| License | Copernicus free and open license |
| Attribution | credit Copernicus / ESA per product license |
| Share-alike | none |
| Resolution | null (not verified against extract; not invented for the pilot) |
| Uncertainty | null (published vertical accuracy not yet extracted; not invented for the pilot) |
| extracted_parameters | elevation postings within pilot bounds |
| applicability | terrain elevation for pilot site; candidate only until download + verification |
| confidence_limitations | resolution and accuracy not extracted from primary documentation; coverage over pilot not yet confirmed |
| evidence_tier: provisional — value = "candidate source; not downloaded; accuracy not extracted"; source = ESA Copernicus |
| Physics-safe for geometry | yes (open license), pending product confirmation and download |

source_provenance (9-key):

- publisher: ESA / Copernicus
- publication_date: null
- document_version: null
- original_url: https://spacedata.copernicus.eu
- source_type: open_raster_dem
- extracted_parameters: elevation postings within pilot bounds
- applicability: terrain elevation for pilot site; candidate until download + verification
- confidence_limitations: resolution and accuracy not extracted from primary documentation; coverage over pilot not yet confirmed
- evidence_tier: provisional — value = "candidate source; not downloaded; accuracy not extracted"; source = ESA Copernicus

### 2.4 Excluded source — Google Photorealistic 3D Tiles

| Field | Value |
|---|---|
| Data layer | Google Photorealistic 3D Tiles |
| Publisher | Google |
| original_url | https://maps.google.com (Google Maps Platform) |
| source_type | proprietary_tileset |
| Use | visualization backdrop only — see licensing_check.md |
| Physics-safe for geometry | NO — prohibited as source of physical geometry, roads, footprints, or terrain |
| Reason | licensed imagery for visualization; tile-derived geometry is not licensed for physics use and is not an independently licensed geographic dataset |

## 3. Evidence tier register

| Source | evidence_tier | Value | Source of value |
|---|---|---|---|
| Pilot area bounds | provisional | stated placeholder bounds | coordinate_spec.json placeholder origin |
| OSM roads | provisional | candidate source; pilot extract not yet verified | openstreetmap.org + ODbL 1.0 |
| OSM building footprints | provisional | candidate source; pilot extract not yet verified | openstreetmap.org + ODbL 1.0 |
| NASA SRTM DEM | provisional | candidate source; not downloaded; accuracy not extracted | USGS Earth Explorer (SRTM) |
| Copernicus DEM | provisional | candidate source; not downloaded; accuracy not extracted | ESA Copernicus |
| Google 3D Tiles | null | not a data source for this inventory | — |

Every non-null evidence_tier above carries both a value and a source; no tier is recorded without both (no tier recorded without both rule satisfied).

## 4. Download status

No geographical datasets have been downloaded. This file is inventory + licensing only. Task 4 acquisition will perform downloads against this inventory.

## 5. Open items

- Confirm pilot bounds against actual OSM and DEM coverage before download
- Extract published resolution/accuracy specs for the chosen DEM product (currently null)
- Confirm ODbL attribution and share-alike handling for derived meshes
- Replace placeholder origin with surveyed origin before physical integration
