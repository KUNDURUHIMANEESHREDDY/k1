# ATLAS-01 Mass Budget

**Status:** PROVISIONAL_DIGITAL_PROTOTYPE - digital engineering model. Not physically validated. Not manufacturing-ready.
**Source of truth:** `requirements/atlas01_config.json` (read-only canonical source; not modified in this task)
**Companion file:** `docs/mechanical/mass_budget.csv` (one record per canonical link, 26 records)
**Producer/consumer:** produced by this task; consumed by Task 5 BOM and Task 8 acceptance gate (downstream Agent 2 tasks, not this task)

## 1. Purpose

Auditable engineering mass budget for the ATLAS-01 canonical humanoid: link masses anchored to the canonical config, an interpretive regional mass allocation, total mass versus the 55.00 kg ceiling, whole-body centre of gravity (CoG) reconciliation, and the 11 completion gates. Every mass value below is a model-derived provisional estimate; no physical measurements are claimed and no masses are invented to force reconciliation.

## 2. Conventions and classifications
- **Units:** SI (m, kg, rad, s, N) per DD-02.
- **Frame convention:** right-handed, +X forward, +Y robot-left, +Z up; origin on the ground plane between the feet at the zero pose.
- **Link mass classification:** `PROVISIONAL_ESTIMATE` (config `validation_state.masses`).
- **Derived inertia/CoM classification:** `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY` (config `validation_state.inertia_tensors`; derived by `scripts/atlas_core.py` `link_inertial()` / `model_metrics()` from collision primitives).
- **Actuator-module mass:** already included in each link mass (one link per actuated DoF carries its actuator-module mass). Listed once only - no separate actuator line items, no double-counting.
- **55.00 kg ceiling:** a ceiling, not a target. 7.70 kg headroom is deliberately preserved and unallocated.
- **Regional breakdown:** interpretive. The config does not define regions; the assignment below is an engineering grouping documented as such, with uncertainties listed in Section 8.

## 3. Canonical link mass table (26 links)
Order matches the canonical `links` array in `requirements/atlas01_config.json`. Masses are `mass_kg` values from the config; all mirror pairs carry identical masses (verified by `scripts/validate_config.py` `check_mirror`).

| # | Link | Mass (kg) | Region | Mirror pairing |
|---:|---|---:|---|---|
| 1 | pelvis | 5.50 | Pelvis | none (root link) |
| 2 | torso_link | 7.50 | Torso | none (single link) |
| 3 | neck_link | 0.50 | Neck | none (single link) |
| 4 | head | 2.00 | Neck | none (single link) |
| 5 | right_shoulder_link | 0.80 | Arms | right<->left pair with left_shoulder_link |
| 6 | right_shoulder_roll_link | 0.80 | Arms | right<->left pair with left_shoulder_roll_link |
| 7 | right_upper_arm_link | 1.30 | Arms | right<->left pair with left_upper_arm_link |
| 8 | right_forearm_link | 1.20 | Arms | right<->left pair with left_forearm_link |
| 9 | right_hand_link | 0.90 | Hands | right<->left pair with left_hand_link |
| 10 | left_shoulder_link | 0.80 | Arms | right<->left pair with right_shoulder_link |
| 11 | left_shoulder_roll_link | 0.80 | Arms | right<->left pair with right_shoulder_roll_link |
| 12 | left_upper_arm_link | 1.30 | Arms | right<->left pair with right_upper_arm_link |
| 13 | left_forearm_link | 1.20 | Arms | right<->left pair with right_forearm_link |
| 14 | left_hand_link | 0.90 | Hands | right<->left pair with right_hand_link |
| 15 | right_hip_yaw_link | 0.90 | Legs | right<->left pair with left_hip_yaw_link |
| 16 | right_hip_roll_link | 0.90 | Legs | right<->left pair with left_hip_roll_link |
| 17 | right_thigh_link | 4.00 | Legs | right<->left pair with left_thigh_link |
| 18 | right_shin_link | 3.20 | Legs | right<->left pair with left_shin_link |
| 19 | right_ankle_link | 0.70 | Legs | right<->left pair with left_ankle_link |
| 20 | right_foot_link | 1.20 | Feet | right<->left pair with left_foot_link |
| 21 | left_hip_yaw_link | 0.90 | Legs | right<->left pair with right_hip_yaw_link |
| 22 | left_hip_roll_link | 0.90 | Legs | right<->left pair with right_hip_roll_link |
| 23 | left_thigh_link | 4.00 | Legs | right<->left pair with right_thigh_link |
| 24 | left_shin_link | 3.20 | Legs | right<->left pair with right_shin_link |
| 25 | left_ankle_link | 0.70 | Legs | right<->left pair with right_ankle_link |
| 26 | left_foot_link | 1.20 | Feet | right<->left pair with right_foot_link |
| | **Total (26 links)** | **47.30 kg** | | |

## 4. Regional mass allocation (interpretive)

| Region | Links | Subtotal (kg) |
|---|---|---:|
| Pelvis | pelvis | 5.5 |
| Torso | torso_link | 7.5 |
| Neck | neck_link + head | 2.5 |
| Arms | right/left shoulder_link, shoulder_roll_link, upper_arm_link, forearm_link (4 per side; hands excluded) | 8.2 |
| Hands | right_hand_link + left_hand_link | 1.8 |
| Legs | right/left hip_yaw_link, hip_roll_link, thigh_link, shin_link, ankle_link (5 per side; feet excluded) | 19.4 |
| Feet | right_foot_link + left_foot_link | 2.4 |
| **Total** | **26 links** | **47.3** |

Check: 5.5 + 7.5 + 2.5 + 8.2 + 1.8 + 19.4 + 2.4 = 47.3 kg. Regional subtotals sum exactly to the canonical total.

## 5. Whole-body centre of gravity

Model totals at the zero pose, root frame (from `scripts/validate_config.py` `model_metrics`, derived from collision primitives):

- Whole-body COM in root frame: (0.0021, 0.0000, -0.0357) m
- Ground plane in root frame: z = -0.900 m
- CoG above ground: -0.0357 - (-0.900) = 0.8643 m
- Standing height: 1.7000 m
- Normalised CoG height: 0.8643 / 1.7000 = 0.5084 (about 50.8%; reported com_ratio = 0.508)
- Validation band: 0.45-0.60 -> 0.508 is inside the band (check `mass: whole-body centre of mass inside the expected band` PASS)

The CoG reconciles to 0.8643 m above ground, i.e. com_ratio about 0.508 of the 1.700 m height.

## 6. Budget compliance

| Quantity | Value |
|---|---|
| Canonical total link mass | 47.30 kg |
| Design mass ceiling (`mass_budget_kg`) | 55.00 kg (ceiling, not a target) |
| Headroom (unallocated) | 55.00 - 47.30 = 7.70 kg |
| +/-5% tolerance band on the 47.30 kg baseline | 44.94-49.66 kg (exact: 44.935-49.665 kg) |
| Baseline inside tolerance band? | Yes (47.30 kg within 44.94-49.66 kg) |

No mass is allocated against the 7.70 kg headroom in this budget; it remains unallocated reserve.

## 7. Actuator mass accounting

Per the config one-link-per-actuated-DoF convention, each link mass already includes its actuator-module mass. The budget lists link mass only and contains no separate actuator line items, so actuator-module mass is counted exactly once - no double-counting.

## 8. Assumptions and uncertainties

- All link masses are `PROVISIONAL_ESTIMATE`, not measured or supplier data. No physical measurement claims are made anywhere in this document.
- Regional assignment is interpretive: the config defines no regions. Neck groups neck_link with head; Arms excludes hands; Legs excludes feet. Subtotals are sums of config link masses, not independently derived values.
- CoG and inertia are derived estimates from collision primitives at uniform density (`link_inertial()` / `model_metrics()`), not physical properties.
- Actuation parameters are `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` placeholders; no physical actuators are selected.
- Payload (3.0 kg per hand) is excluded from the link mass budget; it is a design target handled separately by the actuator static load case.

## 9. Completion gates (11)

| # | Gate | Requirement | Result | Evidence |
|---|---|---|---|---|
| 1 | Link-mass record count | Exactly 26 records, one per canonical link | PASS | CSV has 26 data rows; config `links` array has 26 entries |
| 2 | Link names match canonical model | Every CSV link name present in config `links` array | PASS | Names ordered identically to `requirements/atlas01_config.json` links[0]...links[25] |
| 3 | Regional subtotals sum to total | Region subtotals sum to 47.30 kg | PASS | 5.5 + 7.5 + 2.5 + 8.2 + 1.8 + 19.4 + 2.4 = 47.3 kg |
| 4 | Whole-body CoG | CoG = 0.8643 m above ground; com_ratio = 0.508 of 1.700 m | PASS | `scripts/validate_config.py`: com_height=0.8643 m, com_ratio=0.508, band 0.45-0.6 PASS |
| 5 | +/-5% tolerance | 44.94-49.66 kg band applied to 47.30 kg baseline | PASS | 47.30 kg +/- 2.365 kg -> 44.935-49.665 kg; baseline inside |
| 6 | Headroom | 7.70 kg unallocated (55.00 - 47.30) | PASS | `check_mass_budget`: headroom=7.70 kg PASS; nothing allocated against it |
| 7 | No actuator double-count | Actuator-module mass included once per link, no separate line items | PASS | Link masses from config only; Section 7 accounting |
| 8 | Assumptions labeled | All estimates and the interpretive regional breakdown explicitly labeled | PASS | Sections 2, 4, 6, 7, 8 |
| 9 | CSV parse | CSV parses; no duplicate link records | PASS | 26 unique link names; verified by parse check below |
| 10 | Authorized files only | Only docs/mechanical/mass_budget.md and mass_budget.csv created/edited | PASS | Git status shows only the two new untracked files |
| 11 | Canonical integrity | `requirements/atlas01_config.json` and generated-model hashes unchanged | PASS | Config untouched; `config_sha256` unchanged; no edits to any canonical/URDF/MJCF/CAD file |

CSV parse verification command (run after creation):
```
python -c "import csv; from pathlib import Path; rows=list(csv.DictReader(Path('docs/mechanical/mass_budget.csv').open())); names=[r['link_name'] for r in rows]; assert len(rows)==26; assert len(set(names))==26; total=sum(float(r['mass_kg']) for r in rows); assert abs(total-47.30)<1e-9; print('CSV OK: 26 rows, 26 unique names, total =', total, 'kg')"
```

## 10. Files changed

| File | Action | Reason |
|---|---|---|
| `docs/mechanical/mass_budget.md` | CREATE | This mass budget report (only deliverable alongside the CSV) |
| `docs/mechanical/mass_budget.csv` | CREATE | One record per canonical link; machine-readable companion |

No canonical configuration, URDF, MJCF, or CAD file was modified.

## 11. Source integrity

- `requirements/atlas01_config.json`: not modified; `config_sha256` unchanged.
- Generated models (URDF/MJCF/CAD spec): not regenerated; hashes unchanged per `scripts/generate_models.py --check`.
- Git commit at task time: `f009781b03d73e7e5dc605132461d2f1d5404079`.
- Pre-existing working-tree modification (`K1/world_database/industrial/factory.json`) left untouched, per task constraints. No commit, push, merge, or branch created.

Generated by this task. Do not edit by hand; regenerate from `requirements/atlas01_config.json` if link masses change.
