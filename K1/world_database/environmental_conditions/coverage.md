# K1 environmental_conditions environment - coverage report

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t08` (based on `main`)
- Scope: K1-T07 - coverage integrity report for the environmental_conditions environment entries (bengaluru, tirupati).

## Available evidence (per city)

### Bengaluru (ENV-EC-BLR-001)

All blocks tier "published", all values from IMD Climatological Tables 1991-2020 (WMO 30-year normals):

- temperature minimum: 19.4 deg C (mean daily minimum temperature) - IMD Climatological Tables 1991-2020, station 43295, period 1991-2020.
- temperature normal: 24.6 deg C (annual mean temperature) - IMD Climatological Tables 1991-2020, station 43295, period 1991-2020.
- temperature maximum: 29.8 deg C (mean daily maximum temperature) - IMD Climatological Tables 1991-2020, station 43295, period 1991-2020.
- humidity relative_humidity: 66 percent (annual mean relative humidity) - IMD Climatological Tables 1991-2020, station 43295, period 1991-2020.

### Tirupati (ENV-EC-TPT-001)

- temperature minimum: 23.9 deg C (mean daily minimum temperature) - IMD Climatological Tables 1991-2020, station 43275, period 1991-2020.
- temperature maximum: 34.8 deg C (mean daily maximum temperature) - IMD Climatological Tables 1991-2020, station 43275, period 1991-2020.
- humidity relative_humidity: 52 percent (relative humidity at 1730 IST, annual mean) - IMD Climatological Tables 1991-2020, station 43275, period 1991-2020.

## Missing measurements

### Null blocks

Tirupati temperature.normal is rendered as a null block: value null, evidence_tier null, confidence "unverified", source null, applicable "pending". No IMD-published annual mean temperature exists for Tirupati station 43275; no estimate or derived value is substituted (see coverage limitations below).

### Omitted categories

Both entries omit the floor, stairs, doors, corridors, ramps, lighting, obstacles and human_activity categories entirely. No climatological source supports these categories for ambient city environments.

## Source limitations

- **Reference period**: all values are WMO 30-year climatological normals for 1991-2020. They are long-term averages, not real-time conditions, not current weather, and not measured building conditions.
- **IMD station coverage**: Bengaluru station 43295 and Tirupati station 43275 are the verified sources. Other Indian cities are not covered in this dataset.
- **Missing annual mean temperature (Tirupati)**: IMD Climatological Tables 1991-2020 do not directly publish an annual mean temperature for Tirupati station 43275. The field is left as a null block; no derivation or estimate is provided.
- **Humidity observation time**: Bengaluru reports annual mean relative humidity; Tirupati reports relative humidity at 1730 IST annual mean. These are different observation protocols and cannot be directly compared.
- **Paywalled or restricted sources**: some IMD climatological tables may sit behind access restrictions; values here are transcribed from publicly available IMD publications.
- **Indian-specific availability**: the verified public corpus documents no indoor building temperature or humidity conditions for these cities; those categories are omitted.

## Simulation suitability

- **Can seed simulation environment design (framework/methodology sources only)**: city ambient climate normals define baseline outdoor conditions a simulation can be designed against.
- **A simulation is not physical validation**: the entries carry published climatological normals. These values record long-term climate averages, not measured conditions of any specific building or site.
- **Omitted categories carry no simulated values**: floor, stairs, doors, corridors, ramps, lighting, obstacles, human_activity, and (for Tirupati) temperature.normal - no fabricated values enter the entries.

## Physical measurement requirements

Before K1 can claim real-world readiness for the environmental_conditions dataset, the following must be measured or validated:

- **Existing urban ambient conditions**: measured temperature and humidity at actual building sites in Bengaluru and Tirupati - on hardware (actual measurements) or via validated experiments.
- **Indoor conditions**: temperature and humidity ranges inside buildings (published climatological normals are outdoor ambient conditions, not indoor conditions).
- **Post-construction verification**: every simulation result that consumes these entries carries its own physical-validation evidence separately; a simulation is not physical validation.

## Single-source-of-truth note

No robot numbers appear in this dataset. All ATLAS-01 robot numbers live in `requirements/atlas01_config.json` and remain read-only. This dataset documents environmental condition facts (climatological normals) only - never ATLAS-01 hardware specifications.
