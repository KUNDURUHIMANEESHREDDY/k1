# ATLAS-01 Simulation Assumptions Register

## Document control

| Field | Value |
| --- | --- |
| Document | `documentation/simulation_assumptions.md` |
| Branch / baseline | `mission-004` at `bafacb9` |
| Task | Mission 004 Task 2 — assumptions register (pairs with `documentation/mission_004_design.md`) |
| Producer | This task (Task 2) |
| Consumer | Code Reviewer + Security Auditor independent review (Task 3), then user approval gate before Phase 2 |
| Status | Proposed for review; not approved |

## 1. Tier definitions

Every parameter the Mission 004 framework varies is classified into **exactly one** of three tiers:

| Tier | Meaning |
| --- | --- |
| **Manufacturer specification** | Supported by a supplier datasheet. |
| **Derived from the existing model** | Computed from, or read at runtime from, `requirements/atlas01_config.json` or the generated MJCF (e.g., nominal torque limits from `torque_max_nm`, nominal sensor placements from `sensors[]`, root height from `core.root_height_offset(cfg)`). |
| **Provisional assumption** | Not measured, not supplier data. Labelled as such, with a replacement trigger (datasheet or measured value when available). |

## 2. Supplier-selection statement (read before the register)

**No manufacturer specification exists for any actuator or sensor parameter in this repository.**

- `requirements/PRODUCT_REQUIREMENTS.md` and `README.md`: no actuator or sensor has been selected from a supplier; no part number appears in this release.
- `requirements/atlas01_config.json`: torque values are sizing targets from a stated static single-leg load case (`torque_justification`, design margin factor 2.0). The `actuation` block carries status `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` and source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`; its note reads "Assumed simulation control parameters, not measured, not supplier data, no hardware selected."
- The config `validation_state` marks dimensions, masses, joint limits, and actuator torque/velocity as `PROVISIONAL_ESTIMATE` or `PROVISIONAL_ESTIMATE_STATIC_LOAD_CASE`.

**No manufacturer spec is fabricated in this document.** Every parameter without supplier data is classified Provisional (or Derived where the numeric value lives in the config) and carries an explicit replacement trigger. Where a config value is a sizing target rather than measured hardware, that is stated in the row.

## 3. Parameter register

| # | Parameter | Value(s) used in testing | Tier | Source / justification | Replacement trigger |
|---|---|---|---|---|---|
| 1 | Actuator torque limits (`torque_max_nm` per joint) | Per joint from config, range 5–150 N*m; default floor 5.0 N*m | Derived from the existing model | Read from `atlas01_config.json joints[].torque_max_nm` at runtime; emitted to the MJCF motor force range. Sized from the static single-leg load case (`requirement = load * g * lever`, margin factor 2.0, DD-10). **No manufacturer spec exists; sizing target, not measured hardware.** | Supplier datasheet plus dynamic load / duty-cycle / thermal analysis. |
| 2 | Actuator speed limits (`velocity_max_rad_s` per joint) | Per joint from config, 4–12 rad/s | Derived from the existing model | Read from `atlas01_config.json joints[].velocity_max_rad_s` at runtime; used by the controller rate limit. Same static-load sizing basis as torque. | Same as #1. |
| 3 | Actuator control gains `kp_nm_per_rad`, `kv_nms_per_rad` | Per joint from the `actuation` block | Provisional assumption | `actuation` block: status `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`, source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`. Not measured, not supplier data, no hardware selected. | Supplier datasheet or identified control gains from hardware. |
| 4 | Actuator armature (`armature_kg_m2`) and damping (`damping_nms_per_rad`) | Per joint from the `actuation` block | Provisional assumption | Same `actuation` block as #3; assumed control-design placeholders. | Same as #3. |
| 5 | Actuator gear ratio | 1.0 (config `actuation.gear_ratio`) | Derived from the existing model | Read from `atlas01_config.json actuation.gear_ratio` at runtime; joint-space torque, gear 1.0. | Supplier gearbox data if a gearbox is selected. |
| 6 | Actuator parameter variation band | ±10% applied to assumed gains/torque limits at runtime | Provisional assumption | Robustness-test band assumed for the sensitivity sweep; the band itself is not in the config and not measured. | Supplier tolerance specs or measured unit-to-unit variation. |
| 7 | Response delay — control delay | 1 / 5 / 10 / 20 ms swept | Provisional assumption | Test sweep levels; no delay model in the config; no measured control latency. Delay in steps = round(delay / timestep), computed at runtime from the config timestep (0.002 s). | Measured control-to-actuation latency (hardware or supplier). |
| 8 | Response delay — actuation delay | 1 / 5 / 10 / 20 ms swept | Provisional assumption | Same as #7; torque command lags the control command. | Same as #7. |
| 9 | Sensor noise | 1x / 2x / 5x relative to an assumed nominal noise level; nominal itself assumed | Provisional assumption | The config defines sensors (`imu_torso`, `camera_head_left/right`, `foot_contact_left/right`) but no noise parameters. Nominal noise and multipliers are assumed; additive zero-mean noise applied at runtime. | Datasheet noise density or measured Allan variance per sensor. |
| 10 | Sensor bias | Constant offset, magnitude assumed per sensor type | Provisional assumption | No bias parameters exist in the config; no calibration data. | Datasheet bias spec or measured calibration. |
| 11 | Sensor frequency (output rate) | Nominal rate assumed per sensor type (IMU, camera, contact) | Provisional assumption | No sensor rates exist in the config. | Datasheet output data rate. |
| 12 | Sensor dropout | Random dropped readings at an assumed probability per sensor type | Provisional assumption | No dropout model exists in the config; no measured link reliability. | Measured dropout rate. |
| 13 | Sensor nominal placements | `imu_torso` on `torso_link` [0, 0, 0.2]; cameras on `head`; foot contacts on foot links [0.02, 0, -0.06] | Derived from the existing model | Read from `atlas01_config.json sensors[]` at runtime; names resolved in the MJCF by the runner. Never hard-coded. | N/A — config-controlled; changes via config edit plus regeneration. |
| 14 | Floor friction | [1.0, 0.5, 0.1] (config nominal) plus test variants | Derived from the existing model | Read from `atlas01_config.json simulation_defaults.floor_friction` at runtime; emitted to the MJCF floor geom. | Measured floor–robot contact data if hardware is tested. |
| 15 | Terrain variation | Flat / incline / step profiles (scenario levels) | Provisional assumption | Scenario definitions for the terrain test family; not in the config; no measured terrain data. | Terrain requirement spec or measured terrain data. |
| 16 | Payload nominal (per hand) | 3.0 kg | Derived from the existing model | Read from `atlas01_config.json design_targets.payload_per_hand_kg` at runtime. | Supplier/component mass data if hardware is built. |
| 17 | Payload variation scenarios | 0 / 3.0 / 6.0 kg per hand (6.0 kg = 2× nominal overload) | Provisional assumption | Scenario matrix assumed for the payload test family; overload level not from the config. | Payload requirement spec. |
| 18 | Timestep | 0.002 s | Derived from the existing model | Read from `atlas01_config.json simulation_defaults.timestep_s`; `model.opt.timestep` carries the same value (config-sha guarded). A 10 s run = 5000 steps. | Timestep convergence study if dynamics or integrator change. |
| 19 | Gravity | 9.81 m/s² | Derived from the existing model | Read from `atlas01_config.json simulation_defaults.gravity_m_s2` (Earth gravity). | None for Earth simulation; config change only for other gravity. |

## 4. How variation is applied at runtime

- All nominal values above are read from `requirements/atlas01_config.json` or the generated MJCF at runtime. No actuator gain, torque limit, joint range, sensor placement, link dimension, or friction value is hard-coded in Mission 004 code or documentation as a robot number.
- Variations (delay, noise, bias, dropout, friction variants, terrain, payload) are applied **in memory** to the loaded model/data for each trial and reverted between trials. No config file and no generated file (MJCF/URDF/CAD spec) is edited, so config-sha drift cannot occur (`tests/test_models.py` would fail on drift).
- The `StandingController` from `control/standing.py` is consumed unmodified; its gains, limits, and clamps all come from the config.

## 5. Replacement plan summary

| What replaces it | Source | When |
| --- | --- | --- |
| Actuator torque/speed limits | Supplier datasheet + dynamic load/duty-cycle/thermal analysis | Before any hardware control claim |
| Actuator gains/armature/damping/gear ratio | Supplier datasheet or identified hardware gains | Before actuator selection |
| ±10% variation band | Supplier tolerance specs / measured unit-to-unit variation | When actuator parts are characterized |
| Control/actuation delay | Measured control-to-actuation latency | When control hardware exists |
| Sensor noise/bias/frequency/dropout | Datasheet values / measured calibration | When sensors are selected |
| Terrain profiles | Terrain requirement spec / measured terrain data | Before terrain-dependent claims |
| Payload overload levels | Payload requirement spec | Before payload claims are made |

## 6. Parameters not varied (held at config nominal)

These are read from the config and held constant across all Mission 004 families: timestep 0.002 s, gravity 9.81 m/s², integrator `implicitfast`, joint limits, link masses/geometry/inertia, sensor placements, robot collision policy (floor-only), floor friction nominal [1.0, 0.5, 0.1], and nominal payload 3.0 kg per hand.

## 7. Open items

- Nominal sensor noise, bias, frequency, and dropout magnitudes have no basis in this repo (no supplier, no calibration); they remain Provisional assumptions until supplier or measured data exists (rows 9–12).
- The delay injection model (ring buffer over `data.ctrl`) is an approximation of real latency (row 7–8, risk M004-R4).
- Terrain and payload-overload levels are scenario assumptions, not config data (rows 15, 17).
