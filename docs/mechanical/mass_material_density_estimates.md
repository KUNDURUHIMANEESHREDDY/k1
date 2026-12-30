# ATLAS-01 Material-Density-Based Mass Estimates

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main` (working tree; `agent-2-mass-budget` workstream)
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` — digital engineering model, not physically validated
**Layer status:** SEPARATE ESTIMATE LAYER — does not override `requirements/atlas01_config.json` link masses

---

## 1. Purpose

This document records **material-density-based component mass estimates**, computed as collision-primitive volume × material density, recorded as a separate layer from the provisional baseline in `docs/mechanical/mass_budget.md`.

Per the plan convention (user decision #5): separate estimates, record assumptions and sources, no measured or validated claims. All values here are **DERIVED_ESTIMATE** — none are measured, none are supplier data, and none replace or adjust the config link masses.

The config masses (`PROVISIONAL_ESTIMATE`) remain the authoritative baseline: 47.30 kg total, 7.70 kg headroom under the 55.0 kg ceiling. This layer is an independent cross-check only.

---

## 2. Basis and method

**Geometry source:** `requirements/atlas01_config.json` `links[].collision` primitives (one primitive per link). Each link is treated as a **single solid homogeneous primitive** of the assigned material.

**Volume formulas:**
- Box: `V = sx × sy × sz`
- Cylinder: `V = π × r² × l`
- Sphere: `V = 4/3 × π × r³`

**Mass estimate:** `m_est = V × ρ` where `ρ` is the assigned material density.

**Units:** SI — metres (m), kilograms (kg), kg/m³ (DD-02).

**Classification:** `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY` — the same classification as the config's derived inertias, but computed independently here with explicitly assigned per-link materials.

---

## 3. Material density table

| Material | Density (kg/m³) | Basis / source |
|---|---:|---|
| Al 6061-T6 | 2700 | Published standard density for aluminium alloy 6061-T6 (typical structural airframe/robotics alloy) |
| Steel AISI 4140 | 7850 | Published standard density for alloy steel 4140 (typical for dense compact joints / gear housings) |
| Engineering plastic (POM / Delrin) | 1410 | Published standard density for polyoxymethylene (typical lightweight end-effector / low-friction part) |

**Convention:** densities are published standard values, not measured for this robot. Each material is assigned per-link below; the assignment is an engineering assumption, not a supplier selection.

---

## 4. Per-link density-based estimates

| Link | Material | Volume (m³) | Density (kg/m³) | Est. mass (kg) | Config mass (kg, PROVISIONAL_ESTIMATE) | Rationale for material |
|---|---|---:|---:|---:|---:|---|
| pelvis | Al 6061-T6 | 0.007280 | 2700 | 19.66 | 5.50 | Primary structure |
| torso_link | Al 6061-T6 | 0.025920 | 2700 | 69.98 | 7.50 | Primary structure |
| neck_link | Al 6061-T6 | 0.000254 | 2700 | 0.69 | 0.50 | Lightweight structure |
| head | Al 6061-T6 | 0.007238 | 2700 | 19.54 | 2.00 | Sensor/compute housing shell |
| right_shoulder_link | Al 6061-T6 | 0.000697 | 2700 | 1.88 | 0.80 | Joint housing |
| right_shoulder_roll_link | Al 6061-T6 | 0.000595 | 2700 | 1.61 | 0.80 | Joint housing |
| right_upper_arm_link | Al 6061-T6 | 0.001885 | 2700 | 5.09 | 1.30 | Limb structure |
| right_forearm_link | Al 6061-T6 | 0.001278 | 2700 | 3.45 | 1.20 | Limb structure |
| right_hand_link | POM / Delrin | 0.000800 | 1410 | 1.13 | 0.90 | Lightweight end effector |
| left_shoulder_link | Al 6061-T6 | 0.000697 | 2700 | 1.88 | 0.80 | Joint housing |
| left_shoulder_roll_link | Al 6061-T6 | 0.000595 | 2700 | 1.61 | 0.80 | Joint housing |
| left_upper_arm_link | Al 6061-T6 | 0.001885 | 2700 | 5.09 | 1.30 | Limb structure |
| left_forearm_link | Al 6061-T6 | 0.001278 | 2700 | 3.45 | 1.20 | Limb structure |
| left_hand_link | POM / Delrin | 0.000800 | 1410 | 1.13 | 0.90 | Lightweight end effector |
| right_hip_yaw_link | Al 6061-T6 | 0.000679 | 2700 | 1.83 | 0.90 | Joint housing |
| right_hip_roll_link | Al 6061-T6 | 0.000725 | 2700 | 1.96 | 0.90 | Joint housing |
| right_thigh_link | Al 6061-T6 | 0.006362 | 2700 | 17.18 | 4.00 | Primary structure |
| right_shin_link | Al 6061-T6 | 0.003593 | 2700 | 9.70 | 3.20 | Primary structure |
| right_ankle_link | Steel AISI 4140 | 0.000268 | 7850 | 2.10 | 0.70 | Dense compact joint |
| right_foot_link | Al 6061-T6 | 0.001296 | 2700 | 3.50 | 1.20 | Foot structure |
| left_hip_yaw_link | Al 6061-T6 | 0.000679 | 2700 | 1.83 | 0.90 | Joint housing |
| left_hip_roll_link | Al 6061-T6 | 0.000725 | 2700 | 1.96 | 0.90 | Joint housing |
| left_thigh_link | Al 6061-T6 | 0.006362 | 2700 | 17.18 | 4.00 | Primary structure |
| left_shin_link | Al 6061-T6 | 0.003593 | 2700 | 9.70 | 3.20 | Primary structure |
| left_ankle_link | Steel AISI 4140 | 0.000268 | 7850 | 2.10 | 0.70 | Dense compact joint |
| left_foot_link | Al 6061-T6 | 0.001296 | 2700 | 3.50 | 1.20 | Foot structure |
| **Total** | | | | **208.72** | **47.30** | |

---

## 5. Interpretation (required reading)

### 5.1 This layer does NOT override the config

The density-based total (**208.72 kg**) is **4.4×** the config baseline (**47.30 kg**) and far exceeds the 55.0 kg design ceiling. **This is expected and is not a failure of the config** — it is a consequence of the modeling convention:

- The collision primitives are **solid bounding-box stand-ins** (DD-06: primitive-only geometry, zero external assets). A solid aluminum torso box of 0.24 × 0.3 × 0.36 m is ~70 kg by volume, whereas the real structure is a hollow frame; the config's 7.50 kg is the provisional estimate that already bundles the actuator module and reflects a realistic (non-solid) structure.
- Treating every link as one solid homogeneous primitive is a deliberately conservative bounding calculation. Real links are hollow, mixed-material, and partially void.
- The config masses are the single source of truth (DD-01). **No config mass was adjusted, and no link mass was changed, to force agreement with this layer.**

### 5.2 What this layer is useful for

- A **bounding/sanity cross-check**: it shows the upper bound if every link were solid material at the assigned density.
- **Relative comparisons within the layer**: e.g. thighs (~17 kg each) dominate the density-based estimate, consistent with them being the largest/heaviest links in the config too (4.0 kg each, the largest config masses).
- Flagging links where the solid-primitive assumption is most distorting (torso, head, thighs) — these are where hollow/mixed-material construction matters most.

### 5.3 Assumptions and uncertainties (all explicitly labeled)

| Item | Assumption / uncertainty |
|---|---|
| One solid primitive per link | Each link's collision geometry is treated as fully solid; real links are hollow/mixed. Overestimates mass. |
| Uniform density | Each link is one material throughout; real links are assemblies. |
| No actuator mass separate | Actuator-module mass is bundled into config link masses (DD-03); this layer assigns material to the whole link volume including where the actuator sits. |
| No fasteners, bearings, mounts | Additive features (Task 3/6) add mass not represented here. |
| Densities = published standard values | Not measured for this robot; not supplier data. |
| Mirror pairs use identical material/volume | Left/right symmetry preserved per DD-05. |

### 5.4 What is NOT claimed

- No measured or validated mass. All values are model-derived estimates.
- No supplier selection, no prices, no procurement.
- No manufacturing-readiness claim.
- No physical validation (a simulation is not physical validation).
- No change to `requirements/atlas01_config.json`, URDF, MJCF, CAD spec, tests, or evidence.

---

## 6. Completion gates

| # | Gate | Result |
|---|---|---|
| 1 | Exactly 26 link estimates, one per canonical link | PASS — 26 rows, matches config links[] |
| 2 | Every link name matches the canonical model | PASS — names match config links[] exactly |
| 3 | Volumes recomputed from collision primitives | PASS — box/cylinder/sphere formulas applied per primitive |
| 4 | Every estimate labeled DERIVED_ESTIMATE | PASS — stated throughout |
| 5 | Every material density sourced (published standard) | PASS — density table above |
| 6 | Layer explicitly does not override config | PASS — sections 5.1–5.4 |
| 7 | No canonical file modified | PASS — this is a new additive file only |
| 8 | All assumptions/uncertainties labeled | PASS — table in 5.3 |
| 9 | No measured/supplier/validated claims | PASS — explicitly disclaimed in 5.4 |

---

## 7. Changed files

| File | Action | Reason |
|---|---|---|
| `docs/mechanical/mass_material_density_estimates.md` | CREATE | New separate material-density estimate layer (this task's only deliverable) |

No canonical files were modified. The file creates no producer/consumer drift: downstream tasks (BOM cross-check, Task 5; acceptance gate, Task 8) consume this layer as a reference only, never as the mass baseline.

---

*This is a digital engineering estimate only. A simulation is not physical validation. No physical measurement, hardware test, or manufacturing-readiness claim is made.*
