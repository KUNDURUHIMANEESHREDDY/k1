# Mission 007 — Simulation & Physics Validation (proposed number — see Q1)

Task type: FEATURE — K1 digital-body simulation validation campaign (Agent 3 — Simulation & Physics)
Authorization: PLAN APPROVED PENDING (decisions Q1–Q4 recorded below; awaiting your explicit go-ahead to delegate Task 1)
Repo: C:\Users\himan\Downloads\robs (KUNDURUHIMANEESHREDDY/k1, private)
Branch: `mission-007` to be created from `main` HEAD `f009781` (contains Mission 003 at `dbd58d7`)
Worktree: `C:\Users\himan\Downloads\robs-mission-007` to be created
Status: No branch, worktree, commit, push, or merge yet.

## Prior plan state (not clobbered)

`.opencode/state/current_plan.md` holds the stale Agent 1 plan (K1 environment families; Task 4 entry-level validation tests IN DELEGATION). It is left untouched. Q3 asks whether to resume Agent 1 after Mission 007 or finish Agent 1 first. This mission writes only to `mission_007_plan.md` under `.opencode/state/`.

## Decisions (user-resolved; supersede the proposals in the investigation report)

D1. **Mission 007** — branch `mission-007` from `main` HEAD `f009781` (verified current `main` HEAD; contains Mission 003 at `dbd58d7`); worktree `C:\Users\himan\Downloads\robs-mission-007`. No push/merge without explicit approval. (`c95c571` cited in discussion was stale from the Agent 1 plan.)
D2. **Baseline disturbance:** 5 N·s impulse, 100 trials across 6 azimuths split 17/17/17/17/16/16 with pre-registered deterministic seeds; threshold >= 95% overall, per-azimuth rates reported so no weak azimuth is hidden. Mission 003's 15 N·s result (0/60, report-only) stays byte-identical and visible — the 5 N·s test is a separate, clearly labeled test, not a redefinition of the 15 N·s test.
D3. **Stale Agent 1 plan** (`.opencode/state/current_plan.md`, Task 4 entry-level validation tests in delegation): left untouched; resume Agent 1 after Mission 007.
D4. **Isaac Lab scope:** integration plan document + offline URDF↔MJCF transfer reconciliation (joint count, limits, mass properties). Full Isaac Lab model transfer deferred until Isaac Lab/Isaac Sim is installed; never claimed as completed.
D5. **Report/evidence locations:** new mission reports under `documentation/` (per evidence_integrity_plan convention); new evidence under `simulation/results/mission_007/` (never overwrites `mission_003/` or `mission_004/`).


## Investigation Report

### Conventions in scope

- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01); generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; `scripts/generate_models.py --check` and tests enforce drift." — `mission_003_plan.md`, `mission_006_plan.md`
- "A simulation is not physical validation." — repeated across mission plans; no physical standing/balance/walking/manufacturing claim from simulation results.
- Mission 002 evidence (`control/standing.py`, `STANDING_CRITERIA`, `tests/test_standing.py`, `simulation/results/mission_002_*`) remains byte-identical; thresholds never loosened after seeing results. — `mission_003_plan.md`
- Mission 003 work and evidence (`control/balance.py`, `tests/test_balance*.py`, `scripts/run_mission003_*.py`, `simulation/results/mission_003_*`) remain untouched; `simulation/results/mission_003_validation.md` shows 15 N·s: 0/60 recovered (report-only) — **this failure must remain visible; never redefined or hidden.**
- Mission 004 branch/files unmodified; F5/F6 failures (25/100 each) must not be concealed or downgraded. — `mission_006_plan.md`
- Additive-only rule (`K1/research/audit.md`, carried into Agent 1 plan): "K1 never modifies existing validated work. All K1 extensions are additive — new content only." Mission 004 scenario JSONs and tests are read-only here; new scenario JSONs are created instead of editing existing ones.
- Separate branch; no push or merge without explicit user approval; `robs/`, `.opencode/state/current_plan.md` (stale robs plan) and `.handoff/` stay untouched. — `mission_003_plan.md`
- Windows PowerShell 5.1; ASCII-only commands; UTF-8 no BOM, LF line endings.
- Evidence integrity: existing simulation results are never silently overwritten; new evidence goes to a new directory (`simulation/results/mission_007/`). — `evidence_integrity_plan.md`

### Existing objects this change extends (read-only references unless noted)

| File | Role |
|---|---|
| `requirements/atlas01_config.json` | Canonical robot config (25 DoF, 47.3 kg, provisional masses/inertias/limits/actuation). Read-only. |
| `simulation/mujoco/atlas01.xml` | Generated MJCF: 27 bodies, 25 hinge + 1 free joint, 25 torque motors, floor-only collision (`contype="2"`, `conaffinity="1"`), floor friction `[1.0, 0.5, 0.1]`, timestep 0.002 s, `implicitfast`, pelvis z 0.900 m. Config sha256 `83f65fb7d...` |
| `control/standing.py` | Mission 002 `StandingController`, `STANDING_CRITERIA` (10 s standing, pelvis height <= 10 mm error, drift <= 10 mm, roll/pitch <= 1 deg, 0 joint-limit violations beyond 1e-3 rad, 0 contact-loss). Read-only. |
| `control/balance.py` | Mission 003 harness + fixed-foot recovery layer: frozen impulse levels (5/10/15 N·s), 6 azimuths, 10 trials/direction, 0.05 s pelvis-body xfrc at COM, Gate A/B/C criteria, `LEVEL_ACCEPTANCE = {5: 1.0, 10: 0.8, 15: None}`. Read-only. |
| `tests/test_models.py` | Model compilation checks: 25 hinges + 1 free, nq=32/nv=31, mass sum 47.3 kg, URDF↔MJCF agreement, joint limits == config, zero pose inside limits, pelvis z 0.90 / foot z 0.06, 250 steps finite. |
| `tests/test_standing.py`, `tests/test_balance.py`, `tests/test_balance_recovery.py` | Mission 002/003 test suites (92 → 110 tests passing at baseline). |
| `experiments/runner/` (`runner.py`, `controller_bridge.py`, `evidence.py`, `__init__.py`) | Mission 004 deterministic runner: scenario JSON → per-trial evidence under `simulation/results/mission_004/`. Controller base = `control.standing.StandingController` unchanged. |
| `simulation/actuators/actuator_models.py` | Mission 004: ±10% actuator variation on 6 parameters (torque_max_nm, velocity_max_rad_s, kp, kv, damping, armature); limits enforced. |
| `simulation/sensors/sensor_models.py` | Mission 004: sensor noise/bias/dropout/latency/frequency; readings reach controller pipeline. |
| `simulation/environments/environment_models.py` | Mission 004: friction/slope/terrain/payload independently configurable. |
| `requirements/scenarios/{nominal,actuator_variation,sensor_variation,terrain_variation,delay_variation,combined_uncertainty}.json` + `schema.json` | Mission 004 scenario JSONs (validated). Read-only; new scenarios added additively. |
| `scripts/validate_scenarios.py`, `scripts/run_mission004_experiments.py`, `tests/test_mission004_experiments.py` | Mission 004 scenario validation + experiment runner + tests. |
| `scripts/generate_models.py`, `scripts/validate_config.py`, `scripts/atlas_core.py`, `scripts/provenance.py`, `scripts/run_foundational_checks.py` | Model generation, config validation (16/16), core utilities, provenance, foundational checks. |
| `simulation/results/mission_003_validation.md` | Mission 003 evidence: 5 N·s 60/60 PASS, 10 N·s 60/60 PASS (new layer), **15 N·s 0/60 (0%, report-only)** with per-azimuth failure reasons (joint-limit violation at 0/180 deg; `stepping_required` contact loss at 60/240/300 deg). |
| `simulation/results/mission_004/` | Mission 004 evidence: F1 Nominal 100/100 PASS, F2 Actuator 100/100 PASS, F3 Sensors 100/100 PASS, F4 Terrain 100/100 PASS, **F5 Delay 25/100 FAIL**, **F6 Combined 25/100 FAIL**; per-family JSON/MD/CSV + `mission_004_summary.md`. |

### Genuinely new surface

| File | Role | Producer | Consumer |
|---|---|---|---|
| `tests/test_model_validation.py` | Model loading ×N clean runs (100%), MJCF compilation, per-link and total mass reconciliation computed from config, joint limits + actuator parameters vs config, contact masks/floor friction, missing/inconsistent inertial/actuator properties, generated-model drift checks — verify actual MJCF↔config correspondence rather than hard-asserting expected values | Software Engineer | `pytest`; model audit report; Task 5 reconciliation |
| `documentation/mission_007_model_audit.md` | Model audit report: masses, inertias, contact properties (contype/conaffinity/group), friction, actuator models vs config; discrepancies classified | Software Engineer | Coordinator; failure analysis task; final report |
| `scripts/run_mission007_baseline.py` | Runner: Gate A standing 30 s × 5 runs (5/5) + baseline disturbance recovery at Q2 impulse level, 100 trials, writes `simulation/results/mission_007/baseline.*` | Software Engineer | `tests/test_mission007_baseline.py`; final report |
| `tests/test_mission007_baseline.py` | Tests: standing criteria; >= 95% recovery across 100 trials; per-azimuth rates; joint-limit/torque/contact conditions; same-config+seed reproducibility within tolerance | Software Engineer | `pytest`; final report |
| `documentation/mission_007_f5f6_failure_analysis.md` | Read-only analysis of Mission 004 `delay_variation` + `combined_uncertainty` evidence: failure reasons per scenario, root-cause hypotheses, F5/F6 25% pass rates preserved | Software Engineer | Coordinator; final report |
| `requirements/scenarios/payload_variation.json` | New additive scenario: payload variation (per config payload_per_hand_kg) — extends terrain/sensor/actuator coverage without editing Mission 004 scenarios | Software Engineer | `scripts/run_mission007_variation.py`; tests |
| `scripts/run_mission007_variation.py` | Runner: terrain/payload/sensor-noise/actuator-variation scenarios via Mission 004 runner + models, evidence under `simulation/results/mission_007/variation/`, every scenario reports success rate + failure reason | Software Engineer | `tests/test_mission007_variation.py`; final report |
| `tests/test_mission007_variation.py` | Tests: each variation scenario reports success rate and failure reason; limits enforced under variation | Software Engineer | `pytest`; final report |
| `documentation/mission_007_isaac_lab_plan.md` | Isaac Lab integration plan: transfer steps, Isaac Sim install prerequisite, equivalence criteria (joint count, limits, mass properties), go/no-go gates | Software Engineer | Coordinator/user approval gate; deferred transfer task |
| `tests/test_model_transfer.py` | Offline transfer reconciliation (Isaac Lab not installed): URDF vs MJCF joint count (25 hinge + 1 free), joint limits equal config, link mass sum 47.3 kg | Software Engineer | `pytest`; Isaac Lab plan evidence |
| `documentation/mission_007_simulation_report.md` | Final reproducible simulation report: model validation, audit, standing, baseline disturbance (15 N·s Mission 003 0/60 preserved as historical evidence), variation results, F5/F6 analysis, Isaac Lab plan status, reproducibility, thresholds met/missed | Coordinator (writes from evidence) | User approval gate |

### Stored vs derived vs projected

- Stored: canonical config (unchanged), generated MJCF (unchanged), new scenario JSONs, new evidence JSON/MD/CSV under `simulation/results/mission_007/`.
- Derived per step: pelvis/COM state, contacts, torques, utilisation, limit margins, recovery time, success/failure classification.
- Projected: none. Cross-simulator transfer is an offline reconciliation (URDF vs MJCF), not a projection of stored state.

### Producers and consumers (Hard Rule 5 — every new symbol has both in its task)

Every implementation task above pairs a producer file with a consumer (test/runner/report) in the same task, per the table.

### Preserved historical evidence (binding)

- `simulation/results/mission_003_validation.md`: 15 N·s disturbance — 0/60 recovered; remains visible in full in the final Mission 007 report. Never redefined, never excluded from headline history.
- `simulation/results/mission_004/`: F5 Delay 25/100 FAIL, F6 Combined 25/100 FAIL; remain visible.
- No Mission 002/003/004 file is edited or deleted by this mission.

## Acceptance thresholds (user-specified, mapped to verification)

| Threshold | Verification |
|---|---|
| Model loading 100% across clean test runs | `test_model_validation.py`: N clean loads of `atlas01.xml`, all succeed |
| Joint limits: zero unintended violations | `test_model_validation.py` limit checks + standing/disturbance runs: 0 violations beyond 1e-3 rad |
| Static standing 5/5 baseline trials | Gate A: 30 s × 5 runs, all pass standing criteria |
| Baseline disturbance recovery >= 95% across 100 trials | Q2 impulse level, 100 trials, deterministic seeds |
| Robustness scenarios: every scenario reports success rate and failure reason | Per-scenario JSON rows with pass/fail + failure reason; no aggregate-only percentage |
| Reproducibility: same config + seed → same result within tolerance | Repeat-seed test in `test_mission007_baseline.py` |
| Simulation transfer: joint count, limits, mass properties reconciled across simulators | `test_model_transfer.py` URDF↔MJCF + Isaac Lab plan equivalence criteria |

## Plan (execution order, after Q1–Q5 approval)

1. **Task 0** — Branch `mission-007` from `main` @ `f009781`; create worktree `robs-mission-007`; record repo state. No push/merge.
2. **Task 1** — MuJoCo model validation + audit (`tests/test_model_validation.py`, `documentation/mission_007_model_audit.md`).
3. **Task 2** — Standing + baseline disturbance scenarios (`scripts/run_mission007_baseline.py`, `tests/test_mission007_baseline.py`).
4. **Task 3** — F5/F6 failure investigation (read-only; `documentation/mission_007_f5f6_failure_analysis.md`).
5. **Task 4** — Terrain/payload/sensor-noise/actuator-variation tests (`requirements/scenarios/payload_variation.json`, `scripts/run_mission007_variation.py`, `tests/test_mission007_variation.py`).
6. **Task 5** — Isaac Lab integration plan + offline model-transfer reconciliation (`documentation/mission_007_isaac_lab_plan.md`, `tests/test_model_transfer.py`).
7. **Task 6** — Reproducibility evidence + final simulation report (`documentation/mission_007_simulation_report.md`).
8. **Reviews** — Code Reviewer + Security Auditor after implementation tasks where business logic/simulation changes occur; convergence caps per Hard Rule 10.

## First-task checkpoint

After plan approval I will restate Task 0/Task 1 in full (exact files, intent, producer/consumer, conventions) and wait for explicit go-ahead before delegating anything.
