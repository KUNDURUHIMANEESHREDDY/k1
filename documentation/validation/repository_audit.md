# ATLAS-01 Repository Reconciliation Audit (Mission 002, Phase 1)

- Date: 2026-12-26
- Branch / baseline: `mission-002` at `1773960` (same commit as `main` and `origin/main`)
- Scope: read-only reconciliation of the tracked repository at baseline; this file is the only
  change made by the audit. No commit was created.
- Claim boundary: digital prototype only. No physical validation, no manufacturing-readiness claim,
  no standing, balance or walking claim.

## 1. Authoritative ATLAS-01 components

| Component | Path | Measured role and contents |
| --- | --- | --- |
| Canonical config | `requirements/atlas01_config.json` | Single source of truth for robot numbers. sha256 `ac331e568f0fa810a45ea75f245b14f6f23b745fc20fbd792e83e252e7317cd5`. 26 links, 25 joints, 5 sensors; design targets height 1.7000 m, 25 DoF, 55.0 kg budget, 3.0 kg payload per hand. |
| Core model utilities | `scripts/atlas_core.py` | Independent zero-pose forward kinematics, primitive geometry, derived inertials, model metrics, config loading and sha256. |
| Generator | `scripts/generate_models.py` | Writes three artefacts from the config: URDF, MJCF and CAD spec. `--check` verifies the three files on disk against a fresh generation. |
| URDF | `robot-description/urdf/atlas01.urdf` | Generated. 26 links plus virtual `world`, 25 revolute joints plus 1 floating root joint, no `<mesh>`, no sensors. |
| MJCF (authoritative simulation model) | `simulation/mujoco/atlas01.xml` | Generated. 27 bodies (26 links plus world), 53 geoms, 25 hinge joints, 1 free joint, 2 cameras, 4 sensors (accelerometer, gyro, 2 foot touch sites), no actuator elements (`model.nu == 0`). `<option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast"/>`. |
| CAD placement spec | `mechanical/cad/atlas01_cad_spec.json` | Generated: 26 solids (one per visual primitive) with 4x4 zero-pose world matrices, ground plane at z = 0. |
| CAD macro and verifier | `mechanical/cad/atlas01_assembly.FCMacro`, `mechanical/cad/verify_assembly.py` | Macro consumes the spec and writes `atlas01_assembly.FCStd` (20,872 bytes) and `atlas01_assembly.step` (69,396 bytes). Verifier runs inside FreeCAD and emits `ATLAS_CAD_VERIFY {json}`. |
| Validator | `scripts/validate_config.py` | 15 structural checks on the config. Optional `--json` and `--report` outputs. Does not write the tracked report unless asked. |
| Foundational checks | `scripts/run_foundational_checks.py` | 17 checks covering config validation, generation sync, URDF/MJCF compilation, FK parity, limits, masses, passive step probe, CAD spec and FreeCAD verifier. Writes `simulation/results/foundational_checks.{json,md}`. |
| Test suite | `tests/conftest.py`, `tests/test_config.py`, `tests/test_kinematics.py`, `tests/test_models.py`, `tests/test_cad_spec.py`, `pytest.ini` | pytest suite, 39 tests collected and passing. `pytest.ini` pins `testpaths = tests`. |
| Derived reports / evidence | `documentation/validation/validation_report.md`, `simulation/results/validation_summary.json`, `simulation/results/foundational_checks.json`, `simulation/results/foundational_checks.md` | Current contents match current validator and checks output on this machine (spot-checked below). |

### Authoritative simulation

`simulation/mujoco/atlas01.xml` is the authoritative simulation model for ATLAS-01. It is generated
from `requirements/atlas01_config.json`, carries the config sha256 in its generated banner, and is
cross-checked against `robot-description/urdf/atlas01.urdf` and `scripts/atlas_core.py` by the test
suite and foundational checks.

### Explicitly non-authoritative earlier work

- `robs/` is an earlier, unrelated MuJoCo prototype, preserved untouched. It has 8 files
  (`__init__.py` empty, `grasp.py`, `locomotion.py`, `run_sim.py`, `scene.py`, `sim.py`, `vision.py`,
  `models/humanoid.xml`). Its own `robs/models/humanoid.xml` has `<actuator>` elements (`position`
  servos and root motors, lines 91-120) and `robs/run_sim.py` has a standing PD controller
  (`_make_stabilize`, lines 47-88). Those do not apply to ATLAS-01's generated MJCF. Searching the
  whole repo for `actuator` finds this earlier prototype; ATLAS-01's `simulation/mujoco/atlas01.xml`
  has zero actuator elements.
- `.opencode/state/current_plan.md` is a tracked stale `robs` plan, not an ATLAS-01 plan. Its title
  is `Plan - robs humanoid simulator (MuJoCo v1, Isaac Lab v2 target)` and it refers to files not
  present in the repo (`robs/demo_pick_place.py`, `robs/bom.yaml`, `robs/isaac/...`). It was left
  untouched and is not evidence for ATLAS-01.
- Untracked coordination files at audit time: `.handoff/` and
  `.opencode/state/mission_002_plan.md`. They are not tracked baseline files and were left untouched.
- Empty-by-design future workstreams: `control/`, `ros2/`, `presentation/`, `mechanical/bom/`,
  `mechanical/drawings/`, `robot-description/meshes/` (`.gitkeep` only) and `robot-description/xacro/`
  (README only, intentionally no xacro).

## 2. Measured baseline

### Environment and repository state

| Item | Measured value |
| --- | --- |
| Python | 3.11.9 |
| MuJoCo | 4.2.0 |
| numpy | 2.4.6 |
| pytest | 9.2.0 |
| FreeCAD | 26.3.0 (found at `%LOCALAPPDATA%\Programs\FreeCAD 26.3\bin\freecadcmd.exe`; recorded in evidence JSON) |
| Platform | Windows-10-10.0.26340-SP0 |
| Branch / HEAD | `mission-002` at `1773960` |

### Commands run and exact results

| Command | Exit | Measured result |
| --- | --- | --- |
| `python -m pytest -q` | 0 | `39 passed in 0.50s` |
| `python scripts/validate_config.py` | 0 | `15/15 checks passed` |
| `python scripts/generate_models.py --check` | 0 | `up to date: 3 generated files match config sha256 ac331e568f0f` |
| `python scripts/run_foundational_checks.py` | 0 | `17/17 checks passed, 0 blocker(s)` |
| `git log --oneline -6` | 0 | 5 commits listed below |
| `git status --short` | 0 | `?? .handoff/` and `?? .opencode/state/mission_002_plan.md`; no tracked modifications |

`git log --oneline -6` returned:

```
1773960 (HEAD -> mission-002, origin/main, main) Verify the FreeCAD assembly on FreeCAD 26.3.0
be1c6d9 Write generated reports with LF line endings on every platform
abb98d8 Pin camera look direction, stereo baseline and sensor placement in tests
a26a363 Pin LF line endings so the config sha256 survives a Windows checkout
683fa41 ATLAS-01 v0.1-alpha: digital prototype foundation
```

### Key measured details from validator and foundational checks

- Validator: 26 links, 25 joints; groups arm_left=5, arm_right=5, leg_left=6, leg_right=6, neck=2,
  waist=1; total mass 47.30 kg against 55.00 kg budget (headroom 7.70 kg); standing height
  1.7000 m; COM ratio 0.508 (com height 0.8643 m); 11 mirror joint pairs verified; 25 joints sized
  with margins 1.00x to 24.00x; 5 sensors declared; 2 cameras clear of link primitives.
- Foundational checks: MJCF `hinges=25, free=1, nq=32, nv=31, nbody=27, ngeom=53`; URDF `hinges=25,
  free=1, nq=32, nv=31, nbody=27, ngeom=26`; mechanism tuples both `(32, 31, 26, 27)`; MJCF FK max
  position error `5.551e-17 m` (worst link `right_ankle_link`), URDF FK max error `0`; hinge ranges
  and link masses match config (total 47.3000 kg); passive step probe 500 steps at dt = 0.002 s,
  actuators in model = 0, pelvis z 0.900 -> 0.45668666386908263 m, finite state true, contacts at
  end 29; CAD 26/26 solids, 26 link groups, placement max error `4.857e-17`, volume max error
  `6.939e-18`; bounding box x [-0.12, 0.14], y [-0.255, 0.255], z [0.0, 1.7] m; STEP volume matches
  FCStd volume.
- Extra consistency checks (read-only Python comparison): `documentation/validation/validation_report.md`
  equals freshly rendered output (`report_matches_regenerated= True`); `simulation/results/validation_summary.json`
  equals fresh `validate_config.py --json` output on this machine (`validation_summary_matches= True`);
  all three generated model artefacts equal fresh generator output (`generated_all_match= True`).
- Running the foundational checks rewrote `simulation/results/foundational_checks.{json,md}` with
  identical bytes: no tracked file changed (git status above).

## 3. Doc-vs-code conflicts

Rows marked "baseline true, Mission 002 stale" are not currently false about the baseline MJCF; they
become false when Mission 002 adds actuators and a standing controller. Rows without that marker are
conflicts/inaccuracies already present at `1773960`.

| File:line | Quoted claim | Measured reality |
| --- | --- | --- |
| `README.md:31` | `# 39 tests` | Measured `39 passed in 0.50s`. Consistent with current suite. |
| `requirements/PRODUCT_REQUIREMENTS.md:66` | `Test suite exists and runs | met, 34 tests` | Measured 39 tests collected and passed. Conflicts with `README.md:31`, `documentation/specifications/build_and_run.md:59`, and the measured suite. |
| `README.md:41` | `The model has no actuators or controller. It will collapse under gravity. That is expected.` | Baseline true: `simulation/mujoco/atlas01.xml` has no `<actuator>`, `model.nu == 0`, passive probe drops pelvis 0.900 -> 0.4567 m over 500 steps. Baseline true, Mission 002 stale. |
| `README.md:20` | `The robot stands, balances or walks | Not claimed | no controller exists in this release` | Baseline true: `control/` is empty and no ATLAS-01 controller exists. The "no controller exists" wording becomes stale under Mission 002; the no-physical-claim boundary must stay. |
| `README.md:89-91` | `Day 2 starts with MuJoCo actuators and a standing controller, not with more geometry.` | Baseline true as a plan statement; no ATLAS-01 actuators/controller exist yet. Becomes historical/needs update after Mission 002. |
| `requirements/PRODUCT_REQUIREMENTS.md:46` | `No actuators or controller in the simulation model. The MJCF is a passive mechanism.` | Baseline true (`model.nu == 0`; `control/` empty). Baseline true, Mission 002 stale. |
| `requirements/DESIGN_DECISIONS.md:100-105` | `DD-11 Simulation model is passive ... It contains no actuators.` | Baseline true (`model.nu == 0`). Baseline true, Mission 002 stale. |
| `requirements/DESIGN_DECISIONS.md:109-111` | `torque_max_nm` and `velocity_max_rad_s` ... `will drive MJCF actuators in Day 2` | Baseline has no MJCF actuator elements; these values are only in config and URDF limits/inertial metadata so far. Forward-looking statement, Mission 002 stale. |
| `simulation/README.md:5` | `Generated MuJoCo model: 27 bodies, 53 geoms, 25 hinge joints, 1 free joint, no actuators` | Measured topology matches (27 bodies, 53 geoms, 25 hinges, 1 free), and `model.nu == 0`. Baseline true, Mission 002 stale. |
| `simulation/README.md:21-22` | `No actuators. Actuator dynamics belong with the standing controller (Day 2).` | Baseline true (`model.nu == 0`). Baseline true, Mission 002 stale. |
| `documentation/specifications/build_and_run.md:47` | `25 hinge joints, 1 free joint, 53 geoms, sensor sites and cameras, no actuators` | Measured matches: 25 hinges, 1 free, 53 geoms, 2 cameras, 4 sensors; `model.nu == 0`. Baseline true, Mission 002 stale. |
| `documentation/specifications/build_and_run.md:100-101` | `There are no actuators and no controller. On play the robot collapses under gravity.` | Baseline true (`model.nu == 0`, no controller; passive probe drops pelvis to 0.4567 m). Baseline true, Mission 002 stale. |
| `documentation/specifications/build_and_run.md:167-168` | `No actuators, no controller, no standing or walking behaviour, no ROS 2 packages, no learned policies...` | Baseline true for actuators/controller/ROS2/learned policies/standing or walking behaviour. Mission 002 adds simulated actuation and a standing controller; physical/no-walking boundaries remain. |
| `documentation/specifications/robot_architecture.md:160-161` | `The simulation model has no actuators and no controller and falls under gravity when released.` | Baseline true (`model.nu == 0`, no controller; passive probe falls). Baseline true, Mission 002 stale. |
| `requirements/RISK_REGISTER.md:9` | `Bipedal balance is hard; no controller exists ... Standing controller is the first Day 2 task` | Baseline true: no ATLAS-01 controller exists. Becomes stale after Mission 002 adds a controller; balance risk itself does not disappear. |
| `requirements/RISK_REGISTER.md:8` | `Dynamic load case is Day 2 work. No actuator is selected.` | Baseline true (no selected actuator). Mission 002 adds assumed actuator placeholders; no supplier selection claim may be added. |
| `.opencode/state/current_plan.md:1` | `Plan - robs humanoid simulator (MuJoCo v1, Isaac Lab v2 target)` | Not ATLAS-01. It is a stale tracked `robs` plan; it is not followed by any ATLAS-01 component and was left untouched. |
| `documentation/specifications/robot_architecture.md:127-129` | `The three tightest are the two neck joints ... ankle_pitch at 1.08x ... shoulder_pitch at 1.13x` | Minor wording conflict: validator output lists four joints at the tight end (neck_yaw 1.00x, neck_pitch 1.00x, ankle_pitch 1.08x, shoulder_pitch 1.13x), i.e. three distinct margin values across four joints. |

### Terminology and scope notes

- `README.md:14` ("25 actuated joints") and `requirements/PRODUCT_REQUIREMENTS.md:19` ("Actuated
  degrees of freedom | 25 | met") refer to the 25 declared/sized joint DoFs in the config. The
  baseline MJCF has zero actuator elements (`model.nu == 0`). No hard contradiction: "actuated" is
  the design target/allocation, not an implemented actuator element until Mission 002.
- `robs/` contains its own actuators and controller, but it is explicitly an earlier unrelated
  prototype (`README.md:69`) and is not the authoritative ATLAS-01 simulation. Its code must not be
  cited as evidence that ATLAS-01's generated MJCF is actuated.
- `mechanical/cad/` output is a layout model only; no manufacturing-readiness claim is made.

## 4. Mission 002 impact

### Statements that become outdated when actuators + standing controller land

| File / location | What changes | Required later doc action (not done in this audit) |
| --- | --- | --- |
| `README.md:20, 41, 87-92` | `no actuators or controller`, `no controller exists`, `Next task` / Day 2 forward-looking text | Update to describe generated actuators and the standing controller, the actual test/check counts, and simulated-only standing evidence. Keep the physical-validation and no-walking non-claims. |
| `requirements/PRODUCT_REQUIREMENTS.md:46` | Non-goal "No actuators or controller in the simulation model. The MJCF is a passive mechanism." | Update scope for Mission 002; retain non-goals for physical validation, manufacturing, walking/balance claims; fix the `34 tests` count at line 66 to measured count. |
| `requirements/DESIGN_DECISIONS.md:100-111` | DD-11 "Simulation model is passive" and DD-12 future tense "will drive MJCF actuators in Day 2" | Rewrite DD-11 to describe the generated actuator model (still labelled assumed/provisional, not supplier hardware); update DD-12 to the implemented config-driven actuator path. Preserve DD-01 through DD-10 constraints. |
| `simulation/README.md:5, 21-22, 24-32` | Model has no actuators; actuator dynamics are Day 2 work; evidence description | Update model description (actuator count/controls) and evidence list; add Mission 002 standing evidence paths; keep "simulation is not physical validation". |
| `documentation/specifications/build_and_run.md:47, 59, 63-66, 84, 100-101, 167-168` | Artifact shape "no actuators"; test count; test coverage table; passive step wording; "no actuators/controller/standing behaviour"; not-in-release list | Update expected counts and coverage, actuator/controller run commands, evidence outputs, and release scope. Keep physical/no-walking boundaries. |
| `documentation/specifications/robot_architecture.md:123-130, 157-163` | No actuators/controller statement and what the architecture does not establish | Update absence statements and add simulated standing evidence if produced; keep no physical validation / no manufacturing / no manipulation or walking claim. Torque margins remain provisional static-case estimates. |
| `requirements/RISK_REGISTER.md:8-9` | R-02 static-case-only sizing and R-03 "no controller exists" | Update R-02 for dynamic/control test status (still no selected supplier actuator); revise R-03 to reflect simulated nominal standing while keeping balance/fall risk open. Review other risks if test/evidence environment changes. |
| `README.md:31-32`, `documentation/specifications/build_and_run.md:33, 59, 76`, `README.md:14` | Counts and evidence references will change if tests/checks/artifacts change | Re-measure and update all quoted counts; never copy old expected counts. |
| `.opencode/state/current_plan.md` | Stale robs plan is not ATLAS-01 | Do not treat as an ATLAS-01 doc and do not edit it per scope; audit records that it is non-authoritative. |
| Generated evidence files | `simulation/results/foundational_checks.{json,md}`, `simulation/results/validation_summary.json`, `documentation/validation/validation_report.md`, `mechanical/cad/atlas01_cad_spec.json` (and generated URDF/MJCF) | Regenerate from config after any config/generator/validator/checks change; do not hand-edit. Note editing the config changes its sha256, so generated banners/evidence sha references and CAD spec source sha change; re-run the FreeCAD verifier if the config changes. |

### Constraints to preserve

- The 25-DoF allocation stays unchanged: 12 leg DoF, 10 arm DoF, 1 waist DoF, 2 neck DoF. No joint,
  link, dimension, mass, limit or sensor geometry changes are part of Mission 002 unless explicitly
  approved; Mission 002 may add a clearly labelled assumed `actuation` block in the config.
- `requirements/atlas01_config.json` remains the single source of truth (DD-01). No generated file
  may be hand-edited.
- A standing-controller result is simulated evidence only. It is not physical validation, not
  manufacturing readiness, and not a walking, balance-recovery or manipulation claim.
- Actuator values and gains added by Mission 002 must be labelled as assumed/provisional; no
  supplier selection, part number, price or measured hardware claim may be introduced.
- `robs/`, `.opencode/state/current_plan.md`, `.handoff/` and the untracked mission plan remain
  untouched.

## 5. Open inconsistencies and blockers

**Blockers: none on this machine.** All required commands exited 0; FreeCAD 26.3.0 was found and its
verifier returned `ok: true`; the foundational evidence file reports `0 blocker(s)`.

Non-blocking open inconsistencies / observations:

1. `tests/test_config.py:46-47` defines `test_dataclass()` with only `pass`. It is a no-op test and
   is counted in the 39-test total. It proves nothing; QA/implementation should replace or remove it
   in a later task.
2. `requirements/PRODUCT_REQUIREMENTS.md:66` still says `34 tests`; measured suite is 39 passed.
   Listed in the conflicts table above.
3. `.opencode/state/current_plan.md` is a tracked stale `robs` plan referencing non-existent future
   paths (`robs/demo_pick_place.py`, `robs/bom.yaml`, `robs/isaac/...`). It is explicitly outside
   ATLAS-01 and preserved untouched.
4. `robs/` contains its own actuators and standing PD controller, so repo-wide "no actuator" keyword
   searches are misleading. ATLAS-01's `simulation/mujoco/atlas01.xml` is independently measured as
   `model.nu == 0`; only the earlier prototype has actuators.
5. `simulation/results/validation_summary.json` embeds an absolute build-machine path
   (the tracked JSON contains an absolute local `requirements\atlas01_config.json` path). It matches current output on
   this machine, but is not covered by `generate_models.py --check` or a drift test, and will differ
   if regenerated from another checkout path. `documentation/validation/validation_report.md` also
   matches current rendered output but has no automated drift test; only the three generated model
   artifacts are drift-checked.
6. Minor wording: `documentation/specifications/robot_architecture.md:127-129` says "three
   tightest" and then names four joint names (three distinct margin levels). `simulation/README.md:7`
   mentions a blocker list, whereas no blockers section is written when the blocker list is empty.
7. Untracked coordination files `.handoff/HANDOFF.md` and `.opencode/state/mission_002_plan.md` were
   observed in `git status --short`; they are not part of the tracked baseline and were left
   untouched. `git status --short` after creating this audit file will also show this new file as
   untracked until a later commit step.
