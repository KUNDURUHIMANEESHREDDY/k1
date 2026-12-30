# K1 Residential environment - coverage report

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ dbd58d7`)
- Scope: K1-T07 - coverage integrity report for the residential environment entries (apartment, house, multi_storey).

## Available evidence (per building type)

### apartment (ENV-RES-APT-001)

All blocks tier "published", all regulatory/minimum-requirement values with exact citations:

- floor material: "clay tile (carborundum finish)" - MoHUA Harmonised Guidelines 2021, Appendix 2 (slip resistance materials, row 1: very good dry / very good wet).
- stairs rise: 0.15 m (maximum) - SP 7:2016 12.18.1.3 / SP 73:2023 general requirements (one/two-family dwellings may use 190 mm).
- stairs tread: 0.30 m (minimum) - SP 7:2016 12.18.1.2 / SP 73:2023 (one/two-family dwellings 250 mm).
- stairs width: 1.25 m (minimum clear) - SP 73:2023 Table 38 (apartment houses up to 15 m height) / SP 7:2016 12.18.1.1(b) Residential A-1/A-3/A-4.
- doors width: 0.90 m (minimum clear opening / accessible entrance door) - SP 7:2016 Part 3 B-5.1 / B-5.3.2.1.
- doors height: 2.00 m (exit door minimum) - SP 7:2016 Part 4 4.4.2.4.1(b) / SP 73:2023.
- corridors width: 1.50 m (minimum unobstructed) - SP 7:2016 Part 3 B-5.2.2 / Karnataka SP 73:2023 (preference 1.80 m; 2.10 m rooms-both-sides variant documented).
- corridors turning clearance: 1.50 m (turning circle diameter at direction changes) - SP 7:2016 Part 3 B-5.2.2 / MoHUA Harmonised Guidelines 2021 sec 4.4 fig 4.4.
- ramps gradient: "1:12" (maximum for 150-300 mm level difference) - SP 7:2016 Part 3 Table 10 (B-6.2.2).
- ramps surface: non-glare, smooth, level, even, slip-resistant - SP 7:2016 Part 3 B-6.2.4.
- lighting illuminance: 100 lux (minimum corridor/manoeuvring zone) - SP 7:2016 Part 3 B-5.2.8.

### house (ENV-RES-HSE-001)

- stairs rise: 0.19 m (maximum) - SP 73:2023 / SP 7:2016 12.18.1.3 / IS 1634:1992 5.3.2.
- stairs tread: 0.25 m (minimum) - SP 73:2023 / SP 7:2016 12.18.1.2 / IS 1634:1992 5.3.1 (wood treads >= 270 mm documented as variant).
- stairs width: 1.00 m (minimum clear) - SP 73:2023 Table 38 (one/two-family dwellings) / SP 7:2016 12.18.1.1(a) / IS 1634:1992 5.5.

### multi_storey (ENV-RES-MST-001)

All blocks tier "published":

- floor material: "clay tile (carborundum finish)" - MoHUA Harmonised Guidelines 2021, Appendix 2 (same citation as apartment).
- stairs rise: 0.15 m (maximum) - SP 7:2016 12.18.1.3 / SP 73:2023.
- stairs tread: 0.30 m (minimum) - SP 7:2016 12.18.1.2 / SP 73:2023.
- stairs width: 1.50 m (minimum clear, high-rise residential) - SP 73:2023 Table 38 (high-rise) / SP 7:2016 12.18.1.1(c) (residential hotel A-5/A-6 1.50 m).
- doors width: 1.00 m (minimum exit door width) - SP 7:2016 Part 4 4.4.2.4.1(b) / SP 73:2023.
- doors height: 2.00 m (exit door minimum) - SP 7:2016 Part 4 4.4.2.4.1(b) / SP 73:2023.
- corridors width: 1.50 m (minimum unobstructed) - SP 7:2016 Part 3 B-5.2.2 / Karnataka SP 73:2023 (2.10 m rooms-both-sides variant documented).
- corridors turning clearance: 1.50 m - SP 7:2016 Part 3 B-5.2.2 / MoHUA 2021 sec 4.4 fig 4.4.
- ramps gradient: "1:12" - SP 7:2016 Part 3 Table 10 (B-6.2.2).
- ramps surface: non-glare, smooth, level, even, slip-resistant - SP 7:2016 Part 3 B-6.2.4.
- lighting illuminance: 100 lux - SP 7:2016 Part 3 B-5.2.8 (stairs >= 150 lux B-6.3.4 documented as variant).

## Missing measurements

The apartment and multi_storey entries render floor friction, floor roughness, doors opening force and lighting shadows as null blocks, and omit the temperature, humidity, obstacles and human activity categories. The house entry renders doors width as a null block and omits every other category beyond stairs: floor (no published source for private dwellings - the NBC/RPwD accessibility annexes cover public and group housing, not private dwellings), corridors, ramps, lighting, temperature, humidity, obstacles and human activity. No published or measured residential source in the K1-T07 corpus supports these categories.

## Source limitations

- **Paywalled standards**: SP 7:2016 full texts sit behind the BIS licence; values here are transcribed from public catalogue abstracts, the Internet Archive full-text scan, and public-content reproductions. Clause/section numbers are recorded as cited.
- **Supersession**: SP 7:2016 is superseded by SP 7:2026 (National Building Construction Standards 2026); values above reflect the 2016 edition as cited. Local bye-laws and the adopted edition are authoritative and must be checked before any construction use.
- **Unverifiable dates**: publication/version dates for some source editions sit beyond machine verification; the entries reflect edition years, not verified publication instants.
- **Indian-specific availability**: the verified public corpus documents no residential friction coefficient. Residential human activity density, obstacle location profiles and physical building dimensions sit in the same gap.
- **Multi-variant limitations**: see index.md (stair width variants, corridor width variants, floor material variants, lighting variants, ramp gradient table). The schema's single-`value` blocks cannot carry these variants; they remain documented in the entries' `notes` and `extracted_parameters`.
- **International references**: international codes (IBC 2024: stairway min 44 in / 1118 mm; accessible egress stairway 48 in / 1219 mm; corridors within dwelling units min 36 in / 914 mm; 2010 ADA Standards: walking-surface min 36 in / 915 mm) were reviewed for classification completeness. They apply to international residential typologies, not Indian buildings; no international value is recorded as a measured value in any entry.
- **IS 196:2024** (atmospheric test conditions: 27 C / 65 % RH / 1013 mbar standard test atmosphere; range 15-35 C, 45-75 % RH) carries an instrument test atmosphere, a span outside residential occupancy conditions; the entries exclude it from temperature and humidity blocks.
- **ASHRAE 55-2023** carries the comfort-zone framework (zones as a function of clo/met/radiation); the entries cite it for scope only.

## Simulation suitability

- **Can seed simulation environment design (framework/methodology sources only)**: stair regulatory minimum widths, tread/rise limits, door/corridor/ramp minimums, illuminance minimums - these define layout-tolerance floors a simulation can be designed against.
- **A simulation is not physical validation**: the entries carry regulatory minima. Stair, corridor, door, ramp and illumination values record the code floor, not a measured or published condition of an existing building.
- **Omitted categories carry no simulated values**: temperature, humidity, floor material friction/roughness, doors opening force, lighting shadows, obstacles and human activity - no fabricated values enter the entries.

## Physical measurement requirements

Before K1 can claim real-world readiness for the residential dataset, the following must be measured or validated:

- **Existing residential buildings**: measured stair width, tread, riser, clear headroom, door width/height, corridor width, ramp gradient and surface condition, illuminance at task planes - on hardware (actual buildings) or via validated experiments.
- **Material data**: slip-resistance coefficient measurement for actual floor materials (qualitative ratings are published; numeric coefficients are absent).
- **Occupancy conditions**: temperature and humidity ranges in use (published test atmospheres and comfort frameworks are not occupancy measurements).
- **Human activity profiles**: occupant density and movement patterns in real buildings.
- **Obstacle and mobility profiles**: actual obstacle dimensions and locations.
- **Post-construction verification**: every simulation result that consumes these entries carries its own physical-validation evidence separately; a simulation is not physical validation.

## Single-source-of-truth note

No robot numbers appear in this dataset. All ATLAS-01 robot numbers live in `requirements/atlas01_config.json` and remain read-only. This dataset documents residential environment facts (dimensions, materials, illumination, conditions) only - never ATLAS-01 hardware specifications.
