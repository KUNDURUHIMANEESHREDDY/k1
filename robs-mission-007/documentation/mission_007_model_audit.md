# Mission 007 — ATLAS-01 MuJoCo Model Audit

## Identity

- Worktree: `C:\Users\himan\Downloads\robs-mission-007`, branch `mission-007`
- Commit: `f009781`, working tree clean except the two new files below
- Canonical config: `requirements/atlas01_config.json`, sha256 `83f65fb7d012…`
- Audited model: `simulation/mujoco/atlas01.xml` (generated file, banner present, treated as read-only)
- Test file: `tests/test_model_validation.py` (20 tests)
- Audit report: this file
- Environment: Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6, pytest 9.2.0, run on Windows

## Scope

This audit verifies that the MuJoCo model loads cleanly on repeated runs and that its
masses, inertias, contact properties, floor friction and actuator parameters correspond
to the canonical config. It produces an audited model baseline without changing the model.

Boundaries:
- expected values are computed from `requirements/atlas01_config.json` at assert time
  instead of hard-asserted constants
- this is a digital model audit only; per repo guidance, "a simulation is not physical
  validation", so the report makes no physical-validation claim
- Task 2 standing/disturbance-recovery runs and Task 5 Isaac Lab transfer are out of
  scope for this audit; Isaac Lab is not installed. The report feeds Task 5 and the
  final report.

## Producer/consumer

Producer: `tests/test_model_validation.py` loads `simulation/mujoco/atlas01.xml`
10 times, compiles each instance, and asserts MJCF↔config correspondence.
Consumer: `pytest` (this suite plus the existing `tests/test_models.py`) and this
document, which feeds Task 5 and the final report.

## Required checks — results

All checks passed. Zero discrepancies found.

| # | Check | Result | Detail |
|---|-------|--------|--------|
| 1 | Repeated model compilation | PASS | 10/10 clean runs; each run parses and compiles the MJCF from scratch (`MjModel.from_xml_path`) followed by `mj_forward`, no exception |
| 2 | Total mass and per-link mass reconciliation | PASS | Config total computed from `sum(mass_kg over 26 links)` = 47.300000000000004 kg; the total is computed at assert time rather than written as a constant. MJCF `body_mass` matches per-link config mass for all 26 links and the MJCF sum equals the config total |
| 3 | Joint limits and actuator parameters | PASS | 25/25 hinge joints: `jnt_range` == config `limit_rad`; 25/25 actuators: per-DOF damping == config `damping_nms_per_rad`, armature == config `armature_kg_m2`, motor `ctrlrange`/`forcerange` == +/- config `torque_max_nm`, gear == 1.0; every joint has exactly one actuator named `{joint}_actuator` and every actuator references a known joint |
| 4 | Contact masks and floor friction | PASS | All 26 collision geoms: `contype="2"`, `conaffinity="1"` (floor-only collision policy); all 26 visual geoms: `contype="0"`, `conaffinity="0"`; floor geom `type="plane"`, `friction="1 0.5 0.1"` == config `simulation_defaults.floor_friction` `[1.0, 0.5, 0.1]` |
| 5 | Missing/inconsistent inertial and actuator properties | PASS | All 26 links have an inertial with positive mass and a positive-definite inertia tensor (eigvals > 0); MJCF `fullinertia` equals `atlas_core.link_inertial` derivation from the config; every joint has an actuator and every actuator references a known joint |
| 6 | Generated-model drift checks | PASS | `scripts/generate_models.py --check`: up to date, 3 generated files match config sha256; `scripts/validate_config.py`: 16/16 checks pass, exit code 0 |

## Serialization notes (informational, not discrepancies)

- `kp_nm_per_rad` (config `actuation.joints`) is a control-law gain; the MJCF `<motor>`
  uses fixed `gear="1"`, so kp lives outside the MJCF. The test asserts gear == 1.0 in
  place of a kp check.
- `kv_nms_per_rad` is a distinct config field; the MJCF serializes damping only
  (for example waist_yaw: damping 1.0, kv 24.0).
- `velocity_max_rad_s` is cross-checked in the URDF `<limit velocity="..."/>` because
  the MJCF does not serialize it (25/25 match).

## Drift evidence

- `scripts/generate_models.py --check` (run from the worktree):
  `up to date: 3 generated files match config sha256 83f65fb7d012…`, exit code 0.
- `scripts/validate_config.py` (run from the worktree): 16/16 checks passed,
  exit code 0; config asserts provisional status only, no physical-validation claims.
- Generated files derived from the config: `robot-description/urdf/atlas01.urdf`,
  `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`.

## Model baseline facts

- Bodies: 27 (26 links + world); joints: 26 (25 hinge + 1 free root `root`);
  actuators: 25; geoms: 53 (26 collision, 26 visual, 1 floor); sensors: 5
- DoF: 25, matching `design_targets.dof_target`
- Total mass: 47.300000000000004 kg computed from config (budget 55.0 kg, headroom 7.7 kg)
- Model integrity: 250-step forward simulation in the existing `tests/test_models.py`
  stays finite (that suite is unchanged and still passes: 15/15)

## Discrepancies

None. All six required check families match; classification: 6 match, 0 discrepancy.

## Conclusion

The ATLAS-01 MuJoCo model at `simulation/mujoco/atlas01.xml` compiles cleanly on
repeated runs and corresponds to `requirements/atlas01_config.json` for masses,
inertias, contact properties, floor friction and actuator parameters. Model and config
files are unmodified. This audit establishes the digital model baseline; it is not
physical validation.
