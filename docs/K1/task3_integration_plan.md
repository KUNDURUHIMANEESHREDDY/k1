# K1 Task 3 — Standing-Controller Integration Plan (Planning Only)

**Status:** Planning document (no implementation authorized).  
**Author:** Coordinator (read-only documentation; `docs/**` only).  
**Repository:** `C:\Users\himan\Downloads\robs` (KUNDURUHIMANEESHREDDY/k1).  
**Branch:** `main` (working tree; no commits/pushes authorized by this plan).

## 0. Purpose and scope

This plan specifies the technical preparation for integrating the existing StandingController
(`control/standing.py`) with the canonical K1 robot model
(`simulation/mujoco/atlas01.xml`) for repeatable standing validation. It is a **plan only**:
no implementation, no controller tuning, no edits to canonical files or existing tests, no
commits or pushes. Implementation requires a separate explicit approval after this plan passes
independent A1 review.

This plan does not claim physical validation. Per `simulation/README.md`: "A simulation is not
physical validation." All standing results from this plan's execution would be simulation-internal
evidence only.

## 1. Integration architecture

### 1.1 Components (read-only references)

| Component | Path | Role | Status |
|---|---|---|---|
| Canonical MJCF | `simulation/mujoco/atlas01.xml` | Robot model: 25 hinge joints + 1 free root joint (world → pelvis); read-only | Generated from config; hash unchanged |
| Canonical config | `requirements/atlas01_config.json` | Single source of truth: links, joints, actuation gains/limits, simulation defaults; read-only | Hash `83f65fb7d...d25882c0ff88f6e8` |
| StandingController | `control/standing.py` | Joint-space PD standing controller; read-only; gains sourced from config | Hash `ad96bf702f092ca5624d1829353855f26aad1bcd56a89fc2c4c5eca19aebbc8f` |
| atlas_core | `scripts/atlas_core.py` | Config loading, model metrics, kinematics; read-only | Used for root height offset, model metrics |

### 1.2 Integration flow (no file modifications)

1. Load canonical MJCF via `mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / MJCF_REL))`.
2. Load canonical config via `atlas_core.load_config()`.
3. Construct `StandingController(cfg, model, kp_scale=1.0, kv_scale=1.0)` — resolves all 25 joints and actuators by name, validates hinge type and actuator-drives-joint mapping.
4. Reset controller to zero configuration (clamped to each joint's limit range).
5. Run `mj_step` loop: each step calls `controller.compute(data, dt)` writing `data.ctrl`, then logs metrics per `LOG_COLUMNS`.
6. Evaluate `evaluate_criteria(metrics, cfg)` against the 18 predefined `STANDING_CRITERIA`.
7. Preserve raw logs and machine-readable metrics; do not modify `atlas01.xml`, `standing.py`, or `atlas01_config.json`.

### 1.3 Boundary assumptions (labelled)
- **Assumption:** The integration reuses `run_standing` unchanged (duration hard-coded to 10.0 s per `STANDING_CRITERIA["duration_s"]`; G-7 recorded this as a gap vs the requested 5 s). No duration parameter will be added during planning.
- **Assumption:** Controller parameters (`kp_scale=1.0`, `kv_scale=1.0`) are fixed; no tuning is planned.
- **Assumption:** Root joint remains unactuated (free joint only); torso orientation and base position are controlled through joint torques (hip/ankle strategy), consistent with the canonical model's absence of root actuators.

## 2. Mapping of all 25 actuated hinge joints

The following table enumerates all 25 actuated hinge joints from `requirements/atlas01_config.json` (`cfg["joints"]`). Each maps one-to-one to a StandingController gain entry (verified in `StandingController.__init__`: every joint name must exist in `cfg["actuation"]["joints"]`, and each actuator `{name}_actuator` must drive its joint).

| # | Joint | Parent → Child | Axis | Limit (rad) | Torque max (N·m) | Vel max (rad/s) | Group |
|---|---|---|---|---|---|---|---|
| 1 | waist_yaw | pelvis → torso_link | [0,0,1] | [-0.79, 0.79] | 60 | 4.0 | waist |
| 2 | neck_yaw | torso_link → neck_link | [0,0,1] | [-1.22, 1.22] | 5 | 6.0 | neck |
| 3 | neck_pitch | neck_link → head | [0,1,0] | [-0.79, 0.70] | 5 | 6.0 | neck |
| 4 | right_shoulder_pitch | torso_link → right_shoulder_link | [0,-1,0] | [-0.87, 2.79] | 40 | 12.0 | arm_right |
| 5 | right_shoulder_roll | right_shoulder_link → right_shoulder_roll_link | [-1,0,0] | [-0.35, 2.62] | 30 | 12.0 | arm_right |
| 6 | right_shoulder_yaw | right_shoulder_roll_link → right_upper_arm_link | [0,0,-1] | [-1.22, 1.22] | 20 | 12.0 | arm_right |
| 7 | right_elbow_pitch | right_upper_arm_link → right_forearm_link | [0,-1,0] | [0, 2.53] | 30 | 12.0 | arm_right |
| 8 | right_wrist_roll | right_forearm_link → right_hand_link | [0,0,-1] | [-1.57, 1.57] | 8 | 12.0 | arm_right |
| 9 | left_shoulder_pitch | torso_link → left_shoulder_link | [0,-1,0] | [-0.87, 2.79] | 40 | 12.0 | arm_left |
| 10 | left_shoulder_roll | left_shoulder_link → left_shoulder_roll_link | [1,0,0] | [-0.35, 2.62] | 30 | 12.0 | arm_left |
| 11 | left_shoulder_yaw | left_shoulder_roll_link → left_upper_arm_link | [0,0,1] | [-1.22, 1.22] | 20 | 12.0 | arm_left |
| 12 | left_elbow_pitch | left_upper_arm_link → left_forearm_link | [0,-1,0] | [0, 2.53] | 30 | 12.0 | arm_left |
| 13 | left_wrist_roll | left_forearm_link → left_hand_link | [0,0,1] | [-1.57, 1.57] | 8 | 12.0 | arm_left |
| 14 | right_hip_yaw | pelvis → right_hip_yaw_link | [0,0,-1] | [-0.61, 0.61] | 60 | 12.0 | leg_right |
| 15 | right_hip_roll | right_hip_yaw_link → right_hip_roll_link | [-1,0,0] | [-0.35, 0.79] | 120 | 12.0 | leg_right |
| 16 | right_hip_pitch | right_hip_roll_link → right_thigh_link | [0,-1,0] | [-0.52, 2.09] | 150 | 12.0 | leg_right |
| 17 | right_knee_pitch | right_thigh_link → right_shin_link | [0,1,0] | [0, 2.35] | 150 | 12.0 | leg_right |
| 18 | right_ankle_pitch | right_shin_link → right_ankle_link | [0,-1,0] | [-0.79, 0.44] | 100 | 12.0 | leg_right |
| 19 | right_ankle_roll | right_ankle_link → right_foot_link | [-1,0,0] | [-0.44, 0.44] | 50 | 10.0 | leg_right |
| 20 | left_hip_yaw | pelvis → left_hip_yaw_link | [0,0,1] | [-0.61, 0.61] | 60 | 12.0 | leg_left |
| 21 | left_hip_roll | left_hip_yaw_link → left_hip_roll_link | [1,0,0] | [-0.35, 0.79] | 120 | 12.0 | leg_left |
| 22 | left_hip_pitch | left_hip_roll_link → left_thigh_link | [0,-1,0] | [-0.52, 2.09] | 150 | 12.0 | leg_left |
| 23 | left_knee_pitch | left_thigh_link → left_shin_link | [0,1,0] | [0, 2.35] | 150 | 12.0 | leg_left |
| 24 | left_ankle_pitch | left_shin_link → left_ankle_link | [0,-1,0] | [-0.79, 0.44] | 100 | 12.0 | leg_left |
| 25 | left_ankle_roll | left_ankle_link → left_foot_link | [1,0,0] | [-0.44, 0.44] | 50 | 10.0 | leg_left |

### 2.1 Mirror rule (verbatim from config)
For a left/right pair, `axis_right = (-ax, ay, -az)` and `origin_y_right = -origin_y_left`. A positive angle produces the same anatomical motion on both sides. The StandingController validates joint limits and mirror consistency via `validate_config.py` (`check_mirror` PASS: 11 left/right pairs verified).

### 2.2 Zero configuration
The standing target is `target_rad = np.clip(0.0, limit_lo, limit_hi)` — zero lies inside every limit at the standing pose. `StandingController.reset()` clamps initial joint positions to `[limit_lo, limit_hi]`.

## 3. Controller configuration and parameter provenance

### 3.1 Parameter source (verbatim convention)
From `control/standing.py` header: "All gains, torque limits, velocity limits and joint ranges are read from `requirements/atlas01_config.json` (and the generated MJCF named objects), never duplicated here."

### 3.2 Actuation block classification
`cfg["actuation"]` is classified:
- `status`: `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`
- `source`: `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`
- `note`: "Assumed simulation control parameters, not measured, not supplier data, no hardware selected."

### 3.3 Per-parameter provenance
| Parameter | Source | Classification |
|---|---|---|
| `kp_nm_per_rad` | `cfg["actuation"]["joints"][name].kp_nm_per_rad` | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |
| `kv_nms_per_rad` | `cfg["actuation"]["joints"][name].kv_nms_per_rad` | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |
| `torque_max_nm` | `cfg["joints"][*].torque_max_nm` | PROVISIONAL_ESTIMATE |
| `velocity_max_rad_s` | `cfg["joints"][*].velocity_max_rad_s` | PROVISIONAL_ESTIMATE |
| `damping_nms_per_rad`, `armature_kg_m2` | `cfg["actuation"]["joints"][name]` | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |

### 3.4 Planned behaviour (no changes)
- `kp_scale=1.0`, `kv_scale=1.0` — fixed; no tuning planned.
- Zero configuration as standing target (rate-limited by per-joint `velocity_max_rad_s`).
- Torque clipped to `±torque_max_nm`; velocity-limited components zeroed.
- Saturation and velocity-limitation flags recorded per step.

## 4. Reset, initialization, and failure handling

### 4.1 Initialization sequence
1. Load canonical MJCF and config (read-only).
2. Construct StandingController (validates all 25 joints + actuators exist and are correctly wired).
3. `controller.reset(qpos=None)` → `q_cmd = target_rad` (zero configuration clamped to limits).
4. Set root free joint to standing pose: pelvis at height 0.9000 m (derived from geometry via `atlas_core.root_height_offset(cfg)`), zero orientation, zero velocity.
5. Zero all joint velocities.

### 4.2 Reset behaviour (from `StandingController.reset`)
- Re-clamp `q_cmd` to `[limit_lo, limit_hi]` from current `qpos` if provided; otherwise zero target.
- Rate-limited target trajectory restarts from current joint positions.

### 4.3 Failure handling (controller behaviour, no modification)
| Failure mode | Controller response | Integration handling |
|---|---|---|
| Joint-limit violation | `q_cmd` clamped to `[limit_lo, limit_hi]`; violation recorded in `max_joint_limit_violation_rad` | Criterion threshold 0.001 rad; violation beyond threshold = fail |
| Torque saturation | `tau` clipped to `±torque_max_nm`; saturation flagged per step | Criterion: command/applied excess ≤ 1e-6 N·m |
| Velocity limit | Torque component zeroed when `|qdot| >= velocity_max` and `(tau * qdot) > 0` | Criterion: hinge speed excess ≤ 1e-9 rad/s beyond `velocity_max` |
| Contact loss | `both_feet_contact_fraction` drops; non-foot contact detected | Criterion: both-feet ≥ 0.95; non-foot contact steps = 0 |
| Hinge speed excess | `max_hinge_speed_rad_s` recorded | Criterion: ≤ 0.10 rad/s over window |

### 4.4 Unresolved decisions (labelled)
- **Unresolved:** Whether the integration reuses `run_standing` exactly (10.0 s fixed duration) or wraps it with a configurable duration. G-7 recorded the 10.0 s duration as an explicit gap vs the requested 5 s. Adding a duration parameter would require modifying `control/standing.py`, which is prohibited. Decision deferred to implementation approval.
- **Unresolved:** Whether pelvis horizontal drift (root xy) is an acceptable proxy for COM displacement in regression tests. G-7 recorded COM displacement as an unmeasured gap.

## 5. Regression tests and repeatable standing validation

### 5.1 Reproduction of G-7 standing validation
The integration shall reproduce the G-7 experiment structure:
- Three independent runs with identical parameters (`kp_scale=1.0`, `kv_scale=1.0`).
- 18 criteria per run from `evaluate_criteria(metrics, cfg)` (fixed thresholds, not tuned after seeing results).
- Bit-identical reproducibility expected (G-7 confirmed max_diff 0.0 across runs for all metrics).
- Raw logs and machine-readable metrics preserved; model/controller hashes verified unchanged before and after.

### 5.2 Criteria summary (from `STANDING_CRITERIA`, fixed pre-run)
| Criterion | Threshold | Operator |
|---|---|---|
| duration_s | 10.0 | == |
| pelvis_z_mean_tolerance_m | 0.020 | <= (deviation from mean over window) |
| pelvis_z_max_deviation_m | 0.050 | <= |
| pelvis_vertical_drift_m | 0.010 | <= |
| pelvis_horizontal_drift_m | 0.050 | <= |
| max_tilt_deg | 5.0 | <= (pelvis and torso) |
| joint_limit_violation_rad | 0.001 | <= |
| both_feet_contact_fraction | 0.95 | >= |
| non_foot_floor_contact_steps | 0 | <= |
| foot_slip_m | 0.020 | <= |
| torque_limit_tolerance_nm | 1e-6 | <= |
| max_utilisation | 0.80 | <= (of torque_max_nm) |
| max_hinge_speed_rad_s | 0.10 | <= |
| hinge_speed_limit_tolerance_rad_s | 1e-9 | <= |
| repeatability_tolerance | 1e-9 | <= (cross-run max diff) |
| repeats | 5 | count |

### 5.3 Pass vs historical context
- G-7 result: all 18 criteria passed on all 3 runs (pelvis z mean 0.899785 m, max tilt 0.014 deg, both-feet contact 1.0, max utilisation 0.08684, max hinge speed 0.000193 rad/s).
- Mission 002 historical evidence (context only, not a pass criterion): 18/18 passed, 5/5 repeats identical.
- Repeatability is verified cross-run (max_diff 0.0), not across Mission 002.

### 5.4 Unresolved decisions (labelled)
- **Unresolved:** Whether regression tests enforce the 5-repeats structure (`STANDING_CRITERIA["repeats"]: 5`) or the G-7 3-run structure. G-7 used 3 runs; Mission 002 used 5 repeats. Decision deferred to implementation approval.
- **Unresolved:** Whether regression tests include whole-body COM displacement measurement (unmeasured gap from G-7).

## 6. Preservation of G-7 raw logs, metrics, and existing evidence

### 6.1 G-7 evidence (preserved read-only)
| Artifact | Path | Content |
|---|---|---|
| Experiment summary (markdown) | `C:\Users\himan\AppData\Local\Temp\opencode\k1-standing-20261230T184921Z-49fff6e\summary/k1_standing_experiment.md` | Human-readable summary, gaps documented |
| Machine-readable metrics | `.../summary/k1_standing_metrics.json` | Per-run metrics, criteria, hashes, env, gap_notes |
| Raw per-step logs (×3) | `.../raw/run_{1,2,3}_log.csv` | `LOG_COLUMNS` per step, 5000 steps each |
| Completion sentinel | `.../_COMPLETE` | exit_code 0 |

### 6.2 Preservation rules
- The plan does **not** reference, modify, overwrite, or discard any G-7 file.
- G-7 raw logs and metrics remain in their scratch directory; the integration plan does not relocate or alias them.
- Model hash `0e567ef7...edad968`, controller hash `ad96bf70...`, config hash `83f65fb7d...` recorded unchanged before and after G-7; the integration plan preserves these as read-only references.

## 7. Assumptions and unresolved decisions

### Assumptions
1. `run_standing` is reused unchanged (10.0 s duration fixed; no duration parameter added).
2. `kp_scale=1.0`, `kv_scale=1.0` are fixed; no controller tuning.
3. Root joint remains unactuated; hip/ankle strategy for standing.
4. Zero configuration is the standing target (clamped to joint limits).
5. G-7 evidence is preserved read-only and not referenced by implementation code.

### Unresolved decisions (deferred to implementation approval)
1. Duration: 10.0 s (fixed in `run_standing`) vs requested 5 s — requires controller modification to change, which is prohibited.
2. Roll/pitch vs tilt magnitude — `run_standing` reports tilt magnitude only; separate roll/pitch not available without controller modification.
3. COM displacement vs pelvis horizontal drift — `run_standing` reports root xy drift only; whole-body COM not computed.
4. Repeats count: 3 (G-7) vs 5 (Mission 002 / `STANDING_CRITERIA`).

## 8. Acceptance criteria for this plan

Before implementation is authorized, this plan must:
- Be reviewed independently by A1 (read-only inspection).
- Cover all six required planning areas (sections 1–6 above).
- Preserve G-7 logs, metrics, controller behaviour, and canonical files (no modifications proposed).
- Not propose implementation code, controller tuning, canonical file edits, commits, or pushes.
- Label all assumptions and unresolved decisions (section 7).

Implementation remains unauthorized until A1's review is complete and explicit implementation approval is given.
