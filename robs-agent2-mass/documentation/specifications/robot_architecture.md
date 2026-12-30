# ATLAS-01 Robot Architecture

Status: PROVISIONAL_DIGITAL_PROTOTYPE. Every number below is produced by
`requirements/atlas01_config.json`. The full joint, mass and actuator-margin tables are generated
into `documentation/validation/validation_report.md`; this document explains the structure.

## Conventions

- Right-handed. +X forward, +Y robot-left, +Z up. Ground plane at z = 0.
- Root link `pelvis`, floating base. Its height above the ground, 0.900 m, is *derived* from the leg
  geometry (`atlas_core.root_height_offset`), never typed in by hand.
- Every link frame sits at the anchor of the joint that produces it. Joint origins and axes are
  expressed in the parent link frame.
- Zero pose: legs extended, arms hanging at the sides, head upright, every hinge at 0 rad.
- Mirrored axes: for a left/right pair, `axis_right = (-ax, ay, -az)` and `origin_y_right = -origin_y_left`,
  with identical limits. A positive angle therefore produces the same anatomical motion on both sides.
  The validator enforces this for all 11 pairs, so control code needs no left/right sign table.

## Kinematic tree

25 actuated joints, 26 links, plus a virtual `world` link that exists only in the URDF so that
MuJoCo imports the pelvis as a free body.

```
pelvis (root, floating)
├── waist_yaw ──> torso_link
│   ├── neck_yaw ──> neck_link
│   │   └── neck_pitch ──> head                    [torso IMU, 2 head cameras, 70 mm baseline]
│   ├── left_shoulder_pitch ──> left_shoulder_link
│   │   └── left_shoulder_roll ──> left_shoulder_roll_link
│   │       └── left_shoulder_yaw ──> left_upper_arm_link
│   │           └── left_elbow_pitch ──> left_forearm_link
│   │               └── left_wrist_roll ──> left_hand_link
│   └── right_shoulder_pitch ──> ... (mirror of the left arm)
├── left_hip_yaw ──> left_hip_yaw_link
│   └── left_hip_roll ──> left_hip_roll_link
│       └── left_hip_pitch ──> left_thigh_link
│           └── left_knee_pitch ──> left_shin_link
│               └── left_ankle_pitch ──> left_ankle_link
│                   └── left_ankle_roll ──> left_foot_link    [foot contact site]
└── right_hip_yaw ──> ... (mirror of the left leg)
```

Three hip axes intersect at one point, and so do the two ankle axes. That makes each hip and ankle a
spherical cluster with closed-form inverse kinematics. This is a modelling choice, not a statement
about how a real mechanism would be packed.

## Vertical ledger (zero pose, measured from the generated model)

| Landmark | Height above ground (m) | How it is produced |
| --- | --- | --- |
| Ground plane | 0.000 | world |
| Sole / foot bottom | 0.000 | foot box 0.24 x 0.09 x 0.06, centre 0.03 below the ankle roll axis |
| Ankle axis | 0.060 | shin length 0.40 below the knee |
| Knee axis | 0.460 | thigh length 0.44 below the hip |
| Hip centre = `pelvis` | 0.900 | root height, derived from the chain above |
| Waist yaw | 0.950 | pelvis + 0.05 |
| Shoulder | 1.385 | waist yaw (0.95) + 0.435 |
| Neck base | 1.440 | waist yaw + 0.49 |
| Head centre | 1.580 | neck frame + 0.14 |
| Crown | 1.700 | head sphere radius 0.12 |

Other key dimensions: stance half-width 0.10 m, shoulder half-width 0.20 m, upper arm 0.30 m,
forearm 0.27 m, hand 0.10 m (a 0.10 x 0.08 x 0.10 box).

The validator re-measures this from the config on every run: height 1.7000 m, sole at z = 0.0000,
whole-body COM at 0.8643 m above the ground (50.8% of height). If the config changes and any of
those drift out of band, the run fails.

## Mass distribution (provisional estimates)

| Region | Mass (kg) | Share |
| --- | --- | --- |
| Legs (2 x 10.9) | 21.8 | 46% |
| Arms (2 x 5.0) | 10.0 | 21% |
| Torso | 7.5 | 16% |
| Pelvis | 5.5 | 12% |
| Head | 2.0 | 4% |
| Neck | 0.5 | 1% |
| **Total** | **47.3** | budget 55.0, headroom 7.7 |

A human adult sits near 55% of height for the whole-body COM; this model is at 50.8%, slightly
bottom-heavy. That is a mild advantage for balance and a disadvantage for leg swing inertia.

Each link's inertia tensor and COM are derived from its collision primitives at uniform density
(`atlas_core.link_inertial`), not measured. One link exists per actuated DoF, and each carries the
mass of its actuator module, so neither URDF nor MuJoCo has to accept a massless intermediate body.

## Degrees of freedom

| Group | Per side | Joints |
| --- | --- | --- |
| Legs | 6 | `hip_yaw`, `hip_roll`, `hip_pitch`, `knee_pitch`, `ankle_pitch`, `ankle_roll` |
| Arms | 5 | `shoulder_pitch`, `shoulder_roll`, `shoulder_yaw`, `elbow_pitch`, `wrist_roll` |
| Waist | 1 | `waist_yaw` |
| Neck | 2 | `neck_yaw`, `neck_pitch` |

25 total. Rationale, costs of the omitted DoF and the alternatives (`wrist_pitch` per arm to 27,
waist pitch and roll to 27) are in `requirements/DESIGN_DECISIONS.md` (DD-04) and open decisions
A1-A5 of `requirements/PRODUCT_REQUIREMENTS.md`. They are open for review, not settled.

## Positive motion per joint

| Group | Joint | Axis (left / right) | Positive motion |
| --- | --- | --- | --- |
| waist | `waist_yaw` | +Z | torso turns toward robot-left |
| neck | `neck_yaw` | +Z | head turns left |
| neck | `neck_pitch` | +Y | head tips forward, looks down |
| arm | `shoulder_pitch` | -Y | arm swings forward and up |
| arm | `shoulder_roll` | +X / -X | arm abducts away from the body |
| arm | `shoulder_yaw` | +Z / -Z | arm rotates outward about its long axis |
| arm | `elbow_pitch` | -Y | elbow flexes |
| arm | `wrist_roll` | +Z / -Z | hand rotates about the forearm axis |
| leg | `hip_yaw` | +Z / -Z | leg rotates outward (toe-out) |
| leg | `hip_roll` | +X / -X | leg abducts away from the midline |
| leg | `hip_pitch` | -Y | thigh swings forward (hip flexion) |
| leg | `knee_pitch` | +Y | knee flexes, shin swings back |
| leg | `ankle_pitch` | -Y | foot dorsiflexes, toes up |
| leg | `ankle_roll` | +X / -X | foot everts, sole rolls outward |

Exact limits, velocities and torque values: `documentation/validation/validation_report.md`.

## Actuator sizing (provisional)

Every joint's `torque_max_nm` is checked against one stated static case per
`torque_justification` in the config: single-leg support with the relevant load at a declared lever,
multiplied by a design margin of 2.0. Achieved margins run from 1.00x to 24.00x. The three tightest
are the two neck joints at exactly the 5 N*m floor, `ankle_pitch` at 1.08x the margined requirement,
and `shoulder_pitch` at 1.13x. No actuator has been selected from a supplier; these are sizing
targets, not part numbers.

## Actuator model and collision policy (Mission 002)

The generated MJCF has 25 torque motors, one per hinge joint, driven by the config `actuation`
block. That block is labelled `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` with source
`ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`: assumed control-design placeholders for
simulation, not supplier data, and no hardware is selected. Each motor has gear ratio 1.0 and
control and force ranges of +/- the joint `torque_max_nm`; joint `damping` and `armature` come
from the config. The simulated standing controller in `control/standing.py` uses the config
`kp_nm_per_rad` and `kv_nms_per_rad` gains on a zero-pose target clamped to `limit_rad`,
rate-limited by `velocity_max_rad_s`, with torque clipped to `torque_max_nm` and a velocity-limit
guard.

Robot collision geoms collide with the floor only (`contype="2"`, `conaffinity="1"`);
robot self-collision is disabled. Non-adjacent link primitives overlap at the zero pose (46
robot-robot contacts, up to about 0.07 m), so this is a documented limitation, R-08 stays open,
and no geometry, mass or limit was changed to remove the overlap.

## Sensors

| Sensor | Link | Origin in link frame (m) | Notes |
| --- | --- | --- | --- |
| `imu_torso` | torso_link | 0, 0, 0.20 | accelerometer + gyro on one site, at the torso box centre |
| `camera_head_left` | head | 0.14, +0.035, 0.14 | optical axis +X, 60 deg vertical FOV |
| `camera_head_right` | head | 0.14, -0.035, 0.14 | 70 mm stereo baseline, parallel to the left |
| `foot_contact_left` | left_foot_link | 0.02, 0, -0.06 | touch site on the sole plane, 20 mm ahead of the ankle |
| `foot_contact_right` | right_foot_link | 0.02, 0, -0.06 | mirror of the left |

Camera lens origins sit at radius 0.1346 m from the head sphere centre (radius 0.12), 14.6 mm proud
of the shell. A validator check enforces that no camera origin lies inside its own link geometry;
before that check existed both cameras were 10.6 mm *inside* the head sphere and would have
rendered from inside opaque geometry.

In the MJCF each sensor becomes an accelerometer + gyro site for the IMU, two `<camera>` elements
and two touch sites. The URDF carries none of them: URDF has no sensor element, so sensors exist
only in the MJCF and in the config.

## Geometry policy

Every visual and collision shape is a box, cylinder or sphere. No mesh file is referenced anywhere.
Visual and collision primitive lists are separate fields per link even where they are currently
identical, so the two can diverge later without a format change.

## What this architecture does not establish

No claim of physical standing, balance recovery, walking, manipulation or physical safety. The
inertia tensors are derived from primitive volumes at uniform density. A simulated nominal
standing hold is recorded in `simulation/results/mission_002_standing.md` using assumed actuator
and control parameters and floor-only robot collision; it is not a physical validation, and
without a controller the model falls under gravity when released. The CAD layout has no mating
features, tolerances or fasteners; links interpenetrate at the joints and no clearance has been
checked. The FreeCAD assembly (26 solids, z 0.000 to 1.700 m) was verified against the generated
spec on FreeCAD 26.3.0 and is a layout model, not manufacturing-ready engineering.