# K1 Industrial environment - coverage report

- Date: <PII type="DATE" id="187"/>
- Branch: `k1-t01` (based on `main @ dbd58d7`)
- Scope: K1-T07 - coverage integrity report for the industrial environment entries (factory, warehouse).

## Available evidence (per building type)

### factory (ENV-IN-FAC-001)

All blocks tier "published", all regulatory/minimum-requirement values with exact citations:

- stairs rise: 0.15 m (maximum) - NBC (SP 7:2016) Vol. 1 Part 4 Clause 4.4.2.4.3.1 (other buildings incl. Industrial G-1); per Karnataka State Fire and Emergency Services Group G-1 checklist.
- stairs tread: 0.30 m (minimum) - same clause.
- stairs width: 1.50 m (minimum clear) - NBC Part 4 Clause 4.4.2.4.3.2 (Industrial G-1); per Karnataka State Fire and Emergency Services Group G-1 checklist.
- doors width: 1.0 m (minimum exit doorway width, non-assembly) - NBC Part 4 Clause 4.4.2.4.1 doorways(b).
- doors height: 2.0 m (minimum exit door height) - same clause.
- corridors width: 1.5 m (minimum corridor/exit access width, non-residential) - NBC Part 4 Clause 4.4.3 (secondary source; confidence low).
- ramps gradient: "1:12" (maximum for 150-300 mm level difference) - NBC Part 3 Table 10 B-6.2.2.
- ramps surface: non-glare, smooth, level, even, slip-resistant - NBC Part 3 B-6.2.4.
- lighting illuminance: 300 lux (middle of 200-300-500 lux range; recommended service illuminance) - NBC Part 8 Table 4 item 7.3.1 (machine and tool shops).

### warehouse (ENV-IN-WHS-001)

- floor material: null block (NBC SP 7:2016 records no floor material value for Group H storage — no schema block alternative).
- floor friction: null block (no source).
- stairs rise: 0.15 m (maximum) - NBC Part 4 Clause 4.4.2.4.3.1 (other buildings incl. storage); per Karnataka State Fire and Emergency Services Group H Storage building checklist.
- stairs tread: 0.30 m (minimum) - same clause.
- stairs width: 1.50 m (minimum clear) - NBC Part 4 Clause 4.4.2.4.3.2 (Storage H); per Karnataka State Fire and Emergency Services Group H Storage building checklist ('1) Storage H : 1.50 m').
- doors width: 1.0 m (minimum exit doorway width, non-assembly incl. storage) - NBC Part 4 Clause 4.4.2.4.1 doorways(b).
- doors height: 2.0 m (minimum exit door height) - same clause.
- corridors width: 1.5 m (minimum corridor/exit access width, non-residential; rack aisles serving as exit access fall under this minimum) - NBC Part 4 Clause 4.4.3 (secondary source; confidence low).
- ramps gradient: "1:12" - NBC Part 3 Table 10 B-6.2.2.
- ramps surface: non-glare, smooth, level, even, slip-resistant - NBC Part 3 B-6.2.4.
- lighting illuminance: 150 lux (middle of 100-150-200 lux range; recommended service illuminance) - NBC Part 8 Table 4 warehouse/storage item (secondary lighting references; confidence low).
- temperature minimum/normal/maximum: null blocks (no NBC SP 7:2016 storage temperature value).
- humidity relative humidity: null block (no source).
- obstacles dimensions/location/mobility: null blocks (no source).
- human_activity density/movement_patterns: null blocks (no source).

## Missing measurements

The factory entry renders doors opening force, corridors turning clearance and lighting shadows as null blocks, and omits the floor, temperature, humidity, obstacles and human activity categories entirely. The warehouse entry renders floor material/friction, doors opening force, corridors turning clearance, lighting shadows, temperature minimum/normal/maximum, humidity relative humidity, obstacles dimensions/location/mobility and human activity density/movement_patterns as null blocks. No published or measured industrial source in the K1 corpus supports these categories.

## Source limitations

- **Paywalled standards**: SP 7:2016 full texts sit behind the BIS licence; values here are transcribed from public catalogue abstracts, public-content reproductions, and Karnataka State Fire and Emergency Services checklists. Clause/section numbers are recorded as cited.
- **Supersession**: SP 7:2016 is superseded by SP 7:2026 (National Building Construction Standards 2026); values above reflect the 2016 edition as cited. Local bye-laws and the adopted edition are authoritative and must be checked before any construction use.
- **Unverifiable dates**: publication/version dates for some source editions sit beyond machine verification; the entries reflect edition years, not verified publication instants.
- **Indian-specific availability**: the verified public corpus documents no industrial floor friction coefficient, no storage temperature/humidity value, no obstacle or human-activity parameter.
- **Multi-variant limitations**: see index.md (stair width variants, corridor secondary-source status, lighting range variants). The schema's single-`value` blocks cannot carry these variants; they remain documented in the entries' `notes` and `extracted_parameters`.

## Simulation suitability

- **Can seed simulation environment design (framework/methodology sources only)**: stair regulatory minimum widths, tread/rise limits, door/corridor/ramp minimums, illuminance minimums - these define layout-tolerance floors a simulation can be designed against.
- **A simulation is not physical validation**: the entries carry regulatory minima. Stair, corridor, door, ramp and illumination values record the code floor, not a measured or published condition of an existing building.
- **Omitted categories carry no simulated values**: floor material/friction, doors opening force, corridors turning clearance, lighting shadows, temperature, humidity, obstacles and human activity - no fabricated values enter the entries.

## Physical measurement requirements

Before K1 can claim real-world readiness for the industrial dataset, the following must be measured or validated:

- **Existing industrial buildings**: measured stair width, tread, riser, clear headroom, door width/height, corridor width, ramp gradient and surface condition, illuminance at task planes - on hardware (actual buildings) or via validated experiments.
- **Material data**: slip-resistance coefficient measurement for actual floor materials (qualitative ratings are published; numeric coefficients are absent).
- **Occupancy conditions**: temperature and humidity ranges in use.
- **Human activity profiles**: occupant density and movement patterns in factories and warehouses.
- **Obstacle and mobility profiles**: actual obstacle dimensions and locations.
- **Post-construction verification**: every simulation result that consumes these entries carries its own physical-validation evidence separately; a simulation is not physical validation.

## Single-source-of-truth note

No robot numbers appear in this dataset. All ATLAS-01 robot numbers live in `requirements/atlas01_config.json` and remain read-only. This dataset documents industrial environment facts (dimensions, materials, illumination, conditions) only - never ATLAS-01 hardware specifications.
