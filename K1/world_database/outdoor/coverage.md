# K1 Outdoor environment - coverage report

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ f009781`)
- Scope: K1-T05 - coverage integrity report for the outdoor environment entries (sidewalk_footpath, public_park).

## Available evidence (per building type)

### sidewalk_footpath (ENV-OTD-SDW-001)

All blocks tier "published", all regulatory/minimum-requirement values with exact citations:

- floor material: "cement concrete / paver block" - MoHUA Harmonised Guidelines 2021 pedestrian facilities (stable, firm, level, slip-resistant surfacing); IRC:103-2012 Guidelines for Pedestrian Facilities.
- ramps gradient: "1:12" (maximum for 150-300 mm level difference) - NBC (SP 7:2016) Vol. 1 Part 3, Table 10 (B-6.2.2).
- ramps surface: non-glare, smooth, level, even, slip-resistant - NBC (SP 7:2016) Vol. 1 Part 3, B-6.2.4.

### public_park (ENV-OTD-PRK-001)

- floor material: "cement concrete / paver block / compacted earth" - MoHUA Harmonised Guidelines 2021 pedestrian facilities and public open spaces (stable, firm, level, slip-resistant surfacing).
- ramps gradient: "1:12" (maximum for 150-300 mm level difference) - NBC (SP 7:2016) Vol. 1 Part 3, Table 10 (B-6.2.2).
- ramps surface: non-glare, smooth, level, even, slip-resistant - NBC (SP 7:2016) Vol. 1 Part 3, B-6.2.4.

## Missing measurements

The sidewalk_footpath entry renders floor friction, floor roughness, lighting illuminance/shadows, obstacles dimensions/location/mobility, human activity density/movement_patterns, temperature minimum/normal/maximum, and humidity relative humidity as null blocks, and omits the stairs, doors, and corridors categories entirely. The public_park entry renders the same categories as null blocks or omits them. No published or measured outdoor source in the K1-T05 corpus supports these categories.

## Source limitations

- **Paywalled standards**: SP 7:2016 full texts sit behind the BIS licence; values here are transcribed from public catalogue abstracts and public-content reproductions. Clause/section numbers are recorded as cited.
- **IRC:103-2012 not directly accessible**: the IRC:103-2012 Guidelines for Pedestrian Facilities full text was not directly accessible in this session; parameter categories (footpath width, surfacing, obstructions) are known from public summaries only, not verified from the primary text.
- **Supersession**: SP 7:2016 is superseded by SP 7:2026 (National Building Construction Standards 2026); values above reflect the 2016 edition as cited. Local bye-laws and the adopted edition are authoritative and must be checked before any construction use.
- **Unverifiable dates**: publication/version dates for some source editions sit beyond machine verification; the entries reflect edition years, not verified publication instants.
- **Indian-specific availability**: the verified public corpus documents no outdoor friction coefficient, roughness value, illuminance value, obstacle dimension, or human-activity parameter.
- **Multi-variant limitations**: see index.md (floor material variants, ramp gradient table). The schema's single-`value` blocks cannot carry these variants; they remain documented in the entries' `notes` and `extracted_parameters`.

## Simulation suitability

- **Can seed simulation environment design (framework/methodology sources only)**: ramp regulatory minimum gradients and surfaces, footpath surfacing requirements - these define layout-tolerance floors a simulation can be designed against.
- **A simulation is not physical validation**: the entries carry regulatory minima. Ramp gradient and surface values record the code floor, not a measured or published condition of an existing outdoor environment.
- **Omitted categories carry no simulated values**: floor friction/roughness, lighting illuminance/shadows, obstacles and human activity, temperature and humidity - no fabricated values enter the entries.

## Physical measurement requirements

Before K1 can claim real-world readiness for the outdoor dataset, the following must be measured or validated:

- **Existing outdoor environments**: measured footpath width, surface condition, ramp gradient and surface condition, illuminance at task planes - on hardware (actual outdoor environments) or via validated experiments.
- **Material data**: slip-resistance coefficient measurement for actual outdoor floor materials (qualitative ratings are published; numeric coefficients are absent).
- **Occupancy conditions**: temperature and humidity ranges in outdoor conditions.
- **Human activity profiles**: occupant density and movement patterns in public outdoor spaces.
- **Obstacle and mobility profiles**: actual obstacle dimensions and locations in footpaths and parks.
- **Post-construction verification**: every simulation result that consumes these entries carries its own physical-validation evidence separately; a simulation is not physical validation.

## Single-source-of-truth note

No robot numbers appear in this dataset. All ATLAS-01 robot numbers live in `requirements/atlas01_config.json` and remain read-only. This dataset documents outdoor environment facts (dimensions, materials, illumination, conditions) only - never ATLAS-01 hardware specifications.
