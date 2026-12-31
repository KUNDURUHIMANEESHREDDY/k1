# K1-M10-A - AI Training Interface Specification (Proposed)

# Robot: ATLAS-01 (K1 digital humanoid), release v0.1-alpha
# Config status: PROVISIONAL_DIGITAL_PROTOTYPE - "Digital engineering model. Not physically validated. Not manufacturing-ready."
# Document status: PROPOSED design contract only. Not implemented. Not validated. No code is added or changed by this document.
# Producer: Software Engineer (Agent 1)
# Consumer: Coordinator (K1-M10-A review) + A2/A3 (future implementers who consume the interface contract)
# Scope: Read-only repository inspection apart from this file. No modification of requirements/atlas01_config.json, URDF, MJCF,
# actuators, controller, simulation environments, CAD, or any existing repo file. No dependency installation. No training wrapper
# implementation.

---

# Preamble - what this document is and is not

This document defines a proposed observation/action interface and training-environment contract for ATLAS-01 so the robot can
eventually be trained and evaluated through MuJoCo and NVIDIA Isaac Lab. It addresses product-readiness blocker G2 (absence of a
defined observation/action interface and reusable training environment) identified in docs/K1/product_readiness_audit.md.

It does not:

- claim MuJoCo or Isaac Lab compatibility that has not been tested,
- invent sensor specifications, actuator capabilities, or physical validation results,
- describe PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS as verified hardware capability,
- modify any existing repo file, or
- implement the training wrapper, policy loader, or trainer.

Every proposed observation/action field is traced either to an existing model element (requirements/atlas01_config.json or
simulation/mujoco/atlas01.xml) or is explicitly marked "requires future implementation". All proposed values, thresholds, weights,
and time horizons are marked PROPOSED and are unverified placeholders pending implementation and physical validation.

Conventions applied (verbatim from repo):

- requirements/atlas01_config.json is the single source of truth for robot numbers (DD-01 / K1 research audit.md). Generated files
  (robot-description/urdf/atlas01.urdf, simulation/mujoco/atlas01.xml, mechanical/cad/atlas01_cad_spec.json) are never hand-edited;
  they carry the config sha256 and tests/test_models.py fails on drift.
- K1 never modifies existing validated work. All K1 extensions are additive - new content only (K1 research audit.md).
- "A simulation is not physical validation." (simulation/README.md; mission evidence.)
- Units: length m, mass kg, angle rad, time s, force N, torque N*m, angular_velocity rad/s (config meta.units).
- Frame convention: right-handed, +X forward, +Y robot-left, +Z up; origin on the ground plane between the feet at the zero
  configuration (config frames). root_link = pelvis, root_joint = root (free joint), zero pose = standing with every hinged joint at
  0 rad.

---

# 1. Architecture and data flow

## 1.1 Roles of each simulator

| Simulator | Role in this interface | Status |
|---|---|---|
| MuJoCo (simulation/mujoco/atlas01.xml) | Canonical physics backend. Generated from requirements/atlas01_config.json; never hand-edited. 26-link + world model, 25 hinge joints, 1 free root joint (root on pelvis), 25 torque motors, 5 declared sensors (IMU site imu_torso_site on torso_link; cameras camera_head_left/camera_head_right on head; touch sites foot_contact_left/foot_contact_right), floor plane at z = 0 with friction 1 0.5 0.1. Compiler angle="radian", option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast". | Present; compiles; nominal standing evidence exists (Mission 002). Simulation only. |
| NVIDIA Isaac Lab (IsaacLab/) | Proposed alternative backend behind the same reset()/step() interface (section 7). Directory exists and is empty. | Empty; no compatibility claimed, not tested. |

## 1.2 Observation flow (model/sensor -> policy)

1. MuJoCo steps the model (mj_step) and produces mjData: joint qpos/qvel, actuator ctrl/actuator_force, site positions, sensor
   readings (accelerometer, gyro, touch), camera renders.
2. The environment wrapper reads the relevant mjData fields and config-declared sensors (section 2) and assembles the observation
   vector.
3. Optional in-memory sensor imperfection (simulation/sensors/sensor_models.py: noise, bias, dropout, latency, frequency) and
   actuator imperfection (simulation/actuators/actuator_models.py) may be applied, mirroring Mission 004 Task 6/7 pipeline. These are
   provisional.
4. The observation is presented to the policy (RL algorithm / neural network). The policy is out of scope of this document.

## 1.3 Action flow (policy -> data.ctrl)

1. The policy emits an action vector: 25 torque commands, one per hinge joint, in config joint order (section 2.2).
2. The wrapper applies the proposed safety clip to per-joint torque_max_nm (section 6). Actuator-variation scaling via
   apply_actuator_variation_to_command is a documented future hook, not wired into step(); it is not applied before data.ctrl
   in the current implementation (see simulation/training/mujoco_env.py module header lines 38-39).
3. data.ctrl is consumed by the 25  actuators in the MJCF (ctrlrange/forcerange = +/- joint torque_max_nm).
4. mj_step advances physics; the loop returns to observation flow.

## 1.4 Data-flow diagram (proposed)

policy (action: 25 torques, N*m)
      |
      v  safety clip + actuator variation scaling
data.ctrl (25)  ---->  MuJoCo mj_step  ---->  mjData (qpos/qvel/ctrl/sensors)
                                                |
                                                v
                                        observation vector  ---->  policy

MuJoCo sits at the center of the loop (physics + sensing). Isaac Lab, if adopted later, would replace only the physics/backend step
behind the same reset()/step() contract (section 7).

---

# 2. Observation/action space tables

Units and dimensions follow meta.units (m, kg, rad, s, N, N*m, rad/s). Joint ordering is the config.joints order (25 joints): waist,
neck, right arm (5), left arm (5), right leg (6), left leg (6). Every field below maps to an existing model element or is explicitly
marked "requires future implementation".

## 2.1 Proposed observation space

| # | Field | Shape/dtype | Units | Source / model element | Status |
|---|---|---|---|---|---|
| O1 | joint_position | [25] float | rad | config.joints[*]; MJCF 25 hinge joints (waist_yaw ... left_ankle_roll); qpos segment after root | Maps to existing element |
| O2 | joint_velocity | [25] float | rad/s | config.joints[*].velocity_max_rad_s; MJCF hinge joints; qvel segment after root | Maps to existing element |
| O3 | pelvis_position | [3] float | m | MJCF freejoint root on pelvis, qpos[0:3]; zero pose pelvis z ~0.9 m (MJCF comment) | Maps to existing element |
| O4 | pelvis_orientation | [4] float (unit quat w,x,y,z) | 1 | MJCF freejoint root on pelvis, qpos[3:7] | Maps to existing element |
| O5 | pelvis_linear_velocity | [3] float | m/s | MJCF freejoint root, qvel[0:3] | Maps to existing element |
| O6 | pelvis_angular_velocity | [3] float | rad/s | MJCF freejoint root, qvel[3:6] | Maps to existing element |
| O7 | imu_accelerometer | [3] float | m/s^2 | config.sensors imu_torso (torso_link); MJCF accelerometer name="imu_torso_acc" site="imu_torso_site" | Maps to existing element |
| O8 | imu_gyro | [3] float | rad/s | config.sensors imu_torso; MJCF gyro name="imu_torso_gyro" site="imu_torso_site" | Maps to existing element |
| O9 | torso_tilt | float | rad | Bridge-derived from IMU (pelvis_tilt_deg/torso_tilt_deg exposed by sensor_models.py bridge in deg; convert to rad) | Proposed; sensor provisional |
| O10 | left_foot_contact | bool | 1 | config.sensors foot_contact_left (left_foot_link); MJCF touch name="foot_contact_left" site="foot_contact_left_site" | Maps to existing element |
| O11 | right_foot_contact | bool | 1 | config.sensors foot_contact_right (right_foot_link); MJCF touch name="foot_contact_right" site="foot_contact_right_site" | Maps to existing element |
| O12 | head_camera_left | image (H,W,C) | - | config.sensors camera_head_left (head); MJCF camera name="camera_head_left" fovy="60" | requires future implementation (camera exposes no numeric reading in current bridge; vision pipeline absent) |
| O13 | head_camera_right | image (H,W,C) | - | config.sensors camera_head_right (head); MJCF camera name="camera_head_right" fovy="60" | requires future implementation (same as O12) |

Observation vector size (numeric, excluding images): O1-O8 = 25 + 25 + 3 + 4 + 3 + 3 + 3 + 3 = 69 floats, plus O10/O11 booleans, plus O9.
Cameras (O12/O13) are separate image observations when implemented.

All sensor values are provisional: simulation/sensors/sensor_models.py carries PROVENANCE.classification = provisional,
supplier_data = False, with a documented replacement trigger.

## 2.2 Proposed action space

| # | Field | Shape/dtype | Units | Source / model element | Status |
|---|---|---|---|---|---|
| A1 | joint_torque_command | [25] float | N*m | config.joints[*].torque_max_nm; MJCF 25 motor actuators (..._actuator, ctrlrange/forcerange = +/- torque_max_nm, gear 1.0), written to data.ctrl via apply_actuator_variation_to_command before mj_step | Maps to existing element |
| A2 | root_position_command | [3] float | m | MJCF freejoint root on pelvis - no actuator, damping_root_free_joint = 0.0 | requires future implementation (root is free-joint only; not directly actuated) |
| A3 | root_orientation_command | [4] float | 1 | Same as A2 | requires future implementation |
| A4 | grasp / end-effector command | - | - | No end-effector/grasp actuator in config.joints or MJCF actuator block | requires future implementation (grasp_site absent - product_readiness_audit finding F26) |

Action vector size: A1 = 25 floats (N*m), one per hinge joint in config order. A2-A4 are not part of the base action space until
implemented.

Actuation is PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS, source ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA (config actuation),
gear_ratio 1.0, per-joint kp/kv/armature/damping. No hardware selected; not supplier data.

---

# 3. Proposed API contract

The interface is a minimal, gymnasium-style environment contract over the MuJoCo model. Method signatures are proposed and are written
to be implementable and testable against simulation/mujoco/atlas01.xml (read-only).

## 3.1 Methods

reset(options=None) -> (observation, info)

- Resets the simulation to the zero configuration (standing; all hinged joints at 0 rad; pelvis at zero pose).
- Records reproducibility metadata in info: config sha256 of requirements/atlas01_config.json, MuJoCo version,
  simulation_defaults.timestep_s (0.002 s), gravity_m_s2 (9.81), integrator (implicitfast), floor friction ([1.0, 0.5, 0.1]),
  episode seed, scenario id (if provided).
- Accepts optional options: {seed, scenario_id, initial_pose}; initial_pose is PROPOSED and defaults to zero pose.
- Returns initial observation (section 2.1) and info dict.

step(action) -> (observation, reward, terminated, truncated, info)

- action: joint_torque_command[25] in N*m (section 2.2).
- Applies proposed safety clip to per-joint torque_max_nm (section 6), then optional actuator-variation scaling, then writes to
  data.ctrl.
- Calls mj_step once at simulation_defaults.timestep_s (0.002 s).
- Reads sensors and assembles observation (section 2.1).
- Computes proposed reward (section 4).
- Evaluates proposed terminated / truncated (section 4).
- Returns (observation, reward, terminated, truncated, info) where info carries per-step metrics (pelvis z, tilt, contact, utilisation,
  hinge speed, joint-limit violation, command/applied excess) matching requirements/scenarios/* acceptance-rule metric names.

## 3.2 Episode configuration (proposed)

| Field | Proposed value | Source / basis |
|---|---|---|
| timestep_s | 0.002 | config.simulation_defaults.timestep_s |
| gravity_m_s2 | 9.81 (vector 0 0 -9.81) | config.simulation_defaults.gravity_m_s2; MJCF option gravity |
| integrator | implicitfast | config.simulation_defaults.integrator; MJCF option integrator |
| floor_friction | [1.0, 0.5, 0.1] | config.simulation_defaults.floor_friction; MJCF floor geom friction="1 0.5 0.1" |
| max_episode_steps | PROPOSED (e.g. 5000 for 10.0 s) | Mirrors requirements/scenarios/nominal.json acceptance steps_completed == 5000 (duration_s 10.0 / timestep_s 0.002) |
| episode_seed | integer, caller-provided | Scenario seeds lists (e.g. [0] nominal; [0..19] F2-F6) |
| scenario_id | from requirements/scenarios/*.json | F1 nominal ... F6 combined_uncertainty |

## 3.3 Reproducibility (proposed)

Each episode info / run record must capture:

- config_sha256: sha256 of requirements/atlas01_config.json at scenario creation time (same guard as requirements/scenarios/schema.json:
  config_hash pattern ^[0-9a-f]{64}$, fails on mismatch / config drift). Also carried in the MJCF banner (simulation/mujoco/atlas01.xml
  line 2).
- mujoco_version: MuJoCo library version used at runtime.
- timestep_s: 0.002.
- seed: integer episode seed.
- simulation_only: true: marker that results are simulation-only (all scenario files set simulation_only: true).

These thresholds and seeds must be fixed before execution and never tuned after seeing results (principle from
requirements/scenarios/nominal.json notes).

---

# 4. Reward and termination design (PROPOSED)

All reward terms, weights, thresholds, and time horizons below are PROPOSED placeholders. They are not tuned, not validated, and not
physical claims. They are listed so the interface has a concrete place to plug them in.

## 4.1 Proposed reward terms

| Term | Proposed form | Basis / source | Status |
|---|---|---|---|
| r_upright | negative torso/pelvis tilt (rad) from IMU (O8/O9) | Encourages standing; scenario pelvis_max_tilt_deg <= 5.0, torso_max_tilt_deg <= 5.0 | PROPOSED |
| r_height | negative abs(pelvis_z - standing_height) | Nominal pelvis z mean ~0.899785 m (Mission 002); MJCF zero-pose comment z = 0.9 m | PROPOSED |
| r_progress | forward (+X) pelvis velocity toward locomotion target | config.design_targets.locomotion_speed_target_m_s = 0.5 | PROPOSED (locomotion not yet implemented) |
| r_effort | negative sum of squared normalised torque (|command| / torque_max_nm) | Scenario max_utilisation_window <= 0.8 of torque_max_nm | PROPOSED |
| r_contact | both-feet contact fraction; foot-slip penalty | Scenario both_feet_contact_fraction >= 0.95, foot_slip_m <= 0.02 | PROPOSED |
| r_limits | negative joint-limit proximity / violation | config.joints[*].limit_rad; scenario max_joint_limit_violation_rad <= 0.001 | PROPOSED |

Reward = weighted sum of terms. Weights are PROPOSED and TBD by the implementer (A2/A3).

## 4.2 Proposed termination / truncation

| Signal | Proposed condition | Basis / source | Status |
|---|---|---|---|
| terminated (fall) | pelvis_z below a fall threshold | Nominal pelvis z ~0.9 m; PROPOSED threshold TBD | PROPOSED |
| terminated (limit violation) | joint-limit violation > tolerance | max_joint_limit_violation_rad <= 0.001 rad (scenarios) | PROPOSED |
| terminated (non-foot contact) | any non-foot floor contact | Scenario non_foot_floor_contact_steps_window <= 0 | PROPOSED |
| truncated | step_count >= max_episode_steps | steps_completed == 5000 (nominal 10.0 s) | PROPOSED |

Failure classification (per-scenario success rate + failure reason) should follow the Mission 007 robustness discipline: per-scenario
rate and failure reason, no aggregate-only percentage, thresholds frozen before evaluation. This interface spec does not execute those
tests.

---

# 5. Scenario definitions

Required training scenarios and their mapping to requirements/scenarios/. Files F2-F6 are uncertainty variations applicable to standing;
they do not themselves define new locomotive/manipulation tasks.

| Scenario | Mapping to requirements/scenarios/ | Notes |
|---|---|---|
| Standing | nominal.json (F1) | 10.0 s standing hold at zero pose, no parameter variation, seeds [0], 5000 steps; acceptance rules are the Mission 002 standing criteria (control/standing.py STANDING_CRITERIA). simulation_only: true. |
| Balance recovery | No scenario file yet - PROPOSED | Mission 003 balance/recovery area (control/balance.py). Venue candidate: M8 residential environment (simulation/environments/residential.py, A2 - DO NOT TOUCH). Disturbance-rejection thresholds and seeds TBD. |
| Basic locomotion | No scenario file yet - PROPOSED | Speed target from config.design_targets.locomotion_speed_target_m_s = 0.5 m/s. Requires forward-motion task and reward (r_progress) not yet defined. |
| Later manipulation | No scenario file yet - PROPOSED | Payload target from config.design_targets.payload_per_hand_kg = 3.0. Requires grasp_site / end-effector frame (absent - audit finding F26) and manipulation task not yet defined. |

Uncertainty families (reuse with any of the above once tasks exist):

- actuator_variation.json (F2): actuator +/-10% torque_max_nm on all joints; 20 seeds [0..19]; torque and speed limits enforced.
- sensor_variation.json (F3): sensor noise 0.02 rad gaussian, bias 0.005, update rate 200 Hz, dropout 0.01 on imu_torso,
  foot_contact_left, foot_contact_right; 20 seeds.
- terrain_variation.json (F4): friction [0.6, 1.4], slope [-2.0, 2.0] deg, geometry flat_plane, payload [0.0, 5.0] kg; 20 seeds.
- delay_variation.json (F5): control delay requested [1, 5, 10, 20] ms at timestep_s 0.002; documented actual timesteps [0, 2, 5, 10]
  (quantization); 20 seeds.
- combined_uncertainty.json (F6): simultaneous actuator + sensor + delay + terrain uncertainty; 20 seeds.

All scenario files declare simulation_only: true and the same config_hash (drift guard per schema.json).

---

# 6. Safety constraints (PROPOSED, pending supplier data)

All limits below are read from requirements/atlas01_config.json and reflected in simulation/mujoco/atlas01.xml. Actuation is
PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS (source ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA); these constraints are PROPOSED
and must be re-verified against supplier data via the documented replacement trigger before any hardware use.

## 6.1 Torque limits (per joint, N*m)

One motor per hinge joint with ctrlrange / forcerange = +/- config.joints[*].torque_max_nm. Representative values: neck 5, wrist 8,
waist 60, shoulder pitch 40, shoulder roll 30, shoulder yaw 20, elbow 30, hip yaw 60, hip roll 120, hip pitch 150, knee pitch 150, ankle
pitch 100, ankle roll 50 (same left/right). Full table is in config.joints (25 entries) and the MJCF actuator block.

Proposed safety rejection on every action:

If |command[i]| > torque_max_nm[i], the action is rejected with ValueError before any simulation advancement. Actions are rejected, not silently clipped. Rejected actions leave the simulation state unchanged and return no observation. The caller must resubmit within per-joint torque limits.

## 6.2 Velocity limits (per joint, rad/s)

config.joints[*].velocity_max_rad_s (12 rad/s for arm/leg hinges; 10 rad/s for ankle roll; 4-6 rad/s for waist/neck). Proposed guard:
zero the torque component that would increase speed when a joint is at its velocity limit in the torque direction (mirrors
actuator_models.verify_limits_enforced at-limit speed guard). max_hinge_speed_excess_over_velocity_max_rad_s <= 1e-9 (scenario
tolerance).

## 6.3 Joint position limits (per joint, rad)

config.joints[*].limit_rad, enforced by MJCF joint range="lo hi" with compiler autolimits="true". Proposed violation tolerance <= 0.001
rad outside limit_rad (scenario max_joint_limit_violation_rad).

## 6.4 Safety clipping summary (PROPOSED)

1. Reject action with ValueError if any |command[i]| > torque_max_nm[i] (section 6.1). Actions are rejected, not clipped.
2. Actuator-variation scaling (apply_actuator_variation_to_command) is a documented future hook, not wired into step(); it is not applied before data.ctrl in the current implementation (see simulation/training/mujoco_env.py module header lines 38-39).
3. MuJoCo clamps applied force to the (possibly varied) actuator force range.
4. Controller-level at-limit speed guard zeros torque driving a joint past velocity_max_rad_s.
5. MJCF joint range clamps position to limit_rad.

None of the above is supplier-verified. The replacement trigger in config.actuation / simulation/actuators/actuator_models.py
(_PROVENANCE) and in simulation/sensors/sensor_models.py (_PROVENANCE) governs when assumed values are replaced.

---

# 7. MuJoCo / Isaac Lab integration strategy

## 7.1 MuJoCo (primary, present)

The interface is implemented against the generated simulation/mujoco/atlas01.xml via the MuJoCo Python API (MjModel / MjData, mj_step).
The model is read-only on disk; in-memory actuator/sensor variation (Mission 004 Tasks 6/7) may be applied without editing the MJCF.
This path is the only one with file-level evidence in the repo.

## 7.2 Isaac Lab (proposed, not tested)

IsaacLab/ exists as an empty directory (product_readiness_audit G5). No Isaac Lab integration exists in the repo, and no MuJoCo-to-
Isaac-Lab compatibility is claimed. If Isaac Lab is adopted later:

- The same reset()/step() contract (section 3) and observation/action spaces (section 2) are kept so the policy contract is stable
  across backends.
- A thin backend adapter isolates simulator-specific code (model load, step, sensor read, data.ctrl write). MuJoCo is the adapter
  implemented now; an Isaac Lab adapter would be added later, behind the same interface.
- Each backend must independently demonstrate reproducibility (config sha256, timestep, seed) before results are compared across
  backends.

## 7.3 Abstraction layer concept (PROPOSED)

+------------------+      reset()/step(action)       +---------------------+
| Policy / trainer | <==============================>| Environment interface |
+------------------+   (observation, reward, term,   +---------------------+
                                     trunc, info)        |                    |
                                                         |  backend adapter   |
                                                         |  (MuJoCo now;      |
                                                         |  Isaac Lab later)  |
                                                         +----------+---------+
                                                                    |
                                                            MuJoCo model (read-only)

The adapter boundary keeps the policy contract simulator-agnostic while each backend owns physics fidelity, sensor modeling, and
reproducibility evidence. This is a concept only; it is not implemented.

---

# 8. Implementation sequence (ordered)

1. Review and approve this spec (Coordinator). No code changes.
2. Implement the MuJoCo-backed environment wrapper with reset()/step() per section 3, observation/action per section 2, safety clipping
   per section 6, reproducibility capture per section 3.3. Reads only from requirements/atlas01_config.json and
   simulation/mujoco/atlas01.xml; does not modify canonical files.
3. Wire the scenario runner to emit observations/actions through the interface (requirements/scenarios/* + schema.json, P3 G18 from
   product_readiness_audit).
4. Prototype reward and termination terms (section 4) as PROPOSED, flagged for tuning; not used for physical claims.
5. Integrate M8 residential environment (simulation/environments/residential.py, build_residential_worldbody /
   load_residential_environment / RESIDENTIAL_ASSUMPTIONS) as an optional venue for balance recovery and indoor scenarios. Dependency:
   A2's M8 must land first. This spec does not touch M8 files.
6. Integrate M9 robot integration (A3) for hardware deployment, grasp_site / end-effector frame (audit F26), and root actuation (audit
   F27). Dependency: A3's M9 must land first. Out of scope of this simulation interface.
7. Replace assumed actuation/sensor parameters via the documented replacement triggers once supplier data and hardware selection exist
   (config actuation status PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS; _PROVENANCE in actuator_models.py and sensor_models.py).
8. (Optional) Add Isaac Lab backend behind the abstraction layer (section 7), only after the MuJoCo backend is proven and
   reproducibility is demonstrated. No compatibility claimed today.
9. Physical validation campaign (separate from this interface; simulation is not physical validation).

Dependencies on M8/M9 are clearly identified in steps 5-6; this spec creates no dependency on them for the MuJoCo standing interface
(step 2 works with the canonical floor plane only).

---

# 9. Open questions and dependencies

| Item | Why it blocks / matters | Dependency |
|---|---|---|
| Residential environment (M8) | Balance recovery and indoor venues need simulation/environments/residential.py; not part of this spec. | A2's M8 - DO NOT TOUCH; lands before step 5. |
| Robot integration (M9) | Hardware deployment, grasp site / end-effector frame (F26), root actuation (F27) are outside the simulation interface. | A3's M9 - DO NOT TOUCH; lands before step 6. |
| Supplier-verified actuator data | Actuation is PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS, not supplier data; no hardware selected. | Hardware selection + replacement trigger (config actuation). |
| Supplier-verified sensor data | Sensor imperfection parameters are provisional (supplier_data = False); no manufacturer specification exists. | Hardware selection + replacement trigger (sensor_models.py). |
| Physical validation | All standing/balance evidence is simulation-internal (Mission 002); a simulation is not physical validation. | Separate physical validation test campaign; not part of this interface. |
| Grasp site / end-effector frame | Absent from config.joints and MJCF actuator block (audit F26); required for manipulation. | Requires new model element - additive only, future work. |
| Camera vision pipeline | Cameras expose no numeric reading in the current bridge; images (O12/O13) require future implementation. | Future sensor/bridge work. |
| Isaac Lab availability / licensing | IsaacLab/ empty; MuJoCo is a third-party dependency needing license review for redistribution (product_readiness_audit F18/G10). | Not evaluated in this spec; no compatibility claimed. |
| Reward weights and termination thresholds | All PROPOSED and TBD; must be fixed before evaluation and never tuned after seeing results. | Implementer (A2/A3) pre-registration. |

---

# Traceability and audit boundary

- Single source of truth: requirements/atlas01_config.json (units, frames, joints, limits, torque/velocity, actuation, sensors, simulation
  defaults, design targets).
- Generated model: simulation/mujoco/atlas01.xml (carries config sha256 banner; freejoint root; imu_torso_site; cameras; foot touch
  sites; 25 motors; floor friction).
- Actuator model: simulation/actuators/actuator_models.py (data.ctrl before mj_step; provisional).
- Sensor model: simulation/sensors/sensor_models.py (bridge readings pelvis_tilt_deg, torso_tilt_deg, left_foot_contact,
  right_foot_contact; provisional).
- Scenarios: requirements/scenarios/{nominal,actuator_variation,sensor_variation,terrain_variation,delay_variation,
  combined_uncertainty,schema}.json.
- Product-readiness audit: docs/K1/product_readiness_audit.md (blocker G2, gaps F10-F11, F26, F27).
- K1 conventions: K1/research/audit.md (additive-only; read-only; simulation is not physical validation).

Audit boundary: This document is the only file created or modified. It is read-only with respect to the canonical robot, actuators,
controller, simulation environments, and configuration. It does not touch A2's M8 (simulation/environments/residential.py) or A3's M9
robot-integration files. No commits, pushes, or merges are performed. No compatibility is claimed without file-level evidence cited above.
No standard ID, measurement, tolerance, or actuator/sensor spec is invented; every numeric value cited is present in the repository or
explicitly marked PROPOSED / requires future implementation.