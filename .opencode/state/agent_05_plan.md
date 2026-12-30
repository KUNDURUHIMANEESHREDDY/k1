# AGENT 5 — Verification, Security & Evidence (K1 engineering claims)

Task type: FEATURE + verification runs (new verification surface, reports, tracker; no production robot code)
Repo: C:\Users\himan\Downloads\robs (KUNDURUHIMANEESHREDDY/k1, private)
Branch: main @ c95c571 (working tree clean)
Authorization: This plan requires explicit user approval before any delegation. No commits, pushes, merges, or branch creation without explicit authorization. Deliverable files stay uncommitted in the working tree unless the user approves a commit.

## Assumption correction (Hard Rule 2 — tripwire fired)

The existing `.opencode/state/evidence_integrity_plan.md` states "investigation and proposal only. No implementation yet." That is STALE relative to the current repo: evidence-integrity controls were already implemented and merged at `4319e77` ("Merge evidence-integrity: evidence integrity controls (Phases 1-5 complete)").

Implemented and present on `main @ c95c571`:
- `scripts/provenance.py` — run IDs (`<mission>-<UTC ts>-<short sha>`), git fingerprints, SHA-256 file/directory hashing, provenance manifest assembly/writing, overwrite-protection gate (`check_evidence_destination`, `create_run_directory` with `raw/` + `summary/`), `_COMPLETE` sentinel written at run-dir root (not `raw/_COMPLETE` as the proposal says).
- `tests/test_evidence_integrity.py` — acceptance criteria C1–C8 (overwrite prevention, provenance required, determinism, historical recoverability, config-hash detection, missing-provenance rejection, incomplete-run detection, dirty-tree flagging, plus concurrency/interruption/git-fallback tests).
- `scripts/validate_config.py` — 15 structural checks + `validate_config_with_provenance()` (manifest embedded in `--json`, rendered in `--report`, writable via `--manifest-out`).
- `scripts/run_mission002_standing.py` — writes run-specific `simulation/results/<run_id>/` with `raw/` and `summary/`, `_COMPLETE` sentinel only on exit 0, legacy flat copies skipped when they already exist (historical evidence read-only).
- `experiments/runner/` (runner.py, evidence.py, controller_bridge.py) — Mission 004 runner/evidence writer.

Agent 5's mission therefore shifts from "build the provenance foundation" to **validate, audit, track, reproduce, report, and release-gate** on top of what exists. This plan reflects the implemented state, not the stale proposal.

Divergences implementation vs proposal (implementation wins; tests pin the contract):
- Provenance helpers live in `scripts/provenance.py`, not `scripts/atlas_core.py`.
- `_COMPLETE` sentinel at run-dir root; proposal said `raw/_COMPLETE`.
- Run dirs at `simulation/results/<run_id>/` (flat); proposal said `simulation/results/<mission>/<run_id>/`.
- Manifest field set is a subset of the proposal (no `model_sha256`, `generated_by`, `command_line`, per-file evidence lists).
- `scripts/validate_scenarios.py` and `experiments/runner/` DO exist (proposal claimed absent).

## Investigation Report

### Conventions in scope (binding, verbatim)

- DD-01 (README.md / mission plans / K1/research/audit.md): "`requirements/atlas01_config.json` is the single source of truth for robot numbers ... Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."
- "A simulation is not physical validation." (README.md and evidence documents throughout.)
- K1 additive-only rule (K1/research/audit.md): "K1 never modifies existing validated work. All K1 extensions are additive — new content only. K1 does not edit `atlas01_config.json`, URDF, MJCF, CAD spec, tests, or any Mission evidence."
- Mission evidence preservation: Mission 002 and Mission 003 evidence remain byte-identical (K1/research/audit.md; `.opencode/state/mission_004_plan.md`). "Do not conceal or downgrade F5/F6 failures." (`.opencode/state/mission_006_plan.md`)
- Shell/encoding: Windows PowerShell 5.1; ASCII-only commands; UTF-8 no BOM, LF line endings.
- Always-on skills (AGENTS.md): ponytail (smallest change), caveman (terse, exact facts), stop-slop, concise-responses, opencode-skills-first.

### Existing objects this change extends

- `scripts/provenance.py` — run ID, git fingerprint, SHA-256, provenance manifest, overwrite protection, run directories.
- `tests/test_evidence_integrity.py` — C1–C8 acceptance tests (reads historical evidence only to hash it; never writes there).
- `scripts/validate_config.py` — 15 structural checks + `validate_config_with_provenance()`.
- `scripts/atlas_core.py` — `config_sha256`, `load_config`, `model_metrics`, zero-pose FK.
- `scripts/run_mission002_standing.py` — run-specific evidence dirs, provenance manifest, `_COMPLETE` sentinel.
- `scripts/run_mission003_validation.py`, `scripts/run_mission003_baseline.py`, `scripts/run_foundational_checks.py`, `scripts/generate_models.py`.
- `experiments/runner/` (runner.py, evidence.py, controller_bridge.py).
- `tests/test_models.py`, `tests/test_cad_spec.py`, `tests/test_config.py`, `tests/test_kinematics.py`, `tests/test_actuation.py` — config / URDF / MJCF / CAD coverage.
- `documentation/evidence_integrity_architecture_proposal.md` — target architecture (partially implemented; see divergences above).
- `documentation/mission_004_validator_root_cause.md` — findings F1–F5; root cause NOT DETERMINED (hypothesis only).
- `simulation/results/` — ALL historical evidence is flat legacy format: `mission_002_standing.*`, `mission_003_baseline.*`, `mission_003_validation.*`, `mission_004/<6 families>.{json,md,png,log.csv}`, `foundational_checks.*`, `validation_summary.json`. NONE carry run IDs, provenance manifests, or `_COMPLETE` sentinels (pre-integrity-control era).
- `requirements.txt` — `mujoco`, `numpy`, `opencv-python-headless`, `pytest`. No `LICENSE` file in repo. Geometry is primitive-only; no external mesh assets (validation check 7, `tests/test_config.py`).
- `K1/world_database/` — AGENT 1's environment families (separate workstream, active in `.opencode/state/current_plan.md`; Agent 5 reviews it as an independent consumer, Task 9).

### Genuinely new surface (Agent 5 creates)

1. `documentation/validation/evidence_pipeline_audit.md` — per-run inventory of `simulation/results/`, provenance completeness gaps.
2. `documentation/validation/failure_regression_tracker.md` — central failure/regression registry (seeded with F1–F5 + Task 1 gaps).
3. `scripts/verify_evidence.py` + `tests/test_verification_suite_exits_clean.py` — automated verification suite.
4. `documentation/validation/dependency_license_review.md` — dependency/asset license inventory.
5. `documentation/validation/evidence_integrity_report.md` — consolidated evidence-integrity report (deliverable).
6. `documentation/validation/reproducibility_report.md` — 3 clean reruns per release-critical test (deliverable; verification runs only).
7. `documentation/validation/release_readiness_checklist.md` — acceptance-threshold check (deliverable).

### Stored vs derived vs projected

- All verification metadata (run IDs, hashes, fingerprints, exit codes) is stored per run; nothing is derived or projected in this task set. Historical evidence stays stored, read-only, byte-identical.

### Producers and consumers (per task, in the plan below)

Every new file has a producer and a consumer in the same task (Hard Rule 5).

### Open questions (block plan approval until resolved)

1. **Plan file location.** AGENT 1's `.opencode/state/current_plan.md` is active (Task 4 in delegation) and must not be clobbered. Agent 5's plan lives in `.opencode/state/agent_05_plan.md` — confirm this is acceptable.
2. **Release-critical test set** for the "3 successful clean reruns" threshold. Proposed: `tests/test_evidence_integrity.py`, `tests/test_models.py`, `tests/test_config.py`, `tests/test_kinematics.py`, `tests/test_actuation.py`, `scripts/run_foundational_checks.py`. Confirm or adjust.
3. **Dependency licenses.** `requirements.txt` = mujoco (proprietary), numpy, opencv-python-headless, pytest. Proposed: record declared licenses from installed package metadata; MuJuCo proprietary status needs owner confirmation before any shipping claim. Confirm approach.
4. **Commit policy.** User stated "no PR's, only to main" / direct fast-forward; mission plans also require explicit authorization for commits/pushes/merges. Proposed: Agent 5 deliverables remain uncommitted in the working tree; no branch creation, no commits, no pushes unless explicitly authorized. Confirm.

---

## Plan

Acceptance thresholds (user): evidence completeness 100% of accepted runs have required metadata; artifact integrity 100% hash verification; configuration validation zero unexplained schema failures; test traceability every acceptance claim links to a test and artifact; reproducibility 3 successful clean reruns of each release-critical test; regression testing zero unresolved critical regressions; security review zero unresolved critical findings before release; dependency licensing 100% of shipped dependencies and assets reviewed.

Deliverables: automated verification suite, evidence-integrity report, security review, reproducibility report, release-readiness checklist.

### Task 1 — Evidence pipeline audit: provenance completeness inventory
Intent: Determine which evidence under `simulation/results/` carries complete provenance metadata (run ID, git fingerprint, config SHA-256, `_COMPLETE` sentinel) and which is legacy flat evidence without it, establishing the evidence-completeness baseline.
Files: READ `simulation/results/`, `simulation/results/mission_004/`, `scripts/provenance.py`, `tests/test_evidence_integrity.py`, `scripts/run_mission002_standing.py`. CREATE `documentation/validation/evidence_pipeline_audit.md` (inventory + gap findings, read-only on historical evidence).
Conventions: read-only on historical evidence — never modify or delete historical results; UTF-8 no BOM, LF line endings.
Producer/consumer: Producer — Software Engineer (audit document). Consumer — evidence-integrity report (Task 6).
Failure modes to avoid: writing into `simulation/results/` historical paths; claiming legacy flat evidence has provenance it does not contain; altering `requirements/atlas01_config.json`.
Out of scope: regenerating or repairing historical evidence; modifying any Mission 002/003/004 evidence file.

### Task 2 — Central failure and regression tracker
Intent: Create the registry where every validation failure, regression, incomplete run, and security finding is recorded (id, mission, severity, linked test, linked artifact, status), seeded with F1–F5 and the Mission 004 flat-evidence gaps from Task 1; F5/F6-class failures are recorded, not concealed or downgraded.
Files: CREATE `documentation/validation/failure_regression_tracker.md`.
Conventions: additive only — no existing files touched; severity/history preserved across updates.
Producer/consumer: Producer — Software Engineer (tracker). Consumer — security review (Task 7) and release-readiness checklist (Task 8).
Failure modes to avoid: downgrading F5/F6; losing the F1–F4 "root cause not determined" status; linking to tests/artifacts that do not exist.
Out of scope: resolving regressions in this task (tracking only).

### Task 3 — Automated verification suite (config, generated URDF/MJCF/CAD, evidence integrity)
Intent: Add `scripts/verify_evidence.py` which runs config validation (`validate_config.py`), generated-model drift check (`generate_models.py --check`), foundational checks (`run_foundational_checks.py`), and evidence-integrity tests (`tests/test_evidence_integrity.py`), asserting clean exit codes and stable artifact hashes; add a test that invokes the suite and asserts success.
Files: CREATE `scripts/verify_evidence.py`; CREATE `tests/test_verification_suite_exits_clean.py`.
Conventions: no historical evidence modified; `run_foundational_checks.py` rewrites `foundational_checks.{json,md}` byte-identical on this machine per the repository audit; UTF-8 no BOM, LF line endings.
Producer/consumer: Producer — `scripts/verify_evidence.py` (runs checks, reports exit codes and artifact hashes). Consumer — `tests/test_verification_suite_exits_clean.py` (asserts suite exits 0, hashes stable). Both in this task (Hard Rule 5).
Failure modes to avoid: hand-editing generated URDF/MJCF/CAD (config-sha drift fails `tests/test_models.py`); treating a non-zero exit as success; writing evidence into `simulation/results/` historical paths.
Out of scope: adding new validation checks beyond wiring existing ones; changing `atlas01_config.json` or acceptance thresholds.

### Task 4 — Dependency and license review
Intent: Inventory shipped dependencies (`requirements.txt`: mujoco, numpy, opencv-python-headless, pytest) and external assets (geometry primitive-only, no mesh downloads, no downloaded models in repo), record declared licenses and sources, flag proprietary MuJuCo status for owner confirmation.
Files: CREATE `documentation/validation/dependency_license_review.md`; READ `requirements.txt` and installed package metadata.
Conventions: no repo writes other than the review doc; license facts recorded as declared, not asserted as legal clearance.
Producer/consumer: Producer — Security Auditor (review document). Consumer — security review (Task 7) and release-readiness checklist (Task 8).
Failure modes to avoid: presenting declared package metadata as legal clearance; omitting MuJuCo's proprietary status; inventing license text.
Out of scope: fetching or auditing external artifact downloads beyond what `requirements.txt` and the repo contain.

### Task 5 — Clean-checkout reproducibility: 3 reruns per release-critical test
Intent: Run each release-critical test 3 consecutive times from the clean checkout and record per-run pass/fail; require 3/3 success per test (verification runs only, no repo writes).
Files: N/A — verification run only; results feed the reproducibility report (Task 6).
Conventions: tests write only to `tmp_path`; `simulation/results/` historical evidence untouched.
Producer/consumer: Producer — test suite runs. Consumer — reproducibility report (Task 6).
Failure modes to avoid: counting a single pass as reproducible; rerunning after changing code/config between runs; writing results into historical evidence paths.
Out of scope: fixing flaky tests in this task (record and refer to tracker).

### Task 6 — Evidence-integrity report
Intent: Consolidate Task 1 audit, Task 2 tracker state, F1–F5 root-cause status (not determined — hypothesis only), Task 3 suite results, Task 4/5 outcomes into the evidence-integrity report deliverable.
Files: CREATE `documentation/validation/evidence_integrity_report.md`.
Conventions: labels simulation results as simulation-only ("A simulation is not physical validation"); no invented measurements.
Producer/consumer: Producer — Technical Writer or Software Engineer (report). Consumer — user approval gate + release-readiness checklist (Task 8).
Failure modes to avoid: claiming physical validation; concealing F1–F4's undetermined root cause; stating 100% hash verification before Task 3 confirms it.
Out of scope: security verdict (Task 7 owns it).

### Task 7 — Security review
Intent: Security Auditor reviews the dependency/license review (Task 4) and new Agent 5 code (Task 3) for vulnerabilities, secrets, and logic flaws; zero unresolved critical findings before release.
Files: reviews `documentation/validation/dependency_license_review.md`, `scripts/verify_evidence.py`, `tests/test_verification_suite_exits_clean.py`. No writes by the auditor; findings routed back to the author.
Conventions: Hard Rule 10 convergence cap — after any rejected review, do not immediately redelegate; get tighter instructions first.
Producer/consumer: Producer — Security Auditor (findings). Consumer — author remediation + release-readiness checklist (Task 8).
Failure modes to avoid: clearing dependency licensing without the 100% review threshold; missing MuJuCo proprietary status.
Out of scope: infrastructure/CI changes (no DevOps scope in this plan).

### Task 8 — Release-readiness checklist
Intent: Check all 8 acceptance thresholds (evidence completeness 100%, artifact integrity 100% hash verification, zero unexplained schema failures, test traceability, 3 clean reruns, zero unresolved critical regressions, zero critical security findings, 100% dependency licensing review).
Files: CREATE `documentation/validation/release_readiness_checklist.md`.
Conventions: a threshold is "met" only when evidenced by a Task 1–7 artifact.
Producer/consumer: Producer — Coordinator (checklist). Consumer — user release decision.
Failure modes to avoid: marking a threshold met without linked evidence.
Out of scope: release execution, version bumps, changelog (user decision after checklist).

### Task 9 — Independent review of other agents' results (AGENT 1 K1 environment families)
Intent: Review AGENT 1's submitted K1 work (environment entries, index/coverage docs, entry-level validation tests) against `environments.schema.json` and the evidence-integrity conventions; record the review outcome in the tracker (Task 2).
Files: READ `K1/world_database/*` (entries, schema, tests, index.md, coverage.md). No writes in this task; review notes go into the tracker via Task 2 if findings arise.
Conventions: K1 additive-only rule; no robot numbers in K1; no invented standard IDs or measurements.
Producer/consumer: Producer — Coordinator/Reviewer (review). Consumer — tracker (Task 2) and AGENT 1's Task 5 evidence-review gate.
Failure modes to avoid: editing AGENT 1's files (K1 workstream is additive-only for K1; Agent 5 reviews, does not rewrite); duplicating AGENT 1's test suite.
Out of scope: AGENT 1's Task 4 implementation itself (in delegation under current_plan.md).

---

Next: on user approval of this plan and the open questions, I restate Task 1 in full (files, intent, producer, consumer, conventions) for a second confirmation before delegating it to `@Software Engineer`.
