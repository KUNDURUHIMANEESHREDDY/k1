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

### Task 4 — Local commit on main (DevOps Engineer) — COMPLETE <PII type="DATE" id="19"/> commit `fc22e8c` (36 files, local only, no push; remaining untracked = `IsaacLab/`, `.claude-flow/` exclusions only)
Intent: Snapshot all acceptance-related work locally; nothing pushed.
Exact file list fixed at delegation time from `git status` after Task 3 (exclude caches/junk: `.claude-flow/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, `IsaacLab/` unless user directs otherwise). Commit message: `feat(k1): Phase A contact validation + 10s standing acceptance evidence`. NO push, NO merge, NO history rewrite.

## Security audit
N/A rationale: Tasks 2-3 change no business logic/infrastructure/code — execution + docs only. Re-evaluate if Task 2 author deviates and edits code; then `@Security Auditor` reviews exact diff before Task 3 closes.

## Phase B revision (<PII type="DATE" id="18"/>, user decisions)

Superseded assumption: detailed build deferred until after standing acceptance; simulator unspecified.
Corrected user decisions: (1) build detailed humanoid and test in real-world scenarios in simulator — MuJoCo first, Isaac Lab second; (2) component selection proposed from `K1/research/manufacturer_datasheets/component_index.md`, table approved by user before any model uses selected parts.
Plan validity: Tasks 1-4 above unchanged and nearly complete (Task 4 commit pending). Phase B is additive after Task 4.
New invariants: canonical files still untouched (detailed model = in-memory MuJoCo overlay); no invented part numbers, IDs, materials, or tolerances; Isaac Lab port only after MuJoCo overlay passes its tests.

### Phase B Task B1 — Component selection proposal — COMPLETE <PII type="DATE" id="22"/> (`docs/K1/component_selection_proposal.md`; verdicts under engineer-proposed rules R1-R4: FIT 0/10, <PII type="BIC_SWIFT" id="23"/>-MASS 2/10, GAP 8/10; awaiting user ruling on R1/R4 + B2 scope)
Intent: table mapping each joint group (neck 5 Nm … hip/knee 150 Nm per config `torque_max_nm`) and each sensor/power/material class to a datasheet-index candidate or an explicit gap.
Files to read: `K1/research/manufacturer_datasheets/component_index.md`, `requirements/atlas01_config.json` (joint torque/velocity/limits, mass budget 55 kg), `docs/K1/manufacturing_handoff_feasibility.md` §3.
Files to create: `docs/K1/component_selection_proposal.md` (CREATE, docs only).
Coordinator pre-check (<PII type="DATE" id="18"/>): index actuator pair (maxon EC 45 flat 200142, 57.1 mNm nominal × GP 42 C 21:1, η≤81%) yields ≈0.97 Nm continuous / ≈4.5 Nm stall at output — below every config joint's torque_max (min neck_pitch/yaw 5 Nm) and 435 g/joint vs neck_link total mass 0.5 kg. Index therefore contains NO selectable actuator set for this robot; B1 must say so with numbers and propose a manufacturer-datasheet research expansion (larger frameless/QDD/harmonic classes) with exact verification method, not invented IDs. Sensors (Bosch BNO055, Same Sky AMT23 15.7 g, Intel D435i) and materials (6061-T6) are selectable as classes subject to missing excerpt values noted in index. Battery (Panasonic 18650, <49.5 g, 12 Wh) remains parametric until power draw is measured in B2 simulations.
Producer/consumer: Producer — B1 proposal doc. Consumer — user approval gate, then B2 overlay build.

### Phase B Task B2 — Detailed MuJoCo overlay + scenario tests — COMPLETE (11/11 tests PASS; detailed standing FAIL 15/18 reported; impulse PASS; awaiting Security Auditor + Code Reviewer) (user decisions <PII type="DATE" id="24"/>: keep R1 conservative; build + research in parallel)
Intent: in-memory detailed model using B1 best fetched candidates (CubeMars AK80-9 V3.0 for neck/wrist_roll, AK10-9 V3.0 for remaining 21 joints) with peak-torque saturation and continuous-torque shortfalls reported per joint, tested on standing, residential composite, actuator-variation scenario, and a pre-registered 15 N·s pelvis impulse recovery test (PASS iff by t=12 s: pelvis_z ∈ [0.880, 0.920] m, tilt ≤5°, both-feet ≥95% in final 2 s, non-foot floor contact == 0; thresholds frozen before run).
Files: CREATE `simulation/detailed/__init__.py`, `simulation/detailed/overlay.py` (`apply_detailed_actuators(model, cfg)`, `load_detailed_model(cfg)`, `load_detailed_residential(cfg)`), `tests/test_detailed_overlay.py`, `docs/K1/b2_detailed_overlay_report.md`. Canonical MJCF/config/URDF/CAD and `control/standing.py` read-only.
Producer/consumer: Producer — overlay module. Consumer — `tests/test_detailed_overlay.py` + B2 report.
After B2: Security Auditor on new code, then Code Reviewer (independent re-run). No commut yet.

### Phase B Task B2R — Larger actuator research — COMPLETE (all ≥60 Nm groups GAP; strongest fetched complete unit AKH70-48 74 Nm cont. but 28 rpm fails R3; G9 closed, G2 partial; `docs/K1/actuator_expansion_research.md`, awaiting evidence review) (parallel with B2)
Intent: find manufacturer-verified complete actuators meeting R1 for ≥60/100/150 Nm groups, or prove gaps per class.
Files: CREATE `docs/K1/actuator_expansion_research.md` only. Consumer — B2 overlay update task after user review.

### Phase B Task B3 — Isaac Lab port (separate approval)
Intent: USD/env port of the verified MuJoCo overlay into nested `IsaacLab/` clone for RL training. Not started; requires its own plan (GPU/Kit availability evidence first).

## Hard Rule 10 ruling — B2 security rejection (<PII type="DATE" id="29"/>)

- Accepted findings (all 6): (M1) unbounded `scale` → `inf` written to actuator ranges (`overlay.py:140-144,255-259`); (M2) non-atomic `apply_detailed_actuators` leaves caller model half-mutated on late failure (`overlay.py:251-261`); (M3) `_resolve` lacks hinge/`nv` checks present in `control/standing.py:124-125` (`overlay.py:215-232`); (L1) `_check_cfg` allows duplicate names + non-finite `torque_max_nm` (`overlay.py:147-154,196`); (L2) unbounded `duration_s` in `run_detailed_residential` (`overlay.py:622,630,321`); (L3) unchecked `mj_name2id == -1` indexing in tests (`test_detailed_overlay.py:185-190,108-111`).
- Rejected findings: none. Auditor confirmed absent: dangerous primitives, path/XXE injection via B2 inputs, secrets/logging, network/test writes.
- Missing context causing rejection: delegation never specified input-validation/atomicity invariants for the new public API — author followed fail-fast-per-joint pattern already in repo, which is insufficient for multi-write apply. Remedial instructions below close this without plan change.
- Exact remedial files allowed: `simulation/detailed/overlay.py`, `tests/test_detailed_overlay.py` ONLY. No other edits; canonical/standing/residential untouched.
- Original plan still valid: yes — fixes are local hardening of B2 API; scope, candidates, thresholds, and verdicts unchanged. Re-audit (Security Auditor) required before Code Reviewer; B2 test results must be re-confirmed after fixes (11/11 + standing regression + ruff), detailed-standing FAIL/impulse PASS outcomes may not change thresholds — if numbers change, report why.
- Re-audit result: APPROVED (all 6 closed, verified line-by-line). Auditor execution caveat closed by coordinator <PII type="DATE" id="31"/>: `pytest tests/test_detailed_overlay.py -q` → 32 passed exit 0; `git diff --name-only` → `.opencode/state/current_plan.md` + concurrent writer's `ai_training_interface_spec.md`/`m10a_independent_acceptance_review.md` only, no canonical files. Residual accepted non-blocking: unvalidated `dt` from caller-supplied model (`overlay.py:414`) — self-DoS only under in-process threat model, both loaders use fixed canonical timestep 0.002; one-line guard deferred to next B2 touch.

## Hard Rule 10 ruling — B2R research rejection (<PII type="DATE" id="32"/>)

- Accepted findings (all): (1) PRIMARY — missed fetched-source candidate Damiao DM-J10422P-2EC (rated 100 Nm, peak 400 Nm, rated 100 rpm, ≈2700 g, 48 V, 22:1, integrated dual-encoder; damiaokeji.com id=126 + DAMIAO 2026 Selection Manual) satisfies R1∧R2∧R3∧R4 for waist_yaw (60 Nm/38.2 rpm, torso 7.5 kg → 36.0%) = FIT; headline/§2.6/§5/§6/§7 wrong. Other groups stay GAP with this unit. (2) RS04 rated-speed revision unreconciled (167 rpm cited vintage vs current manual 40 Nm tested at 100 rpm) — record discrepancy, RS04 verdicts unchanged. (3) §4.2 arithmetic 467%→500%. (4) §5 ankle/hip_roll DM verdict parentheticals omit R3 failure. (5) §2.5 RS03 peak claim false (rated 20/peak 60 Nm). (6) Missing URLs (Sumitomo attempted URL, §7 rows, AKA60-6, AK70 driver board).
- Rejected findings: none. Reviewer spot-checks (a) AKH70-48 MATCH, (b) RS04 vs cited PDF MATCH, (c) Kollmorgen TBM G9 MATCH — those parts stand.
- Missing context causing rejection: B2R delegation named Damiao DM-J10010 class; author treated J10010 as series ceiling without sweeping larger DM-J units. "Strongest fetched" was presented as class ceiling in headline — overstatement.
- Exact remedial files allowed: `docs/K1/actuator_expansion_research.md` ONLY.
- Original plan still valid: yes. Downstream effect: after corrected doc passes re-review, a B2 overlay-update task switches waist_yaw candidate AK10-9 → DM-J10422P-2EC (peak 400 Nm saturation, ≈2700 g mass gap noted); all other groups unchanged (hip_yaw still GAP: R3 100<114.6 rpm, R4 300%).

## Hard Rule 10 ruling — B2 code-review rejection (<PII type="DATE" id="33"/>)

- Accepted findings (all 4): (1) `b2_detailed_overlay_report.md:50` config sha256 is a corrupted 53-char token, not the frozen 64-char hash (canonical file itself untouched, verified); (2) report claim "also asserted in the test suite" false — `test_detailed_overlay.py:99-104` asserts only before/after snapshot equality, no frozen literals; (3) report §8 states 11 tests, actual 22 functions/32 cases incl. security section (f) `test_detailed_overlay.py:277-396`; (4) `simulation/detailed/__init__.py:17` docstring names non-existent `run_impulse_recovery` (actual export `run_detailed_impulse_recovery`).
- Rejected findings: none. Reviewer independently reproduced every measured outcome (standing FAIL values, ×0.9, impulse PASS, residential, shortfall table, DD-01 hashes, gains-not-retuned).
- Missing context causing rejection: B2 report written before security-fix tests were added; hash transcription corrupted in transit; docstring export renamed during implementation without doc update.
- Exact remedial files allowed: `docs/K1/b2_detailed_overlay_report.md`, `simulation/detailed/__init__.py`, `tests/test_detailed_overlay.py` (literal-hash assertions only). No other edits.
- Original plan still valid: yes — documentation-only defects; code, thresholds, candidates, measured outcomes unchanged. Re-review by same Code Reviewer session required.

## Open questions
None blocking Tasks 1-4. Deferred (non-blocking): perturbation-test pre-registration; locomotion/grasp design; push authorization.

## Investigation summary (carried over, verified prior session)
Legacy `robs/` (27.8 kg, 11 position servos + 4 root motors, torso z=0.95) vs K1 canonical (`requirements/atlas01_config.json` source of truth, 25 torque motors gear=1, no root actuators, no grasp_site, 47.30 kg / 1.70 m, PROVISIONAL). Actuator-unit mismatch (rad vs N·m) makes legacy controllers non-transferable. Detail: `docs/K1/legacy_humanoid_integration_audit.md`.
