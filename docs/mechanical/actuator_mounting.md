# ATLAS-01 Actuator Mounting & Serviceability

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main` (working tree; `agent-2-mass-budget` workstream)
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` — digital engineering model, not physically validated
**Layer status:** ADDITIVE documentation only — does not modify `requirements/atlas01_config.json`, URDF, MJCF, CAD spec, tests, or evidence

---

## 1. Purpose

Per the Agent 2 plan (Task 4): define actuator mounting and serviceability designs per joint, referencing the Task 1 joint interface register (`docs/mechanical/joint_interface_spec.md`) and the existing URDF frames (`robot-description/urdf/atlas01.urdf`).

This document records **mounting concepts and serviceability considerations only**. It does **not** select specific supplier actuators, state prices, or claim measured torque/thermal performance. All actuator parameters are `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` / `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA` per the config (DD-13), and sizing uses the config's stated static load case as a sanity floor (DD-10), not as a specification.

---

## 2. Basis and conventions

**Sources (read-only):**
- `requirements/atlas01_config.json` — `actuation.joints[*]` (kp, kv, armature, damping per joint) and `joints[*].torque_max_nm` / `velocity_max_rad_s` (declared effort and velocity limits).
- `docs/mechanical/joint_interface_spec.md` — joint register (25 actuated revolute joints + floating root), mirror rule DD-05, one link per actuated DoF DD-03.
- `mechanical/cad/atlas01_mechanical.FCMacro` (Task 3) — per-joint bearing / shaft / mount flange features placed at each joint location at the zero pose.
- `scripts/validate_config.py` `check_torque` — declared torque vs static load case with 2.0x design margin.

**Units:** SI — metres (m), kilograms (kg), radians (rad), newtons (N), N*m, rad/s (DD-02).
**Frame:** right-handed, +X forward, +Y robot-left, +Z up (DD-02).
**Mirror rule:** left/right mounting is mirror-symmetric per DD-05 (`axis_right = (-ax, ay, -az)`, `origin_y_right = -origin_y_left`).

---

## 3. Actuator sizing context (sanity floor, not spec)

The config's `torque_justification` block sizes each joint against a single-leg static support at full forward lean (centre of mass over the toe line), with `design_margin_factor = 2.0` and `default_minimum_torque_nm = 5.0`. `check_torque` passes for all 25 joints (declared torque >= requirement x margin in every case).

Tightest declared-torque margins from `check_torque`:

| Joint | Required x margin (N*m) | Declared (N*m) | Ratio | Basis |
|---|---:|---:|---:|---|
| neck_yaw | 5.00 | 5.0 | 1.00 | minimum |
| neck_pitch | 5.00 | 5.0 | 1.00 | minimum |
| right_ankle_pitch | 92.80 | 100.0 | 1.08 | total_mass |
| left_ankle_pitch | 92.80 | 100.0 | 1.08 | total_mass |
| right_shoulder_pitch | 35.32 | 40.0 | 1.13 | payload |
| left_shoulder_pitch | 35.32 | 40.0 | 1.13 | payload |
| right_wrist_roll | 5.89 | 8.0 | 1.36 | payload |
| left_wrist_roll | 5.89 | 8.0 | 1.36 | payload |
| right_knee_pitch | 74.24 | 150.0 | 2.02 | total_mass |
| left_knee_pitch | 74.24 | 150.0 | 2.02 | total_mass |

**Interpretation:** neck and ankle-pitch joints carry the lowest declared-torque headroom (~1.0–1.08x). Mounting design for these joints should prioritize minimizing structural compliance and lost motion, since there is little declared torque to waste. High-torque leg joints (hip_pitch 150 N*m, knee 150 N*m, hip_roll 120 N*m) dominate the mass budget and mounting stiffness requirements.

**Not claimed:** these ratios are the config's internal consistency check, not a supplier-qualified duty cycle, thermal limit, or lifetime rating.

---

## 4. Mounting concept per joint group

Each joint's actuator mounts between the parent link (fixed reference) and the child link (rotating output), at the joint origin specified in the URDF/config, coaxial with the joint axis. The Task 3 mechanical layer already places a bearing/shaft/mount flange at each joint location; this section assigns an actuator mounting concept to each group.

### Waist (1 joint): waist_yaw
- **Location:** `pelvis` → `torso_link`, origin `[0, 0, 0.05]`, axis `[0, 0, 1]` (yaw about vertical).
- **Declared effort:** 60 N*m, velocity 4 rad/s.
- **Mounting concept:** pancake/axial-flank actuator mounted between pelvis and torso, hollow shaft through the yaw axis to pass waist-level services (wiring, coolant) to the torso. Bearing carries overturning moment from the torso mass (7.50 kg + above).
- **Serviceability:** access from the rear of the pelvis; cable slack loop through the hollow shaft to accommodate continuous yaw.

### Neck (2 joints): neck_yaw, neck_pitch
- **Location:** neck_yaw `torso_link` → `neck_link` origin `[0, 0, 0.49]` axis `[0, 0, 1]`; neck_pitch `neck_link` → `head` origin `[0, 0, 0]` axis `[0, 1, 0]`.
- **Declared effort:** 5 N*m each, velocity 6 rad/s (tightest torque margin in the model, ~1.0x).
- **Mounting concept:** compact low-inertia actuator (direct-drive or low-ratio) at the neck yaw between torso and neck link; neck pitch between neck link and head. Minimize overhung mass on the head (2.00 kg) to preserve the declared torque margin.
- **Serviceability:** neck-pitch actuator accessible by removing the head shell; camera/IMU cables routed with service loops (sensors on `head` and `torso_link`).

### Right arm (5 joints): shoulder_pitch, shoulder_roll, shoulder_yaw, elbow_pitch, wrist_roll
- **Declared effort:** 40 / 30 / 20 / 30 / 8 N*m, velocity 12 rad/s.
- **Mounting concept:** shoulder_pitch mounted on the torso at `[0, -0.2, 0.435]`; shoulder_roll and shoulder_yaw stacked at the shoulder joint; elbow_pitch on the upper arm; wrist_roll at the forearm/hand interface. Wrist declared effort is lowest in the arm chain (8 N*m) — keep wrist actuator mass off the hand (0.90 kg).
- **Serviceability:** shoulder actuators accessible from the torso sides; elbow actuator on the outer upper-arm link; wrist actuator accessible from the forearm end. Mirror layout to the left arm (DD-05): `origin_y` negated, axis x/z signs flipped.

### Left arm (5 joints): mirror of right arm
- Same effort/velocity as right arm. Mounting mirror-symmetric per DD-05 (origin `[0, 0.2, 0.435]` for shoulder_pitch, axis `[1, 0, 0]` for shoulder_roll, etc.).
- Serviceability mirrored correspondingly.

### Right leg (6 joints): hip_yaw, hip_roll, hip_pitch, knee_pitch, ankle_pitch, ankle_roll
- **Declared effort:** 60 / 120 / 150 / 150 / 100 / 50 N*m, velocity 12/12/12/12/12/10 rad/s.
- **Mounting concept:** hip_yaw on the pelvis at `[0, -0.1, 0]`; hip_roll/hip_pitch stacked at the hip; knee_pitch between thigh and shin (largest declared lever in the leg chain, 74.24 N*m required x margin); ankle_pitch between shin and ankle (92.80 N*m required x margin — second-tightest margin after neck); ankle_roll at the foot interface.
- Ankle_pitch carries full single-leg static support with margin — mount stiffness and zero backlash at the ankle are load-path critical.
- **Serviceability:** hip actuators accessible from the pelvis sides; knee actuator on the outer thigh/shin; ankle actuator accessible at the lower shin before the foot.

### Left leg (6 joints): mirror of right leg
- Same effort/velocity. Mounting mirror-symmetric per DD-05 (origin `[0, 0.1, 0]` for hip_yaw, axis `[1, 0, 0]` for hip_roll, etc.).
- Serviceability mirrored correspondingly.

### Floating root joint (world → pelvis): not actuated
- 6 unactuated DoFs; no actuator mounting. The pelvis is the robot's floating base, pose set by the simulator (not by URDF). No serviceability concept applies.

---

## 5. Per-joint mounting summary

| Joint | Declared effort (N*m) | Velocity (rad/s) | Mount parent | Mount concept | Service access |
|---|---:|---:|---|---|---|
| waist_yaw | 60 | 4 | pelvis | axial-flank, hollow shaft | rear pelvis |
| neck_yaw | 5 | 6 | torso_link | compact low-inertia | rear torso |
| neck_pitch | 5 | 6 | neck_link | compact, low head overhung mass | head shell removal |
| right_shoulder_pitch | 40 | 12 | torso_link | torso side mount | torso side |
| right_shoulder_roll | 30 | 12 | right_shoulder_link | stacked at shoulder | shoulder |
| right_shoulder_yaw | 20 | 12 | right_shoulder_roll_link | stacked at shoulder | shoulder |
| right_elbow_pitch | 30 | 12 | right_upper_arm_link | outer upper arm | upper arm |
| right_wrist_roll | 8 | 12 | right_forearm_link | forearm end | forearm end |
| left_shoulder_pitch | 40 | 12 | torso_link | mirror of right | torso side |
| left_shoulder_roll | 30 | 12 | left_shoulder_link | mirror of right | shoulder |
| left_shoulder_yaw | 20 | 12 | left_shoulder_roll_link | mirror of right | shoulder |
| left_elbow_pitch | 30 | 12 | left_upper_arm_link | mirror of right | upper arm |
| left_wrist_roll | 8 | 12 | left_forearm_link | mirror of right | forearm end |
| right_hip_yaw | 60 | 12 | pelvis | pelvic side | pelvis side |
| right_hip_roll | 120 | 12 | right_hip_yaw_link | stacked at hip | hip |
| right_hip_pitch | 150 | 12 | right_hip_roll_link | high-stiffness load path | hip/thigh |
| right_knee_pitch | 150 | 12 | right_thigh_link | outer thigh/shin | thigh/shin |
| right_ankle_pitch | 100 | 12 | right_shin_link | load-path critical, low backlash | lower shin |
| right_ankle_roll | 50 | 10 | right_ankle_link | foot interface | ankle |
| left_hip_yaw | 60 | 12 | pelvis | mirror of right | pelvis side |
| left_hip_roll | 120 | 12 | left_hip_yaw_link | mirror of right | hip |
| left_hip_pitch | 150 | 12 | left_hip_roll_link | mirror of right | hip/thigh |
| left_knee_pitch | 150 | 12 | left_thigh_link | mirror of right | thigh/shin |
| left_ankle_pitch | 100 | 12 | left_shin_link | mirror of right | lower shin |
| left_ankle_roll | 50 | 10 | left_ankle_link | mirror of right | ankle |

---

## 6. Serviceability considerations

- **Cable routing:** every actuated joint needs power + signal cables through its mounting. Hollow shafts (waist) and service loops (neck, wrist, ankle) are recommended so cable flex life is not consumed by joint travel. Declared velocity limits (4–12 rad/s) inform flex-cycle estimates only; no measured cable data exists.
- **Actuator removal:** mounting concepts assume each actuator can be removed without disassembling adjacent links (shoulder from torso side, knee from outer thigh, ankle from lower shin). No fastener patterns or tolerances are specified here (v0.1-alpha non-goal; PRODUCT_REQUIREMENTS.md §4).
- **Thermal:** no measured thermal performance; assumed actuator parameters are control-design placeholders. Mounting concepts assume conductive path from actuator to link structure (aluminium links per Task 2b material assignments) as a passive heat-spreading concept only — not a validated thermal design.
- **Mirror symmetry:** left/right service access is mirror-symmetric per DD-05 so a single service procedure template applies to each pair.

---

## 7. What is NOT claimed / out of scope

- No specific supplier actuator selected (DD-13: assumed parameters are placeholders, not supplier data).
- No prices, lead times, or procurement.
- No measured torque, speed, thermal, or lifetime performance.
- No fastener patterns, tolerances, bearing part numbers, or drawing sheets (v0.1-alpha non-goal; drawings are a future expansion under `mechanical/drawings/`).
- No physical validation (a simulation is not physical validation).
- No changes to `requirements/atlas01_config.json`, URDF, MJCF, CAD spec, tests, or evidence.

---

## 8. Completion gates

| # | Gate | Result |
|---|---|---|
| 1 | Every one of the 25 actuated joints has a mounting concept | PASS — table in §5 covers all 25 |
| 2 | Each concept references the joint register origin/axis/effort/velocity | PASS — values match config and joint_interface_spec.md |
| 3 | Left/right pairs mirror-symmetric per DD-05 | PASS — arm/leg tables mirror; origins and axes negated per rule |
| 4 | Floating root joint documented as unactuated (no mount) | PASS — §4 |
| 5 | Sizing references the config static load case as sanity floor only | PASS — §3, no claim beyond check_torque pass |
| 6 | No supplier selection, prices, or measured performance claimed | PASS — §7 disclaims all |
| 7 | No canonical file modified | PASS — new additive file only |
| 8 | All assumptions labeled (provisional, assumed, concept) | PASS — stated throughout |

---

## 9. Changed files

| File | Action | Reason |
|---|---|---|
| `docs/mechanical/actuator_mounting.md` | CREATE | Actuator mounting & serviceability per joint (this task's only deliverable) |

No canonical files were modified. Downstream consumers: Task 5 (BOM cross-check against these mounting concepts) and Task 8 (acceptance gate: interfaces 100% specified).

---

*This is a digital engineering mounting concept only. A simulation is not physical validation. No physical measurement, hardware test, supplier selection, or manufacturing-readiness claim is made.*
