# ATLAS-01

Digital humanoid engineering package for **ATLAS Robotics**. Release: **v0.1-alpha**.

This repository is a **digital prototype**. It contains a robot description, a simulation model
with an assumed actuator model and a simulated standing controller, a preliminary CAD layout and
the validation evidence for all of them. Nothing here has been built, measured or physically
tested.

## What is proven, and what is not

| Claim | Status | Evidence |
| --- | --- | --- |
| One canonical config drives URDF, MJCF and the CAD layout | Proven | `tests/test_models.py`, `scripts/generate_models.py --check` |
| The kinematic graph is a single rooted tree with 25 actuated joints | Proven | `scripts/validate_config.py` (16/16 checks) |
| The MJCF and URDF compile in MuJoCo as the same 25-DoF mechanism | Proven | `simulation/results/foundational_checks.json` |
| MuJoCo forward kinematics matches the independent FK in `scripts/atlas_core.py` | Proven | same evidence file (max error 5.6e-17 m) |
| Zero-pose standing height is 1.700 m and the feet sit on z = 0 | Proven | `tests/test_kinematics.py` |
| Links, masses, joint limits and sensors are modelled | Proven (as estimates) | validation report |
| The MJCF carries 25 config-driven torque motors with joint damping and armature | Proven (assumed parameters) | `tests/test_actuation.py`, `simulation/results/foundational_checks.json` |
| The controller holds the zero pose in nominal simulation | Proven (simulation only) | `simulation/results/mission_002_standing.md` |
| Masses, inertias and joint limits are correct for a real robot | **Not proven** | all provisional estimates |
| The robot stands, balances or walks physically | **Not claimed** | simulated nominal standing hold only; no physical validation, no balance-recovery or walking claim |
| The CAD assembly is manufacturable | **Not claimed** | primitives at zero pose, no mating features |
| The FreeCAD macro runs, builds 26 solids and exports STEP | Proven | `simulation/results/foundational_checks.json` (FreeCAD 26.3.0), `mechanical/cad/verify_assembly.py` |
| Any actuator or sensor has been selected from a supplier | **Not claimed** | torque values are sizing targets from a stated static load case; `actuation` values are assumed control-design placeholders, not supplier data |

## Quick start

```bash
python scripts/validate_config.py            # 16/16 structural checks on the canonical config
python scripts/generate_models.py            # regenerate URDF, MJCF, CAD spec from the config
python scripts/generate_models.py --check    # fail if generated files drifted from the config
python -m pytest -q                          # 110 tests
python scripts/run_foundational_checks.py    # 17/17 checks including FreeCAD, writes simulation/results/
python scripts/run_mission002_standing.py    # simulated standing evidence, evaluates predefined criteria
```

Inspect the robot in MuJoCo:

```bash
python -m mujoco.viewer --mjcf=simulation/mujoco/atlas01.xml
```

The model has 25 config-driven torque motors with joint damping and armature from the assumed
`actuation` block. No controller runs in the viewer, so with zero control the robot collapses
under gravity. That is expected. The standing controller is in `control/standing.py` and is run
by `scripts/run_mission002_standing.py`. Robot collision geoms collide with the floor only;
robot self-collision is disabled (R-08).

## Where to read next

| Document | What it answers |
| --- | --- |
| `documentation/specifications/robot_architecture.md` | Kinematic tree, frames, vertical ledger, mass split, DOF rationale, sensors |
| `documentation/specifications/build_and_run.md` | Install, run, regenerate, troubleshoot, run the FreeCAD macro and verifier |
| `documentation/validation/validation_report.md` | Generated: every check, every joint, every link mass, actuator margins |
| `documentation/validation/mission_002_report.md` | Mission 002 status, actuator model, standing criteria and results, limitations |
| `requirements/PRODUCT_REQUIREMENTS.md` | Design targets, scope, non-goals, **open decisions A1-A5 for review** |
| `requirements/DESIGN_DECISIONS.md` | Fourteen decisions and what each one costs |
| `requirements/RISK_REGISTER.md` | Sixteen risks with severity and current mitigation |
| `simulation/results/foundational_checks.md` | Generated: what actually ran, check by check |
| `simulation/results/mission_002_standing.md` | Generated: Mission 002 simulated standing criteria, measured values and repeatability |

## Repository map

```
requirements/            product requirements, design decisions, risk register
  atlas01_config.json    THE single source of truth for every robot parameter
mechanical/cad/          FreeCAD macro, verifier, generated spec, FCStd and STEP output
robot-description/       generated URDF (xacro and meshes deliberately absent, see its README)
simulation/mujoco/       generated MJCF
simulation/results/      foundational check and Mission 002 standing evidence
documentation/           architecture, build instructions, validation audit and report
scripts/                 atlas_core, validator, generators, checks, standing evidence runner
tests/                   pytest suite
control/                 standing controller and acceptance criteria
ros2/                    empty: future workstream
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

Mission 003 is balance and recovery: disturbance rejection and balance-recovery behaviour beyond
the nominal standing hold. The DoF allocation (A1-A5) is still an open architecture-review item.
The actuator model is now in the config as labelled assumed control-design values
(`PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`), not supplier data; supplier selection remains open.