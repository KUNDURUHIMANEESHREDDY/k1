# K1 environmental_conditions environment dataset

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t08` (based on `main`)
- Scope: K1-T07 — credible environmental_conditions dataset for ATLAS-01: city-specific ambient climate reference entries (Indian climatological normals, primary source family).
- Neighbor: `K1/world_database/environments.schema.json` (K1-T06, fixed; **not modified**).

## What this dataset carries

Two environment entries, one per city, each validated against the K1-T06 schema without invented dimensions or hardware specifications:

| Entry | id | Scope |
| --- | --- | --- |
| `bengaluru.json` | `ENV-EC-BLR-001` | Bengaluru, Karnataka — IMD station 43295, climatological normals 1991-2020 |
| `tirupati.json` | `ENV-EC-TPT-001` | Tirupati, Andhra Pradesh — IMD station 43275, climatological normals 1991-2020 |

Each entry carries the schema-required fields: `schema_version` ("1.0.0"), `environment_id` (`^ENV-EC-`), `family` ("environmental_conditions"), `building_type` ("bengaluru" / "tirupati"), `location`, `properties` (populated categories only: temperature and humidity), `source_provenance` (all nine keys present), and `notes`.

## Climate normals vs measured conditions

- **Climate normals** — 30-year averages (WMO reference period 1991-2020) from IMD Climatological Tables. Evidence tier "published", never "measured". These are long-term climate averages, not real-time conditions and not indoor building conditions.
- **Measured building conditions** — not applicable; no on-site measurements exist in this dataset.
- **Current weather** — not applicable; this dataset records climatological normals only.

## Category coverage

| Category | Sub-property | Status |
| --- | --- | --- |
| `temperature` | minimum | published (Bengaluru 19.4 deg C; Tirupati 23.9 deg C) |
| `temperature` | normal | published (Bengaluru 24.6 deg C); null block (Tirupati - not directly published by IMD for station 43275) |
| `temperature` | maximum | published (Bengaluru 29.8 deg C; Tirupati 34.8 deg C) |
| `humidity` | relative_humidity | published (Bengaluru 66 percent annual mean; Tirupati 52 percent at 1730 IST annual mean) |
| `floor` | — | omitted (no climate source) |
| `stairs` | — | omitted (no climate source) |
| `doors` | — | omitted (no climate source) |
| `corridors` | — | omitted (no climate source) |
| `ramps` | — | omitted (no climate source) |
| `lighting` | — | omitted (no climate source) |
| `obstacles` | — | omitted (no climate source) |
| `human_activity` | — | omitted (no climate source) |

Every populated block carries an exact citation, an evidence tier of "published", and explicit wording that the value is a published climatological normal — **no climatological normal is represented as a measured building condition**.

## Evidence inventory

| City | Station | Populated (tier "published") | Null block (unknown) | Omitted (no source) |
| --- | --- | --- | --- | --- |
| Bengaluru | 43295 | temperature min/normal/max; humidity relative_humidity | none | floor, stairs, doors, corridors, ramps, lighting, obstacles, human_activity |
| Tirupati | 43275 | temperature min/max; humidity relative_humidity | temperature.normal | floor, stairs, doors, corridors, ramps, lighting, obstacles, human_activity |

## Cross-reference to K1-T06 schema

All entries validate against `K1/world_database/environments.schema.json` (K1-T06) with **no schema change**. Entries never carry robot numbers; nothing in K1 duplicates `requirements/atlas01_config.json`.

## Boundary statement

The dataset is a structured record of published climatological normals, and ATLAS-01 hardware specifications live in `requirements/atlas01_config.json`. Data-structure correctness is not environmental accuracy: published normals prove climate reference values, not real building conditions. A simulation is not physical validation. Physical measurement of actual urban ambient conditions is required before K1 can claim real-world readiness (see coverage.md).

## Multi-variant limitation statements

- **Temperature normal (Tirupati)**: IMD Climatological Tables 1991-2020 do not directly publish an annual mean temperature for Tirupati station 43275. The schema records a null block; no estimate or derived value is substituted.
- **Humidity observation time**: Bengaluru reports annual mean relative humidity; Tirupati reports relative humidity at 1730 IST annual mean. These are different observation protocols and are documented in each entry's `source_provenance.applicability` and `confidence_limitations`.
- **Reference period**: all values are WMO 30-year climatological normals for 1991-2020, not current weather.
