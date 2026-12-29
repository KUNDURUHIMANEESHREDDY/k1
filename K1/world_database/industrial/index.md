# K1 Industrial environment dataset

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ dbd58d7`)
- Scope: K1-T07 — credible industrial environment dataset for ATLAS-01: Indian Group G-1 factory (NBC SP 7:2016) and Group H storage warehouse (NBC SP 7:2016), Indian building-standard typology.
- Neighbor: `K1/world_database/environments.schema.json` (K1-T06, fixed; **not modified**).

## What this dataset carries

Two environment entries, one per industrial building type, each validated against the K1-T06 schema without invented dimensions or hardware specifications:

| Entry | id | Scope |
| --- | --- | --- |
| `factory.json` | `ENV-IN-FAC-001` | Indian industrial factory (Group G-1 low-hazard industrial) |
| `warehouse.json` | `ENV-IN-WHS-001` | Indian industrial warehouse (Group H storage) |

Each entry carries the schema-required fields: `schema_version` ("1.0.0"), `environment_id` (`^ENV-IN-`), `family` ("industrial"), `building_type` ("factory" / "warehouse"), `location`, `properties` (populated categories only), `source_provenance` (all nine keys present), and `notes`.

## Three-concept separation (geometry / physics / activity)

- **Building geometry** — stairs (rise, tread, width), doors (width, height), corridors (width, turning clearance), ramps (gradient, surface): dimensions and locations as published code requirements.
- **Environmental physics** — floor (material friction/roughness), lighting (illuminance): material slip-resistance and illumination requirements.
- **Operational activity** — human activity and mobility obstacles: **not populated** (no source verified; see coverage.md).

### Category-to-concept mapping

| Category | Concept | Status |
| --- | --- | --- |
| `floor` | Physics | factory: category absent (no NBC SP 7:2016 Group G-1 floor value extracted); warehouse: material and friction recorded as null blocks (no source) |
| `stairs` | Geometry | published (rise/tread/width as regulatory minimums, other buildings incl. Group G-1 / Storage H) |
| `doors` | Geometry | published (width / height as regulatory minimums); opening force omitted (no source) |
| `corridors` | Geometry | published (width; secondary source only — confidence low); turning clearance omitted (no source) |
| `ramps` | Geometry | published (gradient; surface) |
| `lighting` | Physics | published (illuminance; range 200-300-500 lux machine/tool shops factory, 100-150-200 lux warehouse/storage; shadows omitted) |
| `temperature` | Physics | omitted (no source for industrial occupancy) |
| `humidity` | Physics | omitted (no source for industrial occupancy) |
| `obstacles` | Geometry/activity | omitted (no source) |
| `human_activity` | Activity | omitted (no source) |

## Evidence inventory

| Building type | Populated (tier "published") | Omitted (no published/measured source) |
| --- | --- | --- |
| factory | stairs rise/tread/width; doors width/height; corridors width; ramps gradient/surface; lighting illuminance | floor entire category; doors opening force; corridors turning clearance; lighting shadows; temperature; humidity; obstacles; human activity |
| warehouse | stairs rise/tread/width; doors width/height; corridors width; ramps gradient/surface; lighting illuminance | floor material/friction (null blocks); doors opening force; corridors turning clearance; lighting shadows; temperature minimum/normal/maximum; humidity relative humidity; obstacles dimensions/location/mobility; human activity density/movement patterns |

Every populated block carries an exact citation (section/table/clause), an evidence tier of "published", and explicit regulatory wording — **no regulatory requirement is represented as a measured building condition**.

## Indian vs international classification

All entries are **Indian building-standard** entries: Indian national codes and regulations (BIS `SP 7:2016`, Karnataka State Fire and Emergency Services Group G-1 / Group H Storage checklists). No international code value is recorded as a measured value in any entry. International context: none recorded for the industrial typology in this dataset.

SP 7:2016 is superseded by SP 7:2026 (National Building Construction Standards 2026); values recorded reflect the 2016 edition as cited. Local bye-laws and the adopted edition are authoritative and must be checked before any construction use.

## Cross-reference to K1-T06 schema

All entries validate against `K1/world_database/environments.schema.json` (K1-T06) with **no schema change**. Entries never carry robot numbers; nothing in K1 duplicates `requirements/atlas01_config.json`. `warehouse.json` is referenced by `factory.json`'s applicability for Group H storage (factory applicability states Group H storage is not applicable to Group G-1 and points to `warehouse.json`).

## Boundary statement

The dataset is a structured record of regulatory minimum requirements, and ATLAS-01 hardware specifications live in `requirements/atlas01_config.json`. Data-structure correctness is not environmental accuracy: regulatory minima prove layout-tolerance floors, not real building conditions. A simulation is not physical validation. Physical measurement of actual industrial buildings is required before K1 can claim real-world readiness (see coverage.md).

## Multi-variant limitation statements

Where sources document variants the single-`value` schema cannot represent:

- **Stairs** (factory / warehouse): NBC Part 4 Clause 4.4.2.4.3.1 documents 150 mm maximum riser and 300 mm minimum tread without nosing for other buildings incl. Industrial G-1 and Storage H; Karnataka State Fire and Emergency Services Group G-1 checklist documents 1.50 m stair width for Industrial G-1; Group H checklist documents 1.50 m for Storage H. Schema records one value per block; documented variants are carried in `notes` and `source_provenance.extracted_parameters`.
- **Corridors** (factory / warehouse): NBC Part 4 Clause 4.4.3 documents 1.5 m minimum corridor/exit access width for non-residential buildings (residential 1.0 m); recorded via secondary source (frE infralens summary / InfraLens NBC Part 4 summary) with confidence low; clause not directly verified from NBC text.
- **Lighting** (factory): NBC Part 8 Table 4 machine and tool shops item 7.3.1 documents range 200-300-500 lux; middle value 300 lux recommended service illuminance; machine-shop fine work 500-1000 lux (item 7.3.3) documented as variant. Schema records the 300 lux middle value.
- **Lighting** (warehouse): NBC Part 8 Table 4 warehouse/storage item documents range 100-150-200 lux; middle value 150 lux recommended service illuminance. Schema records the 150 lux middle value; exact sub-item number not directly verified.
- **Ramps**: Table 10 documents 1:12 for 150-300 mm level differences; full gradient table not recorded (schema records 1:12 representative of small level differences).
- **Floor** (warehouse): floor material and friction recorded as null blocks — NBC SP 7:2016 records no floor material/friction value for Group H storage; no schema block alternative available.
- **SP 7 edition**: SP 7:2016 withdrawn 2026 in favor of SP 7:2026 — values recorded reflect the 2016 edition as cited; check local adoption before any construction use.
