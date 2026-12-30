# K1 Residential environment dataset

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ dbd58d7`)
- Scope: K1-T07 — credible residential environment dataset for ATLAS-01: apartments, independent houses, and multi-storey buildings (Indian residential typology, primary source family).
- Neighbor: `K1/world_database/environments.schema.json` (K1-T06, fixed; **not modified**).

## What this dataset carries

Three environment entries, one per building type, each validated against the K1-T06 schema without invented dimensions or hardware specifications:

| Entry | id | Scope |
| --- | --- | --- |
| `apartment.json` | `ENV-RES-APT-001` | Indian residential apartment (Group A-1/A-3/A-4, apartment houses up to 15 m height) |
| `house.json` | `ENV-RES-HSE-001` | Indian independent one/two-family private dwelling (wood stairs variant also documented) |
| `multi_storey.json` | `ENV-RES-MST-001` | Indian multi-storey residential building (high-rise, 15 m+ height; group housing) |

Each entry carries the schema-required fields: `schema_version` ("1.0.0"), `environment_id` (`^ENV-RES-`), `family` ("residential"), `building_type` ("apartment" / "house" / "multi_storey"), `location`, `properties` (populated categories only), `source_provenance` (all nine keys present), and `notes`.

## Three-concept separation (geometry / physics / activity)

- **Building geometry** — stairs (rise, tread, width), doors (width, height), corridors (width, turning clearance), ramps (gradient, surface): dimensions and locations as published code requirements.
- **Environmental physics** — floor (material friction/roughness), lighting (illuminance): material slip-resistance and illumination requirements.
- **Operational activity** — human activity and mobility obstacles: **not populated** (no source verified; see coverage.md).

### Category-to-concept mapping

| Category | Concept | Status |
| --- | --- | --- |
| `floor` | Physics | material published (qualitative slip-resistance); friction / roughness omitted (no numeric source) |
| `stairs` | Geometry | published (rise/tread/width as regulatory minimums) |
| `doors` | Geometry | published (width / height as regulatory minimums); opening force omitted (no source) |
| `corridors` | Geometry | published (width; turning clearance) |
| `ramps` | Geometry | published (gradient; surface) |
| `lighting` | Physics | published (illuminance); shadows omitted (no source) |
| `temperature` | Physics | omitted (no source for residential occupancy) |
| `humidity` | Physics | omitted (no source for residential occupancy) |
| `obstacles` | Geometry/activity | omitted (no source) |
| `human_activity` | Activity | omitted (no source) |

## Evidence inventory

| Building type | Populated (tier "published") | Omitted (no published/measured source) |
| --- | --- | --- |
| apartment | floor material; stairs rise/tread/width; doors width/height; corridors width/turning clearance; ramps gradient/surface; lighting illuminance | floor friction/roughness; doors opening force; lighting shadows; temperature; humidity; obstacles; human activity |
| house | stairs rise/tread/width (wood stairs variant documented) | floor (entire category); doors width (explicit null block); corridors; ramps; lighting; temperature; humidity; obstacles; human activity |
| multi_storey | floor material; stairs rise/tread/width; doors width/height; corridors width/turning clearance; ramps gradient/surface; lighting illuminance | floor friction/roughness; doors opening force; lighting shadows; temperature; humidity; obstacles; human activity |

Every populated block carries an exact citation (section/table/clause), an evidence tier of "published", and explicit regulatory wording — **no regulatory requirement is represented as a measured building condition**.

## Indian vs international classification

All entries are **Indian building-standard** entries: Indian national codes and regulations (BIS `SP 7:2016`, `SP 73:2023`, `IS 1634:1992`, MoHUA Harmonised Guidelines 2021). No international code value is recorded as a measured value in any entry. International context (recorded separately in coverage.md; not applied in the entries): IBC 2024 2024 minimum stairway width 44 in (1118 mm) and 48 in (1219 mm) for accessible egress; 2010 ADA Standards minimum clear walking-surface width 36 in (915 mm) with a 36 in (914 mm) minimum width for corridors within dwelling units.

## Cross-reference to K1-T06 schema

All entries validate against `K1/world_database/environments.schema.json` (K1-T06) with **no schema change**. Entries never carry robot numbers; nothing in K1 duplicates `requirements/atlas01_config.json`.

## Boundary statement

The dataset is a structured record of regulatory minimum requirements, and ATLAS-01 hardware specifications live in `requirements/atlas01_config.json`. Data-structure correctness is not environmental accuracy: regulatory minima prove layout-tolerance floors, not real building conditions. A simulation is not physical validation. Physical measurement of actual residential buildings is required before K1 can claim real-world readiness (see coverage.md).

## Multi-variant limitation statements

Where sources document variants the single-`value` schema cannot represent:

- **Stairs** (apartment / multi_storey): SP 73:2023 Table 38 documents 1.25 m (up to 15 m) and 1.50 m (high-rise) minimum widths; 12.18.1.1(a) documents 0.75 m for 2-storey row housing; wood stairs (IS 1634:1992) document tread >= 270 mm vs code minimum 250 mm. Schema records one value per block; documented variants are carried in `notes` and `source_provenance.extracted_parameters`.
- **Corridors** (apartment / multi_storey): NBC Part 3 B-5.2.2 documents 1 500 mm minimum / 1 800 mm preference; Karnataka SP 73:2023 documents 1.50 m minimum, 2.10 m (rooms on both sides), 2.40 m (hospitals); Harmonised Guidelines 2021: 1 500 mm for wheelchair+walking person, 1 800 mm for two wheelchairs. Schema records the 1 500 mm minimum; variants are documented in `notes` and `extracted_parameters`.
- **Floor material** (apartment / multi_storey): MoHUA Appendix 2 documents 14 floor materials with qualitative dry/wet slip-resistance ratings; schema records one value (clay tile (carborundum finish)); variants documented in `notes` and `extracted_parameters`.
- **Lighting** (apartment / multi_storey): NBC Part 3 B-5.2.8 records 100 lux minimum (corridor/manoeuvring zone); stairs >= 150 lux (B-6.3.4); Harmonised Guidelines 2021 4.4.6 records 150 lux corridor. Schema records the 100 lux minimum; stair and harmonised-guideline variants are documented in `notes` and `extracted_parameters`.
- **Ramps**: Table 10 documents 1:12 (150-300 mm), 1:12 (301-750 mm), 1:15 (751-3000 mm), 1:20 (>3000 mm); internal ramps max 1:15. Schema records the 1:12 value (representative of small level differences); full gradient table documented in `extracted_parameters`.
