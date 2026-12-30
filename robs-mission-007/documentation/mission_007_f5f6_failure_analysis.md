# Mission 007 - F5 (Delay) and F6 (Combined) Failure Analysis

**Status:** read-only analysis of committed Mission 004 evidence. No Mission 004 file was modified.
**Branch:** `mission-007` (worktree `C:\Users\himan\Downloads\robs-mission-007`)
**Consumer:** Coordinator / final report (Task 6).

## 1. Purpose and scope

This document is a read-only failure analysis of Mission 004's F5 (Delay) and F6 (Combined)
robustness scenarios. It documents per-scenario success rates and failure reasons from the
committed per-trial evidence, forms root-cause hypotheses, and preserves the F5 25/100 FAIL
and F6 25/100 FAIL pass rates exactly as recorded.

All findings are simulation characterization only: **a simulation is not physical validation**.
No physical claim is made or implied. The Mission 003 15 N s test (0/60) is not redefined;
it is cited only as historical context where relevant.

Nothing in this document weakens, conceals, or downgrades any F5 or F6 failure. Results are
reported per delay level and per combined scenario, so no weak scenario is masked by an
aggregate-only percentage (Mission 004 family-by-family acceptance rule).

## 2. Source evidence (committed, unmodified)

All evidence below was read from committed files; none was modified.

| Evidence file | Contents |
|---|---|
| `simulation/results/mission_004/mission_004_delay_variation.json` | F5 per-trial evidence (100 runs) |
| `simulation/results/mission_004/mission_004_combined_uncertainty.json` | F6 per-trial evidence (100 runs) |
| `simulation/results/mission_004/mission_004_summary.md` | Per-family summary table (FAIL per family) |
| `simulation/results/mission_004/mission_004_delay_variation.md` | F5 per-run summary |
| `simulation/results/mission_004/mission_004_combined_uncertainty.md` | F6 per-run summary |

Shared experiment setup (from the committed JSON headers):
- Generator: `experiments/runner/runner.py`
- Model: `simulation/mujoco/atlas01.xml`; joint-space PD standing controller, zero-pose target, torque clipped to `torque_max_nm`
- Simulation: 10.0 s at 0.002 s timestep (5000 steps), evaluation window 2.0-10.0 s
- Config sha256: `83f65fb7d...` (identical for F5 and F6)
- Environment: Python 3.11.9, Windows 10, MuJoCo 4.2.0, NumPy 2.4.6
- `non_claims`: "A simulation is not physical validation."

Pass/fail criteria (17 criteria per run; all must pass for a trial to pass):

| Criterion | Threshold |
|---|---|
| finite_simulation_state | state finite at every step |
| steps_completed | == 5000 |
| pelvis_z_mean_m | 0.900 +/- 0.020 m |
| pelvis_z_max_deviation_m | <= 0.050 m |
| pelvis_vertical_drift_m | <= 0.010 m |
| pelvis_horizontal_drift_m | <= 0.050 m |
| pelvis_max_tilt_deg / torso_max_tilt_deg | <= 5.0 deg |
| max_joint_limit_violation_rad | <= 0.001 rad outside limit |
| both_feet_contact_fraction | >= 0.95 of window steps |
| non_foot_floor_contact_steps_window | == 0 |
| right_foot_slip_m / left_foot_slip_m | <= 0.020 m from t=2.0 s xy |
| max_command_excess_nm / max_applied_excess_nm | <= 1e-06 N m beyond torque_max_nm |
| max_utilisation_window | <= 0.80 of torque_max_nm |
| max_hinge_speed_window_rad_s | <= 0.10 rad/s over window |
| max_hinge_speed_excess_over_velocity_max_rad_s | <= 1e-09 rad/s beyond velocity_max_rad_s |

## 3. F5 - Delay (25/100 FAIL)

Experiment design: delay swept over 1 / 5 / 10 / 20 ms (actual 0 / 2 / 5 / 10 timesteps at
0.002 s), 5 seeds per delay level, 5 repeats per seed = 25 trials per level, 100 trials total.

### 3.1 Per-delay-level results

| Delay | Actual delay | Trials | Pass | Fail | Pass rate | Level result |
|---|---|---|---|---|---|---|
| 1 ms | 0 timesteps | 25 | 25 | 0 | 100% | pass at level |
| 5 ms | 2 timesteps | 25 | 0 | 25 | 0% | FAIL at level |
| 10 ms | 5 timesteps | 25 | 0 | 25 | 0% | FAIL at level |
| 20 ms | 10 timesteps | 25 | 0 | 25 | 0% | FAIL at level |
| **Total** | | **100** | **25** | **75** | **25%** | **FAIL** |

**F5 Delay: 25 pass / 100 trials = 25% pass rate, result FAIL.** Preserved exactly as
recorded in `mission_004_delay_variation.json` (see section 7).

### 3.2 Failure reasons per delay level

Counts are trials (out of 25 at that level) in which the criterion failed.

**Delay 1 ms (actual 0 timesteps):** 0 failures. All 17 criteria pass in all 25 trials.
Representative pass metrics: pelvis z mean 0.899785 m, max tilt 0.014 deg, both-feet contact
1.0, max utilisation 0.087, max hinge speed 0.00019 rad/s.

**Delay 5 ms (actual 2 timesteps):** all 25 trials fail. Failed criteria (25/25 trials each):

| Failure reason | Observed at failure | Threshold |
|---|---|---|
| pelvis_horizontal_drift_m | 0.0977 m | <= 0.050 m |
| max_joint_limit_violation_rad | 0.0249 rad | <= 0.001 rad |
| both_feet_contact_fraction | 0.7756 | >= 0.95 |
| right_foot_slip_m | 0.0871 m | <= 0.020 m |
| left_foot_slip_m | 0.0797 m | <= 0.020 m |
| max_utilisation_window | 1.0 | <= 0.80 |
| max_hinge_speed_window_rad_s | 8.74 rad/s | <= 0.10 rad/s |

**Delay 10 ms (actual 5 timesteps):** all 25 trials fail; all 15 state/criteria checks fail in
all 25 trials (only `finite_simulation_state`, `steps_completed`, `max_command_excess_nm`,
`max_applied_excess_nm` remain true). Representative failing metrics:

| Failure reason | Observed range at failure | Threshold |
|---|---|---|
| pelvis_z_mean_m | 0.203-0.443 m | 0.900 +/- 0.020 m |
| pelvis_z_max_deviation_m | up to 0.777 m | <= 0.050 m |
| pelvis_vertical_drift_m | up to 0.776 m | <= 0.010 m |
| pelvis_horizontal_drift_m | up to 0.975 m | <= 0.050 m |
| pelvis_max_tilt_deg | up to 113.8 deg | <= 5.0 deg |
| torso_max_tilt_deg | up to 113.8 deg | <= 5.0 deg |
| max_joint_limit_violation_rad | up to 0.1927 rad | <= 0.001 rad |
| both_feet_contact_fraction | 0.18-0.38 | >= 0.95 |
| non_foot_floor_contact_steps_window | up to 3281 steps | == 0 |
| right_foot_slip_m | up to 0.307 m | <= 0.020 m |
| left_foot_slip_m | up to 0.307 m | <= 0.020 m |
| max_utilisation_window | 1.0 | <= 0.80 |
| max_hinge_speed_window_rad_s | up to 19.5 rad/s | <= 0.10 rad/s |
| max_hinge_speed_excess_over_velocity_max_rad_s | up to 9.32 rad/s | <= 1e-09 rad/s |

**Delay 20 ms (actual 10 timesteps):** all 25 trials fail; all 15 state/criteria checks fail in
all 25 trials. Worst observed metrics across the level:

| Failure reason | Observed range at failure | Threshold |
|---|---|---|
| pelvis_max_tilt_deg / torso_max_tilt_deg | up to 114.8 deg | <= 5.0 deg |
| both_feet_contact_fraction | down to 0.018 | >= 0.95 |
| non_foot_floor_contact_steps_window | up to 3281 steps | == 0 |
| pelvis_vertical_drift_m | up to 0.776 m | <= 0.010 m |
| pelvis_horizontal_drift_m | up to 0.975 m | <= 0.050 m |
| max_joint_limit_violation_rad | up to 0.1927 rad | <= 0.001 rad |
| right/left foot slip | up to 0.843 m | <= 0.020 m |
| max_utilisation_window | 1.0 | <= 0.80 |
| max_hinge_speed_window_rad_s | up to 36.7 rad/s | <= 0.10 rad/s |
| max_hinge_speed_excess_over_velocity_max_rad_s | up to 24.7 rad/s | <= 1e-09 rad/s |

### 3.3 Recovery rate by delay setting

"Recovery" here means the standing controller keeps the pelvis within the pass criteria over
the evaluation window (no explicit recovery criterion exists in the committed evidence).

| Delay | Recovery (pass) rate | Trials recovered |
|---|---|---|
| 1 ms | 100% | 25/25 |
| 5 ms | 0% | 0/25 |
| 10 ms | 0% | 0/25 |
| 20 ms | 0% | 0/25 |

### 3.4 Best and worst delay levels

- **Best:** 1 ms - 25/25 pass, zero failure reasons, behaviour indistinguishable from nominal.
- **Worst:** 20 ms - 0/25 pass, largest state excursions (tilt up to ~115 deg, contact fraction
  down to ~0.02, vertical drift up to ~0.78 m, hinge speed up to ~36.7 rad/s).
- **Cliff:** pass rate drops from 100% at 1 ms to 0% at 5 ms and stays at 0% through 20 ms;
  severity of failure grows with delay (contact/slip/saturation at 5 ms; gross instability at
  10-20 ms).

## 4. F6 - Combined Uncertainty (25/100 FAIL)

Experiment design: one combined scenario, `combined-001`, 100 trials (seeds 0-19, 5 repeats
each). Delay is assigned per seed group: seeds {0,4,8,12,16} -> 1 ms, {1,5,9,13,17} -> 5 ms,
{2,6,10,14,18} -> 10 ms, {3,7,11,15,19} -> 20 ms, i.e. 25 trials per delay level, identical
structure to F5. `overall_passed: false` in the committed evidence.

### 4.1 Per-combined-scenario results

| Scenario | Delay sub-levels | Trials | Pass | Fail | Pass rate | Result |
|---|---|---|---|---|---|---|
| combined-001 | 1 / 5 / 10 / 20 ms | 100 | 25 | 75 | 25% | FAIL |

**F6 Combined: 25 pass / 100 trials = 25% pass rate, result FAIL.** Preserved exactly as
recorded in `mission_004_combined_uncertainty.json` (see section 7).

### 4.2 Per-delay breakdown within combined-001

| Delay | Trials | Pass | Fail | Failure reasons (trial count out of 25) |
|---|---|---|---|---|
| 1 ms | 25 | 25 | 0 | none |
| 5 ms | 25 | 0 | 25 | max_joint_limit_violation_rad 25, max_utilisation_window 25, max_hinge_speed_window_rad_s 25 |
| 10 ms | 25 | 0 | 25 | all 15 state/criteria checks, 25 each |
| 20 ms | 25 | 0 | 25 | all 15 state/criteria checks, 25 each |

Aggregate reason counts across all 75 F6 failures:

| Failure reason | Trials failing (of 100) | Fails only at delay |
|---|---|---|
| max_joint_limit_violation_rad | 75 | 5 / 10 / 20 ms |
| max_utilisation_window | 75 | 5 / 10 / 20 ms |
| max_hinge_speed_window_rad_s | 75 | 5 / 10 / 20 ms |
| pelvis_z_mean_m | 50 | 10 / 20 ms |
| pelvis_z_max_deviation_m | 50 | 10 / 20 ms |
| pelvis_vertical_drift_m | 50 | 10 / 20 ms |
| pelvis_horizontal_drift_m | 50 | 10 / 20 ms |
| pelvis_max_tilt_deg | 50 | 10 / 20 ms |
| torso_max_tilt_deg | 50 | 10 / 20 ms |
| both_feet_contact_fraction | 50 | 10 / 20 ms |
| non_foot_floor_contact_steps_window | 50 | 10 / 20 ms |
| right_foot_slip_m | 50 | 10 / 20 ms |
| left_foot_slip_m | 50 | 10 / 20 ms |
| max_hinge_speed_excess_over_velocity_max_rad_s | 50 | 10 / 20 ms |

Representative failing metrics in F6: at 5 ms, max utilisation 0.9, hinge speed ~6.4 rad/s;
at 10 ms, tilt up to 113 deg, hinge speed up to 18.8 rad/s; at 20 ms, tilt up to 115 deg,
hinge speed up to 33.1 rad/s.

### 4.3 Which uncertainty dimensions dominate, and interaction effects

The committed per-run evidence records **delay** as the only varied input dimension (delay 1/5/10/20 ms per seed group). The run records contain no separate actuator, sensor, terrain, or payload parameter columns, so dominance of those dimensions cannot be computed from the committed files.

From what is recorded:
- **Delay dominates.** Every pass occurs at 1 ms; every fail occurs at 5/10/20 ms. The failure gradient with delay in F6 mirrors F5 exactly.
- At 5 ms the dominant failure signature is actuator-margin and contact erosion (utilisation 0.9 vs 0.80 threshold, hinge speed ~6.4 rad/s vs 0.10 rad/s limit, joint-limit violation). Pelvis/contact criteria still pass at 5 ms in F6 (unlike F5 at 5 ms, where they also fail), so the combined-001 seeds sit slightly closer to the boundary but cross it for the same reasons.
- At 10-20 ms the signature is gross dynamic instability (tilt >100 deg, contact fraction <0.2, non-foot floor contact, velocity-limit excess).

**Interaction effects (delay x actuator x sensor x terrain x payload):** not isolatable from committed evidence; recorded as hypothesis H5 in section 5, not as a measured result.

## 5. Root-cause hypotheses (hypotheses, not confirmed facts)

Each item below is a hypothesis to be tested, not a confirmed finding.

**H1 - Delay-induced phase lag drives the instability.** The PD controller corrects from a
stale state; at 2+ timesteps of delay the corrective torque arrives after the error has grown,
so corrective action overshoots and tracking error grows with delay. Consistent with the
monotonic worsening from 1 ms (pass) to 5 ms (fail) to 10/20 ms (gross instability).

**H2 - Torque-margin erosion precedes contact loss.** Max utilisation reaches 1.0 (F5) /
0.9 (F6) at 5 ms against the 0.80 threshold, i.e. the actuator is already saturated while the
pelvis is still near nominal. Once saturated, the controller cannot generate the restoring
torque needed to keep both feet in contact.

**H3 - Contact loss and foot slip cause drift and joint-limit violations.** Both-feet contact
fraction falls to 0.78 at 5 ms and to ~0.02 at 20 ms; foot slip reaches 0.08-0.84 m against
the 0.02 m threshold. Sliding and intermittent contact explain the horizontal drift
(up to ~0.98 m) and joint-limit violations (up to ~0.19 rad) observed at 5-20 ms.

**H4 - Gross instability at >= 10 ms is a fall.** Pelvis tilt exceeds 100 deg, vertical drift
reaches ~0.78 m, non-foot floor contact reaches thousands of steps, and hinge velocity
exceeds the velocity limit by up to ~25 rad/s. This pattern is consistent with the robot
falling, not merely degrading.

**H5 - Combined uncertainty compounds delay (interaction hypothesis).** Delay combined with
actuator variation, sensor noise/bias/dropout, terrain friction/slope, and payload variation
is expected to reduce stability margin further than delay alone. This cannot be confirmed or
quantified from the committed F6 evidence because those dimensions are not recorded as
separate per-run parameters; isolating them requires dedicated variation runs (Task 4 scope).

## 6. Preservation statement

- **F5 Delay:** 25 pass / 100 trials = 25% pass rate, result FAIL - recorded exactly as in
  `simulation/results/mission_004/mission_004_delay_variation.json`. The rate is unchanged,
  unconcealed, and not downgraded. Per-delay-level breakdown (1 ms 25/25 pass; 5/10/20 ms
  0/25 each) is given in section 3.
- **F6 Combined:** 25 pass / 100 trials = 25% pass rate, result FAIL - recorded exactly as in
  `simulation/results/mission_004/mission_004_combined_uncertainty.json` (`overall_passed:
  false`). The rate is unchanged, unconcealed, and not downgraded. Per-scenario breakdown is
  given in section 4.
- No aggregate-only percentage is used that hides per-scenario weakness, per the Mission 004
  family-by-family acceptance rule.
- The Mission 003 15 N s 0/60 result in `simulation/results/mission_003_validation.md` is not
  redefined; it remains visible and is cited only for historical context.
- All findings are labeled simulation characterization only: **a simulation is not physical
  validation**.

## 7. Methodology note

This analysis is read-only over committed Mission 004 evidence files. The following files were
read and not modified:

- `simulation/results/mission_004/mission_004_delay_variation.json`
- `simulation/results/mission_004/mission_004_combined_uncertainty.json`
- `simulation/results/mission_004/mission_004_summary.md`
- `simulation/results/mission_004/mission_004_delay_variation.md`
- `simulation/results/mission_004/mission_004_combined_uncertainty.md`

No file under `simulation/results/mission_004/`, `requirements/scenarios/`, or
`experiments/runner/` was modified. No new experiments were run (new variation runs are Task 4
scope under mission_007/). No Isaac Lab transfer was performed (Task 5). All pass/fail counts,
failure reasons, and metrics in sections 3 and 4 were computed directly from the committed
`runs` arrays of the two JSON evidence files.
