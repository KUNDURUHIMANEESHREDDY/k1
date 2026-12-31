# K1 Real-World Digital Twin — Acquisition Manifest (Hyderabad Pilot, M1 Task 4)

**Agent:** Agent 1 (Geospatial Engineer)
**Workstream:** K1 Real-World Digital Twin — M1 Task 4 (bounded geographic data acquisition)
**Status:** Downloads performed against the Task 2 inventory
(`real_world/acquisition/licensing/pilot_inventory.md`). All files below exist on
disk and carry content hashes (SHA-256).

## 1. Pilot bounds (placeholder — from coordinate_spec.json / pilot_inventory.md)

| Field | Value |
|---|---|
| City | Hyderabad, Telangana, India |
| Placeholder origin | lat 17.3850 deg, lon 78.4867 deg, height 515.0 m (WGS84) |
| Acquisition bounds | lat 17.3805–17.3895 deg; lon 78.4820–78.4914 deg (~500 m x 500 m) |
| Frame | +X forward / +Y robot-left / +Z up, metres, ground z = 0 (DD-02) |
| Bounds status | configurable placeholder; not surveyed |

## 2. Downloaded files and content hashes

All downloads are bounded to the pilot box (~500 m x 500 m). No unbounded
download. SHA-256 is computed over the exact file bytes on disk.

| file | source | license | resolution | uncertainty | sha256 | evidence_tier |
|---|---|---|---|---|---|---|
| real_world/acquisition/osm/roads.geojson | OpenStreetMap (Overpass API) | ODbL 1.0 | null | null | abfe15056be9228a3b019ae748b15fb0616af6f81dff88c298548dacaaa5d59d | provisional |
| real_world/acquisition/osm/buildings.geojson | OpenStreetMap (Overpass API) | ODbL 1.0 | null | null | cafffe783a49a45256b595a2405fab9fe917486d56e0788bd562347a0f220a22 | provisional |
| real_world/acquisition/elevation/tiles/11_1470_923.png | NASA SRTM via AWS Open Data elevation-tiles-prod | public domain | null | null | 7b899d39798a76d4e8def287868a19b8e32f8c67eb9a4867db6c39f113608fba | provisional |
| real_world/acquisition/elevation/dem_grid.json | NASA SRTM via AWS Open Data elevation-tiles-prod | public domain | null | null | 29e10e272642eaaa35a52edd6725bbcaba2da88eacb8a64646662140f2228321 | provisional |

- roads.geojson: 242 road features (highway=*) within pilot bounds, GeoJSON LineString.
- buildings.geojson: 1,507 building footprint features (building=*) within pilot bounds, GeoJSON Polygon.
- 11_1470_923.png: SRTM-derived elevation tile (zoom 11) covering the pilot bounds; PNG, encoding elevation_m = R*256 + G - 32768, observed elevation range 464–635 m.
- dem_grid.json: sidecar grid metadata for the DEM tile (source, license, tile index, encoding, observed elevation range).

## 3. Source provenance (9-key source_provenance blocks)

### 3.1 OpenStreetMap — roads

```json
{
  "publisher": "OpenStreetMap Foundation / OpenStreetMap contributors",
  "publication_date": null,
  "document_version": "ODbL 1.0",
  "original_url": "https://www.openstreetmap.org",
  "source_type": "open_geodatabase_vector",
  "extracted_parameters": "road centreline geometry, highway classification, names within pilot bounds",
  "applicability": "roads for walkable paths / navigation graph; downloaded and bounded to pilot",
  "confidence_limitations": "contributor-sourced; completeness and positional accuracy not verified for pilot",
  "evidence_tier": "provisional"
}
```

License: Open Data Commons Open Database License (ODbL) 1.0. Attribution required:
"© OpenStreetMap contributors". Share-alike: adaptations and derived databases
must be shared under ODbL. Physics-safe for geometry with ODbL attribution +
share-alike (see licensing_check.md). Accessed via the public Overpass API
(https://overpass-api.de); no map tiles were interpreted.

### 3.2 OpenStreetMap — building footprints

```json
{
  "publisher": "OpenStreetMap Foundation / OpenStreetMap contributors",
  "publication_date": null,
  "document_version": "ODbL 1.0",
  "original_url": "https://www.openstreetmap.org",
  "source_type": "open_geodatabase_vector",
  "extracted_parameters": "building polygon footprints, building type, height (where tagged)",
  "applicability": "building collision / visual meshes; downloaded and bounded to pilot",
  "confidence_limitations": "contributor-sourced; completeness, footprint accuracy, and tag coverage not verified for pilot",
  "evidence_tier": "provisional"
}
```

License: Open Data Commons Open Database License (ODbL) 1.0. Attribution required:
"© OpenStreetMap contributors". Share-alike applies. Physics-safe for geometry
with ODbL attribution + share-alike.

### 3.3 DEM elevation — NASA SRTM (independently licensed, public domain)

```json
{
  "publisher": "NASA / USGS",
  "publication_date": null,
  "document_version": null,
  "original_url": "https://elevation-tiles-prod.s3.amazonaws.com",
  "source_type": "public_domain_raster_dem",
  "extracted_parameters": "elevation postings within pilot bounds (SRTM-derived tile, zoom 11)",
  "applicability": "terrain elevation for pilot site; downloaded and bounded to pilot",
  "confidence_limitations": "resolution and accuracy not extracted from primary documentation; coverage over pilot confirmed by download",
  "evidence_tier": "provisional"
}
```

License: public domain (US government work). Attribution: credit NASA/USGS per
product documentation. Share-alike: none. Delivered via the AWS Open Data
elevation-tiles-prod bucket
(https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png). No
API key required.

## 4. Excluded source

Google Photorealistic 3D Tiles: visualization ONLY, never a source of physical
geometry (roads, footprints, terrain). Not downloaded, not used. Prohibited by
coordinate_spec.json (google_3d_tiles.restrictions) and k1_world_schema.json
(collision_geometry.source not:pattern).

## 5. Evidence tier register

| Source | evidence_tier | Value | Source of value |
|---|---|---|---|
| OSM roads | provisional | downloaded pilot extract, 242 features | Overpass API + pilot_inventory.md |
| OSM building footprints | provisional | downloaded pilot extract, 1,507 features | Overpass API + pilot_inventory.md |
| NASA SRTM DEM | provisional | downloaded pilot tile, 464–635 m observed | AWS elevation-tiles-prod + pilot_inventory.md |
| Google 3D Tiles | null | not a data source for this acquisition | — |

Every non-null evidence_tier carries both a value and a source; unknowns are
explicit nulls (null-block rule). Nothing is invented.

## 6. Download status

Downloads were performed against live endpoints (Overpass API and AWS SRTM
tiles) and the files above exist on disk with the content hashes recorded in
section 2. No canonical Task 1–3 files were modified. Agents 2 and 3 were not
launched. No commit or push performed.
