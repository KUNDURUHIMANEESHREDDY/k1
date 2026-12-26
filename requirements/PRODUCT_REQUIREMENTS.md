# ATLAS-01 Product Requirements

Release: v0.1-alpha, Mission 001 (project foundation and engineering architecture).

## 1. Purpose

Produce a coherent digital humanoid engineering model that is generated from one configuration,
loads in a physics engine, and can be reviewed before any mechanical detail is committed to.

This document states intent. `requirements/atlas01_config.json` states the numbers. Where the two
disagree, the config is the source of truth and this document is wrong.

## 2. Design targets

| Target | Value | State |
| --- | --- | --- |
| Height | 1700 mm at the zero pose | met exactly by the configured geometry |
| Configuration | Bipedal humanoid: 2 legs, 2 arms, torso, head, floating base | met |
| Actuated degrees of freedom | 25 | met |
| Mass | 55 kg budget, 47.3 kg allocated | provisional estimate |
| Payload per hand | 3 kg | provisional target, drives arm torque sizing |
| Locomotion speed | 0.5 m/s | future target, not demonstrated |
| Units | SI internally (m, kg, rad, s, N, N*m, rad/s) | enforced |
| Coordinate frames | Right-handed, +X forward, +Y robot-left, +Z up, ground at z = 0 | enforced |

## 3. Functional requirements (this release)

1. A canonical machine-readable configuration defines every link, joint, limit, actuator sizing
   value and sensor.
2. A structural validator checks the config: schema, unit declarations, graph connectivity and
   acyclicity, joint count, limit ordering, mirror symmetry, mass budget, height target, centre of
   mass band, and actuator sizing margin.
3. URDF, MJCF and a CAD solid-placement spec are generated from that config, never hand-edited.
4. Both generated descriptions compile in MuJoCo and describe the same mechanism.
5. `atlas_core` forward kinematics must agree with MuJoCo's own forward kinematics at the zero pose.
6. Visual, collision and inertial geometry stay distinct in both generated descriptions.
7. Every provisional value is labelled as an estimate. No document claims measurement that does not
   exist.
8. No third-party models are used. All geometry is procedural primitives, so there is nothing to
   license.

## 4. Non-goals for v0.1-alpha

- No standing, balance, walking, manipulation or safety claim of any kind.
- No learned policies, no Isaac Lab, no ROS 2 nodes (directories exist and stay empty).
- No actuators or controller in the simulation model. The MJCF is a passive mechanism.
- No manufacturing drawings, tolerances, fasteners, bearings or mating features.
- No supplier selection, no prices, no procurement.
- No physical validation of any kind.

## 5. Claims we do not make

1. A simulation is not physical validation.
2. A generated CAD assembly is not manufacturing-ready engineering.
3. Scripted or passive motion is not walking.
4. Estimated mass and inertia are not measured properties.
5. Actuator sizing from a static load case is not a purchased, tested actuator.
6. A part number does not appear in this release, and none should be assumed from a torque figure.

## 6. Exit criteria for Mission 001

| Criterion | Result |
| --- | --- |
| The structure is defined consistently across config, description and CAD | met, checked by generation drift test |
| Model loads and passes documented structural and simulation checks | met for config, URDF, MJCF and the FreeCAD assembly (26 solids, z 0.000 to 1.700 m) |
| Test suite exists and runs | met, 34 tests |
| Evidence on disk | `simulation/results/foundational_checks.*`, `documentation/validation/validation_report.md` |
| Residual blockers reported, not hidden | none on the build machine; remaining findings are risks, not blockers |

## 7. Open decisions for the architecture review

These are deliberately left open for the reviewer rather than settled unilaterally:

- **A1. Wrist freedom.** Each arm has 5 DoF (3 shoulder, 1 elbow, 1 wrist roll). Adding a
  `wrist_pitch` per arm gives a full 6-DoF tool pose for a 27-DoF robot. Cost: 2 more actuators,
  roughly 0.6 kg and two more links.
- **A2. Waist freedom.** One waist DoF (yaw only). Adding waist pitch and roll gives 27 DoF and a
  crouch capability, at the cost of a heavier and more complex torso joint and harder COM control.
- **A3. Head DoF.** Two (yaw, pitch). A third (roll) would make 26 DoF and matters only for
  stabilised vision, which is not in scope.
- **A4. Fingers.** Hands are single rigid bodies with no finger DoF. Gripper design, if required, is
  a separate workstream with its own actuator budget.
- **A5. Foot geometry.** One rigid box per foot with a 6-DoF leg. No toe joint, no separate heel
  compliance, no measured centre of pressure.

Changing A1-A3 is a config edit plus regenerating; the validator and tests will re-check the result.