# K1 standing acceptance evidence - 10 s, 5 repeats, 18 criteria (pre-registered)

This report records one execution of the existing Mission 002 standing runner against the canonical K1 MuJoCo model, exactly as the runner computes it. No code, config, model, or threshold was changed for this run. Thresholds are the frozen control/standing.py STANDING_CRITERIA (10.0 s duration, 5 repeats, evaluation window 2.0-10.0 s). The G-7 14-criterion / 5 s set was not used as the acceptance standard.

## Command and result

- Exact command (from repo root C:\Users\himan\Downloads\robs): python scripts/run_mission002_standing.py
- Exit code: 0
- overall_passed: true (PASS, exactly as computed by the runner)
- Run ID: mission-002-20261230T190805Z-49fff6e
- Run directory: C:\Users\himan\Downloads\robs\simulation\results\mission-002-20261230T190805Z-49fff6e
- Started: 20261230T190805Z; finished: 20261230T190813Z (UTC, per raw/provenance_manifest.json and _COMPLETE)
- _COMPLETE sentinel: present, content: {   "exit_code": 0,   "finished_at": "20261230T190813Z" } 
- Environment (runner-recorded): Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6, Matplotlib 3.11.2, platform Windows-10-10.0.26340-SP0
- Simulation (runner-recorded): 10.0 s at 0.002 s timestep, 5000 planned steps, evaluation window 2.0 to 10.0 s, nominal pelvis height 0.9000000000000001 m
- Controller (runner-recorded): joint-space PD standing controller; zero-pose target clamped to limits, target rate-limited by configured velocity limit, torque clipped to configured torque_max_nm, velocity-limit torque guard
- Gains source (runner-recorded): requirements/atlas01_config.json actuation.joints (assumed placeholders)
- Git (runner-recorded provenance): branch main, commit 49fff6e3e131edf2a3f72f43053280ca2e00ac8e, dirty=true (pre-existing diff recorded in provenance, not touched by this run)

## Model and config hashes (before and after the run)

SHA-256 computed immediately before and immediately after the run; both files were unchanged by the run (hash, mtime, and size identical):

| File | SHA-256 before | SHA-256 after | mtime (UTC) | Size (bytes) |
| --- | --- | --- | --- | --- |
| simulation/mujoco/atlas01.xml | 0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968 | 0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968 | 2026-12-27T04:23:37.332916Z | 19965 |
| requirements/atlas01_config.json | 83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8 | 83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8 | 2026-12-27T04:14:11.770861Z | 20539 |

The config SHA-256 above matches the config_sha256 recorded by the runner in its summary JSON and provenance manifest.

## Historical evidence untouched

The top-level historical file simulation/results/mission_002_standing.json was hashed and stat-checked before and after this run and is unchanged:

- SHA-256 before and after: 572e568740c66c89d0f1d0b3460df46d1bef887f93421f97497f3fb4a6bd4911
- mtime (UTC) before and after: 2026-12-27T04:46:37.321748Z; size 30036 bytes

The runner skipped its legacy flat-path copies because those destinations already exist, printing for each of the .json, .md, and .png paths:

[WARN] legacy evidence destination exists; skipping legacy copy (historical evidence is read-only): <path>

The historical .md and .png mtimes (2026-12-27) also predate this run. No historical evidence under simulation/results/ was overwritten or edited; all new evidence is in the unique run directory listed above.

## Per-criterion results (all 18 criteria, runner own evaluation)

Measured values and PASS/FAIL below are the runner nominal-run criteria from summary/mission_002_standing.json (criteria array). All five repeat runs evaluated the same 18 criteria and every run passed every criterion (see Per-run summary); scalar metrics were identical across repeats.

| # | Criterion | Measured | Threshold | Result |
| --- | --- | --- | --- | --- |
| 1 | finite_simulation_state | true | state finite at every step | PASS |
| 2 | steps_completed | 5000 | == 5000 | PASS |
| 3 | pelvis_z_mean_m | 0.8997846198540036 | within 0.900 +/- 0.020 m | PASS |
| 4 | pelvis_z_max_deviation_m | 0.00021542292785536876 | <= 0.050 m | PASS |
| 5 | pelvis_vertical_drift_m | 9.945244960896105e-09 | <= 0.010 m | PASS |
| 6 | pelvis_horizontal_drift_m | 0.00011825327065710523 | <= 0.050 m | PASS |
| 7 | pelvis_max_tilt_deg | 0.014180274582665828 | <= 5.0 deg | PASS |
| 8 | torso_max_tilt_deg | 0.014180274582665828 | <= 5.0 deg | PASS |
| 9 | max_joint_limit_violation_rad | 1.0426943126707968e-05 | <= 0.001 rad outside limit_rad | PASS |
| 10 | both_feet_contact_fraction | 1.0 | >= 0.95 of window steps | PASS |
| 11 | non_foot_floor_contact_steps_window | 0 | == 0 | PASS |
| 12 | right_foot_slip_m | 4.7460487896260105e-07 | <= 0.020 m from t=2.0 s xy | PASS |
| 13 | left_foot_slip_m | 4.746048789640478e-07 | <= 0.020 m from t=2.0 s xy | PASS |
| 14 | max_command_excess_nm | 0.0 | <= 1e-06 N m beyond torque_max_nm | PASS |
| 15 | max_applied_excess_nm | 0.0 | <= 1e-06 N m beyond torque_max_nm | PASS |
| 16 | max_utilisation_window | 0.08684462919189538 | <= 0.80 of torque_max_nm | PASS |
| 17 | max_hinge_speed_window_rad_s | 0.00019345101035122376 | <= 0.10 rad/s over window | PASS |
| 18 | max_hinge_speed_excess_over_velocity_max_rad_s | 0.0 | <= 1e-09 rad/s beyond velocity_max_rad_s | PASS |

18 of 18 criteria PASS on the nominal run. No criterion failed.

## Repeatability (5 repeats)

From the runner repeatability object in summary/mission_002_standing.json:

- repeats: 5
- all runs passed: true
- metrics identical within tolerance: true
- tolerance: 1e-09
- max metric difference (max_metric_diff): 0.0
- scalar metrics compared: 29
- differences: []
- repeatability result: PASS

Interpretation, exactly as bounded by the evidence: the five repeats produced identical scalar metrics (max difference 0.0, within the 1e-09 tolerance). This is deterministic repeatability of an undisturbed simulation, not robustness across disturbances, initial conditions, or hardware.

## Per-run summary (all 5 runs, none cherry-picked)

Each run completed 5000 steps, passed all 18 criteria, and recorded no failure reasons. Key metrics were identical across runs (pelvis_z_mean_m 0.8997846198540036, pelvis_max_tilt_deg 0.014180274582665828, both_feet_contact_fraction 1.0, max_utilisation_window 0.08684462919189538, max_hinge_speed_window_rad_s 0.00019345101035122376 in every run).

| Run | Passed | Finite | Steps | Wall time (s) |
| --- | --- | --- | --- | --- |
| 1 | PASS | true | 5000 | 1.8644186000001355 |
| 2 | PASS | true | 5000 | 1.1327126999985921 |
| 3 | PASS | true | 5000 | 1.0981309999988298 |
| 4 | PASS | true | 5000 | 1.0741885999996157 |
| 5 | PASS | true | 5000 | 1.157777200000055 |

Total runner wall time: 6.341252399999576 s.

## Failure reasons

None. The runner failure_reasons array is empty ([]), every run failure_reasons array is empty, and no [REASON] lines were printed. There are therefore no verbatim failure reasons to reproduce.

## Evidence files produced (unmoved, in the run directory)

- raw/mission_002_standing_log.csv
- summary/mission_002_standing.json
- summary/mission_002_standing.md
- summary/mission_002_standing.png
- raw/provenance_manifest.json
- _COMPLETE (written last, exit_code 0)

## What this does and does not prove

Proven (within this single execution, on this machine): the canonical K1 MuJoCo model, driven by the existing zero-pose joint-PD standing controller in an undisturbed 10 s simulation, satisfied all 18 pre-registered standing criteria on all 5 repeats, with identical scalar metrics across repeats.

Not proven: balance robustness, disturbance rejection, push recovery, locomotion, or any physical/hardware validation. The runner own non-claims, reproduced verbatim:

> Simulated nominal standing hold only. Not physical validation. No balance-recovery, disturbance-rejection or walking claim.

This is an undisturbed zero-pose joint-PD hold in simulation only. It must not be read as evidence that the robot balances, recovers from pushes, walks, or behaves this way on hardware.
