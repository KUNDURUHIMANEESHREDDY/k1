# ATLAS-01 Joint & Interface Specification

Status: PROVISIONAL_DIGITAL_PROTOTYPE — derived from `requirements/atlas01_config.json` and `robot-description/urdf/atlas01.urdf`. Read-only sources; this document does not modify them.

## Scope

This register documents every joint in the ATLAS-01 digital model: the 25 actuated revolute joints (the approved DoF target) and the floating root joint (`world` → `pelvis`, 6 unactuated DoFs) separately. It is the single authoritative interface reference for downstream mechanical tasks: mass budget, actuator mounting, and interference report.

Open Mission 005 decisions (A1–A5) are preserved untouched; no new DoFs are added and no physical actuators are selected.

## Conventions

- **Units:** SI — metres, kilograms, radians, seconds, newtons, N*m, rad/s (DD-02).
- **Frame convention:** Right-handed, +X forward, +Y robot-left, +Z up, ground plane at z = 0 (DD-02).
- **Root link:** `pelvis`, floating base; its height above ground (0.900 m) is derived from leg geometry, not typed in (DD-02).
- **One link per actuated DoF** (DD-03): each joint produces its own child link carrying that DoF's actuator-module mass.
- **Mirror rule (DD-05):** for every left/right pair, `axis_right = (-ax, ay, -az)` and `origin_y_right = -origin_y_left`, with identical limits. Verified against `scripts/validate_config.py` `check_mirror` — all 11 pairs PASS.
- **Limits:** radians are authoritative; degrees shown for convenience (`deg = rad × 180/π`).
- **Zero pose:** standing, legs extended, arms hanging, head upright, every hinge at 0 rad.

## Joint count

| Category | Count | DoFs | Notes |
|---|---|---|---|
| Actuated revolute joints | 25 | 25 | waist 1, neck 2, arms 10, legs 12 |
| Floating root joint | 1 | 6 | unactuated; `world` → `pelvis` |
| **Total URDF joints** | **26** | **31** | validated by `scripts/validate_config.py` (links=26 incl. `world`, joints=25) |

Approved DoF target: 25 actuated (met exactly; `check_dof` PASS).

## Floating root joint (unactuated, documented separately)

| Field | Value |
|---|---|
| Name | `root` |
| Type | floating |
| Parent | `world` (virtual link, URDF-only; MuJoCo imports as free joint) |
| Child | `pelvis` |
| Origin | n/a (floating joint; no fixed origin) |
| Axis | n/a (6 unconstrained DoFs) |
| Limits | n/a (floating joint; initial pose set by simulator, not by URDF) |
| Effort | n/a |
| Velocity | n/a |
| Actuated? | No — excluded from the 25 DoF target |

## Actuated joint register (25 revolute joints)

### Waist (1 joint)

| Joint | Type | Parent → child | Origin (m) | Axis | Limits (rad) | Limits (deg) | Effort (N*m) | Velocity (rad/s) | Group |
|---|---|---|---|---|---|---|---|---|---|
| `waist_yaw` | revolute | `pelvis` → `torso_link` | [0, 0, 0.05] | [0, 0, 1] | [-0.79, 0.79] | [-45.3°, 45.3°] | 60 | 4 | waist |

### Neck (2 joints)

| Joint | Type | Parent → child | Origin (m) | Axis | Limits (rad) | Limits (deg) | Effort (N*m) | Velocity (rad/s) | Group |
|---|---|---|---|---|---|---|---|---|---|
| `neck_yaw` | revolute | `torso_link` → `neck_link` | [0, 0, 0.49] | [0, 0, 1] | [-1.22, 1.22] | [-69.9°, 69.9°] | 5 | 6 | neck |
| `neck_pitch` | revolute | `neck_link` → `head` | [0, 0, 0] | [0, 1, 0] | [-0.79, 0.70] | [-45.3°, 40.1°] | 5 | 6 | neck |

### Right arm (5 joints)

| Joint | Type | Parent → child | Origin (m) | Axis | Limits (rad) | Limits (deg) | Effort (N*m) | Velocity (rad/s) | Group |
|---|---|---|---|---|---|---|---|---|---|
| `right_shoulder_pitch` | revolute | `torso_link` → `right_shoulder_link` | [0, -0.2, 0.435] | [0, -1, 0] | [-0.87, 2.79] | [-49.9°, 159.9°] | 40 | 12 | arm_right |
| `right_shoulder_roll` | revolute | `right_shoulder_link` → `right_shoulder_roll_link` | [0, 0, 0] | [-1, 0, 0] | [-0.35, 2.62] | [-20.1°, 150.1°] | 30 | 12 | arm_right |
| `right_shoulder_yaw` | revolute | `right_shoulder_roll_link` → `right_upper_arm_link` | [0, 0, 0] | [0, 0, -1] | [-1.22, 1.22] | [-69.9°, 69.9°] | 20 | 12 | arm_right |
| `right_elbow_pitch` | revolute | `right_upper_arm_link` → `right_forearm_link` | [0, 0, -0.3] | [0, -1, 0] | [0, 2.53] | [0°, 145.0°] | 30 | 12 | arm_right |
| `right_wrist_roll` | revolute | `right_forearm_link` → `right_hand_link` | [0, 0, -0.27] | [0, 0, -1] | [-1.57, 1.57] | [-90.0°, 90.0°] | 8 | 12 | arm_right |

### Left arm (5 joints)

| Joint | Type | Parent → child | Origin (m) | Axis | Limits (rad) | Limits (deg) | Effort (N*m) | Velocity (rad/s) | Group |
|---|---|---|---|---|---|---|---|---|---|
| `left_shoulder_pitch` | revolute | `torso_link` → `left_shoulder_link` | [0, 0.2, 0.435] | [0, -1, 0] | [-0.87, 2.79] | [-49.9°, 159.9°] | 40 | 12 | arm_left |
| `left_shoulder_roll` | revolute | `left_shoulder_link` → `left_shoulder_roll_link` | [0, 0, 0] | [1, 0, 0] | [-0.35, 2.62] | [-20.1°, 150.1°] | 30 | 12 | arm_left |
| `left_shoulder_yaw` | revolute | `left_shoulder_roll_link` → `left_upper_arm_link` | [0, 0, 0] | [0, 0, 1] | [-1.22, 1.22] | [-69.9°, 69.9°] | 20 | 12 | arm_left |
| `left_elbow_pitch` | revolute | `left_upper_arm_link` → `left_forearm_link` | [0, 0, -0.3] | [0, -1, 0] | [0, 2.53] | [0°, 145.0°] | 30 | 12 | arm_left |
| `left_wrist_roll` | revolute | `left_forearm_link` → `left_hand_link` | [0, 0, -0.27] | [0, 0, 1] | [-1.57, 1.57] | [-90.0°, 90.0°] | 8 | 12 | arm_left |

### Right leg (6 joints)

| Joint | Type | Parent → child | Origin (m) | Axis | Limits (rad) | Limits (deg) | Effort (N*m) | Velocity (rad/s) | Group |
|---|---|---|---|---|---|---|---|---|---|
| `right_hip_yaw` | revolute | `pelvis` → `right_hip_yaw_link` | [0, -0.1, 0] | [0, 0, -1] | [-0.61, 0.61] | [-35.0°, 35.0°] | 60 | 12 | leg_right |
| `right_hip_roll` | revolute | `right_hip_yaw_link` → `right_hip_roll_link` | [0, 0, 0] | [-1, 0, 0] | [-0.35, 0.79] | [-20.1°, 45.3°] | 120 | 12 | leg_right |
| `right_hip_pitch` | revolute | `right_hip_roll_link` → `right_thigh_link` | [0, 0, 0] | [0, -1, 0] | [-0.52, 2.09] | [-29.8°, 119.7°] | 150 | 12 | leg_right |
| `right_knee_pitch` | revolute | `right_thigh_link` → `right_shin_link` | [0, 0, -0.44] | [0, 1, 0] | [0, 2.35] | [0°, 134.6°] | 150 | 12 | leg_right |
| `right_ankle_pitch` | revolute | `right_shin_link` → `right_ankle_link` | [0, 0, -0.4] | [0, -1, 0] | [-0.79, 0.44] | [-45.3°, 25.2°] | 100 | 12 | leg_right |
| `right_ankle_roll` | revolute | `right_ankle_link` → `right_foot_link` | [0, 0, 0] | [-1, 0, 0] | [-0.44, 0.44] | [-25.2°, 25.2°] | 50 | 10 | leg_right |

### Left leg (6 joints)

| Joint | Type | Parent → child | Origin (m) | Axis | Limits (rad) | Limits (deg) | Effort (N*m) | Velocity (rad/s) | Group |
|---|---|---|---|---|---|---|---|---|---|
| `left_hip_yaw` | revolute | `pelvis` → `left_hip_yaw_link` | [0, 0.1, 0] | [0, 0, 1] | [-0.61, 0.61] | [-35.0°, 35.0°] | 60 | 12 | leg_left |
| `left_hip_roll` | revolute | `left_hip_yaw_link` → `left_hip_roll_link` | [0, 0, 0] | [1, 0, 0] | [-0.35, 0.79] | [-20.1°, 45.3°] | 120 | 12 | leg_left |
| `left_hip_pitch` | revolute | `left_hip_roll_link` → `left_thigh_link` | [0, 0, 0] | [0, -1, 0] | [-0.52, 2.09] | [-29.8°, 119.7°] | 150 | 12 | leg_left |
| `left_knee_pitch` | revolute | `left_thigh_link` → `left_shin_link` | [0, 0, -0.44] | [0, 1, 0] | [0, 2.35] | [0°, 134.6°] | 150 | 12 | leg_left |
| `left_ankle_pitch` | revolute | `left_shin_link` → `left_ankle_link` | [0, 0, -0.4] | [0, -1, 0] | [-0.79, 0.44] | [-45.3°, 25.2°] | 100 | 12 | leg_left |
| `left_ankle_roll` | revolute | `left_ankle_link` → `left_foot_link` | [0, 0, 0] | [1, 0, 0] | [-0.44, 0.44] | [-25.2°, 25.2°] | 50 | 10 | leg_left |

## Mirror-pair verification (DD-05)

All 11 left/right pairs verified against `scripts/validate_config.py` `check_mirror`: **PASS**.

| Left joint | Right joint | Axis mirror `(-ax, ay, -az)` | Origin y mirror | Limits identical | Torque identical | Velocity identical | Child link mass identical | Result |
|---|---|---|---|---|---|---|---|---|
| left_shoulder_pitch | right_shoulder_pitch | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_shoulder_roll | right_shoulder_roll | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_shoulder_yaw | right_shoulder_yaw | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_elbow_pitch | right_elbow_pitch | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_wrist_roll | right_wrist_roll | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_hip_yaw | right_hip_yaw | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_hip_roll | right_hip_roll | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_hip_pitch | right_hip_pitch | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_knee_pitch | right_knee_pitch | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_ankle_pitch | right_ankle_pitch | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| left_ankle_roll | right_ankle_roll | PASS | PASS | PASS | PASS | PASS | PASS | PASS |

## Source consistency findings

| Source | Field compared | Result |
|---|---|---|
| `requirements/atlas01_config.json` (sha256 `83f65fb7d012...`) vs URDF | 25 joint names, parents, children, origins, axes, limits, effort, velocity | Match — joint-by-joint identical |
| URDF vs `documentation/validation/validation_report.md` | 16/16 checks PASS; dof=25/target=25; mirror=11 pairs PASS; mass=47.30 kg within 55 kg budget | Match |
| `scripts/generate_models.py --check` | Generated files (URDF, MJCF, CAD spec) vs config sha256 | "up to date: 3 generated files match config sha256" — no canonical drift |
| URDF vs config `actuation` block | 25 joints covered exactly once; gear_ratio=1.0 | Match |

## Missing or ambiguous specifications

| Item | Status | Disposition |
|---|---|---|
| Floating root initial pose | Simulator-set, not in URDF | By design (URDF has no floating base; MuJoCo imports as free joint). Not a gap. |
| Root joint origin/axis/limits/effort/velocity | n/a for floating joint | Correctly n/a; documented as such above. |
| Physical actuator selection | TBD per DD-13 (`PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`, simulation placeholders only) | Not selected; no supplier data. Out of scope for this task. |
| A1 wrist_pitch per arm | Open decision | Untouched; 25 DoF retained. |
| A2 waist pitch/roll | Open decision | Untouched; waist_yaw only. |
| A3 head roll | Open decision | Untouched; neck yaw/pitch only. |
| A4 fingers | Open decision | Hands are single rigid bodies; no finger DoF. |
| A5 foot geometry | Open decision | One rigid box per foot; no toe joint. |

## Decisions preserved

- No canonical configuration, URDF, MJCF, or generated CAD specification modified.
- A1–A5 open decisions untouched; 25-DoF allocation unchanged.
- No physical actuator selected; torque/velocity values are config-sourced sizing targets, not supplier data.
- All values remain provisional estimates (DERIVED_ESTIMATE / PROVISIONAL_ESTIMATE per config validation_state); no measured or validated claims.

## Changed files

| File | Action | Reason |
|---|---|---|
| `docs/mechanical/joint_interface_spec.md` | CREATE | New joint/interface register (this task's only deliverable) |

No canonical files were modified. The file creates no producer/consumer drift: downstream tasks (mass budget, actuator mounting, interference report) consume this register as their interface reference.

## Validation evidence

- `scripts/validate_config.py`: 16/16 checks PASS, exit code 0.
- `scripts/generate_models.py --check`: up to date, no drift.
- `check_mirror`: 11 joint pairs and their links verified PASS.
- `check_dof`: counted=25, target=25 PASS.
- `check_mass_budget`: total=47.30 kg, budget=55.00 kg, headroom=7.70 kg PASS.