# K1 Phase B Task B2 — Detailed-actuator overlay report

**Status: COMPLETE (simulation only). Producer: `simulation/detailed/overlay.py`.**
**Consumer: `tests/test_detailed_overlay.py`.** This overlay applies the
B1-proposed CubeMars candidates (`docs/K1/component_selection_proposal.md`
§3-4) to the canonical K1 MuJoCo model **in memory only**. No canonical
MJCF/config/URDF/CAD, `control/standing.py`, `mujoco_env.py`, or
`residential.py` file was edited.

**Non-claims:** simulation only — not physical validation, not a locomotion,
grasping, or actuator-selection claim. Standing on the detailed model
**FAILS** overall (3 of 18 criteria, §3 below); the impulse check **passes**
its frozen thresholds (§6). Neither result is retuned or re-thresholded.

## 1. Method

Frozen candidate mapping (B1 §3, not substituted):

| Joints (n) | Candidate | Rated/continuous | Peak | Mass |
|---|---|---|---|---|
| `neck_yaw`, `neck_pitch`, `right_wrist_roll`, `left_wrist_roll` (4) | CubeMars AK80-9 V3.0 KV100 | 9 Nm | 22 Nm | 490 g |
| remaining 21 joints | CubeMars AK10-9 V3.0 KV60 | 18 Nm | 53 Nm | 940 g |

Replacement semantics per joint (by name, fail-fast if missing/miswired):
`actuator_forcerange` and `actuator_ctrlrange` to +/-candidate peak;
`dof_armature` to datasheet rotor inertia x gear^2 (AK10-9: 1002 gcm^2
motor-side x 9^2 = 0.0081162 kg.m^2 output-referred; AK80-9: **0.0**, value
absent in B1); `dof_damping` to 0.0 (no candidate damping in B1; see §7);
backlash modelled 0.0 (no mechanism; see §7). Collision filtering is
untouched: robot-robot self-collision stays filtered and the zero-pose
penetrations (R-08) remain **unresolved** — not claimed resolved.

Controller adaptation (inside `overlay.py` only): the existing
`StandingController` is built on the supplied model and its torque clip
is replaced with the scaled candidate peaks, so saturation is measured
against the candidate limit — not hidden behind config `torque_max_nm`
or PD gains. Gains, velocity limits and joint limits stay config-sourced.
Metrics/criteria are the existing standing machinery
(`_compute_metrics`/`evaluate_criteria`, the same 18 rows).

Impulse mechanism follows the Mission 003 convention
(`control/balance.py`): world-frame +X force on the pelvis body (pelvis
COM, zero moment) of 15 N.s / 0.05 s = 300 N for 0.05 s from t=2.0 s,
recorded integrated impulse 15.0 N.s.

Canonical integrity (computed before and after every run):
`simulation/mujoco/atlas01.xml` sha256
`0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968` and
`requirements/atlas01_config.json` sha256
`83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8` — identical before
and after (snapshot equality verified in the test suite; frozen literals match this report).

## 2. Torque shortfall vs config (R1: continuous >= `torque_max_nm` required)

Per-joint rows are returned by `torque_shortfall_report(cfg)`; grouped:

| Group (`torque_max_nm`) | Candidate cont./peak (Nm) | Continuous shortfall | Peak shortfall | R1 / R2 |
|---|---|---|---|---|
| neck (5) | 9 / 22 | 0 | 0 | pass / pass |
| wrist_roll (8) | 9 / 22 | 0 | 0 | pass / pass |
| shoulder_yaw (20) | 18 / 53 | 2 Nm | 0 | **fail** / pass |
| shoulder_roll + elbow_pitch (30) | 18 / 53 | 12 Nm | 0 | **fail** / pass |
| shoulder_pitch (40) | 18 / 53 | 22 Nm | 0 | **fail** / pass |
| ankle_roll (50) | 18 / 53 | 32 Nm | 0 | **fail** / pass |
| waist_yaw + hip_yaw (60) | 18 / 53 | 42 Nm | 7 Nm | **fail / fail** |
| ankle_pitch (100) | 18 / 53 | 82 Nm | 47 Nm | **fail / fail** |
| hip_roll (120) | 18 / 53 | 102 Nm | 67 Nm | **fail / fail** |
| hip_pitch + knee_pitch (150) | 18 / 53 | 132 Nm | 97 Nm | **fail / fail** |

Only the neck and wrist_roll groups meet R1. Every group >=20 Nm fails
continuous torque; every group >=60 Nm also fails peak torque. These
shortfalls are the overlay's central finding, reported not redefined.

## 3. Test (b) — 10 s standing on the detailed model: overall FAIL

5000 steps completed, state finite. Pelvis-level behaviour holds; the arm
chain does not (diagnosis: window-max hinge speeds are wrist_roll
24.80 rad/s and shoulder_yaw 6.91 rad/s, both sides, under unchanged
config PD gains with datasheet armatures — AK80 armature 0.0 gap and
AK10 0.0081162 kg.m^2 replacing config 0.01/0.005). Gains were **not**
retuned to hide this.

| Criterion | Measured | Threshold | Verdict |
|---|---|---|---|
| finite_simulation_state | True | finite every step | PASS |
| steps_completed | 5000 | == 5000 | PASS |
| pelvis_z_mean_m | 0.899785 m | 0.900 +/- 0.020 m | PASS |
| pelvis_z_max_deviation_m | 0.000215 m | <= 0.050 m | PASS |
| pelvis_vertical_drift_m | 1.07e-08 m | <= 0.010 m | PASS |
| pelvis_horizontal_drift_m | 0.000121 m | <= 0.050 m | PASS |
| pelvis_max_tilt_deg | 0.0143 deg | <= 5.0 deg | PASS |
| torso_max_tilt_deg | 0.0143 deg | <= 5.0 deg | PASS |
| max_joint_limit_violation_rad | 1.84e-05 rad | <= 0.001 rad | PASS |
| both_feet_contact_fraction | 1.000 | >= 0.95 | PASS |
| non_foot_floor_contact_steps_window | 0 | == 0 | PASS |
| right_foot_slip_m | 4.85e-07 m | <= 0.020 m | PASS |
| left_foot_slip_m | 4.85e-07 m | <= 0.020 m | PASS |
| max_command_excess_nm | 0.0 Nm | <= 1e-06 beyond candidate peak | PASS |
| max_applied_excess_nm | 0.0 Nm | <= 1e-06 beyond candidate peak | PASS |
| max_utilisation_window | 1.000 | <= 0.80 of candidate peak | **FAIL** |
| max_hinge_speed_window_rad_s | 24.798 rad/s | <= 0.10 rad/s | **FAIL** |
| max_hinge_speed_excess_over_velocity_max_rad_s | 24.075 rad/s | <= 1e-09 rad/s | **FAIL** |

Saturation steps: 4978 of 5000 (any joint). Overall: **FAIL (15/18 pass)**.

## 4. Test (d) — Actuator variation x0.9: overall FAIL

`requirements/scenarios/actuator_variation.json` supports a 10%
`torque_max_nm` variation (`variation_percent` 10.0, limits enforced on
all 25 joints), so the 0.9 factor is scenario-sourced; the B2 convention
here applies it to the candidate peaks (0.9 x 53 = 47.7 Nm, 0.9 x 22 =
19.8 Nm) rather than to config `torque_max_nm`, and the result is
labelled as such. Standing at x0.9: **FAIL**, same three criteria —
max_utilisation_window 1.000 (>0.80), max_hinge_speed_window_rad_s
22.318 (>0.10), speed excess 20.058 rad/s (>1e-09); pelvis/contact
criteria again pass. Saturation steps 4978.

## 5. Test (c) — Residential composite + detailed actuators, 2 s

Loads and steps finite (1000/1000 steps). Measured contact fractions
differ by definition, reported both ways: both-feet **floor-plane**
contact fraction **0.001**; both-feet **environment-surface** contact
fraction **1.000** (feet rest on the residential corridor box/ramp,
which overlap the origin in the read-only fragment: zero-pose contacts
include shin-ramp penetration approx. -0.139 m and foot-corridor -0.01 m).
Non-foot floor-contact steps 1000; non-foot environment-contact steps 0.
Pelvis z rises 0.900 to 0.922 m and x drifts +0.046 m over the 2 s as the
contact solver resolves those penetrations. No residential pass
threshold was frozen for B2; the fragment (read-only) was not edited.

## 6. Test (e) — Frozen 15 N.s pelvis impulse recovery: PASS

Thresholds frozen in `overlay.py` before any run; reported exactly.
Trial 12 s, impulse at t=2.0 s (+X, pelvis COM), 6000 steps completed,
state finite, integrated impulse 15.0 N.s.

| Check | Measured | Frozen requirement | Verdict |
|---|---|---|---|
| pelvis_z at end | 0.899785 m | in [0.880, 0.920] m | PASS |
| max tilt, final 2 s (pelvis / torso) | 0.086 deg / 0.086 deg | <= 5 deg | PASS |
| both-feet contact, final 2 s | 1.000 | >= 0.95 of steps | PASS |
| non-foot floor contact, final 2 s | 0 steps | == 0 | PASS |

Overall impulse verdict: **PASS**.

## 7. Datasheet parameters not available (gaps, never invented)

- **AK80-9 rotor inertia:** absent in B1 §4.1/§8, overlay armature 0.0
  for the 4 AK80 joints. (This is a documented cause candidate for the
  wrist instability in §3; no value was invented to remove it.)
- **Candidate damping (both CubeMars units):** absent in B1.
  `actuator_models.py` scales canonical damping by a *positive* factor
  only (its validator rejects 0.0), so it cannot express an absent
  candidate damping, `dof_damping` set to 0.0 in the overlay only.
- **Backlash:** modelled 0.0. AK10-9 lists 0.33 deg in B1 §4.1 but no
  reviewed mechanism (`actuator_models.py`/MuJoCo hinge here) exposes
  backlash — recorded as an unmodelled gap. AK80-9 backlash is absent
  from the B1 excerpt.
- **Peak-torque duration / thermal limits, torque-speed curves:** not
  stated on B1 fetched pages (B1 gaps G1/G2); forcerange is a flat
  peak cap, velocity limits remain the config values in the controller.
- **Self-collision:** robot-robot contacts remain filtered; R-08
  zero-pose penetrations unresolved, dynamics unchanged.

## 8. Reproduction

    python -m pytest tests/test_detailed_overlay.py tests/test_standing.py -v

22 test functions / 32 collected cases — (a) forceranges/shortfall/snapshot-hash equality; (b) standing criteria structure and verdict logic; (c) residential 2 s finite + contact fractions; (d) x0.9 scenario-sourced standing; (e) frozen impulse thresholds and verdict recomputation; (f) security-regression cases: scale cap, atomicity, hinge/dof, cfg validation, duration cap, id guards. Combined run with tests/test_standing.py: 52 passed. Simulation only; no physical validation.
