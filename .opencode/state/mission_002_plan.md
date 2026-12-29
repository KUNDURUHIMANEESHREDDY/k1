# Mission 002 — Actuator Dynamics & Controlled Standing

Branch: `mission-002` (do not push to `main`; commit locally on branch only).
Baseline: `main` @ `1773960` = `origin/main` (`KUNDURUHIMANEESHREDDY/k1`).

## Investigation Report (Coordinator, verified on baseline)

### Conventions in scope
- `requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated
  files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`,
  `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and
  `tests/test_models.py` fails on drift.
- DD-11: MJCF is currently passive. DD-12: `torque_max_nm` / `velocity_max_rad_s` live only in the
  config and "will drive MJCF actuators in Day 2".
- Claims discipline: no physical validation, no manufacturing readiness, no walking/balance claims;
  estimates labelled. `torque_max_nm` is a provisional static-load estimate.
- 25-DoF allocation (12 legs + 10 arms + 1 waist + 2 neck) must not change (user rule; A1-A5 remain
  an open architecture-review item, untouched).

### Existing objects this change extends
- `requirements/atlas01_config.json`: top-level `simulation_defaults`, `joints` (25, with
  `torque_max_nm`, `velocity_max_rad_s`, `limit_rad`), `torque_justification`.
- `scripts/generate_models.py`: `generate_mjcf` emits bodies, hinge joints (`range` only), sensors;
  no `<actuator>`; no joint damping/armature.
- `scripts/validate_config.py`: 15 checks. `scripts/atlas_core.py`: config/FK/inertial helpers.
- `scripts/run_foundational_checks.py`: 17 checks; passive probe at lines ~180-215 asserts
  `model.nu == 0` and must be reconciled when actuators appear.
- `tests/`: 39 tests passing (`conftest.py` puts `scripts/` on `sys.path`).
- `control/` exists (`.gitkeep` only), `simulation/results/` holds generated evidence.
- `robs/` is an unrelated earlier prototype (preserve untouched). `.opencode/state/current_plan.md`
  is a stale `robs` plan (preserve untouched; not authoritative for ATLAS-01).

### Genuinely new surface
- `actuation` block in config (assumed per-joint gains, armature, joint damping; labelled assumed).
- MJCF joint `damping`/`armature` + `<actuator>` section (25 torque motors from `torque_max_nm`).
- `control/standing.py` (controller, standing runner, metrics, predefined criteria).
- `scripts/run_mission002_standing.py` (evidence runner).
- `tests/test_actuation.py`, `tests/test_standing.py`.
- `documentation/validation/repository_audit.md`, `documentation/validation/mission_002_report.md`.
- Evidence under `simulation/results/` (json, md, csv, png).

### Stored vs derived vs projected
- Stored (config): joint actuation estimates and limits.
- Derived: MJCF actuators/damping/armature (generated, sha-stamped), controller torques each step,
  metrics computed from the recorded simulation log.
- Projected: report tables and plots generated from the results JSON/CSV; no stored derived values
  hand-copied into docs.

### Producers and consumers
- Task 2: generator writes actuator/damping/armature into `latest` MJCF; consumed by MuJoCo compile
  and `tests/test_actuation.py`; validator validates the config block.
- Task 3: `control/standing.py` produces controller + `run_standing` metrics; consumed by
  `scripts/run_mission002_standing.py` (writes evidence).
- Task 4: tests consume public API of `control/standing.py` and the generated MJCF.
- Task 5: report/docs consume evidence files produced by the runner.

### Doc/code conflicts found (to resolve in audit + final docs)
- `README.md` says 39 tests; `requirements/PRODUCT_REQUIREMENTS.md` says 34 tests.
- README / PRD / DD-11 / simulation README say no actuators or controller; Mission 002 changes that.
- `.opencode/state/current_plan.md` describes the old `robs` simulator, not ATLAS-01.

### Open questions for the user
None blocking. DoF alternatives A1-A5 stay open and unchanged (explicit user rule). Actuator and
gain values are assumptions, labelled in config and report (user permits clearly labelled assumed
values; no supplier specs will be invented).

## Design decisions for Mission 002
- Actuator values added under `actuation` in the canonical config, status label stating they are
  assumed control-design placeholders (not supplier data). Dimensions, masses, DoF, limits unchanged.
- MJCF: one `<motor>` per hinge joint, `gear` from config (1.0 joint-space torque), ctrlrange and
  forcerange = +/- `torque_max_nm`; joint `damping` and `armature` from config.
- Controller: Python PD position/velocity control at the 0.002 s simulation step, target trajectory
  rate-limited by `velocity_max_rad_s` and clamped to joint limits, torque clipped to
  `torque_max_nm`, velocity-limited. Standing target pose = documented zero pose.
- Predefined acceptance criteria (fixed before any run; thresholds NOT tuned after results):
  - run: 10.0 s = 5000 steps at dt 0.002 s from zero pose; evaluation window t in [2.0, 10.0] s.
  - finite state for every step; explicit failure result on non-finite state.
  - pelvis z mean in [0.880, 0.920] m; max |pelvis z - 0.900| <= 0.050 m over window.
  - pelvis vertical drift |mean(last 1 s) - mean([2,3] s)| <= 0.010 m.
  - pelvis horizontal drift <= 0.050 m from t=0.
  - max tilt of pelvis and torso_link from world +Z <= 5.0 deg over window.
  - no joint outside configured limits by more than 1e-3 rad at any step.
  - both feet in contact in >= 95% of window steps; no non-foot link touching the floor; foot
    horizontal slip <= 0.020 m from its t=2.0 s position over window.
  - commanded and applied actuator force <= torque_max_nm; max steady-state utilization in window
    <= 0.80; max |qdot| in window <= 0.10 rad/s (and never above velocity_max_rad_s).
  - repeatability: 5 repeated runs all pass; metrics identical across repeats within 1e-9 (deterministic).
  - these thresholds test a simulated nominal standing hold only; no disturbance rejection,
    walking or balance recovery claim (Mission 003+).

## Revised assumption (user decision, post-Task 3)
- Superseded assumption: the generated MJCF keeps MuJoCo's default robot-robot collision on.
- Measured fact: at the zero pose, non-adjacent link primitives overlap (hands/forearms through
  thighs, pelvis/hip links, shoulder/torso); 46 internal contacts make standing fail at every gain.
- User decision (architecture call): keep floor-only collision. Robot collision geoms collide with
  the floor only (contype 2, conaffinity 1); robot self-collision is disabled for Mission 002 and
  stays an explicit documented limitation (R-08 open).
- Original plan remains valid otherwise (tasks, files, criteria unchanged). New invariant: tests and
  docs must state the floor-only collision policy; no DoF/dimension/limit changes.

## Tasks
1. Repository reconciliation audit -> CREATE `documentation/validation/repository_audit.md` (Phase 1). DONE
2. Actuator model: config `actuation`, MJCF motors/damping/armature, validator, checks, tests. DONE
3. Standing controller + runner: `control/standing.py`, `scripts/run_mission002_standing.py`, evidence. DONE
   (plus collision filter change in `scripts/generate_models.py` per user decision above).
4. Automated standing tests -> CREATE `tests/test_standing.py`; run full suite (Phase 4).
5. Docs + report: CREATE `documentation/validation/mission_002_report.md`; update README,
   PRD, DD, risk register, simulation README, build_and_run, robot_architecture, test counts (Phase 5).
6. Reviews (Code Reviewer, Security Auditor) and fix cycles; final verification; commit on branch.

## Out of scope
- 25-DoF allocation changes, dimensions, masses, walking, balance recovery, disturbance testing,
  manipulation, ROS 2, Isaac Lab, hardware/manufacturing claims, pushing to `main`.
- `robs/`, `.opencode/state/current_plan.md`, `.handoff/` untouched.
