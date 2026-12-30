# Current Plan — A1 Legacy Humanoid Integration & Evidence Audit → Standing Acceptance

## Status
REVISED 2026-12-30 per user approval ("Approve all, run through acceptance" + "Commit on main").
Local commit only. NO push. NO canonical edits.

## Superseded assumptions (user correction, 2026-12-30)
1. Superseded: "Awaiting coordinator approval before Task 3; Phase A not authorized; fresh standing deferred" (prior version of this file + `docs/K1/a3_combined_decision.md` §6-7).
   Corrected: Phase A already implemented and independently verified (`docs/K1/phase_a_independent_verification.md`: 31 targeted / 228 full tests PASS per that report). User now authorizes the full acceptance run-through.
2. Superseded: treating `docs/K1/g7_standing_experiment_report.md` as the standing acceptance.
   Corrected: G-7 is PRELIMINARY only — 5.0 s / 3 runs / 14 criteria via temporary runner. Pre-registered acceptance remains 10.0 s / 5000 steps / 5 runs / 18 criteria (`control/standing.py` STANDING_CRITERIA lines 30-50), executed as-is by `scripts/run_mission002_standing.py` (duration/repeats read from STANDING_CRITERIA, lines 404-412; unique run dir, never overwrites historical evidence, lines 381-396).
3. Original technical plan still valid: audit-first, no legacy port, torque `StandingController` reuse, contact gate before standing claims, no canonical config/URDF/MJCF/CAD edits, defer locomotion/grasp. Only status/gates changed.
4. Perturbation/push test: NOT in this run-through. Requires its own pre-registration (impulse, recovery window, thresholds) approved before running. Deferred follow-up, explicitly not silently dropped.

## Categorization
Task 1: CHORE (docs/state reconciliation). Task 2: experiment execution + evidence (no code changes). Task 3: independent verification. Task 4: local commit.

## Tasks

### Task 1 — Reconcile plan/status (Coordinator, docs/state only) — COMPLETE <PII type="DATE" id="14"/>
Intent: Make plan and decision-doc status match filesystem truth so no task runs on stale gates.
Files (EDIT): `.opencode/state/current_plan.md` (this file), `docs/K1/a3_combined_decision.md` (append status-correction note only; historical §1-7 untouched).
Producer/consumer: Producer — this plan file. Consumer — Task 2/3 delegations and reviewer.
Invariants: no code, canonical, or evidence edits in this task; G-7 labeled preliminary wherever status is stated.

### Task 2 — Standing acceptance run (Software Engineer, execution only) — COMPLETE <PII type="DATE" id="16"/> (overall_passed=true, 18/18, 5/5, run `mission-002-20261230T190805Z-49fff6e`, report `docs/K1/standing_acceptance_10s_report.md`)
Intent: Produce the pre-registered 10 s / 5-run / 18-criteria standing evidence on the canonical K1 model with zero overrides.
Run: `python scripts/run_mission002_standing.py` (no `--duration`/`--repeats` flags exist; do not modify the runner).
Files to read: `control/standing.py` (STANDING_CRITERIA), `scripts/run_mission002_standing.py`, `docs/K1/a3_combined_decision.md` §3, `docs/K1/g7_standing_experiment_report.md` (preliminary context only).
Files created by runner (expected, unique run dir under `simulation/results/`): `summary/mission_002_standing.json|.md|.png`, `raw/mission_002_standing_log.csv`, `raw/provenance_manifest.json`.
Files to create (EDIT/CREATE by Engineer): `docs/K1/standing_acceptance_10s_report.md` (CREATE) — per-criterion table (all 18, measured vs threshold), repeatability, hashes before/after, failures verbatim. No other edits.
Producer/consumer: Producer — runner evidence dir + acceptance report. Consumer — Task 3 independent verifier.
Invariants: no canonical/controller/runner edits; historical `simulation/results/mission_002_standing.json` untouched (runner uses unique run-ID dir); failures reported per-criterion, never downgraded or re-thresholded after seeing results; PASS/FAIL stated exactly as runner computes `overall_passed`.
Out of scope: perturbation tests, locomotion, grasp, commits/pushes, editing G-7 report, rerunning Phase A suite.

### Task 3 — Independent verification (Code Reviewer) — COMPLETE <PII type="DATE" id="17"/> APPROVED (independent re-run exit 0, all 18 criteria + repeatability identical, MISMATCHES: NONE, hashes unchanged)
Intent: Independently reproduce Task 2 result and confirm evidence integrity before any commit.
Re-runs runner to a separate `--out-dir` (e.g. `%TEMP%/opencode/standing-verify`), compares 18 criteria + repeatability + hashes (`simulation/mujoco/atlas01.xml` sha256 must equal pre-run value recorded in report; Phase A report recorded `0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968`).
Verdict: APPROVE only if independent run matches Task 2 on all 18 criteria and repeatability; otherwise REJECT with exact mismatches (Hard Rule 10 ruling follows).

### Task 4 — Local commit on main (DevOps Engineer)
Intent: Snapshot all acceptance-related work locally; nothing pushed.
Exact file list fixed at delegation time from `git status` after Task 3 (exclude caches/junk: `.claude-flow/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, `IsaacLab/` unless user directs otherwise). Commit message: `feat(k1): Phase A contact validation + 10s standing acceptance evidence`. NO push, NO merge, NO history rewrite.

## Security audit
N/A rationale: Tasks 2-3 change no business logic/infrastructure/code — execution + docs only. Re-evaluate if Task 2 author deviates and edits code; then `@Security Auditor` reviews exact diff before Task 3 closes.

## Phase B revision (<PII type="DATE" id="18"/>, user decisions)

Superseded assumption: detailed build deferred until after standing acceptance; simulator unspecified.
Corrected user decisions: (1) build detailed humanoid and test in real-world scenarios in simulator — MuJoCo first, Isaac Lab second; (2) component selection proposed from `K1/research/manufacturer_datasheets/component_index.md`, table approved by user before any model uses selected parts.
Plan validity: Tasks 1-4 above unchanged and nearly complete (Task 4 commit pending). Phase B is additive after Task 4.
New invariants: canonical files still untouched (detailed model = in-memory MuJoCo overlay); no invented part numbers, IDs, materials, or tolerances; Isaac Lab port only after MuJoCo overlay passes its tests.

### Phase B Task B1 — Component selection proposal (next, needs first-task go-ahead)
Intent: table mapping each joint group (neck 5 Nm … hip/knee 150 Nm per config `torque_max_nm`) and each sensor/power/material class to a datasheet-index candidate or an explicit gap.
Files to read: `K1/research/manufacturer_datasheets/component_index.md`, `requirements/atlas01_config.json` (joint torque/velocity/limits, mass budget 55 kg), `docs/K1/manufacturing_handoff_feasibility.md` §3.
Files to create: `docs/K1/component_selection_proposal.md` (CREATE, docs only).
Coordinator pre-check (<PII type="DATE" id="18"/>): index actuator pair (maxon EC 45 flat 200142, 57.1 mNm nominal × GP 42 C 21:1, η≤81%) yields ≈0.97 Nm continuous / ≈4.5 Nm stall at output — below every config joint's torque_max (min neck_pitch/yaw 5 Nm) and 435 g/joint vs neck_link total mass 0.5 kg. Index therefore contains NO selectable actuator set for this robot; B1 must say so with numbers and propose a manufacturer-datasheet research expansion (larger frameless/QDD/harmonic classes) with exact verification method, not invented IDs. Sensors (Bosch BNO055, Same Sky AMT23 15.7 g, Intel D435i) and materials (6061-T6) are selectable as classes subject to missing excerpt values noted in index. Battery (Panasonic 18650, <49.5 g, 12 Wh) remains parametric until power draw is measured in B2 simulations.
Producer/consumer: Producer — B1 proposal doc. Consumer — user approval gate, then B2 overlay build.

### Phase B Task B2 — Detailed MuJoCo overlay + scenario tests (after B1 approval)
Intent: in-memory detailed model (selected-component actuator curves/limits, encoder/IMU noise models, self-collision resolved or explicitly filtered with penetrations reported, foot contact) tested against residential composite + `requirements/scenarios/*.json` variations + perturbation (pre-registered in B2 plan). Exact files named at B2 delegation; canonical MJCF/config read-only.

### Phase B Task B3 — Isaac Lab port (separate approval)
Intent: USD/env port of the verified MuJoCo overlay into nested `IsaacLab/` clone for RL training. Not started; requires its own plan (GPU/Kit availability evidence first).

## Open questions
None blocking Tasks 1-4. Deferred (non-blocking): perturbation-test pre-registration; locomotion/grasp design; push authorization.

## Investigation summary (carried over, verified prior session)
Legacy `robs/` (27.8 kg, 11 position servos + 4 root motors, torso z=0.95) vs K1 canonical (`requirements/atlas01_config.json` source of truth, 25 torque motors gear=1, no root actuators, no grasp_site, 47.30 kg / 1.70 m, PROVISIONAL). Actuator-unit mismatch (rad vs N·m) makes legacy controllers non-transferable. Detail: `docs/K1/legacy_humanoid_integration_audit.md`.
