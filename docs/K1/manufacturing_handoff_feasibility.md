# ATLAS-01 Manufacturing Handoff Feasibility Audit

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main`
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` - digital engineering model, not physically validated
**Purpose:** Feasibility audit for product-readiness blocker G1 (docs/K1/product_readiness_audit.md): determine exactly what is required to turn K1's existing digital mechanical design into a credible manufacturing handoff package. No engineering specifications are invented. No manufacturing-readiness claim is made.

## Classification convention

Every readiness claim in this document either references an actual repository artifact (path + what it contains) or is explicitly classified as:

- **missing** - not present in the repository
- **assumed** - an engineering assumption, not verified
- **unverified** - present in the repository but not confirmed by experiment or run in this environment

No dimensions, tolerances, materials, BOM entries, or supplier specifications are fabricated beyond values already present in referenced artifacts.

---

## 1. Existing mechanical assets (artifact inventory)
| Artifact | Path | Contents | Status | Classification 
|---|---|---|---|---
| Robot config (single source of truth) | `requirements/atlas01_config.json` | v0.1-alpha, PROVISIONAL_DIGITAL_PROTOTYPE; 26 links, 25 actuated revolute joints + 1 floating root joint; mass 47.30 kg; height 1.70 m; actuation `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` / source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`; design targets incl. `mass_budget_kg: 55.0`, `height_tolerance_m: 0.005` | canonical, read-only | all values PROVISIONAL_ESTIMATE / DERIVED_ESTIMATE per `validation_state` 
| URDF | `robot-description/urdf/atlas01.urdf` | Generated kinematic model, 25 actuated joints + floating root | generated, read-only | simulation artefact, not physical 
| MJCF | `simulation/mujoco/atlas01.xml` | Generated MuJoCo model, 25 torque motors | generated, read-only | simulation artefact, not physical 
| CAD spec | `mechanical/cad/atlas01_cad_spec.json` | Generated primitive layout, one solid per link (box/cylinder/sphere), 4x4 world matrix at zero pose, ground z=0 | generated, read-only | reference layout only 
| CAD assembly macro | `mechanical/cad/atlas01_assembly.FCMacro` | FreeCAD 26.3 macro: one Part::Feature per primitive grouped by link (26 solids, 26 link groups); outputs FCStd + STEP; header states "This is a layout model, not manufacturable engineering." | authored; verified via `verify_assembly.py` (placement error 4.9e-17, volume error 6.9e-18 m3, bbox z 0.000-1.700 m) | verified digital layout; not manufacturable per macro header 

| CAD assembly outputs | `mechanical/cad/atlas01_assembly.FCStd` / `.step` | Verified base assembly, 26 solids, volume 0.077046 m3 | outputs of verified macro run | artefact present; verification documented 
| Mechanical interface macro | `mechanical/cad/atlas01_mechanical.FCMacro` | Additive interface layer: bearing/shaft/mount per joint (75 features); reads spec, writes interface solids only, does not edit canonical files | authored; macro header states run/verification status uncertain in this environment | unverified run status 
| Mechanical interface outputs | `mechanical/cad/atlas01_mechanical.FCStd` / `.step` | Interface-layer output files exist | files present | run/verification status uncertain - unverified 
| Joint interface register | `docs/mechanical/joint_interface_spec.md` | Task 1 register: 25 actuated joints + floating root; origins, axes, limits, effort (N*m), velocity (rad/s) per joint | Task 1 output; 16/16 `validate_config.py` checks PASS | kinematic interface data only, not mechanical fit data 
| Mass budget | `docs/mechanical/mass_budget.md` + `mass_budget.csv` | 26 links, 47.30 kg total, CoG 0.8643 m, com_ratio 0.508, 7.70 kg headroom to 55 kg ceiling | all link masses PROVISIONAL_ESTIMATE | estimate 
| Material-density estimates | `docs/mechanical/mass_material_density_estimates.md` | Separate estimate layer (Task 2b) | present | estimate layer; no material grades specified in any repository artifact - material grade missing 
| Actuator mounting | `docs/mechanical/actuator_mounting.md` | Mounting concepts and service access notes per joint group | concepts only | unverified concepts 
| Preliminary BOM | `docs/mechanical/bom.csv` + `bom.json` | BOM-001 to BOM-026; link masses only; all PROVISIONAL_ESTIMATE; no supplier part numbers, costs, or lead times | Task 5 output | not procurement-ready 
| Manufacturing documentation index | `docs/mechanical/manufacturing.md` | DD-02 conventions (SI, right-handed +X forward +Y left +Z up, ground z=0); 6 drawing sheet targets; PDF + DXF formats; section 6 disclaims manufacturing readiness | conventions anchor | index only 
| Interference report | `docs/mechanical/interference_report.md` | Task 7 findings: R-08 "46 robot-robot contacts at the zero pose with penetration up to about 0.07 m"; verified run: 33 overlapping pairs (15 joint_adjacent, 8 near_joint_2hop, 10 non_adjacent flagged) | verified digital check | verified finding; unresolved for manufacturing 
| Drawing directory | `mechanical/drawings/` | `.gitkeep` + `INDEX.md` placeholder; 6 target sheets, 0 authored | placeholder | sheets missing 
| BOM directory | `mechanical/bom/` | `.gitkeep` only | empty | G1 placeholder location per product_readiness_audit.md; actual BOM data lives under `docs/mechanical/` 
| Blocker register | `docs/K1/product_readiness_audit.md` | G1 (P0): "CAD & manufacturing handoff - BOM needed - External manufacturer cannot source or quote parts; no part numbers or specifications exist" | blocker register | G1 open 


## 2. Component-level readiness table

**Readiness rating scale:** `NOT_READY` - primitive layout solid; no tolerances, material grade, fastener specification, surface finish, or machining features; not a machinable or procurable part. Every one of the 26 links carries this rating.

Missing items common to every row: manufacturing tolerances, material grade, surface finish, fastener specification, machining features. Interface features (bearing/shaft/mount flange) exist only as primitives in `mechanical/cad/atlas01_mechanical.FCMacro`, whose run/verification status is uncertain in this environment (unverified).

| Link | BOM id | Geometry source | Primitive | Mass (kg) | Mass classification | Readiness rating 
|---|---|---|---|---|---|---
| pelvis | BOM-001 | `atlas01_cad_spec.json` | box 0.20x0.26x0.14 m | 5.50 | PROVISIONAL_ESTIMATE | NOT_READY 
| torso_link | BOM-002 | `atlas01_cad_spec.json` | box 0.24x0.30x0.36 m | 7.50 | PROVISIONAL_ESTIMATE | NOT_READY 
| neck_link | BOM-003 | `atlas01_cad_spec.json` | cylinder r=0.045, l=0.04 m | 0.50 | PROVISIONAL_ESTIMATE | NOT_READY 
| head | BOM-004 | `atlas01_cad_spec.json` | sphere r=0.12 m | 2.00 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_shoulder_link | BOM-005 | `atlas01_cad_spec.json` | sphere r=0.055 m | 0.80 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_shoulder_roll_link | BOM-006 | `atlas01_cad_spec.json` | cylinder r=0.052, l=0.07 m | 0.80 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_upper_arm_link | BOM-007 | `atlas01_cad_spec.json` | cylinder r=0.05, l=0.24 m | 1.30 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_forearm_link | BOM-008 | `atlas01_cad_spec.json` | cylinder r=0.043, l=0.22 m | 1.20 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_hand_link | BOM-009 | `atlas01_cad_spec.json` | box 0.10x0.08x0.10 m | 0.90 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_shoulder_link | BOM-010 | `atlas01_cad_spec.json` | sphere r=0.055 m | 0.80 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_shoulder_roll_link | BOM-011 | `atlas01_cad_spec.json` | cylinder r=0.052, l=0.07 m | 0.80 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_upper_arm_link | BOM-012 | `atlas01_cad_spec.json` | cylinder r=0.05, l=0.24 m | 1.30 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_forearm_link | BOM-013 | `atlas01_cad_spec.json` | cylinder r=0.043, l=0.22 m | 1.20 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_hand_link | BOM-014 | `atlas01_cad_spec.json` | box 0.10x0.08x0.10 m | 0.90 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_hip_yaw_link | BOM-015 | `atlas01_cad_spec.json` | cylinder r=0.06, l=0.06 m | 0.90 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_hip_roll_link | BOM-016 | `atlas01_cad_spec.json` | cylinder r=0.062, l=0.06 m | 0.90 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_thigh_link | BOM-017 | `atlas01_cad_spec.json` | cylinder r=0.075, l=0.36 m | 4.00 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_shin_link | BOM-018 | `atlas01_cad_spec.json` | cylinder r=0.058, l=0.34 m | 3.20 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_ankle_link | BOM-019 | `atlas01_cad_spec.json` | sphere r=0.04 m | 0.70 | PROVISIONAL_ESTIMATE | NOT_READY 
| right_foot_link | BOM-020 | `atlas01_cad_spec.json` | box 0.24x0.09x0.06 m | 1.20 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_hip_yaw_link | BOM-021 | `atlas01_cad_spec.json` | cylinder r=0.06, l=0.06 m | 0.90 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_hip_roll_link | BOM-022 | `atlas01_cad_spec.json` | cylinder r=0.062, l=0.06 m | 0.90 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_thigh_link | BOM-023 | `atlas01_cad_spec.json` | cylinder r=0.075, l=0.36 m | 4.00 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_shin_link | BOM-024 | `atlas01_cad_spec.json` | cylinder r=0.058, l=0.34 m | 3.20 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_ankle_link | BOM-025 | `atlas01_cad_spec.json` | sphere r=0.04 m | 0.70 | PROVISIONAL_ESTIMATE | NOT_READY 
| left_foot_link | BOM-026 | `atlas01_cad_spec.json` | box 0.24x0.09x0.06 m | 1.20 | PROVISIONAL_ESTIMATE | NOT_READY 

All geometry and mass values trace to `requirements/atlas01_config.json` links[] and `atlas01_cad_spec.json`. No link has a manufacturable rating; no rating above NOT_READY is justified by any artifact.


## 3. Missing manufacturing information

| Information | Status | Evidence / classification | Source artifact 
|---|---|---|---
| General dimensional tolerances | missing | No tolerance values for part dimensions exist anywhere in the repo. `height_tolerance_m: 0.005` in the config is a design target, not a manufacturing tolerance spec | `requirements/atlas01_config.json` (design target only); `docs/mechanical/manufacturing.md` section 6 
| Geometric tolerances (fit, form, position) | missing | - | missing 
| Material grades | missing | `docs/mechanical/mass_material_density_estimates.md` is a density estimate layer only; no material grade or material specification exists in any artifact | missing (estimate layer present at `docs/mechanical/mass_material_density_estimates.md`, unverified by this audit) 
| Surface finishes | missing | - | missing 
| Fastener specifications (sizes, grades, patterns, torque) | missing | `docs/mechanical/manufacturing.md` section 6: no fastener specs; `actuator_mounting.md` states no fastener patterns or tolerances are specified | missing 
| Bearing specifications (part numbers, load ratings, fits) | missing | `atlas01_mechanical.FCMacro` places bearing primitives only; no part numbers, loads, or fits | missing (primitives present; macro run/verification status uncertain - unverified) 
| Actuator specifications | missing | Config actuation block is `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`, source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`; no supplier data | `requirements/atlas01_config.json` - assumed, not supplier data 
| Actuator mounting detail | assumed / concept | Mounting concepts per joint group; no fastener patterns or tolerances | `docs/mechanical/actuator_mounting.md` - concepts only 
| Manufacturing processes (machining, casting, forming, additive) | missing | No process specified for any part | missing 
| Assembly procedures (sequence, torque, service) | missing | No assembly or service procedure exists | missing 
| Drawing sheets (PDF + DXF) | missing | 0 of 6 sheets authored; `mechanical/drawings/` holds `.gitkeep` + `INDEX.md` placeholder only | `docs/mechanical/manufacturing.md` section 4; `mechanical/drawings/INDEX.md` 


## 4. CAD export and drawing-generation feasibility

**Base assembly export (FCStd / STEP).** `atlas01_assembly.FCMacro` produces `atlas01_assembly.FCStd` and `.step`; `verify_assembly.py` re-checks the result: placements match the spec to 4.9e-17, volume error 6.9e-18 m3, bounding box z 0.000-1.700 m, 26 solids, volume 0.077046 m3. Export of the verified base assembly is feasible and documented. STEP is a neutral format: it preserves solid geometry; preservation of FreeCAD document structure (groups, placement tree) is assumed based on STEP being a neutral exchange format and is not verified by any repo artifact - classified assumed.

**Mechanical interface layer export.** `atlas01_mechanical.FCStd` / `.step` files exist, but the macro header states the run/verification status is uncertain in this environment. Re-running the macro and verifying the outputs against the joint register is possible in FreeCAD 26.3 but has not been confirmed here - unverified.

**Drawing sheets.** Six target sheets are listed (GA, joint register, link mass table, actuator mounting, BOM, mechanical interface), all TARGET, 0 authored (`docs/mechanical/manufacturing.md` section 4; `mechanical/drawings/INDEX.md`). Formats are PDF + DXF per convention. No drawing templates, title blocks, or drafting tooling exist in the repository. Generating sheets from the current artefacts is therefore not feasible from repository contents alone: it requires external CAD/drafting tooling (FreeCAD 26.3 is documented as the CAD verification tool in `docs/K1/product_readiness_audit.md` G11) plus engineering decisions on tolerances, sheet standard, and title blocks - none of which exist in the repo. No drawing can be claimed manufacturing-ready; `docs/mechanical/manufacturing.md` section 6 prohibits that claim.

**Pose coverage.** All CAD geometry is zero-pose only. No articulated-pose or joint-limit-pose geometry exists; the joint-limit-pose interference check is planned but not executed (`docs/mechanical/interference_report.md` section 5). Drawing any pose other than zero requires kinematic rebuilds not present in any artifact - missing.


## 5. BOM data requirements

**What exists.** `docs/mechanical/bom.csv` + `docs/mechanical/bom.json`: BOM-001 to BOM-026, one row per link; fields `bom_id, component, region, link, quantity, mass_kg_each, mass_kg_total, specification, source, classification`. Specifications are primitive dimensions from `atlas01_cad_spec.json` / config (e.g. "Cylinder r=0.075 m, l=0.36 m"); source is `atlas01_config.json links[]`; classification is PROVISIONAL_ESTIMATE for all 26 rows. Regional subtotals (pelvis 5.50, torso 7.50, neck 2.50, arms 8.20, hands 1.80, legs 19.40, feet 2.40 kg) are DERIVED_ESTIMATE interpretive aggregations; total model mass 47.30 kg is PROVISIONAL_ESTIMATE and reconciles to `mass_budget.csv`. The `mechanical/bom/` directory referenced by G1 holds only `.gitkeep`; the actual BOM files live under `docs/mechanical/` - a location mismatch that is unresolved.

**What a procurement BOM needs (all missing unless noted above):** supplier part numbers, unit costs, lead times, minimum order quantities, material grades and certs, surface finish specifications, fastener specifications, tolerance classes, per-part drawings, revision control/ECO process, country of origin, compliance documentation. No part numbers, costs, or lead times exist in any artifact and none are fabricated here.

**G1 mapping.** `docs/K1/product_readiness_audit.md` G1: "External manufacturer cannot source or quote parts; no part numbers or specifications exist." The preliminary BOM BOM-001..BOM-026 addresses the identification gap (each link linked to a specification class derived from existing config/CAD spec, without fabricating measurements). It does not close the sourcing gap: without supplier part numbers, costs, lead times, or material grades, an external manufacturer still cannot source or quote. G1 remains open.


## 6. Supplier-dependent information

| Information | Status | Basis 
|---|---|---
| Actuator models matching declared effort/velocity per joint (`torque_max_nm`, `velocity_max_rad_s`) | missing | Config actuation block = assumed simulation control parameters, `gear_ratio: 1.0`, source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`. `check_torque` passes against the config static load case (design margin 2.0) - internal consistency only, not supplier-qualified performance (`docs/mechanical/actuator_mounting.md` section 3) 
| Bearings (part numbers, load ratings, fits) | missing | `atlas01_mechanical.FCMacro` places bearing primitives only; macro run/verification status uncertain 
| Fasteners (sizes, grades, patterns, torque) | missing | No fastener data in any artifact; `manufacturing.md` section 6 
| Material grades | missing | Density estimate layer only at `docs/mechanical/mass_material_density_estimates.md`; no material specification anywhere 
| Lubricants, seals, cable/harness specifications | missing | No data in any artifact 
| Lead times, pricing, MOQ | missing | Procurement out of scope; no data exists 


## 7. Manufacturing risks

| Risk | Evidence | Classification 
|---|---|---
| Interpenetration at zero pose (R-08): "46 robot-robot contacts at the zero pose with penetration up to about 0.07 m" | `docs/mechanical/interference_report.md`; `mechanical/cad/verify_mechanical.py` | verified digital finding; unresolved for manufacturing - interpenetrating primitives have no clean parting line or fastening interface 
| Verified run detail: 33 overlapping pairs = 15 joint_adjacent (accepted by-design per DD-14), 8 near_joint_2hop, 10 non_adjacent flagged; max common volume 0.0006786 m3 (hip_yaw-hip_roll); max non-adjacent 0.0003964 m3 (pelvis-thigh) | `docs/mechanical/interference_report.md` section 3 | verified 
| No tolerances | `docs/mechanical/manufacturing.md` section 6 | missing 
| No fastening strategy | `docs/mechanical/manufacturing.md` section 6; `actuator_mounting.md` (no fastener patterns) | missing 
| Provisional parameters (masses, joint limits, actuation) | `requirements/atlas01_config.json` `validation_state` | assumed / provisional 
| Primitive-only geometry: no fillets, draft angles, wall thicknesses, mating features | `atlas01_assembly.FCMacro` header ("This is a layout model, not manufacturable engineering."); `atlas01_cad_spec.json` (one solid per visual primitive) | verified artifact content 
| Zero-pose only: no joint-limit-pose or articulated geometry | `docs/mechanical/interference_report.md` section 5 (joint-limit-pose planned, not executed) | missing / unverified 
| Mass headroom consumption: 7.70 kg unallocated headroom to 55 kg ceiling; added bearings, fasteners, mounting hardware, cabling will consume headroom | `docs/mechanical/mass_budget.md` | estimate - consumption unverified (assumed) 
| Interface-layer features (bearing/shaft/mount) run status uncertain | `atlas01_mechanical.FCMacro` header | unverified 


## 8. Prioritized implementation sequence

**Phase 0 - can be done now from existing artifacts (no engineering decisions, no supplier data)**

- Maintain the preliminary BOM BOM-001..BOM-026 (`docs/mechanical/bom.csv` + `bom.json`) as the identification layer for G1; keep all classifications (PROVISIONAL_ESTIMATE) intact and do not add supplier data.
- Re-run `mechanical/cad/verify_assembly.py` to re-confirm FCStd/STEP vs spec if the assembly is revisited.
- The six drawing sheet targets are already listed (`docs/mechanical/manufacturing.md` section 4; `mechanical/drawings/INDEX.md`); no sheets are authored and none can be produced from repo artifacts alone.

**Phase 1 - needs engineering decisions (internal; no supplier involvement)**

- Select a material grade per link (density estimates are not material specs).
- Define tolerance classes (general linear and geometric tolerances): none exist.
- Define the fastening strategy per joint (bolted / press-fit / welded), with fastener sizes and patterns: none exist.
- Decide the drawing standard, sheet sizes, title block, and revision policy (first issue 0.1 per `manufacturing.md` section 3).
- Decide whether to add fillets, draft, and wall thickness to primitives (currently layout-only per macro header).
- Decide the manufacturing disposition of R-08 interpenetration: design clearances vs accepted joint interpenetration (DD-14 accepts it digitally; manufacturing needs a position).

**Phase 2 - needs supplier confirmation**

- Actuator selection matching declared effort and velocity per joint.
- Bearings, fasteners, materials: quotes with part numbers, lead times, costs.
- Surface finish and process suppliers.

**Phase 3 - needs physical validation**

- Physical CoG measurement vs the model-derived 0.8643 m (`mass_budget.md`; a simulation is not physical validation per `manufacturing.md` section 6).
- Structural/load validation and prototype build.
- Physical interference and clearance checks.

No canonical file (config, URDF, MJCF, CAD spec) is modified by any phase. No commit or push is part of this audit.


## 9. Explicit blockers and unresolved decisions

- **G1 (P0, `docs/K1/product_readiness_audit.md`):** external manufacturer cannot source or quote parts; no part numbers or specifications exist. Preliminary BOM exists but is not procurement-ready - blocker remains for sourcing and quoting.
- **BOM location mismatch:** G1 points to `mechanical/bom/` (holds only `.gitkeep`); actual BOM data is under `docs/mechanical/bom.csv` + `bom.json`. Where the canonical BOM should live is unresolved.
- **No tolerances, fastener specs, or mating features verified** (`manufacturing.md` section 6) - blocks drawing release and part procurement.
- **R-08 open:** interpenetration up to ~0.07 m quoted; 10 non-adjacent overlaps flagged for review - unresolved for manufacturing.
- **Interface layer verification uncertain:** `atlas01_mechanical.FCMacro` run/verification status uncertain in this environment; bearing/shaft/mount features are unverified.
- **Zero drawing progress:** 0 of 6 sheets authored; no drafting tooling in the repository - drawing generation is not feasible from repo artifacts alone.
- **Unresolved decisions:** material grades, tolerance classes, fastening strategy, actuator supplier, bearing specifications, drawing standard/title block, R-08 manufacturing disposition, headroom consumption by added hardware.


## Conclusion: what can be produced vs what cannot

**1. Data that can be generated now (from existing artifacts)**

- Preliminary BOM BOM-001..BOM-026 with link masses, primitive geometry specifications, and PROVISIONAL_ESTIMATE classifications (`docs/mechanical/bom.csv` + `bom.json`).
- Joint register: 25 actuated joints + floating root, origins, axes, limits, effort, velocity (`docs/mechanical/joint_interface_spec.md`).
- Mass budget: 26 links, 47.30 kg total, CoG 0.8643 m, com_ratio 0.508 (`docs/mechanical/mass_budget.md` + `mass_budget.csv`).
- Verified FCStd/STEP export of the zero-pose base assembly (`mechanical/cad/atlas01_assembly.FCStd` / `.step`, verified by `verify_assembly.py`).
- Drawing sheet target list mapped to source artifacts (`docs/mechanical/manufacturing.md` section 4; `mechanical/drawings/INDEX.md`).

**2. Data requiring engineering decisions**

- Material grades per link; tolerance classes; fastening strategy; drawing standard, sheet sizes, title block, revision policy; geometry detail level (fillets, draft, wall thickness); R-08 manufacturing disposition.

**3. Data requiring supplier confirmation**

- Actuator models/specs; bearing part numbers and load ratings; fastener specifications; material certifications; lead times; pricing; surface finishes.

**4. Data requiring physical validation**

- Measured CoG (model-derived 0.8643 m is not a physical measurement); structural and load validation; physical interference/clearance checks; prototype build. No physical validation exists in the repository and none is claimed (`docs/mechanical/manufacturing.md` section 6: a simulation is not physical validation).

**Bottom line:** a credible manufacturing handoff package cannot be assembled from repository artifacts today. The identifiable data (BOM, joint register, mass budget, verified CAD export) can be curated now; everything a manufacturer needs to source, quote, tool, and build parts - tolerances, materials, fasteners, bearings, actuator specs, drawings, physical validation - is missing, assumed, or unverified, and blocker G1 remains open.

*This is a digital engineering feasibility audit only. No manufacturing-readiness claim is made. No canonical file was modified; no commit or push performed.
