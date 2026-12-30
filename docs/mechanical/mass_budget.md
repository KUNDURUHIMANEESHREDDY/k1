# ATLAS-01 Mass Budget and Centre-of-Gravity Reconciliation

**Repository:** `C:\Users\himan\Downloads\robs`  
**Branch:** `agent-2-mass-budget` (isolated worktree at `C:\Users\himan\Downloads\robs-agent2-mass`)  
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`  
**Canonical config:** `requirements/atlas01_config.json` (sha256 `83f65fb7d...d25882c0ff88f6e8`)  
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` — digital engineering model, not physically validated  
**All mass values:** `PROVISIONAL_ESTIMATE` (config-sourced); derived CoG/inertia: `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY`  
**Frame convention (DD-02):** SI units (m, kg, rad, s, N); right-handed, +X forward, +Y robot-left, +Z up; ground plane at z = 0

---

## 1. Scope and basis

This document reconciles the canonical humanoid model's link masses, regional mass allocation, total mass, and whole-body centre of gravity (CoG) against the existing 47.30 kg baseline and 55.0 kg design ceiling.

**Source of truth:** `requirements/atlas01_config.json` — the only hand-written definition of the robot. URDF, MJCF, and the generated CAD spec are produced from this file by `scripts/generate_models.py` and carry its sha256. No canonical file (config, URDF, MJCF, CAD spec, tests, or simulation evidence) was modified by this task.

**Classification conventions:**
- Link masses from `atlas01_config.json`: `PROVISIONAL_ESTIMATE` (assumed control-design placeholders, not supplier data).
- Whole-body CoG and derived inertias: `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY` (computed by `atlas_core.link_inertial()` / `atlas_core.model_metrics()` from collision primitives using volume-proportional uniform-density distribution and the parallel-axis theorem).
- Regional mass allocation (torso, pelvis, legs, arms, neck, feet, hands): interpretive aggregation — the config does not define regions; subtotals are documented as such.

---

## 2. Engineering decisions preserved

| Item | Value |
|------|-------|
| Existing mass allocation (total) | 47.30 kg |
| Design ceiling (mass_budget_kg) | 55.00 kg |
| Unallocated headroom | 7.70 kg |
| Reconciliation tolerance (±5%) | 44.94–49.66 kg |
| Permitted mass range | 44.94–49.66 kg |

The 55 kg figure is a ceiling, not a target. No mass was added merely to consume headroom. Actuator-module mass is already included in each link mass; it is not double-counted.

---

## 3. Link-level mass reconciliation (26 links)

The canonical model has 26 links: 25 links produced by the 25 actuated revolute joints (one link per actuated DoF, DD-03) plus the root link `pelvis` attached via the floating root joint (`world` → `pelvis`, 6 unactuated DoFs). The floating root joint itself carries no mass; mass is carried by its child link `pelvis`.

All 26 link masses are recorded in `docs/mechanical/mass_budget.csv` and summarized below.

| Link | Mass (kg) | Group | Classification |
|------|-----------|-------|----------------|
| pelvis | 5.50 | waist/root | PROVISIONAL_ESTIMATE |
| torso_link | 7.50 | waist | PROVISIONAL_ESTIMATE |
| neck_link | 0.50 | neck | PROVISIONAL_ESTIMATE |
| head | 2.00 | neck | PROVISIONAL_ESTIMATE |
| right_shoulder_link | 0.80 | arm_right | PROVISIONAL_ESTIMATE |
| right_shoulder_roll_link | 0.80 | arm_right | PROVISIONAL_ESTIMATE |
| right_upper_arm_link | 1.30 | arm_right | PROVISIONAL_ESTIMATE |
| right_forearm_link | 1.20 | arm_right | PROVISIONAL_ESTIMATE |
| right_hand_link | 0.90 | arm_right | PROVISIONAL_ESTIMATE |
| left_shoulder_link | 0.80 | arm_left | PROVISIONAL_ESTIMATE |
| left_shoulder_roll_link | 0.80 | arm_left | PROVISIONAL_ESTIMATE |
| left_upper_arm_link | 1.30 | arm_left | PROVISIONAL_ESTIMATE |
| left_forearm_link | 1.20 | arm_left | PROVISIONAL_ESTIMATE |
| left_hand_link | 0.90 | arm_left | PROVISIONAL_ESTIMATE |
| right_hip_yaw_link | 0.90 | leg_right | PROVISIONAL_ESTIMATE |
| right_hip_roll_link | 0.90 | leg_right | PROVISIONAL_ESTIMATE |
| right_thigh_link | 4.00 | leg_right | PROVISIONAL_ESTIMATE |
| right_shin_link | 3.20 | leg_right | PROVISIONAL_ESTIMATE |
| right_ankle_link | 0.70 | leg_right | PROVISIONAL_ESTIMATE |
| right_foot_link | 1.20 | leg_right | PROVISIONAL_ESTIMATE |
| left_hip_yaw_link | 0.90 | leg_left | PROVISIONAL_ESTIMATE |
| left_hip_roll_link | 0.90 | leg_left | PROVISIONAL_ESTIMATE |
| left_thigh_link | 4.00 | leg_left | PROVISIONAL_ESTIMATE |
| left_shin_link | 3.20 | leg_left | PROVISIONAL_ESTIMATE |
| left_ankle_link | 0.70 | leg_left | PROVISIONAL_ESTIMATE |
| left_foot_link | 1.20 | leg_left | PROVISIONAL_ESTIMATE |
| **Total** | **47.30** | | |

All values match `atlas01_config.json` links[0]…links[25] exactly, in canonical order. No link mass was invented, adjusted, or omitted to force reconciliation.

---

## 4. Regional mass allocation (interpretive)

The config does not define regions; the following breakdown is an interpretive aggregation of stored link masses into anatomical regions. Subtotals reconcile to the 47.30 kg baseline.

| Region | Constituent links | Subtotal (kg) |
|--------|-------------------|---------------|
| Pelvis | pelvis | 5.5 |
| Torso | torso_link | 7.5 |
| Neck | neck_link + head | 2.5 |
| Arms | right_shoulder_link, right_shoulder_roll_link, right_upper_arm_link, right_forearm_link; left equivalents | 8.2 |
| Hands | right_hand_link + left_hand_link | 1.8 |
| Legs | right_hip_yaw_link, right_hip_roll_link, right_thigh_link, right_shin_link, right_ankle_link; left equivalents | 19.4 |
| Feet | right_foot_link + left_foot_link | 2.4 |
| **Total** | **26 links** | **47.3** |

**Uncertainty:** Regional assignment is interpretive (the config stores per-link mass only, not per-region mass). The sum of regional subtotals equals the config total exactly; no mass was reallocated between regions to force a fit.

---

## 5. Total mass and design ceiling

- Total model mass: **47.30 kg**
- Design ceiling: **55.00 kg**
- Unallocated headroom: **7.70 kg** (55.00 − 47.30), preserved unallocated
- Reconciliation tolerance ±5% on the 47.30 kg baseline: **44.94–49.66 kg**
- Baseline 47.30 kg is within the permitted range ✓

The ceiling is not a target; no mass was added to consume headroom.

---

## 6. Centre of gravity

Whole-body CoG is a model-derived estimate computed by `atlas_core.model_metrics()` from link masses and zero-pose transforms. It is **not** a physically measured CoG.

**Calculation:**

| Quantity | Value |
|----------|-------|
| COM in root frame (x, y, z) | (0.0021, 0.0000, -0.0357) m |
| Ground plane z in root frame | -0.9000 m |
| CoG height above ground | -0.0357 - (-0.9000) = **0.8643 m** |
| Model height | 1.7000 m |
| Normalized CoG (com_ratio) | 0.8643 / 1.7000 = **0.5084 ≈ 0.508** (50.8%) |
| Allowed band (validation_rules) | 0.45–0.60 |
| In band? | **Yes** |

`atlas_core.root_height_offset()` returns 0.9000 m, confirming the root link (pelvis) sits 0.900 m above ground at the zero pose.

---

## 7. Inertia and mass assumptions

- Each link has an assigned mass (`PROVISIONAL_ESTIMATE` from the config).
- Inertia and per-link CoM may be derived from collision primitives using volume-proportional uniform-density distribution (`atlas_core.link_inertial()`).
- The parallel-axis theorem is applied when combining primitive inertias about the link frame origin.
- Positive-definite inertia tensors are checked by `atlas_core.link_inertial()` (raises on zero-volume primitives).
- Actuator-module mass is included in each link mass; not double-counted.
- No supplier hardware selected; actuator parameters are `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` / `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`.

---

## 8. Units and coordinate conventions (DD-02)

- Length: metres (m)
- Mass: kilograms (kg)
- Angles: radians (rad)
- Time: seconds (s)
- Force: newtons (N)
- Torque: newton-metres (N*m)
- Frame: right-handed, +X forward, +Y robot-left, +Z upward
- Ground plane: z = 0

---

## 9. Missing allocations and uncertainties

- No link mass is missing; all 26 canonical links are accounted for.
- No duplicated or ambiguous components identified.
- Regional allocation is interpretive (config stores per-link mass only); documented as such.
- Actuator-module mass is bundled into link masses (one link per actuated DoF, DD-03); no separate actuator mass line exists.
- All values remain provisional estimates; no physical validation or manufacturing-readiness claim is made.

---

## 10. Completion gates

| # | Gate | Result |
|---|------|--------|
| 1 | Exactly 26 link-mass records | PASS — CSV has 26 data rows |
| 2 | All link names match canonical model | PASS — matches config links[] exactly |
| 3 | Regional subtotals sum to 47.30 kg | PASS — 5.5+7.5+2.5+8.2+1.8+19.4+2.4 = 47.3 |
| 4 | Whole-body CoG reconciles to 0.8643 m | PASS — 0.8643 m above ground, com_ratio 0.508 |
| 5 | ±5% tolerance on 47.30 kg baseline | PASS — 44.94–49.66 kg; baseline inside |
| 6 | 7.70 kg headroom unallocated | PASS — 55.00 − 47.30 = 7.70 kg |
| 7 | No actuator-module mass double-counted | PASS — link mass only, one row per link |
| 8 | All assumptions/estimates labeled | PASS — PROVISIONAL_ESTIMATE / DERIVED_ESTIMATE / interpretive |
| 9 | CSV parses, no duplicate link records | PASS — 26 unique names, no duplicates |
| 10 | Only two authorized files changed | PASS — mass_budget.md + mass_budget.csv only |
| 11 | Canonical config and generated-model hashes unchanged | PASS — config_sha256 unchanged; no URDF/MJCF/CAD edits |

---

## 11. Verification commands and outputs

```
python scripts/validate_config.py
-> 16/16 checks PASS, exit code 0
   check_mass_budget: total=47.30 kg, budget=55.00 kg, headroom=7.70 kg
   check_com: com_ratio=0.508, com_height=0.8643 m

python -c "import hashlib; print(hashlib.sha256(open('requirements/atlas01_config.json','rb').read()).hexdigest())"
-> 83f65fb7d...d25882c0ff88f6e8 (unchanged vs baseline)

git diff requirements/atlas01_config.json
-> (empty) — canonical config unchanged

git status --short
-> ?? docs/mechanical/mass_budget.md
   ?? docs/mechanical/mass_budget.csv
   (only the two authorized files; pre-existing working-tree changes elsewhere untouched)
```

---

## 12. Canonical integrity confirmation

- `requirements/atlas01_config.json`: unmodified (`git diff` empty; sha256 unchanged at `83f65fb7d...d25882c0ff88f6e8`).
- URDF (`robot-description/urdf/atlas01.urdf`): not modified.
- MJCF (`simulation/mujoco/atlas01.xml`): not modified.
- CAD spec (`mechanical/cad/atlas01_cad_spec.json`): not modified.
- Historical simulation evidence under `simulation/results/`: not modified.
- No commit, push, merge, branch, or worktree created within this task's scope (worktree `robs-agent2-mass` was established by the Coordinator as the isolated working location).

---

*This is a digital engineering mass budget only. A simulation is not physical validation. No physical measurement, hardware test, or manufacturing-readiness claim is made.*
