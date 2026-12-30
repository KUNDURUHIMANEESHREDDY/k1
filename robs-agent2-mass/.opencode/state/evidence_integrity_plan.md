# Evidence Integrity and Provenance Controls — Investigation Plan

Task type: Engineering design and audit proposal (investigation only, no implementation)
Priority: Critical
Authorization: Investigation and proposal only. No implementation yet.
Repo: `C:/Users/himan/Downloads\robs` = `KUNDURUHIMANEESHREDDY/k1` (private)
Branch: `k1-t01` at `dbd58d7` (no new branch needed — investigation is read-only)
Status: Plan written; awaiting Task 1 delegation

## Context

Mission 004 demonstrated a serious evidence-integrity problem:
- Historical evidence contains unexplained validation failures (F1-F3 critical)
- Historical validator execution passes all six scenarios
- Validator source is byte-identical between relevant commits
- Origin of historical failure reports remains undetermined (H1/H2/H3 hypothesis only)
- Mission 006 Task 5 overwrote historical working-tree evidence with regenerated results

Objective: Prevent this class of incident from recurring through an evidence integrity and provenance control architecture.

## Required work (investigation only)

### Task 1 — Audit existing evidence-generation architecture

Inspect (read-only):
- Simulation runners (`experiments/runner/runner.py`, `scripts/run_mission004_experiments.py`, `scripts/run_mission003_*`)
- Validation scripts (`scripts/validate_scenarios.py`, `scripts/validate_config.py`)
- Result serializers (`experiments/runner/evidence.py`)
- Report generators (evidence JSON/MD/CSV/PNG writers)
- Output directory handling (`simulation/results/` pattern)
- Git provenance collection (current state: config sha256 recorded, but no run IDs, no dirty-worktree tracking)
- Existing test coverage (evidence overwrite prevention, hash mismatch detection, etc.)

### Task 2 — Design immutable evidence generation

Propose a system with:
- Unique run identifiers
- Append-only evidence directories
- SHA-256 provenance manifests
- Git commit and working-tree fingerprints
- Scenario and configuration hashes
- Runner and dependency version information
- Complete execution logs and exit codes
- Separate raw results and generated summaries

### Task 3 — Design overwrite protection

Existing evidence must never be silently replaced.
An attempt to reuse an existing evidence destination must fail safely.
Historical results must remain recoverable.

### Task 4 — Design automated verification

Propose tests for:
- Evidence overwrite prevention
- Hash mismatch detection
- Missing provenance rejection
- Incomplete run detection
- Reproducible report generation
- Historical-versus-new evidence comparison

### Task 5 — Independent review preparation

Identify specific controls needed to address Security Auditor's findings F1-F5:
- F1: committed nominal evidence reports schema-validation failures that no committed code can produce
- F2: failure strings absent from all code
- F3: not reproducible with historical code
- F4: config hash match is weak corroboration only
- F5: delay/combined non-repeatability is separate, reproducible issue

## Deliverable

`documentation/evidence_integrity_architecture_proposal.md`

Include architecture, threat model, proposed changes, acceptance criteria, testing strategy, and implementation plan.

## Restrictions (binding)

- Do not modify existing simulation results
- Do not modify canonical robot configuration (`requirements/atlas01_config.json`)
- Do not modify Mission 006 worktree (`robs-mission-006` at `fa76005`)
- No commits, pushes, or merges
- No implementation until separately authorized
- Preserve all historical evidence and Git references
- Stop after producing the proposal and request approval
- Windows PowerShell 5.1 shell; commands ASCII-only; file writes UTF-8 no BOM, LF line endings

## Convention source

Repo convention directory is `documentation/` (not `docs/`). Deliverable will be at `documentation/evidence_integrity_architecture_proposal.md`.

## Decision requested

Plan is ready. Delegating Task 1 (audit existing evidence-generation architecture) to Software Engineer. Read-only investigation only. No commits, pushes, or merges.