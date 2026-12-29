# K1 Controlled testing environment - coverage report

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ dbd58d7`)
- Scope: K1-T07 - coverage integrity report for the controlled testing environment entries (environmental_test_chamber, vibration_test_lab).

## Available evidence (per building type)

### environmental_test_chamber (ENV-CT-ETC-001)

All blocks tier "published", all values published standard reference conditions (IS 196:2024), not measured outdoor or building conditions:

- temperature minimum: 15 °C (lower bound of permissible test measurement range) - IS 196:2024 Clause 3.1.
- temperature normal: 27 °C (standard test atmosphere temperature) - IS 196:2024 Clause 3.
- temperature maximum: 35 °C (upper bound of permissible test measurement range) - IS 196:2024 Clause 3.1.
- humidity relative humidity: 65 % RH (standard test atmosphere relative humidity) - IS 196:2024 Clause 3.
- air pressure: no schema block; standard 1013 mbar and range 860-1060 mbar documented in source_provenance and notes only.
- humidity range 45-75 % RH: no second humidity block; documented in source_provenance and notes only.

### vibration_test_lab (ENV-CT-VTL-001)

- temperature minimum/normal/maximum: null blocks (Test Fc specifies no temperature).
- humidity relative humidity: null block (Test Fc specifies no humidity).
- All other categories (floor, stairs, doors, corridors, ramps, lighting, obstacles, human_activity): not present (not applicable to controlled test chambers/labs).

## Missing measurements

The environmental_test_chamber entry records air pressure and the humidity range 45-75 % RH outside schema blocks (documented in source_provenance and notes only). The vibration_test_lab entry renders temperature minimum/normal/maximum and humidity relative_humidity as null blocks and carries no other categories. Test Fc is a test method: no temperature, humidity, or vibration severity values are specified by the method itself and none are recorded. No published or measured controlled-testing source beyond IS 196:2024 Clause 3 supports these entries.

## Source limitations

- **Paywalled standards**: IS 196:2024 full text sits behind the BIS licence; values here are verified from the IS 196 text (1966 edition, basis of revision) and the BIS IS 196:2024 standard page; full IS 196:2024 text not read directly.
- **Test Fc parameter universality**: IEC `<PII type="CASE_ID" id="114"/>`-6 Test Fc (Edition 7.0; BIS adoption IS (Part 2/Sec 6):2007, reviewed 2025) parameter categories verified from ITC India and Intertek summaries; specific numeric Test Fc parameters (frequency range, amplitude, duration, axes) NOT verified from sources accessed — the method states severity is set by the applicable product specification, so no universal values exist to record.
- **No schema block**: air pressure and humidity range 45-75 % RH have no schema block in environments.schema.json; recorded in source_provenance and notes only.
- **Reference conditions only**: standard test atmosphere values (27 °C / 65 % RH / 1013 mbar) and permissible ranges are test-atmosphere reference values, not measured outdoor or building conditions.

## Simulation suitability

- **Can seed simulation environment design (framework/methodology sources only)**: IS 196:2024 standard test atmosphere (27 °C / 65 % RH / 1013 mbar) and permissible test measurement range (15-35 °C / 45-75 % RH / 860-1060 mbar) define reference conditions a simulation of instrument testing can be designed against.
- **A simulation is not physical validation**: the entries carry published reference conditions, not measured conditions of an actual test chamber or lab.
- **Omitted categories carry no simulated values**: all geometry and activity categories are not applicable to controlled test chambers/labs; vibration_test_lab carries no measured temperature/humidity/vibration values — no fabricated values enter the entries.
- **Test Fc is a method, not conditions**: vibration test lab suitability is limited to documenting the Test Fc method reference; no simulated vibration severity can be derived from the entry.

## Physical measurement requirements

Before K1 can claim real-world readiness for the controlled testing dataset, the following must be measured or validated:

- **Actual test chambers**: measured temperature, humidity, and air pressure conditions in physical environmental test chambers using IS 196:2024 as the reference baseline.
- **Actual vibration test labs**: measured vibration severities per applicable product specification (Test Fc severities are product-specification dependent; no universal values exist).
- **Post-construction verification**: every simulation result that consumes these entries carries its own physical-validation evidence separately; a simulation is not physical validation.

## Single-source-of-truth note

No robot numbers appear in this dataset. All ATLAS-01 robot numbers live in `requirements/atlas01_config.json` and remain read-only. This dataset documents controlled-testing reference conditions only - never ATLAS-01 hardware specifications.
