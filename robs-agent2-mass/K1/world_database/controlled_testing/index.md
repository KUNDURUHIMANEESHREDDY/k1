# K1 Controlled testing environment dataset

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ dbd58d7`)
- Scope: K1-T07 — credible controlled testing environment dataset for ATLAS-01: standard test atmosphere (IS 196:2024) and vibration test lab (Test Fc), labelled as test-atmosphere/test-method reference values.
- Neighbor: `K1/world_database/environments.schema.json` (K1-T06, fixed; **not modified**).

## What this dataset carries

Two environment entries, one per controlled-testing type, each validated against the K1-T06 schema without invented dimensions or hardware specifications:

| Entry | id | Scope |
| --- | --- | --- |
| `environmental_test_chamber.json` | `ENV-CT-ETC-001` | Standard test atmosphere for instrument/material testing (IS 196:2024) |
| `vibration_test_lab.json` | `ENV-CT-VTL-001` | Vibration test laboratory (Test Fc sinusoidal vibration method) |

Each entry carries the schema-required fields: `schema_version` ("1.0.0"), `environment_id` (`^ENV-CT-`), `family` ("controlled_testing"), `building_type` ("environmental_test_chamber" / "vibration_test_lab"), `location`, `properties` (populated categories only), `source_provenance` (all nine keys present), and `notes`.

## Three-concept separation (geometry / physics / activity)

- **Environmental physics** — temperature (minimum/normal/maximum), humidity (relative humidity), air pressure (reference values only): IS 196:2024 standard test atmosphere and permissible test measurement range; recorded as published reference values, never measured conditions.
- **Building geometry** — stairs, doors, corridors, ramps: **omitted** (not applicable to controlled test chambers/labs; no schema block populated).
- **Operational activity** — human activity and mobility obstacles: **omitted** (not applicable to controlled test chambers/labs; no schema block populated).

### Category-to-concept mapping

| Category | Concept | Status |
| --- | --- | --- |
| `temperature` | Physics | published reference values only (environmental_test_chamber: 15/27/35 °C; vibration_test_lab: all null blocks — Test Fc specifies no temperature) |
| `humidity` | Physics | published reference values only (environmental_test_chamber: 65 % RH; vibration_test_lab: null block — Test Fc specifies no humidity) |
| `floor` | Physics | omitted (not applicable; no schema block) |
| `stairs` | Geometry | omitted (not applicable) |
| `doors` | Geometry | omitted (not applicable) |
| `corridors` | Geometry | omitted (not applicable) |
| `ramps` | Geometry | omitted (not applicable) |
| `lighting` | Physics | omitted (not applicable) |
| `obstacles` | Geometry/activity | omitted (not applicable) |
| `human_activity` | Activity | omitted (not applicable) |

## Evidence inventory

| Building type | Populated (tier "published") | Omitted (no published/measured source) |
| --- | --- | --- |
| environmental_test_chamber | temperature minimum/normal/maximum (15/27/35 °C); humidity relative_humidity (65 % RH) | air pressure (1013 mbar standard; 860-1060 mbar range — no schema block, documented in source_provenance and notes only); humidity range 45-75 % (no second humidity block, documented in source_provenance and notes only); floor; stairs; doors; corridors; ramps; lighting; obstacles; human_activity |
| vibration_test_lab | none (Test Fc is a test method, not measured environmental conditions; all measurement blocks null) | temperature minimum/normal/maximum; humidity relative_humidity; air pressure; floor; stairs; doors; corridors; ramps; lighting; obstacles; human_activity |

Every populated block carries an exact citation (section/clause), an evidence tier of "published", and explicit standard wording — **no reference condition is represented as a measured outdoor or building condition**.

## Indian vs international classification

`environmental_test_chamber.json` is an **Indian national standard** entry: BIS `IS 196:2024` Atmospheric Conditions for Testing. `vibration_test_lab.json` references an **international standard adopted by BIS**: IEC `<PII type="CASE_ID" id="114"/>`-6:2007 Test Fc (sinusoidal vibration), BIS adoption IS (Part 2/Sec 6):2007 (reviewed 2025). No international code value is recorded as a measured value in any entry; Test Fc severities are product-specification dependent and no universal numeric values exist to record.

## Cross-reference to K1-T06 schema

All entries validate against `K1/world_database/environments.schema.json` (K1-T06) with **no schema change**. Entries never carry robot numbers; nothing in K1 duplicates `requirements/atlas01_config.json`. Air pressure and the humidity range 45-75 % have no schema block and are documented in `source_provenance` and `notes` only.

## Boundary statement

The dataset records published test-atmosphere and test-method reference conditions for instrument and material testing, and ATLAS-01 hardware specifications live in `requirements/atlas01_config.json`. These are instrument-test reference conditions, not measured outdoor or building conditions; Test Fc is a test method, not a record of measured temperature, humidity, or vibration levels. A simulation is not physical validation. Physical measurement of actual test environments is required before K1 can claim real-world readiness (see coverage.md).

## Multi-variant limitation statements

- **Temperature range** (environmental_test_chamber): IS 196:2024 Clause 3.1 documents permissible test measurement range 15 to 35 °C; schema records minimum 15 °C, normal 27 °C, maximum 35 °C as three separate blocks.
- **Humidity range** (environmental_test_chamber): IS 196:2024 Clause 3.1 documents permissible range 45 to 75 % RH; the schema humidity block has only `relative_humidity`, so the range is documented in `source_provenance.extracted_parameters` and `notes` only, not as a second humidity block.
- **Air pressure** (environmental_test_chamber): IS 196:2024 documents standard 1013 mbar and range 860 to 1060 mbar; no schema block exists for air pressure — documented in `source_provenance` and `notes` only.
- **Test Fc parameters** (vibration_test_lab): IEC `<PII type="CASE_ID" id="114"/>`-6 Test Fc specifies parameter categories (frequency range, vibration amplitude, sweep rate, number of sweep cycles, test duration, test axes, operating/non-operating condition, specimen mounting, functional monitoring, acceptance criteria) but no universal numeric values — severity is set by the applicable product specification. All measurement blocks are null; parameter categories documented in `source_provenance.extracted_parameters` without numeric values.
- **IS 196 edition**: values verified from IS 196 text (1966 edition, basis of the IS 196:2024 revision) and the BIS standard page; IS 196:2024 full text not read directly (paywalled BIS standard).
