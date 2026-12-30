# Mission 007 - Isaac Lab Integration Plan (ATLAS-01 digital body)

**Status:** plan only — Isaac Lab / Isaac Sim not installed; full model transfer deferred.
**Branch:** `mission-007` (worktree `C:\Users\himan\Downloads\robs-mission-007`, from `main` @ f009781)
**Consumer:** Coordinator / final report (Task 6); deferred Isaac Lab transfer task.

## 1. Purpose and scope

This plan defines how the ATLAS-01 digital body (K1/ATLAS-01) is transferred into Isaac Lab,
and the equivalence criteria that gate that transfer. Isaac Lab / Isaac Sim are NOT installed
in this environment (`import isaaclab` and `import isaac_sim` both raise ModuleNotFoundError;
verified offline, Python 3.11.9 with MuJoCo 4.2.0 only), so full Isaac Lab model transfer,
Isaac Lab simulation runs, and cross-simulator trajectory comparison are all deferred until
Isaac Lab is installed.

This document is a plan. It claims nothing that has not been done:

- no URDF import into Isaac Lab has been performed,
- no Isaac Lab articulation exists,
- no cross-simulator comparison has been run.

Everything here is simulation / digital-prototype work on the K1/ATLAS-01 digital body:
**a simulation is not physical validation**. No hardware claim, no physical validation claim,
and no manufacturing claim is made or implied. The robot model numbers are provisional
estimates (`requirements/atlas01_config.json`, status PROVISIONAL_DIGITAL_PROTOTYPE).

## 2. Source of truth and conventions

- `requirements/atlas01_config.json` is the single source of truth for robot numbers
  (DD-01): 25 DoF, root link `pelvis`, root joint `root` (free), masses, joint limits,
  actuation. Read-only; never hand-edited in this plan's scope.
- `robot-description/urdf/atlas01.urdf` and `simulation/mujoco/atlas01.xml` are generated
  from the config by `scripts/generate_models.py` and carry the config sha256 in their headers.
  Generated files are never hand-edited.
- URDF has no floating base: `pelvis` is attached to a virtual `world` link by a URDF
  `floating` joint named `root`; MuJoCo imports that as a free joint. Both descriptions
  therefore contain 25 revolute/hinge joints + 1 floating/free root joint = 26 joints
  (DD-08).
- All geometry is primitive-only (box, cylinder, sphere): no `<mesh>` in the URDF
  (DD-06). Link inertias are derived estimates from collision primitives (DD-07), not
  measured properties.
- Units: m, kg, rad, s, N, N*m, rad/s.

## 3. Prerequisite: Isaac Lab / Isaac Sim installation

Before any transfer step can run:

1. Install Isaac Sim (Isaac Lab is built on Isaac Sim).
2. Install Isaac Lab (`isaaclab`) into the same Python environment.
3. Verify imports: `python -c "import isaaclab; import isaac_sim"` succeeds without
   ModuleNotFoundError.
4. Record the installed versions and the config sha256 of `requirements/atlas01_config.json`
   in the transfer evidence.

Until step 3 passes, the go/no-go gate "Isaac Lab installed" fails and all transfer work is
deferred. This environment currently fails step 3 (see Section 7).

## 4. Transfer steps

(a) Export/confirm the URDF from the config:
    `python scripts/generate_models.py` (or `--check` to verify generated files match the
    config). Confirm `robot-description/urdf/atlas01.urdf` is present and in sync with the
    config sha256.
(b) Import the URDF into Isaac Lab (Isaac Lab URDF importer / Articulation from URDF).
    Record any import warnings or errors; the import must complete without error.
(c) Reconcile joint count, joint limits, and mass properties between the imported Isaac Lab
    articulation, the URDF, the MJCF, and the config (equivalence criteria, Section 5).
(d) Verify articulation drives/actuators: 25 torque actuators mapped to the 25 hinge
    joints, gains/limits from the config actuation block; the floating root joint `root` is
    unactuated.
(e) Go/no-go gate (Section 6). If any gate fails, stop and fix the source config or the
    import pipeline — do not hand-edit generated files.

## 5. Equivalence criteria (reconciled across simulators)

All comparisons use tolerances appropriate to generated output (rounding at emission);
mismatches beyond tolerance block the gate.

| Criterion | URDF | MJCF | Isaac Lab articulation (after import) | Reference |
|---|---|---|---|---|
| Joint count | 25 revolute + 1 floating = 26 | 25 hinge + 1 free = 26 | 26 joints, 25 actuated + 1 unactuated root | config `joints` length (25) + root |
| Root joint | `root`, type floating, parent world, child pelvis | `root`, type free | unactuated floating base | config `frames.root_joint` |
| Joint limits | `limit lower/upper` == `limit_rad`; `effort` == `torque_max_nm`; `velocity` == `velocity_max_rad_s` | `jnt range` == `limit_rad` | joint position limits equal config | config per-joint `limit_rad` |
| Mass properties | link `inertial mass` == `mass_kg` | body `inertial mass` == `body_mass` == `mass_kg` | link masses equal config | config per-link `mass_kg` |
| Total mass | sum of link masses | sum of body masses (world excluded) | articulation total mass equals config sum | sum of config `mass_kg`, computed — not hard-coded |

URDF == MJCF per joint on lower/upper/range, and URDF link mass == MJCF body mass per link.

## 6. Go/no-go gates

All gates must pass for GO:

1. Isaac Lab installed: `import isaaclab` and `import isaac_sim` succeed.
2. URDF import without error: Isaac Lab imports `robot-description/urdf/atlas01.urdf` with no
   errors and produces one articulation.
3. Joint count: 26 joints in the articulation (25 actuated hinge/revolute + 1 free/floating
   root), equal to `len(config joints) + 1`.
4. Joint limits: every imported joint limit equals config `limit_rad` within tolerance; effort
   and velocity limits equal config `torque_max_nm` / `velocity_max_rad_s`.
5. Mass properties: every link mass equals config `mass_kg`; total mass equals the
   config-computed sum.
6. Actuation: articulation drives map to 25 torque actuators, one per hinge joint, gear and
   limits consistent with the config actuation block; root joint unactuated.
7. No regressions vs MuJoCo baseline: URDF<->MJCF agreement (`tests/test_model_transfer.py`)
   passes before and after import.

Any gate fail → NO-GO: transfer deferred, gap recorded, no Isaac Lab simulation run until
resolved.

## 7. Current status (this environment)

- Isaac Lab / Isaac Sim: NOT installed — `import isaaclab` → ModuleNotFoundError;
  `import isaac_sim` → ModuleNotFoundError (verified: Python 3.11.9, MuJoCo 4.2.0 only).
- Offline reconciliation gate: `tests/test_model_transfer.py` passes against the committed
  URDF and MJCF (joint count, limits, mass, positive-definite inertias, no external meshes).
- Full Isaac Lab model transfer: DEFERRED until Isaac Lab is installed and gate 1 passes.

## 8. Deferred work

The following are explicitly NOT part of this task and are deferred until Isaac Lab is
installed and the Section 6 gates pass:

- Full Isaac Lab model transfer (URDF import into Isaac Lab and articulation creation).
- Isaac Lab simulation runs (standing, disturbance, locomotion on the Isaac Lab articulation).
- Cross-simulator trajectory comparison (MuJoCo vs Isaac Lab).
- Any claim that the URDF/MJCF config transfers to or runs in Isaac Lab.

## 9. No physical-validation claim

All models, limits, masses and inertias are provisional digital-prototype estimates from
`requirements/atlas01_config.json`; inertias are derived estimates (DD-07), actuation
parameters are assumed placeholders (DD-13), and none of this is physical validation.
**A simulation is not physical validation.** Isaac Lab integration, when performed, remains
simulation characterization only.

## 10. Related files

- `documentation/mission_007_isaac_lab_plan.md` — this plan (producer)
- `tests/test_model_transfer.py` — offline URDF<->MJCF reconciliation test (producer;
  consumer: pytest and the Isaac Lab plan evidence)
- `requirements/atlas01_config.json` — single source of truth (read-only)
- `robot-description/urdf/atlas01.urdf` — generated URDF (read-only, never hand-edited)
- `simulation/mujoco/atlas01.xml` — generated MJCF (read-only, never hand-edited)
- `scripts/generate_models.py` — generates URDF/MJCF/CAD spec from config

Consumer of this plan: Coordinator / final report (Task 6); a future deferred Isaac Lab
transfer task is gated by the go/no-go criteria in Section 6.
