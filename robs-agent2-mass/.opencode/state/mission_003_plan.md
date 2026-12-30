# Mission 003 - Dynamic Balance and Disturbance Recovery

Branch: `mission-003`, created from `main` @ `bafacb9` (no push, no merge without approval).
Worktree: `C:/Users/himan/Downloads/robs-mission-003` (created from `mission-003`).
Status: DESIGN GATE APPROVED. Worktree created at
`C:/Users/himan/Downloads/robs-mission-003` on branch `mission-003`. Task 1 (harness + baseline
comparison) COMPLETE: control/balance.py, scripts/run_mission003_baseline.py,
tests/test_balance.py created; simulation/results/mission_003_baseline.{json,md,csv}
regenerated and . 92 tests pass; Security Audit PASS; Code Review PASS; Mission 002
files byte-identical. Task 2 COMPLETE control/balance.py RecoveryController, scripts/run_mission003_validation.py, tests/test_balance_recovery.py created; mission_003_validation.{json,md,csv} written. 110 tests pass; Security Audit PASS; Code Reviewer APPROVED; 10 N*s recovery 66.7% -> 100% (baseline failed at 120/240 deg; new recovers 10/10 all 6 azimuths); Gate A 5/5; Mission 002/baseline byte-identical. Task 4 (robotics/simulation review) PASS; Task 5 (documentation/report) COMPLETE: report written to `docs/validation/mission_003_report.md` (Hard Rule 1 scope: `docs/**`; plan referenced `documentation/validation/`). Follow-ups outside coordinator scope: add R-17-R-20 to `requirements/RISK_REGISTER.md`, update test count 65->110 in root `README.md`. All implementation gates pass. No push/merge without approval.

## Approved Design-Gate Decisions (frozen before production code)

1. **Impulse levels:** 5, 10 and 15 N*s.
2. **Directions:** six evenly spaced horizontal azimuths 0/60/120/180/240/300 degrees,
   measured counterclockwise from forward (+X), in the world XY plane. Per DD-02,
   +X forward, +Y robot-left, +Z up.
3. **Joint-limit tolerance:** 1e-3 rad. Count a violation only when a joint exceeds its
   configured limit by more than this tolerance.
4. **Persistent saturation:** zero saturated steps per trial. A step is saturated when
   the unclipped torque command exceeds the configured torque limit.
5. **Fixed-foot vs stepping:** Fixed-foot recovery only. Loss of required foot contact is
   classified `stepping_required` and fails the fixed-foot trial. Stepping controller
   implementation is out of scope for Mission 003.
6. **Config and constants:** Keep `requirements/atlas01_config.json` and all Mission 002
   evidence byte-identical. Balance-layer constants live in `control/balance.py` and derive
   quantities from the model wherever possible.
7. **Tooling:** Use installed `tdd`, `code-review`, and `diagnosing-bugs` skills with the
   repository plan/branch/verification workflow.

### Higher-impulse acceptance criteria

- Trials: 10 trials per direction at each level = 60 trials per impulse level.
- 5 N*s: 100% fixed-foot recovery.
- 10 N*s: at least 80% fixed-foot recovery.
- 15 N*s: challenge level; measure and report the success rate. No mandatory pass threshold.
- Successful recoveries retain the recovery-quality requirements: pelvis height within
  +/-20 mm, final orientation within 2 degrees, horizontal displacement within 30 mm,
  recovery within 2 s, and stable recovery for at least 0.5 s.
- Successful-trial conditions also include: 0 joint-limit violations beyond 1e-3 rad,
  0 torque-limit violations, peak torque utilisation <= 95%, 0 persistent saturation steps,
  0 numerical failures, and fixed-foot contact with no non-foot floor contact.

### Extra measurement: neutral pose near limits

- Record per-joint start angle, configured limits, nearest-limit margin, and whether the
  joint starts at or within 1e-3 rad of a configured limit.
- Report the count of trials starting at/near each limit. The 1e-3 rad tolerance handles
  solver residuals; the report must show any joint whose neutral pose sits on a limit.

### Comparison conditions

- Existing Mission 002 PD and the new recovery layer run on identical initial conditions,
  disturbance specs, and seed identifiers.
- Baseline and new-layer results are reported separately.
- The new layer must show measurable improvement at the harder levels.
- All work stays on `mission-003`; Mission 002 evidence remains unchanged.
- Push and merge require explicit user approval.
- No physical balance, real-world safety, or hardware-readiness claim follows from
  simulation results.

## Frozen Harness Constants (Task 1 pre-registration)

- Impulse levels: `(5.0, 10.0, 15.0)` N*s.
- Azimuths: `(0, 60, 120, 180, 240, 300)` degrees CCW from +X in world XY.
- Trials: `10` per azimuth per level.
- Disturbance: horizontal force applied at pelvis body center of mass (MuJoCo body inertial
  frame origin) for `0.05` s, zero applied moment, force magnitude = impulse / duration.
  Force uses world XY; vertical component zero. The implementation must document and test
  the MuJoCo application point semantics.
- Onset: `5.0` s. Trial duration for Gate B/C: `10.0` s. Gate A duration: `30.0` s,
  `5` runs.
- Trial identifiers/seeds: fixed deterministic per `(level, direction, repeat)`; record in
  every trial row. MuJoCo physics in this repo carries no stochastic noise; identical
  resets produce identical trajectories.
- Gate A: 30 s full-run evaluation, 5/5 runs pass; pelvis height max error <= 10 mm
  (max absolute deviation from nominal 0.900 m), pelvis horizontal drift <= 10 mm
  (max horizontal displacement from initial pelvis XY), base roll <= 1 degree, base pitch
  <= 1 degree (ZYX decomposition of pelvis world rotation; record combined tilt too),
  0 joint-limit violations beyond 1e-3 rad, 0 non-finite states, 0 foot-contact-loss steps.
- Recovery condition: from impulse end (t = 5.05 s), find the earliest contiguous 0.5 s
  window fully inside the trial where pelvis height stays within +/-20 mm of nominal, base
  orientation stays within 2 degrees, horizontal displacement from initial pelvis XY stays
  <= 30 mm, and trial-wide limits hold. Recovery time = window start minus impulse end;
  threshold <= 2.0 s.
- Fixed-foot: both feet in floor contact and no non-foot floor contact at every step from
  impulse onset through trial end. Otherwise classify `stepping_required`.
- Final pose checks use the last 0.5 s window: max pelvis height error <= 20 mm, max base
  orientation <= 2 degrees, max horizontal displacement <= 30 mm relative to initial pelvis XY.
- Joint-limit violations use `> 1e-3 rad` beyond configured limits.
- Saturation = any unclipped per-joint torque command magnitude exceeding configured
  `torque_max_nm`; persistent = any saturated step in the trial.
- Torque-limit violation = any applied torque exceeding configured `torque_max_nm` by more
  than the Mission 002 tolerance (1e-6 N*m).
- Peak utilisation uses max over commanded and applied torque / configured torque_max
  across the trial; threshold <= 0.95.
- Numerical failure = exception in stepping or any non-finite qpos, qvel, ctrl, or
  actuator_force; 0 allowed.
- Near-limit = start joint angle within 1e-3 rad of either configured limit.

## Investigation Report

### Conventions in scope
- `requirements/atlas01_config.json` is the single source of truth for robot numbers
  (DD-01); generated files (`robot-description/urdf/atlas01.urdf`,
  `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never
  hand-edited; `scripts/generate_models.py --check` and tests enforce drift.
- Claims discipline: "A simulation is not physical validation." No walking, balance-recovery,
  manipulation, hardware or manufacturing-readiness claim beyond what measured evidence shows.
- Preserve Mission 002 work and thresholds (`control/standing.py`, `STANDING_CRITERIA`,
  `tests/test_standing.py`, `simulation/results/mission_002_standing.*`). Do not edit Mission
  002 evidence or loosen thresholds after seeing results.
- 25-DoF allocation, dimensions, masses and joint limits remain unchanged; A1-A5 architecture
  review stays open. Floor-only robot collision (DD-14, R-08 open) remains the model policy.
- User git rule: work on a separate branch; no push or merge without approval. `robs/`,
  `.opencode/state/current_plan.md` (stale robs plan) and `.handoff/` stay untouched.

### Existing objects this mission extends
- Model (`simulation/mujoco/atlas01.xml`, generated): 27 bodies, 25 hinge joints + 1 free
  joint, 25 torque motors, floor-only robot collision. Measured baseline: total mass 47.3 kg,
  whole-body COM z 0.864 m at zero pose, nominal pelvis height 0.900 m, foot collision boxes
  0.24 m x 0.09 m x 0.06 m at y = +/-0.10 m (approx 0.24 m x 0.29 m support footprint),
  floor friction `[1.0, 0.5, 0.1]`, timestep 0.002 s.
- `control/standing.py`: `StandingController` (config-gain joint PD, clipped torque,
  velocity guard, limit clamping), `run_standing`, `evaluate_criteria`, `run_repeated`;
  module-level `STANDING_CRITERIA` (10 s, window 2-10 s, 5 repeats). No disturbance-injection
  or COM/support-polygon API exists yet.
- `scripts/run_mission002_standing.py`: evidence runner pattern (JSON/MD/CSV/PNG, exit 0 only
  on pass). `simulation/results/` holds generated evidence.
- Tests: 65 passing at baseline (`python -m pytest -q`).
- Tools available: Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6, matplotlib, scipy; pytest 9.2.0.
  Requested Superpowers skills are not installed in this environment; equivalent installed
  workflow skills are `tdd`, `code-review`, `diagnosing-bugs` and the existing plan/branch/
  verify/review process.

### Baseline characterization (current Mission 002 PD, ad-hoc probes)

**Gate A - 30 s standing, 5 runs** (existing `StandingController`, reset zero pose):
- 15000 steps per run; 5/5 runs identical (max metric diff 0.0); all finite.
- Pelvis z mean 0.899785 m (mean error 0.000215 m); max |z - 0.900| 0.000215 m.
- Pelvis horizontal drift 0.000118 m; pelvis/torso max tilt 0.01418 deg.
- Joint-limit violation max 1.043e-05 rad (**fails literal 0**, passes 1e-3 rad tolerance).
- Both-feet contact fraction 1.0; non-foot floor contacts 0; foot slip 4.746e-07 m.
- Max utilisation 0.08684; saturation steps 0; torque limit excess 0 (Mission 002 evidence).

**Gate B/C - proposed 1/2/3 N*s impulses** (probe: horizontal force on pelvis body via
`data.xfrc_applied`, fixed 0.05 s duration, onset t=5.0 s, 10 s total, 6 azimuths
0/60/120/180/240/300 deg, 18 trials, recovery condition with 1e-3 rad limit tolerance and
fixed-foot contact required):
- Every trial passed all Gate C limits; worst case across 6 directions x 3 levels:
  final z deviation 0.0002 m; final window tilt 0.061 deg; final window xy 0.0008 m;
  peak tilt 0.43 deg; peak xy 0.0047 m; peak utilisation 0.174;
  peak joint-limit violation 3.13e-04 rad; contact loss steps 0; non-foot contacts 0;
  saturation steps 0. Conditions held continuously from disturbance onset, so recovery
  (0.5 s stable window) was satisfied within 0.002 s.
- Therefore the 1/2/3 N*s setup is measurable and reproducible, but the existing PD already
  passes it; the proposed levels do not discriminate a new recovery controller.

**High-impulse sensitivity (same probe, baseline PD, 0.05 s duration)**:
- 5 N*s: all 3 tested azimuths passed (peak tilt 0.7 deg, xy 9 mm, util 0.23, limit 4.94e-4).
- 10 N*s lateral (90 deg): 121 steps of foot contact loss, recovery 0.386 s, peak xy 19 mm,
  util 0.25 (would be `stepping_required` under strict fixed-foot classification).
- 15 N*s: longitudinal joint-limit residual 1.1e-3 rad (>1e-3), lateral contact loss 247
  steps, recovery 0.724 s.
- 20 N*s: recovery 0.61-1.72 s, lateral contact loss 676 steps, limit residual ~1.4e-3 rad,
  util up to 0.70.
- 30 N*s: longitudinal recovery 2.33 s (>2 s) and limit 2.1e-3; lateral/backward fall
  (peak tilt ~106-109 deg, contact loss, util 1.0, saturation).
- Characterisation uncertainty: probe used Python `data.xfrc_applied[pelvis, 0:3]`; the
  final injector must explicitly define the application point relative to pelvis body/COM
  and the equivalent torque, then remain fixed. Probe is deterministic and not committed.

### Genuinely new surface
- `control/balance.py`: classical fixed-foot balance controller (COM/contact feedback
  layer around the existing config-gain PD), deterministic horizontal impulse injector,
  disturbance detector, support/contact/mode classification, recovery metrics and Gate A/C
  definitions.
- `scripts/run_mission003_baseline.py` + baseline evidence files (reproducible baseline
  characterization with existing PD; optional if equated with validation runner).
- `scripts/run_mission003_validation.py`: runs Gate A (30 s x 5) and Gate B/C (levels x 6
  dirs x 10 trials), writes JSON/MD/CSV/PNG evidence, exit 0 only on all gates pass.
- `tests/test_balance.py` (or `tests/test_mission003.py`): automated tests for impulse
  integral/determinism, COM/contact feedback, detection, fixed-foot/stepping classification,
  Gates A/B/C, repeatability, failure handling and evidence freshness.
- `documentation/validation/mission_003_report.md`; risk register and doc reconciliation.

### Stored vs derived vs projected
- Stored: existing canonical config only (unchanged); generated MJCF unchanged. Balance-layer
  constants live in `control/balance.py` and derive quantities from the model where possible.
- Derived per step: pelvis/com state, support/contact flags, disturbance state, detection timings,
  torques, utilisation, limits, recovery time.
- Evidence (generated, not hand-copied): JSON summaries + CSV trial logs + plots; report
  tables consume those values.

### Producers and consumers
- Baseline runner consumes `control/standing.py` and writes baseline evidence; validation
  runner consumes `control/balance.py` and writes final evidence; tests consume both and
  the evidence; report consumes evidence. Every new producer gets its consumer in the same
  task slice.

### Doc/code conflicts to resolve later
- README/PRD/DD currently describe Mission 003 as future work; Mission 003 report and
  reconciliation must be updated only after implementation. No Mission 002 claim changed.
- Existing `RISK_REGISTER.md` has R-02/R-03/R-08/R-15/R-16; Mission 003 needs new entries
  for disturbance testing limits, fixed-foot vs stepping, assumed balance controller
  parameters, and the baseline-passes-thresholds sensitivity.

## Design Comparison (Phase 1)

1. **Classical control first (recommended).** Keep the Mission 002 config-gain joint PD as
   the inner posture loop. Add a deterministic fixed-foot balance layer:
   - measure whole-body COM position/velocity from MuJoCo subtree COM + COM Jacobian,
     base roll/pitch, joint states, foot/floor contacts and support footprint;
   - disturbance detector (onset from COM velocity/error, base angular state or contact
     change; records detection step);
   - COM feedback correction mapped to leg joints (ankle/hip) via the COM Jacobian
     transpose with model-derived gravity/height terms, plus existing PD; clamp total torque
     per configured limits and keep the velocity-limit guard;
   - explicit fixed-foot vs stepping_required classification, and explicit failed result
     (reasons) on non-finite state, MuJoCo failure, limit violation, fall or stepping.
   Simple, explainable, deterministic, no new probes/config needed, measurable failure
   modes. Even though baseline PD passes 1/2/3 N*s, this adds the required COM/contact
   feedback, detection and mode separation and should preserve or improve margins.

2. **Model-based balance (LIPM/capture-point/MPC).** More controller parameters and model
   assumptions; overkill for fixed-foot recovery under the approved small impulses; harder
   to explain/verify; not recommended for Mission 003. Could be a later comparison if the
   approved disturbance levels require it.

3. **Hybrid classical + learned (RL).** Rejected for Mission 003: requires training
   infrastructure, reward design, seed/runtime nondeterminism and much stronger validation;
   no approved design justifies it. Long-term roadmap direction only after classical
   recovery has measured results.

Recommended: **Approach 1** for Mission 003; no RL.

## Approved Task Plan (after design approval)

0. DONE: Create the separate worktree `C:/Users/himan/Downloads/robs-mission-003` on branch
   `mission-003` from `main` @ `bafacb9`; keep `mission-002` untouched; no push/merge.
1. Task 1 (harness + baseline comparison, no recovery controller):
   CREATE `control/balance.py` with the frozen disturbance injector, config-derived impulse
   force and azimuth math, trial-spec/seed builder, fixed-foot/stepping classification,
   Gate A/B/C criteria and evaluation, near-limit start measurement, and metrics using
   existing `control/standing.py` for the baseline controller.
   CREATE `scripts/run_mission003_baseline.py`: runs Gate A 30 s x 5 and Gate B/C
   `5/10/15 N*s` x 6 directions x 10 trials with the existing Mission 002 PD, writes
   `simulation/results/mission_003_baseline.json`, `.md`, and trial CSV; exit 0 when the
   baseline evidence run completes and writes valid evidence, while reporting pass/fail
   against the approved criteria per level and direction. No recovery layer code.
   CREATE `tests/test_balance.py`: harness tests for frozen constants, impulse integral,
   direction/magnitude, deterministic reset/seed schedule, near-limit measurement, Gate A
   criteria, recovery evaluation/classification, failure handling, and evidence freshness.
2. Task 2 (recovery layer): CREATE the classical fixed-foot balance controller in
   `control/balance.py` (COM/contact feedback, disturbance detector, torque limits,
   explicit fixed-foot/stepping failure) and `scripts/run_mission003_validation.py` with
   separate results from baseline, identical initial conditions/disturbances/seeds,
   comparison summary and `simulation/results/mission_003_validation.*` evidence.
3. Task 3: CREATE `tests/test_balance_recovery.py` (or extend `tests/test_balance.py`)
   covering recovery layer, COM/contact feedback, detection, limits, failure modes,
   reproducibility, and evidence freshness; run full `python -m pytest -q`, validator,
   generator check, and runners.
4. Independent reviews: Code Reviewer, Security Auditor, and robotics-specific review of
   simulation assumptions, actuator constraints and controller failure modes. Fix accepted
   findings without loosening approved thresholds.
5. Documentation/report: CREATE `documentation/validation/mission_003_report.md`; update
   `requirements/RISK_REGISTER.md`, README/PRD/DD/simulation/docs test counts and Mission
   003 status after evidence exists. Preserve Mission 002 evidence/docs baselines.
6. Commit on `mission-003` only after mandatory gates pass and reviews are clean; no
   push/merge without explicit user approval. Final report lists implementation, files,
   exact commands, results per level, failed trials/explanations, limitations, reviewer
   findings, commit SHA, remaining risks; report PARTIAL/FAILED honestly if any mandatory
   criterion fails.

## Evidence Scope Boundary
- Simulation only, digital prototype. Never claim physical validation, manufacturing
  readiness, walking, manipulation or balance recovery beyond measured simulation trials.
- Thresholds may be changed only with documented justification and user approval BEFORE
  evaluation is repeated; no post-hoc loosening.
