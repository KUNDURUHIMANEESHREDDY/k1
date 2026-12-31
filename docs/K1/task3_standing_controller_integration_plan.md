# Task 3 - Standing Controller Integration Plan (K1)

Planning document only. No implementation is authorized yet. This plan identifies what existing
controller functionality Task 3 would integrate, which modules and files would be created or
modified, how the 25 actuated joints map, how controller parameters stay traceable to canonical
configuration, how regression and standing tests verify integration, and how G-7 results remain
reproducible. No canonical robot XML/config/controller files are modified. No commits, pushes,
or merges.

Producer: this document docs/K1/task3_standing_controller_integration_plan.md.
Consumer: A1 independent review of proposed design, then Code Reviewer implementation review
after authorization.
Status: proposed awaiting A1 review and implementation authorization.

## 1. Integration scope

### Integration target
The integration target is the existing StandingController in control/standing.py (Mission 002, read-only for Task 3). It is a joint-space PD standing controller that:
- Resolves every joint and actuator by name against the generated MJCF model.
- Reads all gains, torque limits, velocity limits and joint ranges from requirements/atlas01_config.json; nothing is duplicated or hard-coded in the controller (its header states all gains, torque limits, velocity limits and joint ranges are read from requirements/atlas01_config.json and the generated MJCF named objects, never duplicated here).
- Targets the zero configuration clamped to each joint's configured range, rate-limited by the configured joint velocity limit.
- Clips torque to the configured torque limit and zeroes any torque component that would push an already at-limit joint faster.
- Exposes run_standing(cfg, kp_scale=1.0, kv_scale=1.0) for a 10 s nominal hold per STANDING_CRITERIA, and run_repeated(cfg, repeats=5) for repeatability checking with full metrics/criteria evaluation.

### What stays unchanged
- control/standing.py - not modified (read-only, per Hard Rule).
- simulation/mujoco/atlas01.xml - canonical MJCF, not modified (generated from config; hash must remain unchanged).
- requirements/atlas01_config.json - canonical config, not modified (single source of truth; hash must remain unchanged).
- scripts/atlas_core.py - config loading/model metrics, not modified.
- tests/test_standing.py, tests/test_config.py, tests/test_models.py - existing tests not modified; they serve as the regression baseline.
- G-7 evidence docs/K1/g7_standing_experiment_report.md - preserved read-only, not modified or relocated.

### What Task 3 integration would add (planned, not authorized)
- A thin integration harness/script that composes the existing StandingController against the canonical MJCF/config and records standing results, without altering the controller itself.
- New standing/integration tests under tests/ that exercise the composed controller (additive only; existing tests untouched).
- No controller tuning, no balance-recovery, no stepping, no locomotion, no grasping, no manipulation (all out of scope for Task 3).

## 2. Files to create or modify
All paths are relative to the repository root C:\Users\himan\Downloads\robs. No canonical robot files (MJCF, config, URDF, CAD) are touched.

| # | File | Tag | Action | Reason |
|---|------|-----|--------|--------|
| 1 | docs/K1/task3_standing_controller_integration_plan.md | CREATE | Write this plan (sole deliverable of this task). | Bounded implementation plan for A1 review. |
| 2 | scripts/run_task3_standing_integration.py | CREATE | New integration harness: loads canonical MJCF + config, constructs StandingController(cfg, model), runs run_standing, records metrics/hashes. Read-only wrt canonical files. | Composes existing controller without modifying it. |
| 3 | tests/test_task3_standing_integration.py | CREATE | New tests: controller wiring to 25 joints/actuators, trntype verification, parameter traceability to config, standing pass, repeatability, G-7 hash preservation. | Verifies integration end-to-end (additive; existing tests untouched). |
| 4 | tests/conftest.py | EDIT | Add shared fixtures (canonical model, config, controller) reused by new task-3 tests if not already present. | Avoids fixture duplication across new test files. |

Not in scope (explicitly NOT modified): control/standing.py, simulation/mujoco/atlas01.xml, requirements/atlas01_config.json, scripts/atlas_core.py, tests/test_standing.py, tests/test_config.py, tests/test_models.py, any URDF/CAD.

## 3. Joint-actuator mapping (all 25 actuated joints)
Each of the 25 actuated hinge joints maps one-to-one to a StandingController gain entry and a {name}_actuator motor actuator in the MJCF. StandingController.__init__ validates, per joint:
- joint name exists in the config actuation.joints block;
- joint is a MuJoCo hinge (mjJNT_HINGE);
- actuator {name}_actuator exists;
- actuator trntype equals mjTRN_JOINT and actuator trnid[actuator_id, 0] equals joint_id.

| # | Joint | Actuator (MJCF) | Parent -> Child | Axis | Limit (rad) | Torque max (N*m) | Vel max (rad/s) | Group | trntype |
|---|-------|-----------------|-----------------|------|-------------|------------------|-----------------|-------|---------|
| 1 | waist_yaw | waist_yaw_actuator | pelvis -> torso_link | [0,0,1] | [-0.79, 0.79] | 60 | 4.0 | waist | mjTRN_JOINT |
| 2 | neck_yaw | neck_yaw_actuator | torso_link -> neck_link | [0,0,1] | [-1.22, 1.22] | 5 | 6.0 | neck | mjTRN_JOINT |
| 3 | neck_pitch | neck_pitch_actuator | neck_link -> head | [0,1,0] | [-0.79, 0.70] | 5 | 6.0 | neck | mjTRN_JOINT |
| 4 | right_shoulder_pitch | right_shoulder_pitch_actuator | torso_link -> right_shoulder_link | [0,-1,0] | [-0.87, 2.79] | 40 | 12.0 | arm_right | mjTRN_JOINT |
| 5 | right_shoulder_roll | right_shoulder_roll_actuator | right_shoulder_link -> right_shoulder_roll_link | [-1,0,0] | [-0.35, 2.62] | 30 | 12.0 | arm_right | mjTRN_JOINT |
| 6 | right_shoulder_yaw | right_shoulder_yaw_actuator | right_shoulder_roll_link -> right_upper_arm_link | [0,0,-1] | [-1.22, 1.22] | 20 | 12.0 | arm_right | mjTRN_JOINT |
| 7 | right_elbow_pitch | right_elbow_pitch_actuator | right_upper_arm_link -> right_forearm_link | [0,-1,0] | [0, 2.53] | 30 | 12.0 | arm_right | mjTRN_JOINT |
| 8 | right_wrist_roll | right_wrist_roll_actuator | right_forearm_link -> right_hand_link | [0,0,-1] | [-1.57, 1.57] | 8 | 12.0 | arm_right | mjTRN_JOINT |
| 9 | left_shoulder_pitch | left_shoulder_pitch_actuator | torso_link -> left_shoulder_link | [0,-1,0] | [-0.87, 2.79] | 40 | 12.0 | arm_left | mjTRN_JOINT |
| 10 | left_shoulder_roll | left_shoulder_roll_actuator | left_shoulder_link -> left_shoulder_roll_link | [1,0,0] | [-0.35, 2.62] | 30 | 12.0 | arm_left | mjTRN_JOINT |
| 11 | left_shoulder_yaw | left_shoulder_yaw_actuator | left_shoulder_roll_link -> left_upper_arm_link | [0,0,1] | [-1.22, 1.22] | 20 | 12.0 | arm_left | mjTRN_JOINT |
| 12 | left_elbow_pitch | left_elbow_pitch_actuator | left_upper_arm_link -> left_forearm_link | [0,-1,0] | [0, 2.53] | 30 | 12.0 | arm_left | mjTRN_JOINT |
| 13 | left_wrist_roll | left_wrist_roll_actuator | left_forearm_link -> left_hand_link | [0,0,1] | [-1.57, 1.57] | 8 | 12.0 | arm_left | mjTRN_JOINT |
| 14 | right_hip_yaw | right_hip_yaw_actuator | pelvis -> right_hip_yaw_link | [0,0,-1] | [-0.61, 0.61] | 60 | 12.0 | leg_right | mjTRN_JOINT |
| 15 | right_hip_roll | right_hip_roll_actuator | right_hip_yaw_link -> right_hip_roll_link | [-1,0,0] | [-0.35, 0.79] | 120 | 12.0 | leg_right | mjTRN_JOINT |
| 16 | right_hip_pitch | right_hip_pitch_actuator | right_hip_roll_link -> right_thigh_link | [0,-1,0] | [-0.52, 2.09] | 150 | 12.0 | leg_right | mjTRN_JOINT |
| 17 | right_knee_pitch | right_knee_pitch_actuator | right_thigh_link -> right_shin_link | [0,1,0] | [0, 2.35] | 150 | 12.0 | leg_right | mjTRN_JOINT |
| 18 | right_ankle_pitch | right_ankle_pitch_actuator | right_shin_link -> right_ankle_link | [0,-1,0] | [-0.79, 0.44] | 100 | 12.0 | leg_right | mjTRN_JOINT |
| 19 | right_ankle_roll | right_ankle_roll_actuator | right_ankle_link -> right_foot_link | [-1,0,0] | [-0.44, 0.44] | 50 | 10.0 | leg_right | mjTRN_JOINT |
| 20 | left_hip_yaw | left_hip_yaw_actuator | pelvis -> left_hip_yaw_link | [0,0,1] | [-0.61, 0.61] | 60 | 12.0 | leg_left | mjTRN_JOINT |
| 21 | left_hip_roll | left_hip_roll_actuator | left_hip_yaw_link -> left_hip_roll_link | [1,0,0] | [-0.35, 0.79] | 120 | 12.0 | leg_left | mjTRN_JOINT |
| 22 | left_hip_pitch | left_hip_pitch_actuator | left_hip_roll_link -> left_thigh_link | [0,-1,0] | [-0.52, 2.09] | 150 | 12.0 | leg_left | mjTRN_JOINT |
| 23 | left_knee_pitch | left_knee_pitch_actuator | left_thigh_link -> left_shin_link | [0,1,0] | [0, 2.35] | 150 | 12.0 | leg_left | mjTRN_JOINT |
| 24 | left_ankle_pitch | left_ankle_pitch_actuator | left_shin_link -> left_ankle_link | [0,-1,0] | [-0.79, 0.44] | 100 | 12.0 | leg_left | mjTRN_JOINT |
| 25 | left_ankle_roll | left_ankle_roll_actuator | left_ankle_link -> left_foot_link | [1,0,0] | [-0.44, 0.44] | 50 | 10.0 | leg_left | mjTRN_JOINT |

### 3.1 Mirror rule (verbatim from config)
For a left/right pair, axis_right = (-ax, ay, -az) and origin_y_right = -origin_y_left. A positive angle produces the same anatomical motion on both sides. Mirror consistency is enforced by validate_config.py (check_mirror: 11 left/right pairs verified).

### 3.2 Zero configuration
The standing target is target_rad = np.clip(0.0, limit_lo, limit_hi) - zero lies inside every limit. StandingController.reset() clamps initial joint positions to [limit_lo, limit_hi]. The root joint (root, free, world -> pelvis) is unactuated: 26 total joints, 25 actuated + 1 free root joint with no actuator.

## 4. Parameter traceability

### 4.1 Parameter source (verbatim convention)
From control/standing.py header: All gains, torque limits, velocity limits and joint ranges are read from requirements/atlas01_config.json (and the generated MJCF named objects), never duplicated here.

### 4.2 Per-parameter provenance
| Parameter | Source path in config | Classification (config meta) |
|---|---|---|
| kp_nm_per_rad | cfg.actuation.joints[name].kp_nm_per_rad | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |
| kv_nms_per_rad | cfg.actuation.joints[name].kv_nms_per_rad | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |
| torque_max_nm | cfg.joints[*].torque_max_nm | PROVISIONAL_ESTIMATE |
| velocity_max_rad_s | cfg.joints[*].velocity_max_rad_s | PROVISIONAL_ESTIMATE |
| limit_rad (joint range) | cfg.joints[*].limit_rad | PROVISIONAL_ESTIMATE |
| damping_nms_per_rad | cfg.actuation.joints[name].damping_nms_per_rad | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |
| armature_kg_m2 | cfg.actuation.joints[name].armature_kg_m2 | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |
| gear_ratio | cfg.actuation.gear_ratio (= 1.0) | PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS |

StandingController.__init__ reads kp, kv from cfg.actuation.joints[name] and torque_max, velocity_max, limit_lo, limit_hi from cfg.joints - so every parameter is traceable by joint name to atlas01_config.json. The actuator ctrlrange/forcerange in the MJCF are generated from torque_max_nm (verified by test_models.py and test_config.py).

### 4.3 Classification note
cfg.actuation is classified:
- status: PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS
- source: ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA
- note: Assumed simulation control parameters, not measured, not supplier data, no hardware selected.
Task 3 integrates this controller as-is; it does not re-derive, tune, or hard-code any gain/limit. Any future re-baseline of parameters must flow through atlas01_config.json and regenerate the MJCF - never through the controller source.

### 4.4 Planned behaviour (no changes)
- kp_scale=1.0, kv_scale=1.0 - fixed; no tuning planned.
- Zero configuration as standing target (rate-limited by per-joint velocity_max_rad_s).
- Torque clipped to +/-torque_max_nm; velocity-limited components zeroed.
- Saturation and velocity-limitation flags recorded per step.

## 5. Regression and standing test verification

### 5.1 Existing tests (regression baseline not modified)
| Test file | Role for Task 3 |
|---|---|
| tests/test_standing.py | Mission 002 standing regression: 25 actuators, controller wiring (joint/actuator IDs, trntype, kp/kv/torque/velocity/limits), floor collision, joint-limit enforcement, torque/velocity limits, full run result structure, criteria thresholds, repeated standing repeatability (5 repeats, tolerance 1e-9), evidence freshness. All 18 STANDING_CRITERIA rows evaluated per run. |
| tests/test_config.py | Config validation: 25 DOF + group allocation, kinematic tree rooted at pelvis, mirror rule for all L/R pairs, mass budget/COM band, no external assets, torque-declares-beats-static-load-case (25 rows), camera clearance. |
| tests/test_models.py | Model loading: generated URDF/MJCF in sync with config, URDF link/joint topology matches config (25 revolute joints, limits/effort/velocity equal config), MJCF compiles (25 hinges + 1 free, nq=32, nv=31), URDF/MJCF mechanism agreement, forward kinematics agree with atlas_core, joint limits equal config, standing pose uses zero angle inside every limit, model steps without numerical failure, head cameras, sensors present in MJCF only. |

These tests already verify that the StandingController composes correctly with the canonical model and config. Task 3 integration must not regress any of them.

### 5.2 New tests to add (tests/test_task3_standing_integration.py, CREATE)
Additive only; existing tests untouched. Proposed coverage:
- test_task3_integration_composes_standing_controller: loads canonical MJCF + config, constructs StandingController(cfg, model), asserts all 25 joints/actuators resolve and run_standing passes all 18 criteria.
- test_task3_trntype_verification_all_25: asserts actuator_trntype == mjTRN_JOINT and actuator_trnid[actuator_id, 0] == joint_id for every actuator.
- test_task3_parameter_traceability_to_config: asserts controller kp/kv equal cfg.actuation.joints[name] values and torque_max/velocity_max/limits equal cfg.joints values, per joint.
- test_task3_canonical_hashes_unchanged: asserts MJCF and config sha256 match pre-integration recorded values (G-7 recorded: MJCF 0e567ef7...edad968, config 83f65fb7...d25882c0ff88f6e8) before and after runs.
- test_task3_standing_repeatability: asserts bit-identical metrics across repeated runs (reproduces G-7 reproducibility structure).
Conftest edit (tests/conftest.py, EDIT): add shared fixtures (canonical model, config, controller) reused by new task-3 tests if not already present. Fixtures read-only.

## 6. G-7 reproducibility preservation

### G-7 evidence (preserved read-only)
docs/K1/g7_standing_experiment_report.md records:
- Experiment: G-7 fresh standing experiment; ATLAS-01 canonical K1 MJCF; control.standing.StandingController unmodified/read-only; 5.0 s per run, 3 repeats.
- Model sha256 0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968; config sha256 83f65fb7...d25882c0ff88f6e8; timestep 0.002 s; 2500 steps per run.
- 3 bit-identical runs; all 14/14 G-7 criteria PASS; pelvis z mean 0.899785 m; max utilisation 0.099; max hinge speed 0.055 rad/s; reproducibility max diff 0.0.
- Model hash before == after; no canonical file modified.

### Preservation rules (Task 3 plan)
- Task 3 does not reference, modify, overwrite, or discard any G-7 file.
- G-7 results remain reproducible by re-running control.standing.StandingController against the canonical MJCF/config with kp_scale=1.0, kv_scale=1.0 - both unchanged by this plan.
- Task 3 integration harness and new tests record model/config hashes before and after every run; any hash drift fails the test suite.
- G-7's own 5 s / 3-run criteria are distinct from Mission 002's STANDING_CRITERIA (10 s / 5 repeats); Task 3 preserves both structures without merging or retuning either.
- No Task 3 code writes to G-7 output locations or alters the report.

## 7. Acceptance criteria for implementation

Before Task 3 implementation is authorized, all of the following must hold:
1. A1 independent review of this plan is complete and explicit implementation approval is given.
2. No canonical file is modified: control/standing.py, simulation/mujoco/atlas01.xml, requirements/atlas01_config.json, and any URDF/CAD remain byte-identical (sha256 verified before/after).
3. Only additive new files: scripts/run_task3_standing_integration.py, tests/test_task3_standing_integration.py; optional tests/conftest.py edit limited to new fixtures (no changes to existing test bodies).
4. Existing regression suite passes unchanged: tests/test_standing.py, tests/test_config.py, tests/test_models.py all green (18 criteria per standing run, 25-actuator wiring, mirror rule, model sync).
5. New task-3 tests pass: controller composes with canonical model/config, all 25 joint/actuator mappings verified (trntype = mjTRN_JOINT, actuator drives its joint), parameters traceable to atlas01_config.json actuation.joints, standing run passes all criteria, repeatability within 1e-9.
6. G-7 reproducibility preserved: model/config hashes unchanged before/after integration runs; G-7 report untouched; re-running the unmodified StandingController reproduces G-7 metrics.
7. No locomotion, balance-recovery, stepping, grasping, or manipulation code is introduced (out of scope for Task 3).
8. All assumptions and unresolved decisions (section 8) are labeled and deferred to coordinator decision, not silently resolved in implementation.

## 8. Risks and open questions

Requires coordinator decision before implementation:
1. Duration mismatch: run_standing hard-codes the 10.0 s duration from STANDING_CRITERIA duration_s field. G-7 used 5.0 s / 3 runs and recorded the 10 s fixed duration as an explicit gap vs the requested 5 s. Changing duration requires modifying control/standing.py, which is prohibited. Deferred: reuse 10 s exactly, or add a non-controller wrapper duration parameter.
2. Repeats count: G-7 used 3 runs; Mission 002/STANDING_CRITERIA uses 5 repeats. Deferred: which structure regression tests enforce.
3. Whole-body COM displacement: run_standing reports pelvis horizontal drift (root xy) only; G-7 recorded COM displacement as an unmeasured gap. Deferred: whether regression tests add COM measurement (would require model-metrics composition, not controller modification).
4. Roll/pitch vs tilt magnitude: run_standing reports tilt magnitude only; separate roll/pitch not available without controller modification. Deferred.
5. Controller parameter classification: actuation parameters are PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS (placeholders, not supplier data). Task 3 integrates as-is; any claim beyond simulation must be scoped accordingly.
6. No implementation authorized yet: this plan is documentation only; docs/ edits only until explicit implementation approval and A1 sign-off.
