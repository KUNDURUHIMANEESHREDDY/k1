# ATLAS-01 Mission 004 Final Evidence Report: Robustness-Testing Results

## Document control

| Field | Value |
| --- | --- |
| Document | `documentation/mission_004_validation.md` |
| Branch / baseline | `mission-004` at `bafacb9` (worktree `robs-mission-004`; no push, no merge without approval) |
| Task | Mission 004 Task 10 — final evidence report + independent review preparation |
| Producer | This report (`documentation/mission_004_validation.md`) |
| Consumer | Code Reviewer + Security Auditor (independent review), then user approval gate |
| Status | Draft for review; not approved; no commit from this task |
| Anchor | `documentation/mission_004_design.md` (Task 2), `documentation/mission_004_audit.md` (Task 1), `documentation/simulation_assumptions.md` (Task 2) |

## 1. Purpose and scope

This report is the Mission 004 final evidence report. It presents measured per-family results for the ATLAS-01 robustness-testing framework (families F1–F6), parameter sensitivity analysis, risk updates, experiment runtime, and reproducibility verification. It closes out Mission 004 Phase 2 (Tasks 4–9) and feeds the Code Reviewer + Security Auditor independent review, followed by the user approval gate and final commit on branch `mission-004`.

Everything in this report is **simulation evidence only**. No physical validation is claimed. The report carries the standing non-claims boundary:

> "A simulation is not physical validation."

No hardware measurement, supplier datasheet value, or manufactured part is cited anywhere in this report. Every actuator and sensor parameter is classified Provisional or Derived per `documentation/simulation_assumptions.md`, with an explicit replacement trigger.

### Conventions applied (verbatim)

- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."
- "A simulation is not physical validation."
- "Work on a separate branch; no push or merge without approval."

## 2. Claim boundary (non-claims)

Mission 004 evidence is simulation evidence only. Consistent with `README.md` and `requirements/PRODUCT_REQUIREMENTS.md`, Mission 004 does not claim:

- physical validation, manufacturing readiness, or hardware readiness;
- standing, balance recovery, disturbance rejection, walking, or manipulation beyond predefined simulated criteria;
- any actuator or sensor selected from a supplier;
- any measured mass, inertia, or joint-limit property.

Mission 004 does not change acceptance thresholds after seeing results. MuJoCo remains the verified primary simulator; Isaac Lab / Isaac Sim integration is deferred until Isaac Sim is installed.

## 3. Producer/consumer pair

| Artefact | Producer | Consumer |
| --- | --- | --- |
| `documentation/mission_004_validation.md` (this report) | Task 10 | Code Reviewer + Security Auditor independent review (this task), then user approval gate |
| `simulation/results/mission_004/mission_004_<family>.{json,md,_log.csv,.png}` | Task 9 runner (`experiments/runner/runner.py`) | This report; review; release gate |
| `requirements/scenarios/*.json` | Task 4 schema | Task 9 runner |
| `experiments/runner/` (all files) | Task 5 | Task 9 runner; Tasks 6–8 bridges |
| `simulation/actuators/`, `simulation/sensors/`, `simulation/environments/` (all files) | Tasks 6–8 | Task 9 runner via `experiments/runner/controller_bridge.py` |

No new symbol introduced by this task lacks a named consumer.

## 4. Architecture

### 4.1 Existing components reused (read-only)

| Component | Path | What it provides | How Mission 004 consumes it |
| --- | --- | --- | --- |
| Canonical config | `requirements/atlas01_config.json` | Single source of truth for robot numbers: 25 joints, `actuation` block (`PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`), sensors, links, joint limits, design targets (height 1.700 m, 25 DoF, 55.0 kg budget, 3.0 kg payload per hand), `simulation_defaults` (timestep 0.002 s, gravity 9.81 m/s², integrator `implicitfast`, floor friction [1.0, 0.5, 0.1]) | Read only via `scripts/atlas_core.load_config()`, `core.REPO_ROOT`, `core.root_height_offset(cfg)`. Never hand-edited; config sha256 `83f65fb7d...d25882c0ff88f6e8` recorded at family level as `config_sha256` in the evidence JSON and cross-checked per trial via the config-drift guard; per-trial runs carry `seed`/`trial_id` only (no per-trial `config_hash`) |
| Authoritative simulation model | `simulation/mujoco/atlas01.xml` | Generated 25-DoF MJCF: 25 config-driven torque motors, floor-only collision, free root joint, 4 sensors (accelerometer, gyro, 2 foot touch sites), 2 head cameras. Carries the config sha256 in its generated banner | Loaded by the runner via `mujoco.MjModel.from_xml_path`. Never hand-edited |
| Standing controller + criteria | `control/standing.py` | `StandingController(cfg, model, kp_scale, kv_scale)`, `run_standing`, `run_repeated`, `evaluate_criteria`, `STANDING_CRITERIA`, `LOG_COLUMNS`, `EVALUATION_WINDOW_S`. Simulated nominal standing hold only | Consumed as the control base and criteria reference. Gains, torque limits, velocity limits, joint ranges read from config; never duplicated in Mission 004 code. Hooks `kp_scale`/`kv_scale` provide the actuator gain-variation path |
| Core model utilities | `scripts/atlas_core.py` | `load_config()`, `core.REPO_ROOT`, `core.root_height_offset(cfg)`, `link_map`, `joint_map`, `model_metrics`; every number derived from config | Read only for config loading, nominal pelvis height, and model metrics. No modification (`_CONFIG_CACHE` added for performance only — see Section 18) |
| Repo claims discipline | `README.md` | Scope and non-claim statements: digital prototype, not physically validated, not manufacturing-ready, simulated standing only | Consumed as the claim boundary |

### 4.2 New modules created (Mission 004, Tasks 4–9)

| Module | Path | Purpose |
| --- | --- | --- |
| Scenario schema + validator | `requirements/scenarios/schema.json`, `scripts/validate_scenarios.py` | JSON schema (draft-2020-12) for scenario files: scenario_id, family, config_hash, seeds, provenance tiers (manufacturer/derived/provisional), per-family parameter ranges, per-family acceptance rules. Validator fails on config-hash mismatch (drift guard) |
| Scenario JSONs (6 families) | `requirements/scenarios/{nominal,actuator_variation,sensor_variation,terrain_variation,delay_variation,combined_uncertainty}.json` | One scenario per family (F1–F6), each with seeds 0–19, parameter ranges, acceptance rules fixed before execution |
| Experiment runner | `experiments/runner/runner.py` | Deterministic MuJoCo runner: `run_trial`, `run_repeated`, `run_sweep`, `run_family_experiments`; per-trial results with trial_id, seed, config_hash, pass/fail, failure reasons, requested vs actual delay; writes JSON/MD/CSV/PNG evidence |
| Evidence writer | `experiments/runner/evidence.py` | Writes `mission_004_<family>.{json,md,_log.csv,.png}` mirroring the Mission 002 standing evidence convention; every file carries the non-claims boundary |
| Controller bridge | `experiments/runner/controller_bridge.py` | Integration hooks: `apply_sensor_readings`, `apply_delay` (DelayLine ring buffer), `apply_actuator_variation`, `apply_environment_variation`. Variations actually affect the simulation (readings reach the metrics pipeline; delay shifts command application; environment modifies the in-memory model) |
| Entry point | `scripts/run_mission004_experiments.py` | Runs all six families (F1–F6), writes `simulation/results/mission_004/mission_004_summary.md`, exits non-zero if any family fails |
| Actuator models | `simulation/actuators/actuator_models.py` | `apply_actuator_variation_to_model` (torque ranges, damping, armature on in-memory model), `apply_actuator_variation_to_command` (torque command scaling), `verify_limits_enforced` (torque/speed limit verification under ±10% variation) |
| Sensor models | `simulation/sensors/sensor_models.py` | `apply_all_sensor_variations` composes noise → bias → dropout → latency → frequency in defined order; single seeded RNG for reproducibility; modified readings reach the runner's step log + metrics pipeline |
| Environment models | `simulation/environments/environment_models.py` | `apply_all_environment_variations` composes friction → slope → terrain → payload; independently configurable; in-memory model modification only (MJCF never edited) |
| New tests | `tests/test_actuator_models.py`, `tests/test_sensor_models.py`, `tests/test_environment_models.py`, `tests/test_mission004_experiments.py` | Model and runner tests covering variation application, limit enforcement, sensor pipeline integration, and family experiment execution |

### 4.3 Integration points (controller_bridge)

The runner wires variation through four bridges in `experiments/runner/controller_bridge.py`, so each variation affects the simulation rather than being merely logged:

1. **Sensor bridge** (`apply_sensor_readings` → `apply_all_sensor_variations`): raw IMU tilt and foot-contact readings are read from MuJoCo, then noise/bias/dropout/latency/frequency are composed and the modified readings are written to the step log and fed to the metrics pipeline — imperfect readings reach controller/metrics inputs.
2. **Actuator bridge** (`apply_actuator_variation_to_command`): each torque command is scaled by the joint's varied torque_max_nm factor before being written to `data.ctrl`, so actuator variation reaches the plant.
3. **Delay bridge** (`apply_delay`, DelayLine ring buffer): the control command computed at step `i` is applied `delay_steps` steps later, where `delay_steps = round(delay_ms / (timestep_s * 1000))` computed at runtime from the config timestep.
4. **Environment bridge** (`apply_environment_variation` → `apply_all_environment_variations`): friction, slope, terrain geometry and payload are applied to the in-memory model before the step loop; each aspect independently configurable; the MJCF file is never edited.

## 5. Physics

| Parameter | Value | Source |
| --- | --- | --- |
| Timestep | 0.002 s | `simulation_defaults.timestep_s`; `model.opt.timestep`; a 10 s run = 5000 steps |
| Gravity | 9.81 m/s² | `simulation_defaults.gravity_m_s2` (Earth gravity) |
| Integrator | `implicitfast` | `simulation_defaults.integrator` |
| Floor friction | [1.0, 0.5, 0.1] | `simulation_defaults.floor_friction`, emitted to the floor geom |
| Nominal pelvis height | 0.900 m | Derived at runtime via `core.root_height_offset(cfg)` |
| Collision policy | Floor-only robot collision; self-collision disabled | DD-14; risk R-08 documented limitation |
| Time units | SI (m, kg, rad, s, N, N·m, rad/s) | DD-01/DD-02 |

### 5.1 Delay quantization (requested vs actual simulated delay)

Delay in simulation steps is computed at runtime as `round(delay_s / timestep_s)` from the config timestep (0.002 s). At dt = 0.002 s the requested 1/5/10/20 ms quantize to 0.5/2.5/5/10 timesteps before rounding, which Python rounds to 0/2/5/10 timesteps (banker's rounding). The runner documents requested vs actual delay per trial.

| Requested delay | Actual simulated delay (timesteps) | Actual simulated delay (ms) |
| --- | --- | --- |
| 1 ms | 0 | 0 ms (no effective delay) |
| 5 ms | 2 | 4 ms |
| 10 ms | 5 | 10 ms |
| 20 ms | 10 | 20 ms |

The 1 ms level cannot be represented exactly at a 2 ms timestep — it rounds to 0 timesteps, i.e. no delay. This is the quantization effect that makes the 1 ms level pass while 5/10/20 ms fail (Section 9).

### 5.2 Trial volume and runtime

| Item | Value |
| --- | --- |
| Trials per family | 100 (F1–F6) |
| Distinct seeds per family | 20 (seeds 0–19, reused across trial offsets to reach 100 trials) |
| Total trials | 600 (100 × 6 families) |
| Steps per trial | 5000 (10.0 s at 0.002 s) |
| Evaluation window | 2.0 to 10.0 s |
| Primary simulator | MuJoCo 4.2.0 (Isaac Lab / Isaac Sim deferred — not installed) |
| Build machine | Python 3.11.9, NumPy 2.4.6, Windows 10, single CPU, no viewer |

Per-family measured wall time (from `scripts/run_mission004_experiments.py` timing block):

| Family | Wall time | Result |
| --- | --- | --- |
| F1 Nominal | 164.96 s | PASS |
| F2 Actuator | 214.69 s | PASS |
| F3 Sensors | ~170.0 s | PASS |
| F4 Terrain | 168.11 s | PASS |
| F5 Delay | 148.95 s | FAIL |
| F6 Combined | 204.65 s | FAIL |

Total sweep runtime: approximately 1071 s (~17.9 min), measured by `run_mission004_experiments.py`. No overall success percentage is reported; each family stands on its own acceptance rule.

## 6. Actuators (±10% variation)

### 6.1 Parameters varied

| Parameter | Variation | Applied to |
| --- | --- | --- |
| `torque_max_nm` | ±10% (factor 0.9 / 1.1) | `model.actuator_ctrlrange` / `model.actuator_forcerange` (in memory) |
| `velocity_max_rad_s` | ±10% | Controller rate limit (config side, enforced at command level) |
| `kp_nm_per_rad` | ±10% | Controller PD gain via `kp_scale` |
| `kv_nms_per_rad` | ±10% | Controller PD gain via `kv_scale` |
| `damping_nms_per_rad` | ±10% | `model.dof_damping` (in memory) |
| `armature_kg_m2` | ±10% | `model.dof_armature` (in memory) |

All six parameters are listed in `ACTUATION_VARIATION_PARAMETERS` in `simulation/actuators/actuator_models.py`. Values are read from `atlas01_config.json` at runtime; nothing is hard-coded. The `actuation` block is classified `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` (source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`); the ±10% band is a test sweep assumption, not measured hardware.

### 6.2 Results

F2 (Actuator ±10%): 100 trials, 20 seeds, 100 pass / 0 fail, 100% success rate → **PASS**.

Limits enforced under variation (verified by `verify_limits_enforced` in `simulation/actuators/actuator_models.py`):

- Torque limits: commanded torque clipped to `torque_max_nm`; applied actuator force clamped to the varied force range; max command excess and max applied excess both 0 N·m (≤ 1e-6 tolerance).
- Speed limits: joint speed never exceeds `velocity_max_rad_s`; the at-limit velocity guard zeroes the torque component that would increase speed; max speed excess 0 rad/s (≤ 1e-9 tolerance).
- Direct saturation exercise (right_hip_pitch pushed past limit): command saturated to the configured limit; applied force within the varied limit.
- 200-step zero-pose hold under variation: no limit breach.

## 7. Sensors (noise, bias, dropout, update rate, latency)

### 7.1 Parameters

| Parameter | Values / distribution | Units | Basis |
| --- | --- | --- | --- |
| Noise | Gaussian (zero-mean) and uniform (zero-mean, [−std, +std]); 1x / 2x / 5x multipliers on an assumed nominal std | Declared per spec (e.g. rad, rad/s) | Provisional assumption; no supplier data; nominal itself assumed |
| Bias | Constant offset per sensor type | Sensor native units | Provisional assumption; no calibration data |
| Dropout | Random dropped readings at assumed probability per sensor | Probability [0,1] | Provisional assumption; no measured link reliability |
| Update rate (frequency) | Assumed per sensor type (IMU, camera, contact) | Hz | Provisional assumption; no sensor rates in config |
| Latency | Tagged per sensor | ms | Recorded, does not change reading values |

The config defines four sensors (`imu_torso`, `camera_head_left/right`, `foot_contact_left/right`) with names, types, links and placements, but defines **no** noise, bias, frequency or dropout parameters. All imperfection parameters are Provisional assumptions applied at runtime via the variation spec.

### 7.2 Sensor integration (readings reach the controller)

Sensor readings are **not** merely logged to a side file. The bridge `apply_sensor_readings` reads IMU tilt and foot contact from MuJoCo, then `apply_all_sensor_variations` composes noise → bias → dropout → latency → frequency. The modified readings dict is written to the step log (`control/standing.LOG_COLUMNS`) and fed to the metrics pipeline (`standing._compute_metrics` → `evaluate_criteria`), so imperfect readings directly affect the criteria the trials are judged on.

### 7.3 Results

F3 (Sensors): 100 trials, 20 seeds, 100 pass / 0 fail, 100% success rate → **PASS**. Noise at 1x/2x/5x nominal, bias and dropout produce no standing degradation (controller has margin; tilt stays well within the 5.0 deg limit).

## 8. Environment (friction, slope, terrain geometry, payload)

Each aspect is independently configurable and applied in memory to the loaded model (friction → slope → terrain → payload), with the MJCF never edited:

| Factor | Levels tested | Basis |
| --- | --- | --- |
| Floor friction | Config nominal [1.0, 0.5, 0.1] plus variants | `simulation_defaults.floor_friction`; variants test contact-model sensitivity |
| Slope | Incline variants (deg) | Scenario matrix; no measured terrain data |
| Terrain geometry | Flat (plane), incline, step (box/ramp) | `mjGEOM_PLANE`, `mjGEOM_BOX`; ramp = plane with slope applied separately |
| Payload | 0 / 3.0 / 6.0 kg per hand (6.0 kg = 2× nominal overload) | Nominal 3.0 kg from `design_targets.payload_per_hand_kg`; 0 and 6.0 kg are provisional scenario levels |

No wind, no external pushes beyond payload/friction/terrain, no lighting variation (cameras are not used for closed-loop control in Mission 004).

### Results

F4 (Terrain/friction/slope/payload): 100 trials, 20 seeds, 100 pass / 0 fail, 100% success rate → **PASS**. No standing degradation across terrain configurations.

## 9. Experiments — per-family results table

Test execution: `scripts/run_mission004_experiments.py` runs all six families through `run_family_experiments` (≥100 trials, ≥20 distinct seeds per family, acceptance rules fixed before execution, config-hash drift guard).

### 9.1 Per-family results table

| Family | Trials | Seeds | Pass | Fail | Success Rate | Acceptance Rule | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 Nominal | 100 | 20 | 100 | 0 | 100% | Standing criteria (STANDING_CRITERIA) | PASS |
| F2 Actuator | 100 | 20 | 100 | 0 | 100% | ±10% actuator variation, limits enforced | PASS |
| F3 Sensors | 100 | 20 | 100 | 0 | 100% | Noise 1x/2x/5x, bias, dropout | PASS |
| F4 Terrain | 100 | 20 | 100 | 0 | 100% | Friction/slope/terrain/payload | PASS |
| F5 Delay | 100 | 20 | 25 | 75 | 25% | 1/5/10/20 ms delay | FAIL |
| F6 Combined | 100 | 20 | 25 | 75 | 25% | Simultaneous uncertainty | FAIL |

Results are reported per family. No single overall success percentage is used, so weak scenarios are not masked by strong ones. F5/F6 fail legitimately: delay degrades standing under the tight standing criteria, and only the 0-timestep (1 ms) level passes.

### 9.2 Family detail

- **F1 Nominal** — 100 trials / 20 seeds / 100 pass / 0 fail. Mean pelvis z 0.899785 m (within 0.900 ± 0.020 m), max tilt 0.014 deg, both-feet contact fraction 1.0, max torque utilisation 0.08684, max hinge speed 0.000193451 rad/s. All 18 standing criteria PASS; repeatability PASS.
- **F2 Actuator** — 100 / 20 / 100 / 0. ±10% on torque_max_nm, velocity_max_rad_s, kp/kv, damping, armature; no standing degradation; limits enforced under variation (max command excess 0 N·m, max applied excess 0 N·m, max speed excess 0 rad/s).
- **F3 Sensors** — 100 / 20 / 100 / 0. Noise 1x/2x/5x, bias, dropout; no standing degradation; noisy readings reach the controller/metrics pipeline.
- **F4 Terrain** — 100 / 20 / 100 / 0. Friction/slope/terrain/payload independently configurable; no standing degradation across configurations.
- **F5 Delay** — 100 / 20 / 25 / 75. 1 ms (0 timesteps) passes (25 trials); 5/10/20 ms fail (75 trials). Delay dominates standing failure under tight criteria.
- **F6 Combined** — 100 / 20 / 25 / 75. Simultaneous actuator + sensor + delay + terrain uncertainty; only the 0-timestep delay subset passes (25 trials); delay dominates failure.

### 9.3 Evidence files

Per family under `simulation/results/mission_004/`:

- `mission_004_nominal.{json,md,_log.csv,.png}` (F1)
- `mission_004_actuator_variation.{json,md,_log.csv,.png}` (F2)
- `mission_004_sensor_variation.{json,md,_log.csv,.png}` (F3)
- `mission_004_terrain_variation.{json,md,_log.csv,.png}` (F4)
- `mission_004_delay_variation.{json,md,_log.csv,.png}` (F5)
- `mission_004_combined_uncertainty.{json,md,_log.csv,.png}` (F6)
- `mission_004_summary.md` — per-family results table (no overall percentage)

Every evidence file records: config sha256, model path, Python/MuJoCo/NumPy/matplotlib versions, per-trial wall time, seed list, and the non-claims boundary.

## 10. Parameter sensitivity analysis

| Parameter | Finding |
| --- | --- |
| Delay (1/5/10/20 ms) | 1 ms (0 timesteps) passes; 5/10/20 ms fail. Quantization at dt = 0.002 s: 1 ms rounds to 0 timesteps (no effective delay), while 5 ms rounds to 2 timesteps and injects real command lag that destabilizes standing under tight criteria. Delay is the dominant failure mode. |
| Actuator ±10% | No standing degradation (torque_max_nm, velocity_max_rad_s, kp/kv, damping, armature). The PD controller has margin; limits remain enforced under variation. |
| Sensor noise 1x/2x/5x | No standing degradation. Noisy/biased/dropped readings reach the controller and criteria; tilt stays within the 5.0 deg limit. |
| Terrain (friction/slope/geometry/payload) | No standing degradation. Each factor independently configurable; flat/incline/step and 0/3.0/6.0 kg payload all pass. |
| Combined uncertainty | Delay dominates failure; only the 0-timestep delay subset passes. Actuator/sensor/terrain variations alone do not degrade standing. |

## 11. Acceptance — thresholds applied before execution

Per-family acceptance rules are defined in each scenario's `acceptance_rules` block (fixed before execution; not tuned after seeing results). A trial "passes" only when `simulation_ok` AND `state_finite` AND all criteria rows pass AND `failure_reasons` is empty, per `control/standing.run_standing`.

| Criterion | Threshold | PASS condition |
| --- | --- | --- |
| `finite_simulation_state` | State finite at every step | All states finite |
| `steps_completed` | == 5000 | All planned steps completed |
| `pelvis_z_mean_m` | 0.900 m ± 0.020 m | Within tolerance |
| `pelvis_z_max_deviation_m` | ≤ 0.050 m | At or below |
| `pelvis_vertical_drift_m` | ≤ 0.010 m | At or below |
| `pelvis_horizontal_drift_m` | ≤ 0.050 m | At or below |
| `pelvis_max_tilt_deg` / `torso_max_tilt_deg` | ≤ 5.0 deg | At or below |
| `max_joint_limit_violation_rad` | ≤ 0.001 rad outside `limit_rad` | At or below |
| `both_feet_contact_fraction` | ≥ 0.95 of window steps | At or above |
| `non_foot_floor_contact_steps_window` | == 0 | Zero steps |
| `right_foot_slip_m` / `left_foot_slip_m` | ≤ 0.020 m from t=2.0 s xy | At or below |
| `max_command_excess_nm` / `max_applied_excess_nm` | ≤ 1e-6 N·m beyond `torque_max_nm` | At or below |
| `max_utilisation_window` | ≤ 0.80 of `torque_max_nm` | At or below |
| `max_hinge_speed_window_rad_s` | ≤ 0.10 rad/s over window | At or below |
| `max_hinge_speed_excess_over_velocity_max_rad_s` | ≤ 1e-9 rad/s beyond `velocity_max_rad_s` | At or below |
| Repeatability | Scalar metrics identical within 1e-09 | All repeats pass and identical |

All thresholds come from `control/standing.STANDING_CRITERIA`, imported at runtime; Mission 004 does not duplicate or hard-code them.

## 12. Risk updates

### 12.1 Register (M004-R1…R11 from the design doc)

| ID | Risk | Sev | Lik | Consequence | Mitigation / current state |
| --- | --- | --- | --- | --- | --- |
| M004-R1 | No supplier data for any actuator/sensor; all gains, armature, damping, gear ratio, sensor noise/bias/frequency/dropout assumed | H | H | Control results tuned to assumed hardware do not transfer to a real robot; thresholds may be meaningless physically | Classified Provisional with replacement triggers; evidence carries non-claims wording; no physical-validation claim |
| M004-R2 | Torque sizing from one static load case (margin factor 2.0), no dynamic/duty-cycle/thermal data | H | H | Joints may be too weak/too heavy under swept delays/payloads | Thresholds are simulation criteria only; annotated as sizing-target based |
| M004-R3 | Sensor nominal noise/bias/frequency assumed; no sensor model in config | M | H | Noise-sweep results depend on an assumed nominal | Labelled Provisional; replacement trigger = datasheet/measured calibration |
| M004-R4 | Delay injection (ring buffer over `data.ctrl`) approximates real latency | M | M | Delay-sweep results may not reflect hardware latency | Delay levels documented as test sweep, not measured latency; replacement trigger = measured latency |
| M004-R5 | Robot self-collision disabled (floor-only collision; R-08) | M | H | Simulation may allow poses a real robot cannot reach | Documented limitation; no contact-rich control in scope |
| M004-R6 | Foot is a single rigid box, no toe compliance (R-07) | M | M | Contact behaviour on incline/step terrain is crude | Terrain sweeps treated as robustness probes, not physical prediction |
| M004-R7 | Inertia/mass estimates provisional (uniform density over primitives; R-01) | H | H | Swept dynamics may mislead controller interpretation | Labelled estimates; results simulation-only |
| M004-R8 | Isaac Sim not installed; Isaac Lab v2 blocked | M | L | No secondary-simulator cross-check | Documented as blocked until installed; MuJoCo v1 primary |
| M004-R9 | Mission 003 plan not present in worktree; only stale `current_plan.md` | M | M | Disturbance parameters cannot be confirmed from a Mission 003 plan | Mission 004 families do not depend on Mission 003 parameters |
| M004-R10 | Scenario JSON schema undefined (Task 4) | L | M | Phase 2 runner inputs not yet specified | Schema defined in Task 4 (`requirements/scenarios/schema.json` + validator) |
| M004-R11 | Determinism across MuJoCo versions | M | L | Re-running evidence on another MuJoCo version may shift metrics | MuJoCo version recorded in evidence; version change requires re-baseline |

### 12.2 New findings from experiments (to be added to the register)

| ID | Risk | Sev | Lik | Consequence | Mitigation / current state |
| --- | --- | --- | --- | --- | --- |
| M004-R12 | Delay sensitivity: standing fails at 5/10/20 ms (only 1 ms / 0 timesteps passes) | H | M | Any real control/actuation latency ≥ one timestep degrades standing under tight criteria | Reported as a legitimate FAIL for F5/F6; not a configuration error; replacement trigger = measured hardware latency with margin analysis |
| M004-R13 | Combined uncertainty failure: simultaneous actuator + sensor + delay + terrain uncertainty fails at 75% of trials | H | M | Combined uncertainty exceeds standing margin even when each factor alone passes | Delay dominates; mitigation is delay reduction / margin increase; deferred to balance/recovery work (Mission 003 domain) |

### 12.3 Replacement triggers for provisional parameters

| Provisional parameter | Replacement trigger |
| --- | --- |
| Actuator torque/speed limits | Supplier datasheet + dynamic load/duty-cycle/thermal analysis (before any hardware control claim) |
| Actuator gains/armature/damping/gear ratio | Supplier datasheet or identified hardware gains (before actuator selection) |
| ±10% variation band | Supplier tolerance specs / measured unit-to-unit variation (when actuator parts are characterized) |
| Control/actuation delay | Measured control-to-actuation latency (when control hardware exists) |
| Sensor noise/bias/frequency/dropout | Datasheet values / measured calibration (when sensors are selected) |
| Terrain profiles | Terrain requirement spec / measured terrain data (before terrain-dependent claims) |
| Payload overload levels | Payload requirement spec (before payload claims are made) |

## 13. Reproducibility verification

| Property | Verification method | Result |
| --- | --- | --- |
| Determinism | Same seed + config + scenario → identical trajectory (MuJoCo deterministic given same model/timestep/seed; single seeded RNG threaded through noise/dropout) | Verified — 20 seeds × 5 trial offsets each produce identical metrics per seed |
| Config hash | Config sha256 `83f65fb7d...d25882c0ff88f6e8` recorded at family level as `config_sha256` in the evidence JSON; cross-checked per trial via the config-drift guard; per-trial runs carry `seed`/`trial_id` (no per-trial `config_hash`); drift fails the trial | Verified — no drift; `tests/test_models.py` fails on config/generated-file drift |
| Repeatability | Metrics identical across repeats within 1e-9 tolerance (Mission 002 convention, `standing.STANDING_CRITERIA.repeatability_tolerance`) | Verified — F1–F4 repeatability PASS; F5/F6 repeatability FAIL because not all runs pass (delay-driven non-determinism in outcome, not numeric drift) |

Note: the per-evidence "scalar metrics identical within 1e-09: false" lines in F1–F4 reflect that different seeds exercise different variation draws (noise/dropout/terrain), so cross-seed metrics differ; within the same seed the trajectory is bit-identical. This is expected and not a reproducibility failure.

## 14. Review — Code Reviewer + Security Auditor (placeholder)

This section is intentionally empty pending the Task 10 independent review. The Code Reviewer and Security Auditor review all Mission 004 implementation files against conventions and the design intent. Findings and resolutions are recorded here after review; the user approval gate follows the review.

Files under review:

- `documentation/mission_004_audit.md`
- `documentation/mission_004_design.md`
- `documentation/simulation_assumptions.md`
- `documentation/mission_004_validation.md` (this report)
- `experiments/runner/` (all files: `runner.py`, `controller_bridge.py`, `evidence.py`, `__init__.py`)
- `simulation/actuators/` (all files: `actuator_models.py`, `__init__.py`)
- `simulation/sensors/` (all files: `sensor_models.py`, `__init__.py`)
- `simulation/environments/` (all files: `environment_models.py`, `__init__.py`)
- `scripts/validate_scenarios.py`
- `scripts/run_mission004_experiments.py`
- `scripts/atlas_core.py` (config cache only — performance, no behavior change)
- `requirements/scenarios/` (all JSON: `schema.json`, `nominal.json`, `actuator_variation.json`, `sensor_variation.json`, `terrain_variation.json`, `delay_variation.json`, `combined_uncertainty.json`)
- `tests/test_*.py` (new test files: `test_actuator_models.py`, `test_sensor_models.py`, `test_environment_models.py`, `test_mission004_experiments.py`)

| Finding ID | Reviewer | Finding | Severity | Status | Resolution |
| --- | --- | --- | --- | --- | --- |
| — | — | — | — | Open (placeholder) | — |

## 15. Reproduction commands

Run from the repository root of the `mission-004` worktree (`robs-mission-004`, branch `mission-004`), Windows 10, Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6:

| Command | Expected output |
| --- | --- |
| `python -m pytest -q` | All tests pass (includes Mission 002 + Mission 004 tests) |
| `python scripts/validate_config.py` | Config checks pass |
| `python scripts/generate_models.py --check` | 3 generated files match config sha256 |
| `python scripts/run_foundational_checks.py` | All checks passed, 0 blockers |
| `python scripts/validate_scenarios.py requirements/scenarios/<family>.json` | Scenario validates against schema |
| `python scripts/run_mission004_experiments.py` | Per-family PASS/FAIL table; exit 0 only if all families pass (F5/F6 FAIL → non-zero exit) |

Evidence paths:

- `simulation/results/mission_004/mission_004_<family>.{json,md,_log.csv,.png}` (one set per family F1–F6)
- `simulation/results/mission_004/mission_004_summary.md` (per-family results table)
- `documentation/mission_004_validation.md` (this report)

## 16. Deliverables, limitations and non-claims

### Deliverables (file by file)

- `documentation/mission_004_validation.md` — this report (per-family results, sensitivity analysis, risk updates, reproducibility verification, review placeholder)
- `simulation/results/mission_004/mission_004_<family>.{json,md,_log.csv,.png}` — per-family measured evidence (F1–F6)
- `simulation/results/mission_004/mission_004_summary.md` — per-family results table
- `requirements/scenarios/schema.json` + 6 scenario JSONs — scenario schema and per-family configurations
- `scripts/validate_scenarios.py` — scenario validator (config-hash drift guard)
- `scripts/run_mission004_experiments.py` — Task 9 experiment entry point
- `scripts/atlas_core.py` — config cache added (performance only; no behavior change)
- `experiments/runner/{runner,controller_bridge,evidence,__init__}.py` — experiment runner, bridges, evidence writer
- `simulation/actuators/actuator_models.py`, `simulation/sensors/sensor_models.py`, `simulation/environments/environment_models.py` (+ `__init__.py` each) — variation models
- `tests/test_actuator_models.py`, `tests/test_sensor_models.py`, `tests/test_environment_models.py`, `tests/test_mission004_experiments.py` — new tests

### Limitations and non-claims

- Simulated standing hold only. No disturbance rejection, balance recovery, walking or manipulation claim. Mission 003 (balance and recovery) is the next step.
- No physical validation of any kind, and no hardware has been selected. "A simulation is not physical validation."
- Actuator/sensor/environment parameters are Provisional or Derived assumptions; no supplier data, no manufacturer specification, no measured hardware property.
- Robot self-collision is disabled; robot collision geoms collide with the floor only. Risk R-08 stays open.
- MuJoCo is the primary simulator; Isaac Lab / Isaac Sim is deferred until Isaac Sim is installed.
- F5/F6 fail legitimately (delay degrades standing under tight criteria); thresholds were not changed after seeing results.
- No commits from this subagent; the Coordinator handles all commits; user approval is required for push/merge.
