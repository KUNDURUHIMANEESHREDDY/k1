# ATLAS-01 Mission 004 Design Document: Robustness-Testing Architecture

## Document control

| Field | Value |
| --- | --- |
| Document | `documentation/mission_004_design.md` |
| Branch / baseline | `mission-004` at `bafacb9` (do not touch the mission-003 worktree/branch) |
| Task | Mission 004 Task 2 — design document + assumptions register |
| Producer | This task (Task 2) |
| Consumer | Code Reviewer + Security Auditor independent review (Task 3), then user approval gate before Phase 2 |
| Status | Proposed for review; not approved; no production code written by this task |
| Anchor | `documentation/mission_004_audit.md` (Task 1 repository audit, read-only) |

## 1. Purpose and intent

Mission 004 defines the robustness-testing architecture for the ATLAS-01 digital prototype: how the existing simulated standing controller and model are exercised under actuator/sensor/environment uncertainty, with explicit PASS/FAIL thresholds per test family.

This document contains **no production code** and edits **no canonical robot configuration**. All robot numbers are read from `requirements/atlas01_config.json` at runtime. Simulation results are evidence only; nothing here claims physical validation.

> "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."

> "A simulation is not physical validation."

> "Work on a separate branch; no push or merge without approval."

## 2. Scope and out of scope

### In scope for this task (Task 2)

- This design document and `documentation/simulation_assumptions.md` (parameter uncertainty register).
- Architecture, integration points, physics/actuator/sensor/environment assumptions, experiment design, acceptance thresholds, risks, and a review placeholder for Task 3.

### Out of scope

- Production code or simulation modules (Phase 2).
- Scenario JSON files (`requirements/scenarios/*.json`) — Task 4.
- Editing `requirements/atlas01_config.json` or any generated MJCF/URDF/CAD file.
- Editing Mission 002 or Mission 003 files, evidence, or thresholds.
- Isaac Lab installation, GPU-heavy sweeps, or cross-simulator runtime work (blocked until Isaac Sim is installed).
- Commits, push, or merge (the Coordinator handles commits; user approval is required for push/merge).

## 3. Claim boundary (non-claims)

Mission 004 evidence is simulation evidence only. Consistent with `README.md` and `requirements/PRODUCT_REQUIREMENTS.md`, Mission 004 does not claim:

- physical validation, manufacturing readiness, or hardware readiness;
- standing, balance recovery, disturbance rejection, walking, or manipulation beyond predefined simulated criteria;
- any actuator or sensor selected from a supplier;
- any measured mass, inertia, or joint-limit property.

Every Mission 004 evidence file carries the same non-claims wording ("A simulation is not physical validation.") as the Mission 002 evidence convention.

## 4. Producer/consumer pair

| Artefact | Producer | Consumer |
| --- | --- | --- |
| `documentation/mission_004_audit.md` | Task 1 (read-only audit) | This design document |
| `documentation/mission_004_design.md` | This task (Task 2) | Task 3 independent review; Phase 2 implementation |
| `documentation/simulation_assumptions.md` | This task (Task 2) | Task 3 independent review; Phase 2 implementation |

No new symbol introduced by this task lacks a named consumer.

## 5. Architecture

### 5.1 Existing repo components reused (read-only, from the Mission 004 audit)

| Component | Path | What it provides | How Mission 004 consumes it without modification |
| --- | --- | --- | --- |
| Canonical config | `requirements/atlas01_config.json` | Single source of truth for robot numbers: 25 joints, `actuation` block (`PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`), sensors (`imu_torso`, `camera_head_left/right`, `foot_contact_left/right`), links, joint limits, validation rules, design targets (height 1.700 m, 25 DoF, 55.0 kg mass budget, 3.0 kg payload per hand), `simulation_defaults` (timestep 0.002 s, gravity 9.81 m/s², integrator `implicitfast`, floor friction [1.0, 0.5, 0.1]) | Read only via `scripts/atlas_core.load_config()`, `core.REPO_ROOT`, `core.root_height_offset(cfg)`. Never hand-edited. |
| Authoritative simulation model | `simulation/mujoco/atlas01.xml` | Generated 25-DoF MJCF: 25 config-driven torque motors (joint damping + armature from config), floor-only collision attrs, free root joint, 4 sensors (accelerometer, gyro, 2 foot touch sites), 2 head cameras. Carries the config sha256 in its generated banner. | Loaded as the MuJoCo model (`mujoco.MjModel.from_xml_path`) by the Mission 004 runner. Never hand-edited. |
| Standing controller + criteria | `control/standing.py` | `StandingController(cfg, model, kp_scale, kv_scale)`, `run_standing(...)`, `run_repeated(...)`, `evaluate_criteria(metrics, cfg)`, `STANDING_CRITERIA`, `LOG_COLUMNS`, `EVALUATION_WINDOW_S`. Simulated nominal standing hold only; not physical validation. | Consumed as the control base and criteria reference. Gains, torque limits, velocity limits and joint ranges are read from `atlas01_config.json`, never duplicated in Mission 004 code. |
| Core model utilities | `scripts/atlas_core.py` | `load_config()`, `core.REPO_ROOT`, `core.root_height_offset(cfg)`, `link_map`, `joint_map`, `model_metrics`; every number derived from `atlas01_config.json`. | Read only for config loading, nominal pelvis height, and kinematic/model metrics. No modification. |
| Repo claims discipline | `README.md` | Scope and non-claim statements: digital prototype, not physically validated, not manufacturing-ready, simulated standing only, no supplier selection. | Consumed as the claim boundary. Mission 004 evidence carries the same non-claims wording. |

Notes:
- Mission 004 references values only by reading `atlas01_config.json` at runtime. It does not hard-code actuator gains, torque limits, joint ranges, sensor placements, or link dimensions.
- No generated file (URDF/MJCF/CAD spec) is touched, hand-edited, or regenerated by Mission 004.

### 5.2 Simulators

| Simulator | Role | Status |
| --- | --- | --- |
| MuJoCo v1 (MuJoCo 4.2.0) | Primary simulator for Mission 004 robustness runs | Verified on the build machine; `tests/test_models.py` confirms MJCF and URDF compile as the same 25-DoF mechanism |
| NVIDIA Isaac Lab v2 | Secondary simulator target | Isaac Sim is **NOT installed**. Documented here as blocked until installed; no Isaac Lab runtime work, no USD export, no cross-simulator runs in this task |

### 5.3 CAD

| Tool | Role | Status |
| --- | --- | --- |
| FreeCAD 26.3.0 | CAD hand-off verification of `mechanical/cad/atlas01_cad_spec.json` | Verified (DD-09): macro built 26 solids; `verify_assembly.py` confirmed placements, volumes, bounding box z 0.000 to 1.700 m. Mission 004 does not regenerate or edit CAD. |

### 5.4 Proposed integration points (Phase 2 implementation; specified here, not built here)

The Mission 004 runner (Phase 2) wires the existing components as follows, without modifying any of them:

1. **Load config.** `atlas_core.load_config()` reads `requirements/atlas01_config.json`. All nominal robot numbers (torque limits, velocity limits, joint limits, gains, armature, damping, sensor placements, link masses/geometry, payload per hand, simulation defaults) come from the config at runtime.
2. **Load model.** `mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / "simulation/mujoco/atlas01.xml"))`. The model carries the config sha256; drift is detected by `tests/test_models.py`.
3. **Controller.** `control/standing.StandingController(cfg, model, kp_scale, kv_scale)` and `control/standing.run_standing(...)` / `run_repeated(...)` are consumed unmodified. `kp_scale`/`kv_scale` provide the gain-variation hook for actuator sensitivity sweeps. No gains, limits, or ranges are duplicated in Mission 004 code.
4. **Parameter variation (in-memory only).** Each test family applies its variation to the loaded model/data at runtime and reverts it between trials:
   - Actuator control/actuation delay: ring buffer over `data.ctrl` at 1/5/10/20 ms levels (delay in steps = round(delay / timestep), computed at runtime from the config timestep).
   - Sensor noise/bias/dropout: perturbation of IMU accel/gyro, camera image, and foot-contact readings at the sensed value; no sensor model exists in the config, so nominal noise/bias/frequency are provisional assumptions (see assumptions register).
   - Floor friction: `model.geom_friction` override of the floor geom at [1.0, 0.5, 0.1] and test variants (values from config `simulation_defaults.floor_friction`).
   - Terrain: replacement floor geoms (flat / incline / step) built in memory; no file edits.
   - Payload: `model.body_mass` override on hand links at 0 / 3.0 / 6.0 kg per hand (nominal 3.0 kg from config `design_targets.payload_per_hand_kg`).
5. **Evidence.** Outputs written to `simulation/results/mission_004/` following the Mission 002 standing evidence convention (JSON/MD/CSV/PNG with config sha256, environment block, criteria table, repeatability section, per-run summary, non-claims boundary). Exact file names and per-phase criteria are fixed in Phase 2.

## 6. Physics

All physics parameters come from `requirements/atlas01_config.json` `simulation_defaults` and are read at runtime; none are hard-coded in Mission 004 code or docs as robot numbers.

| Parameter | Value | Source / justification |
| --- | --- | --- |
| Timestep | 0.002 s | `simulation_defaults.timestep_s`; also `model.opt.timestep` emitted by the generator (config-sha guarded). A 10 s run = 5000 steps. |
| Gravity | 9.81 m/s² | `simulation_defaults.gravity_m_s2` (Earth gravity). |
| Integrator | `implicitfast` | `simulation_defaults.integrator`. |
| Floor friction | [1.0, 0.5, 0.1] | `simulation_defaults.floor_friction`; emitted to the MJCF floor geom. |
| Nominal pelvis height | 0.900 m | Derived at runtime via `core.root_height_offset(cfg)` from link geometry, not typed in (DD-02). |
| Root joint | Free, `pelvis` | `frames.root_link` / `frames.root_joint`; `damping_root_free_joint` 0.0. |
| Collision policy | Floor-only robot collision | Robot collision geoms collide with the floor only (DD-14); self-collision disabled (risk R-08, documented limitation). |
| Time units | SI | m, kg, rad, s, N, N*m, rad/s (DD-01/DD-02). |

### 6.1 Physics uncertainty ranges and justification

The robustness sweeps vary the following around the config nominal. Every range is a test-matrix choice, not a robot-number change: nominal values always come from the config.

| Varied parameter | Sweep range / levels | Justification |
| --- | --- | --- |
| Timestep | Fixed at config nominal 0.002 s; no sweep (convergence not in scope) | Single verified timestep; changing it would regenerate nothing but changes integration semantics — out of scope for Task 2/Phase 2 sweeps. |
| Gravity | Fixed at config nominal 9.81 m/s² | Earth gravity; no off-Earth scenarios in scope. |
| Floor friction | Config nominal [1.0, 0.5, 0.1] plus reduced/elevated variants in F4 | Config values are the only friction data available; variants test sensitivity to contact-model error. No measured floor data exists. |
| Integrator | Fixed at `implicitfast` | Only integrator available in the generated model; no alternative implemented. |

No claim is made that these ranges represent physical operating limits; they are robustness probes of the simulated model.

## 7. Actuators

### 7.1 Torque model

- The generated MJCF has one torque motor per hinge joint (gear ratio 1.0), with control and force ranges of +/- `torque_max_nm` from the joint config (DD-12). Joint `damping` and `armature` come from the config `actuation` block (DD-13).
- The `StandingController` clips commanded torque to `torque_max_nm` and zeroes any torque component that would push an at-limit joint faster (velocity-limit guard).
- All actuator numbers are read from `atlas01_config.json` at runtime. No actuator gain, torque limit, armature, damping, or gear ratio is hard-coded in Mission 004 code.
- The `actuation` block status is `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` with source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA` (README, config `meta`/`actuation`). No actuator has been selected from a supplier; torque values are sizing targets from the stated static single-leg load case (`torque_justification`, design margin factor 2.0, default floor 5.0 N*m, DD-10), not measured hardware properties.

### 7.2 Control and actuation delay

Both delay types are swept at 1 ms / 5 ms / 10 ms / 20 ms:

- **Control delay** — staleness of the command signal: the control computed at time t is applied to the actuator at t + delay.
- **Actuation delay** — the torque command applied to the plant lags the control command by delay.

Delay in simulation steps is computed at runtime as `round(delay_s / timestep_s)` from the config timestep (0.002 s), so 1/5/10/20 ms correspond to 1/2.5/5/10 timesteps and are rounded to whole steps at runtime. Implemented as an in-memory ring buffer over `data.ctrl`; no model file is edited.

### 7.3 Response model assumptions

- The actuator response model is the config PD standing controller with config-sourced gains (`kp_nm_per_rad`, `kv_nms_per_rad`), torque clamps (`torque_max_nm`), and rate limiting (`velocity_max_rad_s`).
- No measured step response, bandwidth, latency, or thermal/duty-cycle model exists. These are assumed control-design placeholders for simulation (R-15). Replacement: supplier datasheet plus identified hardware dynamics.

## 8. Sensors

The config defines four sensors with names, types, links, and placements (`sensors[]`); it defines **no** noise, bias, frequency, or dropout parameters. All sensor-imperfection parameters below are therefore provisional assumptions applied by the runner at runtime, not read from the config.

| Assumption | Levels / values | Basis |
| --- | --- | --- |
| Sensor noise | 1x / 2x / 5x relative to an assumed nominal noise level; nominal itself assumed | Additive zero-mean noise on IMU accel/gyro, camera image, foot contact. No noise parameters exist in the config; no supplier selected. |
| Sensor bias | Constant offset, magnitude assumed per sensor type | No bias parameters exist in the config; no calibration data. |
| Sensor frequency | Nominal output rate assumed per sensor type (IMU, camera, contact) | No sensor rates exist in the config. |
| Sensor dropout | Random dropped readings at an assumed probability per sensor type | No dropout model exists in the config; no measured link reliability. |

Nominal sensor placements (`imu_torso` on `torso_link`, `camera_head_left/right` on `head`, `foot_contact_left/right` on the foot links) are derived from `atlas01_config.json sensors[]` and resolved in the MJCF by name at runtime — never hard-coded.

## 9. Environment

| Factor | Levels / values | Basis |
| --- | --- | --- |
| Friction | Config nominal [1.0, 0.5, 0.1] plus variants | `simulation_defaults.floor_friction`, applied to the floor geom. |
| Terrain | Flat (nominal), incline, step | Scenario profiles built in memory for F4; not in the config; no measured terrain data. |
| Payload | 0 / 3.0 / 6.0 kg per hand | Nominal 3.0 kg per hand from `design_targets.payload_per_hand_kg`; 0 and 6.0 kg (2x overload) are provisional scenario levels. |

No wind, no external pushes beyond the defined payload/friction/terrain variations, no daylight or lighting model variation (cameras are not used for closed-loop control in Mission 004).

## 10. Experiments

### 10.1 Test families

| Family | What it tests | Levels | Trials per family |
| --- | --- | --- | --- |
| F1 Nominal | Baseline standing criteria (STANDING_CRITERIA) under config defaults | 1 (config nominal) | ≥100 |
| F2 Actuator ±10% variation | torque_max_nm, velocity_max_rad_s, kp/kv, damping, armature ±10%; limits enforced | 6 parameters at ±10% | ≥100 |
| F3 Sensors | Noise 1x/2x/5x, bias, dropout | 3 noise levels + bias + dropout | ≥100 |
| F4 Terrain | Friction, slope, terrain geometry, payload — independently configurable | friction variants / incline / step / 0/3.0/6.0 kg | ≥100 |
| F5 Delay | Control/actuation delay 1/5/10/20 ms; requested vs actual timesteps documented | 4 delay levels | ≥100 (per level) |
| F6 Combined uncertainty | Simultaneous actuator + sensor + delay + terrain uncertainty | combined sweep | ≥100 |

### 10.2 Seeds and reproducibility

- ≥20 distinct seeds per family, drawn from a fixed seed list recorded in the evidence JSON.
- Each seed drives the RNG for noise, dropout, delay jitter, and terrain/payload variation; the MuJoCo model and timestep are identical across seeds.
- Reproducibility: MuJoCo is deterministic given the same model, timestep, and seed. Repeating a trial with identical inputs must produce bit-identical metrics, checked at the STANDING_CRITERIA repeatability tolerance (1e-09), mirroring the Mission 002 convention.
- Every evidence file records: config sha256, model path, Python/MuJoCo/NumPy versions, per-trial wall time, and the seed list — so drift and non-reproducibility are detectable.

### 10.3 Expected runtime (estimate, to be measured in Phase 2)

- One 10 s trial = 5000 steps at dt 0.002 s (same as Mission 002).
- Per-trial wall time is seconds-scale on the build machine (single CPU, no GPU, no viewer required for batch runs). Total sweep time ≈ trials × per-trial time + runner overhead; to be measured after the Phase 2 runner is built. Isaac Lab / GPU-heavy sweeps are out of scope (Isaac Sim not installed).

## 11. Acceptance — explicit PASS/FAIL thresholds per test family

Base criteria (from `control/standing.py` `STANDING_CRITERIA`, imported at runtime; current predefined values shown — not duplicated by Mission 004):

| Criterion | Threshold | PASS condition | FAIL condition |
| --- | --- | --- | --- |
| `finite_simulation_state` | State finite at every step | All states finite | Any non-finite state |
| `steps_completed` | == planned steps (5000 for 10 s) | All planned steps completed | Early stop or exception |
| `pelvis_z_mean_m` | Nominal (0.900 m via `root_height_offset`) ±0.020 m | Within tolerance | Outside tolerance |
| `pelvis_z_max_deviation_m` | ≤0.050 m | At or below | Above |
| `pelvis_vertical_drift_m` | ≤0.010 m | At or below | Above |
| `pelvis_horizontal_drift_m` | ≤0.050 m | At or below | Above |
| `pelvis_max_tilt_deg` / `torso_max_tilt_deg` | ≤5.0 deg | At or below | Above |
| `max_joint_limit_violation_rad` | ≤0.001 rad outside `limit_rad` | At or below | Above |
| `both_feet_contact_fraction` | ≥0.95 of window steps | At or above | Below |
| `non_foot_floor_contact_steps_window` | == 0 | Zero steps | Any non-foot contact |
| `right_foot_slip_m` / `left_foot_slip_m` | ≤0.020 m from t=2.0 s xy | At or below | Above |
| `max_command_excess_nm` / `max_applied_excess_nm` | ≤1e-6 N m beyond `torque_max_nm` | At or below | Above |
| `max_utilisation_window` | ≤0.80 of `torque_max_nm` | At or below | Above |
| `max_hinge_speed_window_rad_s` | ≤0.10 rad/s over window | At or below | Above |
| `max_hinge_speed_excess_over_velocity_max_rad_s` | ≤1e-9 rad/s beyond `velocity_max_rad_s` | At or below | Above |
| Repeatability | Scalar metrics identical within 1e-09 across repeats | All repeats pass and identical | Any repeat fails or metrics differ |

### 11.1 Family-level PASS/FAIL rules

| Family | PASS rule | FAIL rule |
| --- | --- | --- |
| F1 Nominal | Every trial passes all base criteria | Any trial fails any base criterion, or any non-finite state |
| F2 Actuator ±10% | Every ±10% parameter level passes all base criteria; limits enforced | Any level fails; limits-enforcement failure is a hard fail |
| F3 Sensors | Every noise level (1x/2x/5x), bias and dropout passes all base criteria | Any level fails |
| F4 Terrain | Every friction/slope/terrain/payload level passes all base criteria | Any level fails |
| F5 Delay | Every delay level (1/5/10/20 ms) passes all base criteria; delay margin = max passing level reported | Any level fails; hard fail if the 1 ms level fails (nominal adjacent instability under delay) |
| F6 Combined uncertainty | Every combined-uncertainty level passes all base criteria | Any level fails |

A trial "passes" only when `simulation_ok` AND `state_finite` AND all criteria rows pass AND `failure_reasons` is empty, per `control/standing.run_standing`.

## 12. Risks — unsupported assumptions and unresolved dependencies

| ID | Risk | Sev | Lik | Consequence | Mitigation / current state |
| --- | --- | --- | --- | --- | --- |
| M004-R1 | No supplier data exists for any actuator or sensor; all actuator gains, armature, damping, gear ratio, and all sensor noise/bias/frequency/dropout are assumed | H | H | Control results tuned to assumed hardware do not transfer to a real robot; thresholds may be meaningless physically | Explicitly classified Provisional in the assumptions register with replacement triggers; evidence carries non-claims wording; no physical-validation claim |
| M004-R2 | Torque sizing comes from one static load case (margin factor 2.0) with no dynamic, duty-cycle, or thermal data | H | H | Joints may be too weak or too heavy under swept delays/payloads in simulation | Thresholds are simulation criteria only; results annotated as sizing-target based (DD-10, R-02) |
| M004-R3 | Sensor nominal noise/bias/frequency are assumed; no sensor model exists in the config | M | H | Noise-sweep results depend on an assumed nominal | Labelled Provisional; replacement trigger = datasheet / measured calibration |
| M004-R4 | Delay injection fidelity (ring buffer over `data.ctrl`) is an approximation of real control+actuation latency | M | M | Delay-sweep results may not reflect hardware latency | Delay levels documented as test sweep, not measured latency; replacement trigger = measured latency |
| M004-R5 | Robot self-collision disabled (floor-only collision; R-08) | M | H | Simulation may allow poses a real robot cannot reach under disturbance-like sweeps | Documented limitation; no contact-rich control in Mission 004 scope |
| M004-R6 | Foot is a single rigid box, no toe compliance (R-07) | M | M | Contact behaviour on incline/step terrain is crude | Terrain sweeps treated as robustness probes, not physical prediction |
| M004-R7 | Inertia and mass estimates are provisional (uniform density over primitives; R-01) | H | H | Swept dynamics may mislead controller interpretation | Labelled estimates in config; results are simulation-only |
| M004-R8 | Isaac Sim not installed; Isaac Lab v2 is blocked | M | L | No secondary-simulator cross-check in this phase | Documented as blocked until installed; MuJoCo v1 remains the verified primary |
| M004-R9 | Mission 003 plan (`mission_003_plan.md`) is not present in this worktree; only stale `current_plan.md` exists | M | M | Disturbance parameters (impulse levels, azimuths) cannot be confirmed from a Mission 003 plan | Mission 004 test families do not depend on Mission 003 parameters; audit open question Q1 recorded |
| M004-R10 | Scenario JSON schema (`requirements/scenarios/*.json`) undefined (Task 4) | L | M | Phase 2 runner inputs not yet specified | Out of scope for Task 2; schema to be defined in Task 4 |
| M004-R11 | Determinism across MuJoCo versions (R-10) | M | L | Re-running evidence on another MuJoCo version may shift metrics | MuJoCo version recorded in evidence; version change requires re-baseline |

## 13. Review — placeholder for Task 3 findings

This section is intentionally empty. The Code Reviewer and Security Auditor perform the independent review of `documentation/mission_004_design.md` and `documentation/simulation_assumptions.md` in Task 3, then record findings and resolutions here. The user approval gate before Phase 2 follows the review.

| Finding ID | Reviewer | Finding | Severity | Status | Resolution |
| --- | --- | --- | --- | --- | --- |
| — | — | — | — | Open (placeholder) | — |
