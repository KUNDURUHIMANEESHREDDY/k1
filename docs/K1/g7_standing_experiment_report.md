# G-7 fresh standing experiment report

ATLAS-01 5-second joint-PD standing hold on the canonical K1 MuJoCo model,
3 repeatable runs, evidence for independent verification (A1).

**Experiment:** G-7 fresh standing experiment
**Model:** ATLAS-01 (canonical K1 MJCF)
**Controller:** `control.standing.StandingController` (unmodified, read-only)
**Duration:** 5.0 s per run, 3 repeats
**Read-only:** yes â€” no canonical config, URDF, MJCF, CAD, or controller file was
modified; no file other than this report was created; no commits, pushes, or
merges were made.

---

## 1. Preflight report

| Item | Value |
| --- | --- |
| Model path | `simulation/mujoco/atlas01.xml` |
| Config path | `requirements/atlas01_config.json` |
| Model sha256 | `0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968` |
| Config sha256 | `83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8` |
| Model loaded | true |
| Timestep | 0.002 s |
| Planned steps per run | 2500 (5.0 s / 0.002 s) |
| Joints | 25 actuated hinge joints + 1 free root joint = 26 total joints. The oot joint is a floating free joint, not a hinge joint, and has no actuator. |
| Actuators | 25 joint-motor actuators, one per actuated joint, `trntype = mjTRN_JOINT` |
| Controller compatibility | ok â€” all 25 configured joints resolved by name in the model; each `{name}_actuator` resolves and drives its joint |
| Gains source | `requirements/atlas01_config.json actuation.joints` (assumed placeholders) |
| Nominal root height offset | 0.900 m |
| Pelvis height target | 0.900 m |

Joints (in model order): `root` (free), `waist_yaw`, `neck_yaw`, `neck_pitch`,
`right_shoulder_pitch`, `right_shoulder_roll`, `right_shoulder_yaw`,
`right_elbow_pitch`, `right_wrist_roll`, `left_shoulder_pitch`,
`left_shoulder_roll`, `left_shoulder_yaw`, `left_elbow_pitch`, `left_wrist_roll`,
`right_hip_yaw`, `right_hip_roll`, `right_hip_pitch`, `right_knee_pitch`,
`right_ankle_pitch`, `right_ankle_roll`, `left_hip_yaw`, `left_hip_roll`,
`left_hip_pitch`, `left_knee_pitch`, `left_ankle_pitch`, `left_ankle_roll`.

Foot bodies: `right_foot_link` (floor contact at y = -0.1 m) and
`left_foot_link` (floor contact at y = +0.1 m).

---

## 2. Initial state snapshot

Taken at t = 0.0 s, immediately after `mj_resetData` + `mj_forward` and
`controller.reset(data.qpos)`, before the first control step. Identical for all
three runs.

| Quantity | Value |
| --- | --- |
| Pelvis x | 0.0 m |
| Pelvis y | 0.0 m |
| Pelvis z | 0.9 m |
| Pelvis roll | 0.0 deg |
| Pelvis pitch | -0.0 deg |
| Torso tilt | 0.0 deg |
| COM x | 0.002063 m |
| COM y | 0.0 m |
| COM z | 0.864254 m |
| Right foot x | 0.0 m |
| Right foot y | -0.1 m |
| Left foot x | 0.0 m |
| Left foot y | +0.1 m |
| Right foot contact | true |
| Left foot contact | true |
| Both feet contact | true |
| Non-foot floor contact | false |
| Joint limit violation | 0.0 rad |
| Max hinge speed | 0.0 rad/s |

The model loads cleanly, the standing state initializes at the zero configuration
with the pelvis at the documented 0.900 m target, and both feet are in floor
contact from the first step.

---

## 3. Execution log â€” 3 runs Ã— 5.0 s

All three runs completed 2500/2500 steps (5.0 s) with a finite simulation state
and no errors. Runs 1, 2, and 3 are bit-identical (deterministic MuJoCo +
controller, same initial state).

Run wall-clock times: run 1 = 0.884 s, run 2 = 0.954 s, run 3 = 0.944 s.

### Run 1 â€” timestamped state log (1-second samples; runs 2â€“3 identical)

| t_s | pelvis_z_m | pelvis_roll_deg | pelvis_pitch_deg | torso_tilt_deg | com_x_m | com_y_m | com_z_m | com_horizontal_m | right_foot_contact | left_foot_contact | both_feet_contact | max_joint_limit_violation_rad | max_hinge_speed_rad_s | max_utilisation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.0 | 0.900000 | 0.000000 | -0.000000 | 0.000000 | 0.002063 | 0.000000 | 0.864254 | 0.000000 | true | true | true | 0.000000 | 0.000000 | 0.000000 |
| 0.5 | 0.899785 | -0.000000 | 0.009274 | 0.009274 | 0.002193 | 0.000000 | 0.864032 | 0.000129 | true | true | true | 0.000008 | 0.000445 | 0.086209 |
| 1.0 | 0.899785 | -0.000000 | 0.018712 | 0.018712 | 0.002308 | -0.000000 | 0.864032 | 0.000245 | true | true | true | 0.000010 | 0.000063 | 0.087128 |
| 1.5 | 0.899785 | 0.000000 | 0.009266 | 0.009266 | 0.002193 | -0.000000 | 0.864032 | 0.000130 | true | true | true | 0.000007 | 0.000261 | 0.086472 |
| 2.0 | 0.899785 | 0.000000 | 0.006093 | 0.006093 | 0.002154 | -0.000000 | 0.864032 | 0.000091 | true | true | true | 0.000007 | 0.000114 | 0.086331 |
| 2.5 | 0.899785 | 0.000000 | 0.012891 | 0.012891 | 0.002237 | 0.000000 | 0.864032 | 0.000174 | true | true | true | 0.000009 | 0.000130 | 0.086782 |
| 3.0 | 0.899785 | 0.000000 | 0.012914 | 0.012914 | 0.002238 | -0.000000 | 0.864032 | 0.000174 | true | true | true | 0.000009 | 0.000108 | 0.086740 |
| 3.5 | 0.899785 | -0.000000 | 0.008671 | 0.008671 | 0.002186 | -0.000000 | 0.864032 | 0.000122 | true | true | true | 0.000007 | 0.000050 | 0.086471 |
| 4.0 | 0.899785 | -0.000000 | 0.009877 | 0.009877 | 0.002200 | -0.000000 | 0.864032 | 0.000137 | true | true | true | 0.000008 | 0.000082 | 0.086575 |
| 4.5 | 0.899785 | 0.000000 | 0.012174 | 0.012174 | 0.002229 | -0.000000 | 0.864032 | 0.000165 | true | true | true | 0.000008 | 0.000007 | 0.086712 |
| 5.0 | 0.899785 | 0.000000 | 0.010762 | 0.010762 | 0.002211 | -0.000000 | 0.864032 | 0.000148 | true | true | true | 0.000008 | 0.000053 | 0.086608 |

Runs 2 and 3 produce identical rows at every sampled timestamp.

---

## 4. Stability metrics â€” per run

| Metric | Run 1 | Run 2 | Run 3 |
| --- | --- | --- | --- |
| Steps completed / planned | 2500 / 2500 | 2500 / 2500 | 2500 / 2500 |
| Duration achieved (s) | 5.0 | 5.0 | 5.0 |
| State finite | true | true | true |
| Simulation OK | true | true | true |
| Pelvis z mean (m) | 0.899785 | 0.899785 | 0.899785 |
| Pelvis z min (m) | 0.899769 | 0.899769 | 0.899769 |
| Pelvis z max (m) | 0.900000 | 0.900000 | 0.900000 |
| Pelvis z mean abs deviation from 0.900 (m) | 0.000215 | 0.000215 | 0.000215 |
| Pelvis z max abs deviation (m) | 0.000231 | 0.000231 | 0.000231 |
| Pelvis roll max abs (deg) | 0.000000 | 0.000000 | 0.000000 |
| Pelvis roll mean abs (deg) | 0.000000 | 0.000000 | 0.000000 |
| Pelvis pitch max abs (deg) | 0.018839 | 0.018839 | 0.018839 |
| Pelvis pitch mean abs (deg) | 0.010484 | 0.010484 | 0.010484 |
| Torso max tilt (deg) | 0.018839 | 0.018839 | 0.018839 |
| COM mean x (m) | 0.002207 | 0.002207 | 0.002207 |
| COM mean y (m) | 0.000000 | 0.000000 | 0.000000 |
| COM mean z (m) | 0.864032 | 0.864032 | 0.864032 |
| COM horizontal max displacement (m) | 0.000247 | 0.000247 | 0.000247 |
| Both feet contact fraction | 1.000 | 1.000 | 1.000 |
| Right foot contact fraction | 1.000 | 1.000 | 1.000 |
| Left foot contact fraction | 1.000 | 1.000 | 1.000 |
| Non-foot floor contact steps | 0 | 0 | 0 |
| Max joint limit violation (rad) | 0.000010 | 0.000010 | 0.000010 |
| Max hinge speed (rad/s) | 0.055351 | 0.055351 | 0.055351 |
| Max utilisation (of torque_max) | 0.099173 | 0.099173 | 0.099173 |
| Max commanded torque (N m) | 0.495866 | 0.495866 | 0.495866 |
| Max applied torque (N m) | 0.495866 | 0.495866 | 0.495866 |
| Saturation steps | 0 | 0 | 0 |
| Velocity-limited steps | 0 | 0 | 0 |

---

## 5. Robustness comparison â€” run-to-run reproducibility

All three runs are bit-identical, so every compared scalar metric has a max
run-to-run difference of exactly 0.0.

| Compared metric | Run 1 | Run 2 | Run 3 | Max diff |
| --- | --- | --- | --- | --- |
| pelvis_z_mean_m | 0.899784934 | 0.899784934 | 0.899784934 | 0.0 |
| pelvis_z_max_abs_deviation_m | 0.000231034 | 0.000231034 | 0.000231034 | 0.0 |
| pelvis_roll_max_abs_deg | 0.0 | 0.0 | 0.0 | 0.0 |
| pelvis_pitch_max_abs_deg | 0.018839 | 0.018839 | 0.018839 | 0.0 |
| com_horizontal_max_displacement_m | 0.000246538 | 0.000246538 | 0.000246538 | 0.0 |
| both_feet_contact_fraction | 1.0 | 1.0 | 1.0 | 0.0 |
| max_utilisation | 0.099173 | 0.099173 | 0.099173 | 0.0 |
| max_hinge_speed_rad_s | 0.055351 | 0.055351 | 0.055351 | 0.0 |

Reproducibility result: **PASS** (all runs passed; height mean max diff 0.0 m;
scalar metrics identical across all 3 runs).

---

## 6. Integrity check â€” canonical model hash before and after

| Check | Value |
| --- | --- |
| Model sha256 before runs | `0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968` |
| Model sha256 after runs | `0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968` |
| Model hash match | true |
| Config sha256 | `83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8` |

The canonical MJCF (`simulation/mujoco/atlas01.xml`) and config
(`requirements/atlas01_config.json`) are byte-identical before and after the
experiment. No canonical file was modified.

---

## 7. Criteria evaluation

Pre-registered acceptance criteria (G-7, fixed before execution; thresholds not
adjusted after seeing results). Criterion `duration_s` is 5.0 s for this
experiment (distinct from Mission 002's `STANDING_CRITERIA` 10.0 s, which was
not reused).

| # | Criterion | Measured | Requirement | Result |
| --- | --- | --- | --- | --- |
| 1 | Numerical stability | true (finite state every step, no errors) | state finite at every step, no errors | **PASS** |
| 2 | Full duration | 5.0 s | >= 5.0 s, all 2500 steps | **PASS** |
| 3 | Pelvis z mean | 0.899785 m | 0.900 +/- 0.02 m | **PASS** |
| 4 | Pelvis z max abs deviation | 0.000231 m | <= 0.02 m | **PASS** |
| 5 | Pelvis roll max abs | 0.000000 deg | <= 3.0 deg | **PASS** |
| 6 | Pelvis pitch max abs | 0.018839 deg | <= 3.0 deg | **PASS** |
| 7 | COM horizontal max displacement | 0.000247 m | <= 0.02 m | **PASS** |
| 8 | Both feet contact fraction | 1.000 | >= 0.95 of steps | **PASS** |
| 9 | Right foot contact fraction | 1.000 | >= 0.95 of steps | **PASS** |
| 10 | Left foot contact fraction | 1.000 | >= 0.95 of steps | **PASS** |
| 11 | Non-foot floor contact steps | 0 | == 0 | **PASS** |
| 12 | Max joint limit violation | 0.000010 rad | <= 0.001 rad | **PASS** |
| 13 | Max utilisation | 0.099 | <= 0.80 of torque_max | **PASS** |
| 14 | Max hinge speed | 0.055 rad/s | <= 0.10 rad/s | **PASS** |

**Criteria evaluation result: 14/14 PASS. No criterion failed.**

---

## 8. Explicit limitations

What this experiment establishes:
- The canonical ATLAS-01 K1 MJCF, driven by the existing unmodified
  `StandingController` with config-sourced gains/limits, holds a nominal standing
  pose for 5.0 s without numerical instability, with pelvis height within 0.22 mm
  of the 0.900 m target, base roll/pitch under 0.02Â°, COM horizontal displacement
  under 0.25 mm, both feet in continuous floor contact, zero non-foot floor
  contact, joint limit violations under 0.001 rad, hinge speeds under 0.10 rad/s,
  and torque utilisation under 10% of torque_max.
- Results are bit-reproducible across 3 repeated runs.

What this experiment does NOT establish:
- Simulated nominal standing hold only. Not physical validation of the real
  robot. No balance-recovery, disturbance-rejection, or walking claim.
- Does not validate the 10 s Mission 002 duration or Mission 002 `STANDING_CRITERIA`;
  G-7 uses its own pre-registered 5 s criteria.
- No Task 3 controller integration, no M10, no locomotion, no grasping, no
  residential-environment testing, no physical robot testing.
- Gains/torque/velocity parameters are declared assumed placeholders
  (`actuation.status = PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`), not supplier
  data.
- Masses/inertias are provisional estimates derived from collision primitives;
  dimensions are provisional estimates.
- Deterministic bit-identity across runs reflects identical initial conditions and
  the deterministic simulator; it does not imply robustness to perturbations,
  parameter variation, or different initial states.
- No claims about real-world hardware, actuator bandwidth, sensor noise, or
  contact-model fidelity beyond this MuJoCo simulation.

No criterion failed, so no failure is concealed or hidden by threshold
adjustment. Thresholds were fixed before execution and were not adjusted after
seeing results.

---

## 9. Reproduction command

The experiment reads only; it writes nothing to the repo. Run from the repo root:

```
python <temp_runner> \
  --mjcf simulation/mujoco/atlas01.xml \
  --config requirements/atlas01_config.json \
  --controller control.standing.StandingController \
  --duration 5.0 --repeats 3
```

Equivalently, reproduce using the repo's own entry point pattern (read-only,
Mission 002 structure, 10 s duration by default):

```
python scripts/run_mission002_standing.py
```

Note: `scripts/run_mission002_standing.py` uses Mission 002's `STANDING_CRITERIA`
(10 s duration, 5 repeats) and writes evidence under `simulation/results/`;
the G-7 5 s / 3 repeat experiment above was executed with a temporary runner
that applies the G-7 pre-registered criteria and writes nothing to the repo.

Expected outcome: all 3 runs complete 2500/2500 steps (5.0 s), state finite,
14/14 criteria PASS, reproducibility PASS, model hash before == after.

---

**Overall result: PASS.** The canonical K1 model holds a stable 5-second joint-PD
standing stance across 3 repeatable runs; all pre-registered G-7 criteria pass;
no canonical file was modified; no criterion was adjusted after execution.
