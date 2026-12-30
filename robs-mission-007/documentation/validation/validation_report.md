# ATLAS-01 configuration validation report

- Config: `requirements/atlas01_config.json` sha256 `83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8`
- Status: `PROVISIONAL_DIGITAL_PROTOTYPE` - Digital engineering model. Not physically validated. Not manufacturing-ready.
- Checks passed: **16/16**

This report proves internal consistency of the canonical configuration.
It is not a physical validation.

## Check results

| Check | Result | Detail |
| --- | --- | --- |
| schema: required fields and SI units declared | PASS | missing top-level=[], missing units=[], malformed links=[], malformed joints=[] |
| names: links and joints are unique | PASS | duplicate links=[], joints=[] |
| graph: single rooted tree, connected and acyclic | PASS | root=pelvis, unknown_links=[], links_with_multiple_parents=[], root_has_parent=False, unreachable_links=[], cycle_detected=False |
| graph: joint count equals link count minus one | PASS | links=26, joints=25 |
| dof: actuated joint count equals design target | PASS | counted=25, target=25; by group: arm_left=5, arm_right=5, leg_left=6, leg_right=6, neck=2, waist=1 |
| joints: unit axes, ordered limits, positive torque and velocity | PASS | checked 25 joints |
| geometry: primitive-only, no external mesh assets | PASS | no mesh references; all geometry is procedural primitives |
| mass: positive link masses within budget | PASS | total=47.30 kg, budget=55.00 kg, headroom=7.70 kg, non_positive=[] |
| geometry: zero-pose standing height equals target | PASS | measured=1.7000 m, target=1.7000 m +/- 0.0050 m, ground_clearance=-0.9000 m |
| mass: whole-body centre of mass inside the expected band | PASS | com_ratio=0.508, allowed=0.45-0.6, com_height=0.8643 m, com_xy=(0.0021, 0.0000) m |
| symmetry: left/right mirror pairs match the mirror rule | PASS | 11 joint pairs and their links verified |
| actuators: declared torque exceeds the static load case with margin | PASS | 25 joints sized against a static load case; margins range 1.00x to 24.00x |
| actuation: config torque motor and joint impedance parameters cover every joint | PASS | 25 joints covered exactly once; all gains, armature and damping finite and positive; gear_ratio=1.0, status=PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS, source=ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA |
| sensors: every sensor references a known link and type | PASS | 5 sensors declared |
| sensors: camera origins clear their own link geometry | PASS | 2 cameras clear of their link primitives |
| claims: config asserts provisional status only | PASS | status=PROVISIONAL_DIGITAL_PROTOTYPE, offending_fields=[] |

## Degrees of freedom by group

| Group | Count | Joints |
| --- | --- | --- |
| arm_left | 5 | left_shoulder_pitch, left_shoulder_roll, left_shoulder_yaw, left_elbow_pitch, left_wrist_roll |
| arm_right | 5 | right_shoulder_pitch, right_shoulder_roll, right_shoulder_yaw, right_elbow_pitch, right_wrist_roll |
| leg_left | 6 | left_hip_yaw, left_hip_roll, left_hip_pitch, left_knee_pitch, left_ankle_pitch, left_ankle_roll |
| leg_right | 6 | right_hip_yaw, right_hip_roll, right_hip_pitch, right_knee_pitch, right_ankle_pitch, right_ankle_roll |
| neck | 2 | neck_yaw, neck_pitch |
| waist | 1 | waist_yaw |
| **total** | **25** | |

## Joint table

| Joint | Parent -> child | Axis | Limits | Torque max (N*m) | Velocity max (rad/s) | Positive motion |
| --- | --- | --- | --- | --- | --- | --- |
| waist_yaw | pelvis -> torso_link | (+0, +0, +1) | [-45 deg, 45 deg] | 60 | 4 | torso rotates toward robot-left |
| neck_yaw | torso_link -> neck_link | (+0, +0, +1) | [-70 deg, 70 deg] | 5 | 6 | head turns toward robot-left |
| neck_pitch | neck_link -> head | (+0, +1, +0) | [-45 deg, 40 deg] | 5 | 6 | head tips forward (looks down) |
| right_shoulder_pitch | torso_link -> right_shoulder_link | (+0, -1, +0) | [-50 deg, 160 deg] | 40 | 12 | arm swings forward and up |
| right_shoulder_roll | right_shoulder_link -> right_shoulder_roll_link | (-1, +0, +0) | [-20 deg, 150 deg] | 30 | 12 | arm abducts away from the body |
| right_shoulder_yaw | right_shoulder_roll_link -> right_upper_arm_link | (+0, +0, -1) | [-70 deg, 70 deg] | 20 | 12 | arm rotates outward about its long axis |
| right_elbow_pitch | right_upper_arm_link -> right_forearm_link | (+0, -1, +0) | [0 deg, 145 deg] | 30 | 12 | elbow flexes |
| right_wrist_roll | right_forearm_link -> right_hand_link | (+0, +0, -1) | [-90 deg, 90 deg] | 8 | 12 | hand rotates about the forearm axis |
| left_shoulder_pitch | torso_link -> left_shoulder_link | (+0, -1, +0) | [-50 deg, 160 deg] | 40 | 12 | arm swings forward and up |
| left_shoulder_roll | left_shoulder_link -> left_shoulder_roll_link | (+1, +0, +0) | [-20 deg, 150 deg] | 30 | 12 | arm abducts away from the body |
| left_shoulder_yaw | left_shoulder_roll_link -> left_upper_arm_link | (+0, +0, +1) | [-70 deg, 70 deg] | 20 | 12 | arm rotates outward about its long axis |
| left_elbow_pitch | left_upper_arm_link -> left_forearm_link | (+0, -1, +0) | [0 deg, 145 deg] | 30 | 12 | elbow flexes |
| left_wrist_roll | left_forearm_link -> left_hand_link | (+0, +0, +1) | [-90 deg, 90 deg] | 8 | 12 | hand rotates about the forearm axis |
| right_hip_yaw | pelvis -> right_hip_yaw_link | (+0, +0, -1) | [-35 deg, 35 deg] | 60 | 12 | leg rotates outward (toe-out) |
| right_hip_roll | right_hip_yaw_link -> right_hip_roll_link | (-1, +0, +0) | [-20 deg, 45 deg] | 120 | 12 | leg abducts away from the midline |
| right_hip_pitch | right_hip_roll_link -> right_thigh_link | (+0, -1, +0) | [-30 deg, 120 deg] | 150 | 12 | thigh swings forward (hip flexion) |
| right_knee_pitch | right_thigh_link -> right_shin_link | (+0, +1, +0) | [0 deg, 135 deg] | 150 | 12 | knee flexes (shin swings backward) |
| right_ankle_pitch | right_shin_link -> right_ankle_link | (+0, -1, +0) | [-45 deg, 25 deg] | 100 | 12 | foot dorsiflexes (toes up) |
| right_ankle_roll | right_ankle_link -> right_foot_link | (-1, +0, +0) | [-25 deg, 25 deg] | 50 | 10 | foot everts (sole rolls outward) |
| left_hip_yaw | pelvis -> left_hip_yaw_link | (+0, +0, +1) | [-35 deg, 35 deg] | 60 | 12 | leg rotates outward (toe-out) |
| left_hip_roll | left_hip_yaw_link -> left_hip_roll_link | (+1, +0, +0) | [-20 deg, 45 deg] | 120 | 12 | leg abducts away from the midline |
| left_hip_pitch | left_hip_roll_link -> left_thigh_link | (+0, -1, +0) | [-30 deg, 120 deg] | 150 | 12 | thigh swings forward (hip flexion) |
| left_knee_pitch | left_thigh_link -> left_shin_link | (+0, +1, +0) | [0 deg, 135 deg] | 150 | 12 | knee flexes (shin swings backward) |
| left_ankle_pitch | left_shin_link -> left_ankle_link | (+0, -1, +0) | [-45 deg, 25 deg] | 100 | 12 | foot dorsiflexes (toes up) |
| left_ankle_roll | left_ankle_link -> left_foot_link | (+1, +0, +0) | [-25 deg, 25 deg] | 50 | 10 | foot everts (sole rolls outward) |

## Link mass table

| Link | Mass (kg) | COM in link frame (m) |
| --- | --- | --- |
| pelvis | 5.50 | (+0.0000, +0.0000, +0.0000) |
| torso_link | 7.50 | (+0.0000, +0.0000, +1.5000) |
| neck_link | 0.50 | (+0.0000, +0.0000, +0.0100) |
| head | 2.00 | (+0.0200, +0.0000, +0.2800) |
| right_shoulder_link | 0.80 | (+0.0000, +0.0000, +0.0000) |
| right_shoulder_roll_link | 0.80 | (+0.0000, +0.0000, -0.0280) |
| right_upper_arm_link | 1.30 | (+0.0000, +0.0000, -0.1950) |
| right_forearm_link | 1.20 | (+0.0000, +0.0000, -0.1560) |
| right_hand_link | 0.90 | (+0.0000, +0.0000, -0.0450) |
| left_shoulder_link | 0.80 | (+0.0000, +0.0000, +0.0000) |
| left_shoulder_roll_link | 0.80 | (+0.0000, +0.0000, -0.0280) |
| left_upper_arm_link | 1.30 | (+0.0000, +0.0000, -0.1950) |
| left_forearm_link | 1.20 | (+0.0000, +0.0000, -0.1560) |
| left_hand_link | 0.90 | (+0.0000, +0.0000, -0.0450) |
| right_hip_yaw_link | 0.90 | (+0.0000, +0.0000, -0.0270) |
| right_hip_roll_link | 0.90 | (+0.0000, +0.0000, -0.0270) |
| right_thigh_link | 4.00 | (+0.0000, +0.0000, -0.8800) |
| right_shin_link | 3.20 | (+0.0000, +0.0000, -0.6400) |
| right_ankle_link | 0.70 | (+0.0000, +0.0000, +0.0000) |
| right_foot_link | 1.20 | (+0.0240, +0.0000, -0.0360) |
| left_hip_yaw_link | 0.90 | (+0.0000, +0.0000, -0.0270) |
| left_hip_roll_link | 0.90 | (+0.0000, +0.0000, -0.0270) |
| left_thigh_link | 4.00 | (+0.0000, +0.0000, -0.8800) |
| left_shin_link | 3.20 | (+0.0000, +0.0000, -0.6400) |
| left_ankle_link | 0.70 | (+0.0000, +0.0000, +0.0000) |
| left_foot_link | 1.20 | (+0.0240, +0.0000, -0.0360) |
| **total** | **47.30** | |

## Actuator sizing against the static load case

Provisional estimate. Requirement = load x gravity x lever x margin factor, per `torque_justification` in the config. Ratios above 1.0 mean the declared torque exceeds the case.

| Joint | Basis | Required (N*m) | Declared (N*m) | Ratio | Result |
| --- | --- | --- | --- | --- | --- |
| waist_yaw | minimum | 5.0 | 60.0 | 12.00 | PASS |
| neck_yaw | minimum | 5.0 | 5.0 | 1.00 | PASS |
| neck_pitch | minimum | 5.0 | 5.0 | 1.00 | PASS |
| right_shoulder_pitch | payload | 35.3 | 40.0 | 1.13 | PASS |
| right_shoulder_roll | minimum | 5.0 | 30.0 | 6.00 | PASS |
| right_shoulder_yaw | minimum | 5.0 | 20.0 | 4.00 | PASS |
| right_elbow_pitch | payload | 20.6 | 30.0 | 1.46 | PASS |
| right_wrist_roll | payload | 5.9 | 8.0 | 1.36 | PASS |
| left_shoulder_pitch | payload | 35.3 | 40.0 | 1.13 | PASS |
| left_shoulder_roll | minimum | 5.0 | 30.0 | 6.00 | PASS |
| left_shoulder_yaw | minimum | 5.0 | 20.0 | 4.00 | PASS |
| left_elbow_pitch | payload | 20.6 | 30.0 | 1.46 | PASS |
| left_wrist_roll | payload | 5.9 | 8.0 | 1.36 | PASS |
| right_hip_yaw | minimum | 5.0 | 60.0 | 12.00 | PASS |
| right_hip_roll | minimum | 5.0 | 120.0 | 24.00 | PASS |
| right_hip_pitch | total_mass | 46.4 | 150.0 | 3.23 | PASS |
| right_knee_pitch | total_mass | 74.2 | 150.0 | 2.02 | PASS |
| right_ankle_pitch | total_mass | 92.8 | 100.0 | 1.08 | PASS |
| right_ankle_roll | minimum | 5.0 | 50.0 | 10.00 | PASS |
| left_hip_yaw | minimum | 5.0 | 60.0 | 12.00 | PASS |
| left_hip_roll | minimum | 5.0 | 120.0 | 24.00 | PASS |
| left_hip_pitch | total_mass | 46.4 | 150.0 | 3.23 | PASS |
| left_knee_pitch | total_mass | 74.2 | 150.0 | 2.02 | PASS |
| left_ankle_pitch | total_mass | 92.8 | 100.0 | 1.08 | PASS |
| left_ankle_roll | minimum | 5.0 | 50.0 | 10.00 | PASS |

## Model totals (zero pose, root frame)

- Total mass: 47.30 kg
- Standing height: 1.7000 m
- Bounding box: x [-0.120, 0.140], y [-0.255, 0.255], z [-0.900, 0.800] m
- Whole-body COM: (0.0021, 0.0000, -0.0357) m
- Root link height above ground: 0.9000 m

Generated by `scripts/validate_config.py`. Do not edit by hand.
