# ATLAS-01 Manufacturing Drawings — Index Placeholder

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main` (working tree; `agent-2-mass-budget` workstream)
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` — digital engineering model, not physically validated

## Purpose

Placeholder index for manufacturing drawing sheets (PDF + DXF, user decision #6) under `mechanical/drawings/`. v0.1-alpha deliberately had no drawings (PRODUCT_REQUIREMENTS.md §4 non-goal). This directory is the authorized scope expansion for future drawing sheets. Sheets are **targets only** — none are authored yet.

## Planned drawing sheets (targets, not present)

| Sheet (target filename) | Format | Source artefact | Content | Status |
|---|---|---|---|---|
| `ATLAS01_GA_001.pdf` / `.dxf` | PDF + DXF | `docs/mechanical/joint_interface_spec.md`, `mechanical/cad/atlas01_cad_spec.json` | General arrangement: 26-link zero-pose layout, frame convention, 1.70 m height | TARGET |
| `ATLAS01_JOINT_001.pdf` / `.dxf` | PDF + DXF | `docs/mechanical/joint_interface_spec.md` | Joint register: 25 actuated joints + floating root, origins, axes, limits, effort, velocity | TARGET |
| `ATLAS01_LINK_001.pdf` / `.dxf` | PDF + DXF | `docs/mechanical/mass_budget.md`, `docs/mechanical/bom.csv` | Link mass table: 26 links, regional subtotals, 47.30 kg total | TARGET |
| `ATLAS01_ACTUATOR_001.pdf` / `.dxf` | PDF + DXF | `docs/mechanical/actuator_mounting.md` | Actuator mounting concepts per joint group, service access notes | TARGET |
| `ATLAS01_BOM_001.pdf` / `.dxf` | PDF + DXF | `docs/mechanical/bom.csv`, `docs/mechanical/bom.json` | Preliminary BOM: BOM-001…BOM-026, specifications, classifications | TARGET |
| `ATLAS01_MECH_001.pdf` / `.dxf` | PDF + DXF | `mechanical/cad/atlas01_mechanical.FCMacro`, `.FCStd`, `.step` | Mechanical interface layer: bearing/shaft/mount per joint (75 features) | TARGET |

## Conventions

- Units: SI (m, kg, N, N*m) — DD-02
- Frame: right-handed, +X forward, +Y robot-left, +Z up, ground plane at z = 0 — DD-02
- First issue revision: `0.1` (matching ATLAS-01 v0.1-alpha)

## What is NOT present

No tolerances, fastener specs, mating features, physical tooling, or manufacturing-ready drawings. Claiming manufacturing readiness is out of scope for this index.

## Related

- `docs/mechanical/manufacturing.md` — full manufacturing documentation index and data package
- `docs/mechanical/bom.csv`, `bom.json` — Task 5 preliminary BOM (sheets reference these)
