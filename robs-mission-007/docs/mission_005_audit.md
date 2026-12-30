# ATLAS-01 Architecture Audit â€” Mission 005 Task 2

**Repository:** `C:/Users/himan/Downloads/robs-mission-005`
**Branch:** `mission-005`
**Base commit (HEAD):** `dbd58d7` (one commit ahead of `main`, whose tip is `bafacb9`; merge-base `mission-005`/`main` = `bafacb9`)
**Working tree:** clean (no modified, staged, or untracked tracked files)
**Release:** `v0.1-alpha` â€” **PROVISIONAL_DIGITAL_PROTOTYPE**; not physically validated, not manufacturing-ready.
**Task type:** Investigation / documentation only. No source code, generated model, canonical config, or existing evidence file was modified.

## 1. Repository state

- Branch: `mission-005`, created from `main` @ `bafacb9` ("Document Mission 002 standing results and reconcile project docs"). HEAD is `dbd58d7` ("feat(balance): add fixed-foot disturbance recovery validation").
- Worktree path: `C:/Users/himan/Downloads/robs-mission-005`.
- `git status --short`: empty (clean tree).
- Mission 003 ("Dynamic Balance and Disturbance Recovery"): reported. Branch `mission-003` created from `main` @ `bafacb9`; evidence in `docs/validation/mission_003_report.md` and `simulation/results/mission_003_baseline.*` / `mission_003_validation.*`; 92 tests passed.
- Mission 002 (nominal standing hold): reported. Evidence in `documentation/validation/mission_002_report.md` and `simulation/results/mission_002_standing.*`; controller `control/standing.py`.
- Mission 004: no report or evidence exists in this repo (no `mission_004_*` files under `documentation/validation/` or `docs/validation/`). Not started / not in scope for this audit.
- `main`: tip `bafacb9`; `mission-005` is exactly one commit ahead (`dbd58d7`). No push, no merge.

## 2. Canonical configuration

Single source of truth (DD-01): `requirements/atlas01_config.json` is the only hand-written definition of the robot. URDF, MJCF and CAD spec are generated, never hand-edited.

- Schema version: `1.0.0`
- Robot: `ATLAS-01`
- Release: `v0.1-alpha`
- Status: `PROVISIONAL_DIGITAL_PROTOTYPE`
- Claim boundary: "Digital engineering model. Not physically validated. Not manufacturing-ready."
- Authority: "Single source of truth. URDF, MJCF, CAD spec and validation reports are generated from this file and must not be hand-edited."
- Units (SI): length m, mass kg, angle rad, time s, force N, torque N*m, angular velocity rad/s.

**Config SHA256:** `83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8`
This same sha256 is embedded in the header comment of every generated file (`atlas01.urdf`, `atlas01.xml`, `atlas01_cad_spec.json`) and is the value `scripts/generate_models.py --check` verifies against.

**Validation state labels** (from `meta.validation_state`, read verbatim from the config):

| Quantity | Label |
|---|---|
| dimensions | `PROVISIONAL_ESTIMATE` |
| masses | `PROVISIONAL_ESTIMATE` |
| inertia_tensors | `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY` |
| joint_limits | `PROVISIONAL_ESTIMATE` |
| actuator_torque | `PROVISIONAL_ESTIMATE_STATIC_LOAD_CASE` |
| actuator_velocity | `PROVISIONAL_ESTIMATE` |
| external_assets | `NONE_PROCEDURAL_PRIMITIVES_ONLY` |

**Design targets** (`design_targets`): height 1.7 m (Â±0.005 m), dof_target 25, mass_budget_kg 55.0, payload_per_hand_kg 3.0, locomotion_speed_target_m_s 0.5, configuration "Bipedal humanoid: 2 legs, 2 arms, torso, head, floating base".

`scripts/validate_config.py`: **16/16 checks passed** (schema, names, graph/tree, dof count, joint axes/limits/torque/velocity, primitive-only geometry, mass budget, standing height, COM band, mirror symmetry, actuator sizing margins, actuation coverage, sensors, claims). No drift.

## 3. Joint allocation table

Total: **25 actuated hinge joints + 1 free root (floating) joint** = 26 joints in URDF/MJCF. The URDF has no native floating base (DD-08); a virtual `world` link is attached to `pelvis` by a URDF `floating` joint, imported by MuJoCo as a free joint. Actuated groups per DD-04: legs 12 + arms 10 + waist 1 + neck 2 = 25.

All values below are as recorded in `requirements/atlas01_config.json` (`joints` array) and emitted verbatim into `robot-description/urdf/atlas01.urdf` (`<limit effort velocity>`) and `simulation/mujoco/atlas01.xml` (`<motor ctrlrange forcerange>`). Gear ratio = 1.0 everywhere (DD-12).

### Legs â€” right (6) | left (6)

| Joint | Parent | Child | Origin (m) | Axis | Limit (rad) | Vel max (rad/s) | Torque max (NÂ·m) | Group | Positive motion |
|---|---|---|---|---|---|---|---|---|---|
| right_hip_yaw | pelvis | right_hip_yaw_link | [0, -0.1, 0] | [0, 0, -1] | [-0.61, 0.61] | 12 | 60 | leg_right | toe-out |
| right_hip_roll | right_hip_yaw_link | right_hip_roll_link | [0, 0, 0] | [-1, 0, 0] | [-0.35, 0.79] | 12 | 120 | leg_right | abduct |
| right_hip_pitch | right_hip_roll_link | right_thigh_link | [0, 0, 0] | [0, -1, 0] | [-0.52, 2.09] | 12 | 150 | leg_right | hip flexion |
| right_knee_pitch | right_thigh_link | right_shin_link | [0, 0, -0.44] | [0, 1, 0] | [0, 2.35] | 12 | 150 | leg_right | knee flexion |
| right_ankle_pitch | right_shin_link | right_ankle_link | [0, 0, -0.4] | [0, -1, 0] | [-0.79, 0.44] | 12 | 100 | leg_right | dorsiflex (toes up) |
| right_ankle_roll | right_ankle_link | right_foot_link | [0, 0, 0] | [-1, 0, 0] | [-0.44, 0.44] | 10 | 50 | leg_right | evert |
| left_hip_yaw | pelvis | left_hip_yaw_link | [0, 0.1, 0] | [0, 0, 1] | [-0.61, 0.61] | 12 | 60 | leg_left | toe-out |
| left_hip_roll | left_hip_yaw_link | left_hip_roll_link | [0, 0, 0] | [1, 0, 0] | [-0.35, 0.79] | 12 | 120 | leg_left | abduct |
| left_hip_pitch | left_hip_roll_link | left_thigh_link | [0, 0, 0] | [0, -1, 0] | [-0.52, 2.09] | 12 | 150 | leg_left | hip flexion |
| left_knee_pitch | left_thigh_link | left_shin_link | [0, 0, -0.44] | [0, 1, 0] | [0, 2.35] | 12 | 150 | leg_left | knee flexion |
| left_ankle_pitch | left_shin_link | left_ankle_link | [0, 0, -0.4] | [0, -1, 0] | [-0.79, 0.44] | 12 | 100 | leg_left | dorsiflex (toes up) |
| left_ankle_roll | left_ankle_link | left_foot_link | [0, 0, 0] | [1, 0, 0] | [-0.44, 0.44] | 10 | 50 | leg_left | evert |

Left/right pairs follow the mirror rule DD-05: `axis_right = (-ax, ay, -az)` and `origin_y_right = -origin_y_left`, identical limits; validator enforces this for all 11 pairs.

### Arms â€” right (5) | left (5)

| Joint | Parent | Child | Origin (m) | Axis | Limit (rad) | Vel max (rad/s) | Torque max (NÂ·m) | Group | Positive motion |
|---|---|---|---|---|---|---|---|---|---|
| right_shoulder_pitch | torso_link | right_shoulder_link | [0, -0.2, 0.435] | [0, -1, 0] | [-0.87, 2.79] | 12 | 40 | arm_right | forward/up |
| right_shoulder_roll | right_shoulder_link | right_shoulder_roll_link | [0, 0, 0] | [-1, 0, 0] | [-0.35, 2.62] | 12 | 30 | arm_right | abduct |
| right_shoulder_yaw | right_shoulder_roll_link | right_upper_arm_link | [0, 0, 0] | [0, 0, -1] | [-1.22, 1.22] | 12 | 20 | arm_right | rotate outward |
| right_elbow_pitch | right_upper_arm_link | right_forearm_link | [0, 0, -0.3] | [0, -1, 0] | [0, 2.53] | 12 | 30 | arm_right | flex |
| right_wrist_roll | right_forearm_link | right_hand_link | [0, 0, -0.27] | [0, 0, -1] | [-1.57, 1.57] | 12 | 8 | arm_right | roll about forearm |
| left_shoulder_pitch | torso_link | left_shoulder_link | [0, 0.2, 0.435] | [0, -1, 0] | [-0.87, 2.79] | 12 | 40 | arm_left | forward/up |
| left_shoulder_roll | left_shoulder_link | left_shoulder_roll_link | [0, 0, 0] | [1, 0, 0] | [-0.35, 2.62] | 12 | 30 | arm_left | abduct |
| left_shoulder_yaw | left_shoulder_roll_link | left_upper_arm_link | [0, 0, 0] | [0, 0, 1] | [-1.22, 1.22] | 12 | 20 | arm_left | rotate outward |
| left_elbow_pitch | left_upper_arm_link | left_forearm_link | [0, 0, -0.3] | [0, -1, 0] | [0, 2.53] | 12 | 30 | arm_left | flex |
| left_wrist_roll | left_forearm_link | left_hand_link | [0, 0, -0.27] | [0, 0, 1] | [-1.57, 1.57] | 12 | 8 | arm_left | roll about forearm |

### Waist (1) | Neck (2)

| Joint | Parent | Child | Origin (m) | Axis | Limit (rad) | Vel max (rad/s) | Torque max (NÂ·m) | Group | Positive motion |
|---|---|---|---|---|---|---|---|---|---|
| waist_yaw | pelvis | torso_link | [0, 0, 0.05] | [0, 0, 1] | [-0.79, 0.79] | 4 | 60 | waist | torso toward robot-left |
| neck_yaw | torso_link | neck_link | [0, 0, 0.49] | [0, 0, 1] | [-1.22, 1.22] | 6 | 5 | neck | head toward robot-left |
| neck_pitch | neck_link | head | [0, 0, 0] | [0, 1, 0] | [-0.79, 0.7] | 6 | 5 | neck | head tips forward (looks down) |

### Root (free) joint

| Joint | Type | Parent | Child | Notes |
|---|---|---|---|---|
| root | floating | world | pelvis | URDF virtual `world` link + `floating` joint; MuJoCo free joint. 6 DoF (3 translation + 3 rotation), unactuated. Initial standing pose set by the simulator, not by the URDF (DD-08). |

Actuation block (`actuation`, status `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`): gear_ratio 1.0 and per-joint assumed `kp_nm_per_rad`, `kv_nms_per_rad`, `armature_kg_m2`, `damping_nms_per_rad`. Joint damping and armature are emitted into the MJCF; `control/standing.py` reads all gains/limits from the config (DD-13). These are simulation control-design placeholders, not supplier data.

## 4. Link inventory

26 links in the canonical config (plus the virtual `world` link in the URDF). One link per actuated DoF (DD-03); each link carries its actuator-module mass and its visual/collision primitives. Visual and collision primitives are identical per link (DD-06, primitive-only). Masses and primitives as recorded in `requirements/atlas01_config.json` (`links` array); totals validated by `scripts/validate_config.py` (total 47.30 kg vs 55.0 kg budget).

| Link | Mass (kg) | Visual primitive (origin) | Collision primitive (origin) | Group |
|---|---|---|---|---|
| pelvis | 5.5 | box [0.2, 0.26, 0.14] ([0,0,0]) | box [0.2, 0.26, 0.14] ([0,0,0]) | waist/root |
| torso_link | 7.5 | box [0.24, 0.3, 0.36] ([0,0,0.2]) | box [0.24, 0.3, 0.36] ([0,0,0.2]) | torso |
| neck_link | 0.5 | cylinder r0.045 len0.04 ([0,0,0.02]) | cylinder r0.045 len0.04 ([0,0,0.02]) | neck |
| head | 2.0 | sphere r0.12 ([0.01,0,0.14]) | sphere r0.12 ([0.01,0,0.14]) | neck |
| right_shoulder_link | 0.8 | sphere r0.055 ([0,0,0]) | sphere r0.055 ([0,0,0]) | arm_right |
| right_shoulder_roll_link | 0.8 | cylinder r0.052 len0.07 ([0,0,-0.035]) | cylinder r0.052 len0.07 ([0,0,-0.035]) | arm_right |
| right_upper_arm_link | 1.3 | cylinder r0.05 len0.24 ([0,0,-0.15]) | cylinder r0.05 len0.24 ([0,0,-0.15]) | arm_right |
| right_forearm_link | 1.2 | cylinder r0.043 len0.22 ([0,0,-0.13]) | cylinder r0.043 len0.22 ([0,0,-0.13]) | arm_right |
| right_hand_link | 0.9 | box [0.1, 0.08, 0.1] ([0,0,-0.05]) | box [0.1, 0.08, 0.1] ([0,0,-0.05]) | arm_right |
| left_shoulder_link | 0.8 | sphere r0.055 ([0,0,0]) | sphere r0.055 ([0,0,0]) | arm_left |
| left_shoulder_roll_link | 0.8 | cylinder r0.052 len0.07 ([0,0,-0.035]) | cylinder r0.052 len0.07 ([0,0,-0.035]) | arm_left |
| left_upper_arm_link | 1.3 | cylinder r0.05 len0.24 ([0,0,-0.15]) | cylinder r0.05 len0.24 ([0,0,-0.15]) | arm_left |
| left_forearm_link | 1.2 | cylinder r0.043 len0.22 ([0,0,-0.13]) | cylinder r0.043 len0.22 ([0,0,-0.13]) | arm_left |
| left_hand_link | 0.9 | box [0.1, 0.08, 0.1] ([0,0,-0.05]) | box [0.1, 0.08, 0.1] ([0,0,-0.05]) | arm_left |
| right_hip_yaw_link | 0.9 | cylinder r0.06 len0.06 ([0,0,-0.03]) | cylinder r0.06 len0.06 ([0,0,-0.03]) | leg_right |
| right_hip_roll_link | 0.9 | cylinder r0.062 len0.06 ([0,0,-0.03]) | cylinder r0.062 len0.06 ([0,0,-0.03]) | leg_right |
| right_thigh_link | 4.0 | cylinder r0.075 len0.36 ([0,0,-0.22]) | cylinder r0.075 len0.36 ([0,0,-0.22]) | leg_right |
| right_shin_link | 3.2 | cylinder r0.058 len0.34 ([0,0,-0.2]) | cylinder r0.058 len0.34 ([0,0,-0.2]) | leg_right |
| right_ankle_link | 0.7 | sphere r0.04 ([0,0,0]) | sphere r0.04 ([0,0,0]) | leg_right |
| right_foot_link | 1.2 | box [0.24, 0.09, 0.06] ([0.02,0,-0.03]) | box [0.24, 0.09, 0.06] ([0.02,0,-0.03]) | leg_right |
| left_hip_yaw_link | 0.9 | cylinder r0.06 len0.06 ([0,0,-0.03]) | cylinder r0.06 len0.06 ([0,0,-0.03]) | leg_left |
| left_hip_roll_link | 0.9 | cylinder r0.062 len0.06 ([0,0,-0.03]) | cylinder r0.062 len0.06 ([0,0,-0.03]) | leg_left |
| left_thigh_link | 4.0 | cylinder r0.075 len0.36 ([0,0,-0.22]) | cylinder r0.075 len0.36 ([0,0,-0.22]) | leg_left |
| left_shin_link | 3.2 | cylinder r0.058 len0.34 ([0,0,-0.2]) | cylinder r0.058 len0.34 ([0,0,-0.2]) | leg_left |
| left_ankle_link | 0.7 | sphere r0.04 ([0,0,0]) | sphere r0.04 ([0,0,0]) | leg_left |
| left_foot_link | 1.2 | box [0.24, 0.09, 0.06] ([0.02,0,-0.03]) | box [0.24, 0.09, 0.06] ([0.02,0,-0.03]) | leg_left |

Inertia tensors and centres of mass are not hand-written; they are derived per DD-07 by spreading each link's declared mass over its collision primitives in proportion to volume (uniform density), combined with the parallel-axis theorem. Labels: `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY`. The test suite asserts positive-definiteness.

Sensors (config `sensors`, 5 declared): `imu_torso` (imu on torso_link), `camera_head_left` / `camera_head_right` (camera on head, look_axis +X, fov_y 60Â°), `foot_contact_left` / `foot_contact_right` (foot_contact on each foot link). Camera origins clear their own link geometry (validator check).

## 5. Geometry and dimensions

All figures from `requirements/atlas01_config.json` and confirmed by `scripts/validate_config.py`:

- Total height target: **1.7 m** (tolerance Â±0.005 m). Derived zero-pose standing height: **1.7000 m** (validated against 1.7 m target Â±0.005 m; PASS).
- Mass budget: **55.0 kg**. Configured/allocated model mass: **47.30 kg** (sum of configured link masses; labeled `PROVISIONAL_ESTIMATE`, not physically measured). Headroom: **7.70 kg**.
- Foot print (each foot, collision box): 0.24 m Ã— 0.09 m (length Ã— width), origin [0.02, 0, -0.03] on its ankle link.
- Support footprint: the two foot boxes span the stance width set by the hip_yaw origins ([0, âˆ“0.1, 0]); feet rest on z = 0 at the zero pose (ground clearance reported as -0.9000 m because the root/free joint places the pelvis at derived hip height).
- Derived COM height at zero pose: **0.8643 m** (computed from collision primitives under DD-07 uniform-density assumption; labeled `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY`). Whole-body COM ratio: **0.508** (allowed band 0.45â€“0.6; PASS). COM xy: (0.0021, 0.0000) m â€” essentially centred.
- Root link (`pelvis`) sits at hip height 0.90 m, *derived* from leg geometry via `atlas_core.root_height_offset`, not typed in (DD-02). Frame convention DD-02: right-handed, +X forward, +Y robot-left, +Z up; origin on the ground plane between the feet at the zero configuration; root link = pelvis, root joint = root (free).
- Zero pose: standing, legs extended, arms hanging at the sides, head upright; every hinged joint at 0 rad.

## 6. Collision policy

**Floor-only robot collision policy (DD-14).** Robot self-collision is disabled for Mission 002; risk R-08 stays OPEN.

- Generated MJCF sets `contype="2"` and `conaffinity="1"` on every robot collision geom; the floor keeps `contype="1"` (`<geom name="floor" type="plane" ... friction="1 0.5 0.1" condim="3"/>`). Visual geoms use `contype="0" conaffinity="0"` (group 2); collision geoms use group 3.
- In URDF there is no contype/conaffinity equivalent; the policy is realised in the MJCF emission (`_mjcf_geom`, `MATERIAL_COLLISION_GROUP = "3"`).
- Zero-pose overlap context (DD-14): non-adjacent link primitives overlap at the zero pose (e.g. hands/forearms through thighs, pelvis and hip links, shoulder and torso). Observed in MuJoCo simulation: **46 robot-robot contacts**, with penetration up to approximately 0.07 m at the zero pose. With robot-robot collision enabled, nominal standing failed at every gain. No geometry, dimension, mass or limit change was made to remove the overlap.
- Consequence: the simulation can pass through poses a real robot could not reach. Recorded as a documented architectural limitation; R-08 open.

## 7. Architectural limitations

- **25-DoF allocation gaps** (DD-04, listed as open decisions in `PRODUCT_REQUIREMENTS.md`, not settled here):
  - No `wrist_pitch` per arm â†’ 1-DoF wrist means no wrist flexion; hand orientation has two free DoF, not three. Adding `wrist_pitch` per arm â†’ 27 DoF, full tool pose.
  - Single-DoF waist (`waist_yaw` only) cannot lean or crouch. Adding waist pitch and roll â†’ 27 DoF.
  - No fingers (no gripper/actuated finger joints); the single wrist DoF is roll about the forearm, which a parallel gripper needs to orient its jaw.
  - No foot/toe joints (feet are rigid boxes; ankle_pitch + ankle_roll are the ankle DoF).
- **No xacro layer** (DD-08): the config is the parametric layer; `robot-description/xacro/` exists only to explain its absence. URDF is plain, generated.
- **Floating base via virtual world link** (DD-08): URDF has no floating base; a virtual `world` link + `floating` joint is emitted, imported by MuJoCo as a free joint. Initial pose set by the simulator.
- **Primitive-only geometry, zero external assets** (DD-06): mannequin, not a product shell; no mesh files, nothing to license/provenance-check.
- **No self-collision** (DD-14, R-08 open): see section 6.
- **No dynamic model / duty cycle / thermal limit / gearbox data** behind the actuator torque figures (DD-10); actuator values are assumed simulation placeholders (DD-13).

## 8. Dependencies

Dependency chain (config â†’ generator â†’ artefacts â†’ validator â†’ controller â†’ tests), with sha256 drift detection:

1. `requirements/atlas01_config.json` (hand-written, sha256 computed by `scripts/atlas_core.py` `config_sha256`).
2. `scripts/generate_models.py` reads the config and emits three artefacts, each stamped with the config sha256:
   - `robot-description/urdf/atlas01.urdf`
   - `simulation/mujoco/atlas01.xml`
   - `mechanical/cad/atlas01_cad_spec.json`
3. `scripts/validate_config.py` validates the config (structure, graph, dof, limits, mass, geometry, symmetry, actuator margins, sensors, claims).
4. `tests/test_models.py` fails if any regenerated file differs from the file on disk (sha256 drift detection; DD-01).
5. `control/standing.py` reads all gains/limits from the config (never duplicated).
6. Tests under `tests/` (110 tests per README) exercise config, kinematics, actuation, standing, balance, models, CAD spec.

`scripts/generate_models.py --check`: **up to date â€” 3 generated files match config sha256 `83f65fb7d012`** (no drift). `python scripts/validate_config.py`: **16/16 checks passed**.

## 9. Unresolved assumptions

Recorded as-is (not resolved in this audit â€” see Failure modes):

- Actuator parameters are provisional: `actuation.status = PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`, source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`; gear_ratio 1.0; per-joint kp/kv/armature/damping are simulation control-design assumptions, not measured, not supplier data, no hardware selected (DD-13).
- Dimensions: `PROVISIONAL_ESTIMATE` (height, all link primitive sizes, joint origins).
- Masses: `PROVISIONAL_ESTIMATE` (per-link masses; total 47.30 kg vs 55.0 kg budget).
- Joint limits: `PROVISIONAL_ESTIMATE` (all `limit_rad` values).
- Actuator torque/velocity: `PROVISIONAL_ESTIMATE_STATIC_LOAD_CASE` / `PROVISIONAL_ESTIMATE` (single-leg static load case, margin factor 2.0; DD-10); no dynamic, duty-cycle, thermal, or gearbox data.
- Inertia: `DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY`; real hardware has non-uniform density, harnesses, connectors, cable routing (DD-07).
- External assets: `NONE_PROCEDURAL_PRIMITIVES_ONLY` (DD-06); no mesh, no license/provenance burden, but the model is a mannequin.
- Floor-only collision policy means the simulation can pass through poses a real robot could not reach; R-08 open (DD-14).

## Files read (exact paths)

- `requirements/atlas01_config.json` (canonical config; SHA256 above)
- `requirements/DESIGN_DECISIONS.md` (DD-01 through DD-14)
- `robot-description/urdf/atlas01.urdf` (generated; header carries config sha256)
- `simulation/mujoco/atlas01.xml` (generated MJCF; header carries config sha256)
- `mechanical/cad/atlas01_cad_spec.json` (generated CAD spec; `source.sha256` matches config)
- `scripts/generate_models.py` (generator; `--check` verifies no drift)
Also consulted (read-only): `scripts/validate_config.py`, `README.md`, `documentation/validation/mission_002_report.md`, `docs/validation/mission_003_report.md`, `documentation/validation/repository_audit.md`, `documentation/validation/validation_report.md`, `requirements/RISK_REGISTER.md`, `requirements/PRODUCT_REQUIREMENTS.md`, `simulation/results/foundational_checks.json`.

## Confirmation

No source files were modified. `requirements/atlas01_config.json`, `robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`, `control/standing.py`, and all Mission 002/003 evidence files are unchanged (`git status` clean). This document is the only file created (`docs/mission_005_audit.md`).

**Pre-flight checks (run after writing, both passed):**
- `python scripts/validate_config.py` â†’ 16/16 checks passed.
- `python scripts/generate_models.py --check` â†’ up to date: 3 generated files match config sha256 `83f65fb7d012`.

No A1â€“A5 recommendations are included here; that is Task 3. No self-collision analysis, collision validation framework, decision register, or implementation changes are included (out of scope).
