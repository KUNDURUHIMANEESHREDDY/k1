# ATLAS-01

Digital humanoid engineering package for **ATLAS Robotics**. Release: **v0.1-alpha**.

This repository is a **digital prototype**. It contains a robot description, a simulation model,
a preliminary CAD layout and the validation evidence for all three. Nothing here has been built,
measured or physically tested.

## What is proven, and what is not

| Claim | Status | Evidence |
| --- | --- | --- |
| One canonical config drives URDF, MJCF and the CAD layout | Proven | `tests/test_models.py`, `scripts/generate_models.py --check` |
| The kinematic graph is a single rooted tree with 25 actuated joints | Proven | `scripts/validate_config.py` (15/15 checks) |
| The MJCF and URDF compile in MuJoCo as the same 25-DoF mechanism | Proven | `simulation/results/foundational_checks.json` |
| MuJoCo forward kinematics matches the independent FK in `scripts/atlas_core.py` | Proven | same evidence file (max error 5.6e-17 m) |
| Zero-pose standing height is 1.700 m and the feet sit on z = 0 | Proven | `tests/test_kinematics.py` |
| Links, masses, joint limits and sensors are modelled | Proven (as estimates) | validation report |
| Masses, inertias and joint limits are correct for a real robot | **Not proven** | all provisional estimates |
| The robot stands, balances or walks | **Not claimed** | no controller exists in this release |
| The CAD assembly is manufacturable | **Not claimed** | primitives at zero pose, no mating features |
| The FreeCAD macro runs, builds 26 solids and exports STEP | Proven | `simulation/results/foundational_checks.json` (FreeCAD 26.3.0), `mechanical/cad/verify_assembly.py` |
| Any actuator or sensor has been selected from a supplier | **Not claimed** | torque values are sizing targets from a stated static load case |

## Quick start

```bash
python scripts/validate_config.py            # 15/15 structural checks on the canonical config
python scripts/generate_models.py            # regenerate URDF, MJCF, CAD spec from the config
python scripts/generate_models.py --check    # fail if generated files drifted from the config
python -m pytest -q                          # 39 tests
python scripts/run_foundational_checks.py    # 17/17 checks including FreeCAD, writes simulation/results/
```

Inspect the robot in MuJoCo:

```bash
python -m mujoco.viewer --mjcf=simulation/mujoco/atlas01.xml
```

The model has no actuators or controller. It will collapse under gravity. That is expected.

## Where to read next

| Document | What it answers |
| --- | --- |
| `documentation/specifications/robot_architecture.md` | Kinematic tree, frames, vertical ledger, mass split, DOF rationale, sensors |
| `documentation/specifications/build_and_run.md` | Install, run, regenerate, troubleshoot, run the FreeCAD macro and verifier |
| `documentation/validation/validation_report.md` | Generated: every check, every joint, every link mass, actuator margins |
| `requirements/PRODUCT_REQUIREMENTS.md` | Design targets, scope, non-goals, **open decisions A1-A5 for review** |
| `requirements/DESIGN_DECISIONS.md` | Twelve decisions and what each one costs |
| `requirements/RISK_REGISTER.md` | Fourteen risks with severity and current mitigation |
| `simulation/results/foundational_checks.md` | Generated: what actually ran, check by check |

## Repository map

```
requirements/            product requirements, design decisions, risk register
  atlas01_config.json    THE single source of truth for every robot parameter
mechanical/cad/          FreeCAD macro, verifier, generated spec, FCStd and STEP output
robot-description/       generated URDF (xacro and meshes deliberately absent, see its README)
simulation/mujoco/       generated MJCF
simulation/results/      foundational check evidence
documentation/           architecture, build instructions, generated validation report
scripts/                 atlas_core, validator, generators, foundational checks
tests/                   pytest suite
control/ ros2/           empty: future workstreams
presentation/            empty: future workstream
robs/                    earlier MuJoCo prototype, preserved untouched, unrelated to ATLAS-01
```

## The rule that keeps this honest

`requirements/atlas01_config.json` is the only place a robot number is written by hand. URDF, MJCF and
the CAD spec are generated from it, carry a sha256 of the config they came from, and are checked for
drift by the test suite. If a number is wrong, it is wrong in one place and everything downstream
changes with it.

## Awaiting the architecture review

The 25-DoF allocation (12 legs + 10 arms + 1 waist + 2 neck) is a proposal, not a settled decision.
`requirements/PRODUCT_REQUIREMENTS.md` lists the alternatives with their cost: a wrist pitch per arm
(27 DoF, full tool pose), waist pitch and roll (27 DoF, crouch), a third neck DoF, grippers, a toe
joint. Changing any of them is a config edit plus `generate_models.py`; nothing in the generator or
the validator is hard-coded to the current allocation.

## Next task

Day 2 starts with MuJoCo actuators and a standing controller, not with more geometry. Three things
need a decision first: the DoF allocation (A1-A5), the actuator model (kp/kv, gear ratio, armature,
damping) that turns `torque_max_nm` into MJCF actuators, and the standing target to test against
(pelvis height 0.900 m).