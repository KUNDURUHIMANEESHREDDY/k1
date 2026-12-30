# ATLAS-01 Mission 003 Report: Dynamic Balance and Disturbance Recovery

## 1. Status and scope

- Release: v0.1-alpha.
- Mission: 003, "Dynamic Balance and Disturbance Recovery".
- Branch: `mission-003`, created from `main` @ `bafacb9` (no push, no merge).
- Implementation files: `control/balance.py` (created Task 1, edited Task 2), `scripts/run_mission003_baseline.py`, `scripts/run_mission003_validation.py`, `tests/test_balance.py`, `tests/test_balance_recovery.py`, plus evidence `simulation/results/mission_003_baseline.{json,md,csv}` and `simulation/results/mission_003_validation.{json,md,csv}`.
- This report documents the disturbance harness, baseline vs recovery-layer results per level and per azimuth, reviewer findings, and remaining risks.
- Review status: Code Reviewer PASS (Task 1) / APPROVED (Task 2); Security Auditor PASS (Task 1 and Task 2); robotics/simulation review PASS (concerns C1-C3 non-blocking by design).
- Claim boundary: digital prototype only. All results are simulated disturbance trials on the existing generated model. There is no physical validation, no manufacturing-readiness claim, and no balance recovery, disturbance rejection, walking or manipulation claim beyond measured simulation trials.

## 2. Task 1: disturbance harness and baseline (existing Mission 002 PD)

Task 1 created the frozen disturbance harness and characterised the existing Mission 002 joint-PD standing controller (`control.standing.StandingController`) over the disturbance matrix. No recovery controller was added in Task 1.

### Harness

`control/balance.py` holds the frozen design-gate constants (fixed before any run, never tuned after seeing results):

- Impulse levels: 5, 10, 15 N*s.
- Directions: six evenly spaced horizontal azimuths 0/60/120/180/240/300 deg CCW from +X in world XY (DD-02: +X forward, +Y robot-left, +Z up).
- Trials: 10 per direction per level = 60 trials per level, 180 disturbance trials total.
- Disturbance: world-frame horizontal force applied at the pelvis body centre of mass (MuJoCo body inertial frame origin) for 0.05 s, zero applied moment, force magnitude = impulse / duration, via `data.xfrc_applied[body, 0:3]` with `data.xfrc_applied[body, 3:6] = 0`. Onset t = 5.0 s; trial duration 10.0 s.
- Trial identifiers/seeds: fixed deterministic per `(level, direction, repeat)`; MuJoCo physics carries no stochastic noise, so identical resets produce identical trajectories.
- Gate A: 30 s undisturbed standing, 5 runs, 15000 steps per run.
- Recovery condition: earliest contiguous 0.5 s window after impulse end (t = 5.05 s) where pelvis height stays within +/-20 mm of nominal, base orientation within 2 deg, horizontal pelvis displacement within 30 mm, and trial-wide limits hold; recovery time <= 2.0 s. Final pose checked over the last 0.5 s window.
- Fixed-foot: both feet in floor contact and no non-foot floor contact at every step from impulse onset through trial end; otherwise classified `stepping_required` and the fixed-foot trial fails.
- Joint-limit tolerance: 1e-3 rad; persistent saturation: zero saturated steps per trial; peak utilisation <= 0.95; 0 torque-limit violations; 0 numerical failures.

### Baseline runner

`scripts/run_mission003_baseline.py` runs Gate A and Gate B/C (5/10/15 N*s x 6 directions x 10 trials) with the existing Mission 002 PD and writes `simulation/results/mission_003_baseline.json`, `.md` and trial CSV. Config SHA `83f65fb7d012`; `scripts/generate_models.py --check` reports up to date.

### Baseline results

Tests: 92 passed (`python -m pytest -q`).

| Impulse (N*s) | Required fixed-foot recovery | Trials | Recovered | Rate | Result | Failures |
| --- | --- | --- | --- | --- | --- | --- |
| 5 | >= 100% | 60 | 60 | 100% | PASS | none |
| 10 | >= 80% | 60 | 40 | 66.7% | FAIL | azimuths 120 deg and 240 deg (0/10 each), classified `stepping_required` (foot contact loss) |
| 15 | none (report-only) | 60 | 0 | 0% | REPORT-ONLY | all 60 trials failed (contact loss or joint-limit violation) |

Gate A (30 s standing, 5 runs): 5/5 PASS — peak height error 0.23 mm, horizontal drift 0.12 mm, roll/pitch ~0 deg, zero violations.

Baseline evidence: `simulation/results/mission_003_baseline.{json,md,csv}`.

## 3. Task 2: recovery layer (RecoveryController COM/contact feedback)

Task 2 added a classical fixed-foot recovery layer to `control/balance.py` (`RecoveryController`) around the existing Mission 002 joint-PD standing controller. It adds centre-of-mass (COM) horizontal position/velocity feedback to the ankle joints (ankle strategy), with a COM deadband that keeps nominal standing untouched.

### Controller

`RecoveryController` wraps `StandingController` (kp_scale=1.0, kv_scale=1.0) and, per step, adds COM-feedback ankle torque to the base PD command before the final torque clip:

- Whole-body mass and nominal COM resolved from the config and generated model at the zero pose (never duplicated; see `requirements/atlas01_config.json`).
- COM error measured from world-frame `data.subtree_com[0]`; COM velocity by finite difference.
- Frozen gains: `KP_COM = 6.0` (1/s^2), `kd_com = 2*sqrt(KP_COM)` (critically damped), `COM_DEADBAND_M = 0.005` (below this COM error no recovery torque is applied), `recovery_scale = 2.0`.
- Fixed scalar COM gain per axis (ankle strategy); not a true Jacobian transpose.
- Reactive contact-loss detection (not predictive); contact loss is classified `stepping_required` by the harness; this controller never steps.
- Fixed-foot only; no stepping controller.

Gate A is bit-identical to baseline because the 5 mm COM deadband applies no recovery torque during nominal standing.

### Validation runner

`scripts/run_mission003_validation.py` runs Gate A and Gate B/C with the recovery layer, writes `simulation/results/mission_003_validation.{json,md,csv}`, and exits 0 only when all gates pass. Baseline and new-layer results use identical initial conditions, disturbance specs, and seed identifiers.

### Recovery-layer results

Tests: 110 passed (92 original + 18 new recovery tests).

| Impulse (N*s) | Required fixed-foot recovery | Trials | Recovered | Rate | Result | Baseline rate | Baseline result | Delta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | >= 100% | 60 | 60 | 100% | PASS | 100% | PASS | 0 |
| 10 | >= 80% | 60 | 60 | 100% | PASS | 66.7% | FAIL | +33.3 points |
| 15 | none (report-only) | 60 | 0 | 0% | REPORT-ONLY | 0% | n/a | 0 |

Gate A (30 s standing, 5 runs): 5/5 PASS (bit-identical to baseline due to the 5 mm COM deadband).

Per-azimuth at 10 N*s: baseline failed at 120 deg and 240 deg (0/10 each); the new controller recovers 10/10 at all 6 azimuths (0/10 -> 10/10 at 120 deg and 240 deg).

15 N*s: 0/60 recovered = 0% (report-only) — actuator-limit ceiling, not fixable by gain.

Validation evidence: `simulation/results/mission_003_validation.{json,md,csv}`.

## 4. Per-azimuth comparison at 10 N*s (baseline vs recovery layer)

| Azimuth (deg CCW from +X) | Baseline recovered | Baseline rate | Baseline result | New recovered | New rate | New result | Delta |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 10/10 | 100% | PASS | 10/10 | 100% | PASS | 0 |
| 60 | 10/10 | 100% | PASS | 10/10 | 100% | PASS | 0 |
| 120 | 0/10 | 0% | FAIL (`stepping_required`) | 10/10 | 100% | PASS | +10 |
| 180 | 10/10 | 100% | PASS | 10/10 | 100% | PASS | 0 |
| 240 | 0/10 | 0% | FAIL (`stepping_required`) | 10/10 | 100% | PASS | +10 |
| 300 | 10/10 | 100% | PASS | 10/10 | 100% | PASS | 0 |

## 5. Gate A results (baseline vs recovery layer)

| Criterion | Threshold | Baseline worst measured | Baseline result | New worst measured | New result |
| --- | --- | --- | --- | --- | --- |
| peak pelvis height error | <= 10 mm | 0.23 mm | PASS | 0.23 mm | PASS |
| peak horizontal displacement | <= 10 mm | 0.12 mm | PASS | 0.12 mm | PASS |
| peak base roll | <= 1 deg | ~0 deg | PASS | ~0 deg | PASS |
| peak base pitch | <= 1 deg | ~0 deg | PASS | ~0 deg | PASS |
| joint-limit violations (beyond 1e-3 rad) | 0 steps | 0 | PASS | 0 | PASS |
| non-finite states | 0 | 0 | PASS | 0 | PASS |
| contact-loss steps | 0 | 0 | PASS | 0 | PASS |
| steps completed | 15000 per run | 15000/15000 | PASS | 15000/15000 | PASS |

The recovery layer's Gate A results are bit-identical to baseline (5 mm COM deadband).

## 6. Claims boundary / non-claims

The evidence files record what actually ran: simulated disturbance trials only, deterministic and reproducible, with assumed actuator parameters (`PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` in `requirements/atlas01_config.json`, source `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA`) and robot self-collision disabled (floor-only collision, R-08 open).

They do **not** show physical standing, balance recovery, disturbance rejection, walking or manipulation. A simulation is not physical validation. No physical validation of any kind, no hardware selection, and no manufacturing-readiness claim follows. The fixed-foot recovery result at 10 N*s does not extend to impulses outside the frozen matrix, to off-axis azimuths, or to any hardware.

## 7. Reproduction commands and expected outputs

Run from the repository root (Windows 10, Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6, pytest 9.2.0):

| Command | Expected output |
| --- | --- |
| `python -m pytest -q` | `110 passed` |
| `python scripts/validate_config.py` | `16/16 checks passed` |
| `python scripts/generate_models.py --check` | `up to date: generated files match config sha256 83f65fb7d012` |
| `python scripts/run_mission003_validation.py` | exit code 0 (Gate A 5/5 PASS; 5 N*s 100% PASS; 10 N*s 100% PASS; 15 N*s report-only) |

Mission 002 evidence (`control/standing.py`, `tests/test_standing.py`, `simulation/results/mission_002_standing.*`) remains byte-identical and is not re-run or modified by this report.

## 8. Evidence paths

- `docs/validation/mission_003_report.md` (this report — written under `docs/` per coordinator write scope; plan referenced `documentation/validation/`)
- `simulation/results/mission_003_baseline.json` — Task 1 baseline characterisation (existing Mission 002 PD)
- `simulation/results/mission_003_baseline.md` — Task 1 baseline evidence as tables
- `simulation/results/mission_003_baseline_trials.csv` — Task 1 per-trial log
- `simulation/results/mission_003_validation.json` — Task 2 validation evidence (recovery layer)
- `simulation/results/mission_003_validation.md` — Task 2 validation evidence as tables
- `simulation/results/mission_003_validation_trials.csv` — Task 2 per-trial log
- `requirements/atlas01_config.json` — canonical robot config; actuator block labelled `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`

JSON evidence includes wall-clock timing, so re-running can change only those timing fields; measured simulation metrics are deterministic across repeats.

## 9. Deliverables, limitations and non-claims

### Files created or modified (all untracked on branch `mission-003`)

- CREATE `control/balance.py` (Task 1: harness, frozen constants, injector, classification, criteria; no recovery controller)
- CREATE `scripts/run_mission003_baseline.py` (Task 1)
- CREATE `tests/test_balance.py` (Task 1)
- CREATE `simulation/results/mission_003_baseline.{json,md,csv}` (Task 1)
- EDIT `control/balance.py` (Task 2: added `RecoveryController` and `controller` parameter)
- CREATE `scripts/run_mission003_validation.py` (Task 2)
- CREATE `tests/test_balance_recovery.py` (Task 2)
- CREATE `simulation/results/mission_003_validation.{json,md,csv}` (Task 2)

Mission 002 files (`control/standing.py`, `tests/test_standing.py`, `simulation/results/mission_002_standing.*`, `requirements/atlas01_config.json`, `simulation/mujoco/atlas01.xml`) are untouched and byte-identical.

### Controller limitations (documented as designed)

- Fixed-foot only; no stepping controller; contact loss is classified `stepping_required` and fails the fixed-foot trial. Stepping controller implementation is out of scope for Mission 003.
- 15 N*s is the actuator-limit ceiling (0/60 recovered, both layers); report-only as designed, not fixable by gain (torque saturation).
- Reactive contact-loss detection, not predictive.
- Fixed scalar COM gain per axis (ankle strategy), not a true Jacobian transpose; `recovery_scale = 2.0`, critically damped.
- Only six evenly spaced azimuths and three impulse levels tested; no off-axis azimuths (e.g. 30 deg / 150 deg) beyond the frozen matrix.

### Remaining risks

- 15 N*s fixed-foot ceiling cannot be overcome by gain because of torque saturation; recovery beyond this level requires hardware/actuator changes or a stepping controller, both out of scope.
- No off-axis azimuths (e.g. 30 deg / 150 deg) tested beyond the frozen matrix; performance at intermediate directions is unmeasured.
- Actuator and balance-controller parameters are provisional assumptions (`PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`), not supplier data or measured hardware properties; recovery margins transfer only to simulation with these assumed values.

## 10. Reviewer findings

All reviewer findings PASS/APPROVED:

- Code Reviewer (Task 1): PASS
- Security Auditor (Task 1): PASS
- Code Reviewer (Task 2): APPROVED
- Security Auditor (Task 2): PASS
- Robotics/simulation review: PASS (concerns C1-C3 non-blocking by design)

Mission 002 evidence and docs baselines are preserved intact; Mission 003 is reported separately. No Mission 002 claim is changed.

## 11. New risk entries (additive to requirements/RISK_REGISTER.md)

Added without modifying existing entries (R-02, R-03, R-08, R-15, R-16 unchanged):

| ID | Risk | Sev | Lik | Consequence | Mitigation / current state |
| --- | --- | --- | --- | --- | --- |
| R-17 | Disturbance testing limited to a frozen matrix (5/10/15 N*s x six azimuths x 10 repeats); off-axis azimuths (e.g. 30/150 deg) and higher impulses untested | M | M | Recovery performance outside the frozen matrix is unproven; a real disturbance at an untested direction or magnitude may fail | Results reported per level and per azimuth; frozen matrix recorded in `control/balance.py` and the report; extend the matrix only with a new design-gate decision and pre-registered thresholds |
| R-18 | Fixed-foot recovery only; contact loss is classified `stepping_required` and fails; no stepping controller exists | H | M | Disturbances that require foot placement cannot be recovered within Mission 003 scope; 15 N*s trials fall back to stepping_required/recovery_failed | Documented controller limitation; stepping controller explicitly out of scope; 15 N*s is report-only (actuator-limit ceiling) |
| R-19 | Balance-controller parameters are frozen assumptions (KP_COM=6.0, COM deadband 5 mm, recovery_scale=2.0), not supplier or measured data | H | H | Recovery margins tie to assumed actuator parameters and do not transfer to hardware | Parameters live in `control/balance.py`, derived from config/model where possible; labelled as control-design assumptions; replace with supplier/measured data before hardware work (links to R-15) |
| R-20 | Baseline-passes-thresholds sensitivity: existing Mission 002 PD passes 5 N*s (100%) but fails 10 N*s (66.7%, stepping_required at 120/240 deg); the 10 N*s >= 80% gate depends on the recovery layer | M | M | The 10 N*s pass is contingent on the recovery layer; threshold loosening after results would invalidate the comparison | Thresholds frozen in `.opencode/state/mission_003_plan.md` before runs; no post-hoc loosening; 15 N*s report-only with no mandatory threshold |
