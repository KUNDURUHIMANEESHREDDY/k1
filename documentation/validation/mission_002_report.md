# ATLAS-01 Mission 002 Report: Actuator Dynamics and Controlled Standing

## 1. Status and scope

- Release: v0.1-alpha.
- Mission: 002, "Actuator Dynamics and Controlled Standing".
- Branch: `mission-002`.
- Implementation commits: `68e36c9` (repository reconciliation audit), `4700b94` (actuator
  model), `1a969dd` (standing controller and evidence), `55ae885` (standing verification tests).
- This report is committed on the `mission-002` branch after those commits.
- Review status: Code Reviewer APPROVED; Security Auditor reported no exploitable findings.
- Claim boundary: digital prototype only. All standing results are simulated nominal standing
  holds. There is no physical validation, no manufacturing-readiness claim, and no balance
  recovery, disturbance rejection, walking or manipulation claim.

## 2. Phase 1 reconciliation

The repository audit (`documentation/validation/repository_audit.md`, commit `68e36c9`) measured
the tracked baseline at `1773960` before any Mission 002 code change:

- 39 tests passed (`python -m pytest -q`).
- 15/15 structural validator checks passed (`python scripts/validate_config.py`).
- 17/17 foundational checks passed (`python scripts/run_foundational_checks.py`).
- The MJCF had 27 bodies, 53 geoms, 25 hinge joints, 1 free joint and zero actuator elements
  (`model.nu == 0`).

Conflicts found and resolved:

- `requirements/PRODUCT_REQUIREMENTS.md` claimed 34 tests while the measured baseline suite was
  39 tests. The PRD now states 39 tests for Mission 001 close-out and records the Mission 002
  count of 65 tests.
- The README, PRD, DD-11, simulation README, build instructions and robot architecture all
  described the simulation model as passive with no actuators or controller. Those statements
  were true at baseline and are now updated (DD-11 is marked superseded for Mission 002 by
  DD-13; the other documents describe the generated actuator model and the simulated standing
  controller while keeping the non-claim boundaries).
- `.opencode/state/current_plan.md` is a stale tracked `robs` plan that does not describe
  ATLAS-01. It was preserved untouched and is not treated as ATLAS-01 evidence.
- `robs/` is an earlier, unrelated MuJoCo prototype with its own actuators and controller. It
  was preserved untouched and is not evidence for ATLAS-01's generated model.

## 3. Phase 2: actuator model

- The canonical config `requirements/atlas01_config.json` gained an `actuation` block with
  status `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` and source
  `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`.
- The block records `gear_ratio` 1.0 and per-joint control-design placeholders:
  `kp_nm_per_rad`, `kv_nms_per_rad`, `armature_kg_m2` and `damping_nms_per_rad`.
- `scripts/generate_models.py` now emits 25 `<motor>` actuators into
  `simulation/mujoco/atlas01.xml`, one per hinge joint in config order. Each motor has gear
  ratio 1.0 (joint-space torque), and its control and force ranges are +/- `torque_max_nm` from
  the joint config. Joint `damping` and `armature` come from the config `actuation` block.
- No DoF, dimension, mass or joint limit was changed: 25 DoF (12 legs + 10 arms + 1 waist + 2
  neck), 26 links, 25 hinge joints, 1 free joint, 53 geoms, masses and limits unchanged.
- The validator gained an actuation check and now passes 16/16 checks, including coverage of
  every joint exactly once and finite positive gains, armature and damping.
- These actuator and control values are assumptions for simulation control design. They are
  not supplier data, not measured properties, and no hardware or part number has been selected.

## 4. Floor-only collision decision

This was a user architecture call made after the initial controller tests showed that the
zero pose is not collision-free:

- At the zero pose, non-adjacent link primitives overlap (for example hands and forearms
  through the thighs, pelvis and hip links, shoulder and torso). This produced 46 robot-robot
  contacts with penetration up to about 0.07 m, and standing failed at every gain while
  robot-robot collision was enabled.
- Decision: keep floor-only collision for Mission 002. Robot collision geoms collide with the
  floor only (`contype="2"`, `conaffinity="1"`); robot self-collision is disabled in the
  generated MJCF.
- Risk R-08 (self-collision between links is not modelled) stays open and is documented in
  the risk register. No geometry, dimension, mass or limit change was made to hide the overlap.

## 5. Phase 3: standing controller

`control/standing.py` implements the standing controller and acceptance evaluation:

- Standing target: the zero pose, clamped to each joint's configured `limit_rad`.
- Control law: joint-space PD position and velocity control using `kp_nm_per_rad` and
  `kv_nms_per_rad` from the config `actuation` block.
- Command shaping: the target trajectory is rate-limited by each joint's configured
  `velocity_max_rad_s`.
- Torque limits: commanded torque is clipped to +/- the joint's configured `torque_max_nm`.
- Velocity guard: a torque component that would push a joint already at its configured velocity
  limit faster is zeroed.
- Monitoring: pelvis position (x, y, z), pelvis and torso tilt from world +Z, joint limit
  violations, floor contacts for both feet and non-foot links, torque utilisation, commanded and
  applied torque excess, hinge speed, saturation steps and velocity-limited steps.
- Failure handling: non-finite simulation state or any MuJoCo/model failure returns an explicit
  failed result with `state_finite=False` or `simulation_ok=False` and populated
  `failure_reasons`; it does not raise.

`scripts/run_mission002_standing.py` runs the controller for the predefined duration and
repeats and writes the Mission 002 evidence files.

## 6. Phase 4: criteria and results

Test configuration: 10.0 s simulation at 0.002 s timestep (5000 steps), starting from the zero
pose; evaluation window 2.0 to 10.0 s. All 18 criteria PASS; repeatability over 5 runs PASS.
The thresholds were fixed in `.opencode/state/mission_002_plan.md` before any run, were not
changed after results were seen, and no gain tuning was needed (`kp_scale=1.0`,
`kv_scale=1.0`).

| Criterion | Measured | Threshold | Result |
| --- | --- | --- | --- |
| finite_simulation_state | true | state finite at every step | PASS |
| steps_completed | 5000 | == 5000 | PASS |
| pelvis_z_mean_m | 0.899785 | within 0.900 +/- 0.020 m | PASS |
| pelvis_z_max_deviation_m | 0.000215423 | <= 0.050 m | PASS |
| pelvis_vertical_drift_m | 9.94524e-09 | <= 0.010 m | PASS |
| pelvis_horizontal_drift_m | 0.000118253 | <= 0.050 m | PASS |
| pelvis_max_tilt_deg | 0.0141803 | <= 5.0 deg | PASS |
| torso_max_tilt_deg | 0.0141803 | <= 5.0 deg | PASS |
| max_joint_limit_violation_rad | 1.04269e-05 | <= 0.001 rad outside limit_rad | PASS |
| both_feet_contact_fraction | 1 | >= 0.95 of window steps | PASS |
| non_foot_floor_contact_steps_window | 0 | == 0 | PASS |
| right_foot_slip_m | 4.74605e-07 | <= 0.020 m from t=2.0 s xy | PASS |
| left_foot_slip_m | 4.74605e-07 | <= 0.020 m from t=2.0 s xy | PASS |
| max_command_excess_nm | 0 | <= 1e-06 N m beyond torque_max_nm | PASS |
| max_applied_excess_nm | 0 | <= 1e-06 N m beyond torque_max_nm | PASS |
| max_utilisation_window | 0.0868446 | <= 0.80 of torque_max_nm | PASS |
| max_hinge_speed_window_rad_s | 0.000193451 | <= 0.10 rad/s over window | PASS |
| max_hinge_speed_excess_over_velocity_max_rad_s | 0 | <= 1e-09 rad/s beyond velocity_max_rad_s | PASS |

Summary values:

- Mean pelvis z: 0.899785 m.
- Max pelvis z deviation from 0.900 m: 0.000215 m.
- Vertical drift: 9.945e-09 m.
- Horizontal drift: 0.000118 m.
- Pelvis and torso tilt: 0.014 deg.
- Max joint limit violation: 1.04269e-05 rad.
- Both-feet contact fraction: 1.0.
- Foot slip: 4.74605e-07 m.
- Max torque utilisation: 0.08684.
- Max hinge speed: 0.000193451 rad/s.
- Saturation steps: 0; velocity-limited steps: 0.
- Repeatability: 5/5 repeats passed, scalar metrics identical within 1e-09, max metric
  difference 0.

## 7. Reproduction commands and expected outputs

Run from the repository root on the build machine (Windows 10, Python 3.11.9, MuJoCo 4.2.0,
NumPy 2.4.6, pytest 9.2.0):

| Command | Expected output |
| --- | --- |
| `python -m pytest -q` | `65 passed` |
| `python scripts/validate_config.py` | `16/16 checks passed` |
| `python scripts/generate_models.py --check` | `up to date: 3 generated files match config sha256 ...` |
| `python scripts/run_foundational_checks.py` | `17/17 checks passed, 0 blocker(s)` |
| `python scripts/run_mission002_standing.py` | `overall: PASS`, exit code 0 |

Evidence paths:

- `documentation/validation/repository_audit.md` (Phase 1 baseline audit)
- `documentation/validation/mission_002_report.md` (this report)
- `simulation/results/mission_002_standing.json`
- `simulation/results/mission_002_standing.md`
- `simulation/results/mission_002_standing_log.csv`
- `simulation/results/mission_002_standing.png`
- `simulation/results/foundational_checks.json`
- `simulation/results/foundational_checks.md`
- `simulation/results/validation_summary.json`
- `documentation/validation/validation_report.md`

The standing JSON evidence includes wall-clock timing, so re-running the runner can change only
those timing fields; the measured simulation metrics are deterministic across repeats.

## 8. Deliverables, limitations and non-claims

### Deliverables (file by file)

- `requirements/atlas01_config.json`: added the labelled `actuation` block (assumed per-joint
  control-design placeholders, gear ratio 1.0). Dimensions, masses, DoF and limits unchanged.
- `scripts/generate_models.py`: emits 25 `<motor>` actuators, joint damping and armature from
  the config, and floor-only collision settings (`contype="2"`, `conaffinity="1"`).
- `scripts/validate_config.py`: added the actuation block check (15 -> 16 checks).
- `scripts/run_foundational_checks.py`: updated the step probe and expectations for the
  generated actuators.
- `scripts/run_mission002_standing.py`: standing evidence runner (JSON, Markdown, CSV, PNG).
- `control/__init__.py`, `control/standing.py`: standing controller, metrics and predefined
  criteria.
- `tests/test_actuation.py`: actuator model and config actuation tests.
- `tests/test_standing.py`: controller, collision filter, criteria and evidence tests.
- `simulation/mujoco/atlas01.xml`, `robot-description/urdf/atlas01.urdf`,
  `mechanical/cad/atlas01_cad_spec.json`, and generated validation/evidence outputs:
  regenerated from the updated config.
- `documentation/validation/mission_002_report.md`: this report.
- Documentation updated for Mission 002: `README.md`, `requirements/PRODUCT_REQUIREMENTS.md`,
  `requirements/DESIGN_DECISIONS.md`, `requirements/RISK_REGISTER.md`, `simulation/README.md`,
  `documentation/specifications/build_and_run.md`,
  `documentation/specifications/robot_architecture.md`.

### Limitations and non-claims

- Simulated nominal standing hold only. No disturbance rejection, balance recovery, walking or
  manipulation claim. Mission 003 (balance and recovery) is the next step.
- No physical validation of any kind, and no hardware has been selected.
- Actuator and controller parameters (`actuation` block gains, armature, damping, gear ratio)
  are assumed control-design placeholders, not supplier data or measured hardware properties.
- Robot self-collision is disabled; robot collision geoms collide with the floor only. R-08
  stays open.
- The CAD assembly remains a layout model and is not manufacturing-ready.
- The 25-DoF allocation remains a proposal; open decisions A1-A5 are still open.
- Failed tests: none. All 65 tests pass; all 16 validator checks and 17 foundational checks
  pass with 0 blockers; the standing runner passes with exit code 0.

### New risk entries

- R-15: assumed actuator and control parameters (not supplier data). Mitigation: the config
  labels the block `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` with source
  `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`; docs and report repeat the label; no
  supplier or hardware claim is made.
- R-16: standing evidence is simulation-only nominal standing, with no disturbance or hardware
  validation. Mitigation: evidence and docs state the non-claims; balance recovery and
  disturbance testing are deferred to Mission 003.
- Existing risks updated: R-02 (static-case sizing with no selected actuator; nominal
  simulation passes with assumed gains), R-03 (nominal simulated standing passes; balance
  recovery residual stays open), R-08 (self-collision explicitly disabled, floor-only policy,
  stays open).
