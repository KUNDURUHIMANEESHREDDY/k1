# K1 Outdoor environment dataset

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ f009781`)
- Scope: K1-T05 — outdoor environment family entries (sidewalk_footpath, public_park) for ATLAS-01: Indian building standard and IRC/MoHUA guideline, labelled as regulatory-minimum reference values where applicable.
- Neighbor: `K1/world_database/environments.schema.json` (K1-T06, fixed; **not modified**).

## What this dataset carries

Two environment entries, one per outdoor building type, each validated against the K1-T06 schema without invented dimensions or hardware specifications:

| Entry | id | Scope |
|---|---|---|
| `sidewalk_footpath.json` | `ENV-OTD-SDW-001` | Indian sidewalk/footpath (accessible pedestrian route) |
| `public_park.json` | `ENV-OTD-PRK-001` | Indian public park / public open space |

Each entry carries the schema-required fields: `schema_version` ("1.0.0"), `environment_id` (`^ENV-OTD-`), `family` ("outdoor"), `building_type` ("sidewalk_footpath" / "public_park"), `location`, `properties` (populated categories only), `source_provenance` (all nine keys present), and `notes`.

## Three-concept separation (geometry / physics / activity)

- **Building geometry** — ramps (gradient, surface): dimensions and locations as published code requirements.
- **Environmental physics** — floor (material friction/roughness), lighting (illuminance): material slip-resistance and illumination requirements.
- **Operational activity** — human activity and mobility obstacles: **not populated** (no source verified; see coverage.md).

### Category-to-concept mapping

| Category | Concept | Status |
|---|---|---|
| `floor` | Physics | material published (qualitative surfacing specification); friction / roughness omitted (no numeric source) |
| `stairs` | Geometry | omitted (not applicable to outdoor pedestrian routes; no schema block populated) |
| `doors` | Geometry | omitted (not applicable) |
| `corridors` | Geometry | omitted (not applicable) |
| `ramps` | Geometry | published (gradient; surface as regulatory minimums) |
| `lighting` | Physics | omitted (no outdoor illuminance source verified) |
| `obstacles` | Geometry/activity | omitted (no source) |
| `human_activity` | Activity | omitted (no source) |
| `temperature` | Physics | omitted (no source for outdoor occupancy conditions) |
| `humidity` | Physics | omitted (no source for outdoor occupancy conditions) |

## Evidence inventory

| Building type | Populated (tier "published") | Omitted (no published/measured source) |
|---|---|---|
| sidewalk_footpath | floor material; ramps gradient; ramps surface | floor friction/roughness; lighting illuminance/shadows; obstacles dimensions/location/mobility; human activity density/movement_patterns; temperature minimum/normal/maximum; humidity relative humidity; stairs; doors; corridors |
| public_park | floor material; ramps gradient; ramps surface | floor friction/roughness; lighting illuminance/shadows; obstacles dimensions/location/mobility; human activity density/movement_patterns; temperature minimum/normal/maximum; humidity relative humidity; stairs; doors; corridors |

Every populated block carries an exact citation (section/table/clause), an evidence tier of "published", and explicit regulatory wording — **no regulatory requirement is represented as a measured outdoor condition**.

## Indian vs international classification

All entries are **Indian building-standard** entries: Indian national codes and regulations (BIS `SP 7:2016`, MoHUA Harmonised Guidelines 2021, IRC:103-2012). No international code value is recorded as a measured value in any entry. International context: none recorded for the outdoor typology in this dataset.

SP 7:2016 is superseded by SP 7:2026 (National Building Construction Standards 2026); values recorded reflect the 2016 edition as cited. Local bye-laws and the adopted edition are authoritative and must be checked before any construction use.

## Cross-reference to K1-T06 schema

All entries validate against `K1/world_database/environments.schema.json` (K1-T06) with **no schema change**. Entries never carry robot numbers; nothing in K1 duplicates `requirements/atlas01_config.json`.

## Boundary statement

The dataset is a structured record of regulatory minimum requirements, and ATLAS-01 hardware specifications live in `requirements/atlas01_config.json`. Data-structure correctness is not environmental accuracy: regulatory minima prove layout-tolerance floors, not real outdoor conditions. A simulation is not physical validation. Physical measurement of actual outdoor environments is required before K1 can claim real-world readiness (see coverage.md).

## Multi-variant limitation statements

Where sources document variants the single-`value` schema cannot represent:

- **Floor material** (sidewalk_footpath / public_park): MoHUA Harmonised Guidelines 2021 documents multiple footpath surfacing materials; the schema records one value per entry; variants documented in `notes` and `source_provenance.extracted_parameters`.
- **Ramps**: Table 10 documents 1:12 (150-300 mm), 1:12 (301-750 mm), 1:15 (751-3000 mm), 1:20 (>3000 mm); internal ramps max 1:15. Schema records the 1:12 value (representative of small level differences); full gradient table not separately represented.
- **SP 7 edition**: SP 7:2016 withdrawn 2026 in favor of SP 7:2026 — values recorded reflect the 2016 edition as cited; check local adoption before any construction use.
