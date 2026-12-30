# ATLAS-01 Manufacturing Documentation Index

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main` (working tree; `agent-2-mass-budget` workstream)
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` — digital engineering model, not physically validated
**Layer status:** ADDITIVE documentation index only — v0.1-alpha had no manufacturing drawings (PRODUCT_REQUIREMENTS.md §4 non-goal); this index is the authorized scope expansion for future drawing sheets

---

## 1. Purpose

Per the Agent 2 plan (Task 6): index manufacturing drawings (PDF/DXF) and document the manufacturing data package. Drawings are new additive surface under the previously empty `mechanical/drawings/`. No tolerancing, fastener specs, or physical tooling are in scope here — this is an index and conventions document, not a set of released drawings.

---

## 2. Scope boundary (what is and isn't included)

**In scope:**
- Index of drawing sheets (PDF/DXF targets) keyed to the BOM (`docs/mechanical/bom.csv`, `docs/mechanical/bom.json`) and the Task 1–5 mechanical artefacts.
- Manufacturing data package contents and conventions (units, frame, material class, revision policy).
- Mapping from each drawing sheet to its source artefact (joint_interface_spec.md, mass_budget.md, actuator_mounting.md, atlas01_mechanical.FCMacro/FCStd/STEP).

**Out of scope (per plan):**
- Tolerancing and fastener specifications beyond index scope.
- Physical tooling, fixtures, or machining instructions.
- Claiming any drawing is manufacturing-ready (verified tolerances/fasteners do not yet exist).
- Modification of `requirements/atlas01_config.json`, URDF, MJCF, CAD spec, tests, or evidence.

---

## 3. Conventions

| Convention | Value | Source |
|---|---|---|
| Units | SI — metres (m), kilograms (kg), newtons (N), N*m | DD-02 |
| Frame | Right-handed, +X forward, +Y robot-left, +Z up, ground plane at z = 0 | DD-02 |
| Drawing formats | PDF (release sheet) + DXF (2D interchange) | User decision #6 |
| CAD native | FreeCAD 26.3 FCStd / STEP | Task 3 |
| Mass classification | PROVISIONAL_ESTIMATE (config link masses) | mass_budget.md |
| Drawing status | TARGET — not yet authored; requires drafting tooling | this document |
| Revision policy | First issue = `0.1` matching ATLAS-01 v0.1-alpha | this document |

---

## 4. Drawing sheet index (targets)

The sheets below are **targets to be authored where drafting tooling exists**. None are present in the repository yet; `mechanical/drawings/` contains only `.gitkeep` as a placeholder. Each sheet is keyed to its source artefact.

| Sheet (target) | Format | Source artefact | Content | Status |
|---|---|---|---|---|
| `drawings/ATLAS01_GA_001.pdf/.dxf` | PDF + DXF | joint_interface_spec.md, atlas01_cad_spec.json | General arrangement: 26-link zero-pose layout, link names, frame convention, 1.70 m height | TARGET |
| `drawings/ATLAS01_JOINT_001.pdf/.dxf` | PDF + DXF | joint_interface_spec.md | Joint register sheet: 25 actuated joints + floating root, origins, axes, limits, effort, velocity | TARGET |
| `drawings/ATLAS01_LINK_001.pdf/.dxf` | PDF + DXF | mass_budget.md, bom.csv | Link mass table: 26 links, mass per link, regional subtotals, 47.30 kg total | TARGET |
| `drawings/ATLAS01_ACTUATOR_001.pdf/.dxf` | PDF + DXF | actuator_mounting.md | Actuator mounting concepts per joint group, service access notes | TARGET |
| `drawings/ATLAS01_BOM_001.pdf/.dxf` | PDF + DXF | bom.csv, bom.json | Preliminary BOM: BOM-001…BOM-026, specifications, classifications | TARGET |
| `drawings/ATLAS01_MECH_001.pdf/.dxf` | PDF + DXF | atlas01_mechanical.FCMacro, FCStd, STEP | Mechanical interface layer: bearing/shaft/mount per joint (75 features) | TARGET |

**Drawing count:** 6 sheets planned, 0 authored. `mechanical/drawings/.gitkeep` remains as the directory placeholder.

---

## 5. Manufacturing data package

The package referenced by the drawing index above:

| Item | File | Role |
|---|---|---|
| Robot config | `requirements/atlas01_config.json` | Single source of truth for all robot numbers (DD-01) |
| URDF | `robot-description/urdf/atlas01.urdf` | Generated kinematic model, 25 actuated joints + floating root |
| MJCF | `simulation/mujoco/atlas01.xml` | Generated MuJoCo model, 25 torque motors |
| CAD spec | `mechanical/cad/atlas01_cad_spec.json` | Generated primitive layout, one solid per link |
| CAD assembly | `mechanical/cad/atlas01_assembly.FCStd` / `.step` | Verified base assembly (26 solids), FreeCAD 26.3 |
| Mechanical interface layer | `mechanical/cad/atlas01_mechanical.FCStd` / `.step` | Task 3 additive interface features (75 features) |
| Joint interface spec | `docs/mechanical/joint_interface_spec.md` | Task 1 joint/register reference |
| Mass budget | `docs/mechanical/mass_budget.md` + `.csv` | Task 2 mass and CoG reconciliation |
| Material-density estimates | `docs/mechanical/mass_material_density_estimates.md` | Task 2b separate estimate layer |
| Actuator mounting | `docs/mechanical/actuator_mounting.md` | Task 4 mounting concepts per joint |
| Preliminary BOM | `docs/mechanical/bom.csv` + `bom.json` | Task 5 BOM identifiers and specifications |

---

## 6. What is NOT claimed

- No drawing is manufacturing-ready: no tolerances, no fastener specs, no mating features verified (DD-14 / PRODUCT_REQUIREMENTS.md §4 non-goals preserved).
- No physical tooling or machining data.
- No supplier selection, prices, or procurement.
- No physical validation (a simulation is not physical validation).

---

## 7. Completion gates

| # | Gate | Result |
|---|---|---|
| 1 | Drawing index lists every planned sheet with source artefact | PASS — 6 sheets in §4 |
| 2 | Each sheet maps to an existing source artefact | PASS — all sources exist (Tasks 1–5 outputs) |
| 3 | Formats are PDF + DXF per user decision #6 | PASS |
| 4 | Units/frame conventions stated (DD-02) | PASS |
| 5 | No claim of manufacturing readiness | PASS — §6 |
| 6 | No canonical file modified | PASS — new additive files only |
| 7 | `mechanical/drawings/` placeholder preserved (`.gitkeep`) | PASS — untouched |

---

## 8. Changed files

| File | Action | Reason |
|---|---|---|
| `docs/mechanical/manufacturing.md` | CREATE | Manufacturing documentation index (this task's primary deliverable) |
| `mechanical/drawings/INDEX.md` | CREATE | Drawing-sheet index placeholder (this task's secondary deliverable) |

No canonical files were modified. `mechanical/drawings/.gitkeep` is untouched. Downstream consumer: Task 7 (interference report) and Task 8 (acceptance gate: drawing index complete).

---

*This is a digital engineering documentation index only. A simulation is not physical validation. No physical measurement, hardware test, tooling, or manufacturing-readiness claim is made.*
