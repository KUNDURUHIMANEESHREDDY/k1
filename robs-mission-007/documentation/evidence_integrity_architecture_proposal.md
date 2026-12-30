# Evidence Integrity and Provenance Control Architecture — Proposal

**Status:** Design and proposal only. No implementation.  
**Branch:** `k1-t01` at `dbd58d7`  
**Repo:** `C:/Users/himan/Downloads/robs` = `KUNDURUHIMANEESHREDDY/k1` (private)  
**Consumer:** User approval gate (Task 5 is the final task; stop after producing this proposal and request approval).  
**Author:** Software Engineer (Task 2 of the Evidence Integrity investigation plan, `.opencode/state/evidence_integrity_plan.md`).

---

## 0. Context and mandate

Mission 004 demonstrated a serious evidence-integrity problem:

- Historical evidence contains unexplained validation failures (Security Auditor findings F1-F3).
- Historical validator execution passes all six scenarios; validator source is byte-identical between relevant commits; origin of historical failure reports is undetermined (H1/H2/H3 hypotheses only).
- Mission 006 Task 5 overwrote historical working-tree evidence with regenerated results.

This proposal designs an immutable evidence-generation architecture that prevents recurrence of that class of incident. It is a design document only: no code, no configuration change, no commit, no push, no merge. All existing evidence files remain read-only.

### Conventions this design respects (verbatim from mission plans and README)

- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."
- "A simulation is not physical validation."
- "Do not change canonical configuration, generated models, or acceptance thresholds without explicit approval."

### Binding implementation restrictions (apply to any later implementation phase)

- Read-only on existing evidence files — never modify or delete historical results.
- No modification of `requirements/atlas01_config.json`.
- No modification of Mission 006 worktree (`robs-mission-006` at `fa76005`).
- No commits, pushes, or merges (proposal only).
- No implementation until separately authorized.

---

## 1. Architecture — target-state evidence-generation pipeline

### 1.1 Directory separation: raw results vs generated summaries

All evidence is written under `simulation/results/` into mission-scoped, run-specific directories. Each run directory contains two strictly separated subdirectories:

| Layer | Directory (relative to repo root) | Contents | Producer | Consumer |
|---|---|---|---|---|
| Raw | `simulation/results/<mission>/<run_id>/raw/` | Per-step simulation logs (CSV), aggregated trial rows (CSV), raw metrics dumps, unprocessed controller outputs | Runner scripts (`run_mission002_standing.py`, `run_mission003_validation.py`, `run_mission003_baseline.py`) | Summary generators, tests, comparison tooling |
| Summary | `simulation/results/<mission>/<run_id>/summary/` | Generated JSON report, generated Markdown report, generated plots (PNG), generated comparison tables | Report writers invoked by runners | Human reviewers, docs, CI gates |

The `raw/` layer holds machine-readable measurements exactly as produced by the simulation, one file per logical stream, never transformed. The `summary/` layer holds human-readable and machine-readable documents generated from the raw layer. Summary files may be regenerated from raw files; raw files are never regenerated from summary files.

Rationale: the Mission 004 incident mixed regenerated outputs into historical evidence paths with no way to tell which bytes were raw measurement and which were regenerated. Separating raw from summary makes that confusion structurally impossible.

### 1.2 Unique run identifier generation and threading

Every evidence-producing run is assigned a **run ID** at process start, before any simulation or write occurs. The run ID is a single opaque string threaded through every component that touches evidence:

```
<mission_slug>-<utc_timestamp>-<short_git_sha>
```

Example: `mission003-20261227T143022Z-dbd58d7`

- `<mission_slug>` — lowercase mission identifier without spaces (e.g. `mission002`, `mission003`, `foundational`).
- `<utc_timestamp>` — `YYYYMMDDThhmmssZ`, UTC, from the machine clock at run start. Guarantees ordering and prevents collision across machines and re-runs.
- `<short_git_sha>` — first 7 characters of `git rev-parse HEAD`. Ties the evidence to an exact code version.

Run ID generation is a pure function of (mission slug, timestamp, git SHA) and lives in a single helper so every runner produces identical-shaped IDs. The run ID is:

1. Generated once in `main()` of each runner.
2. Passed into every evidence-writing function as an explicit argument (not read from environment inside helpers).
3. Recorded in every raw file header, every trial row, every summary JSON, every Markdown report, and the provenance manifest.
4. Embedded in the output directory name, so the run ID is recoverable from the filesystem path alone.

Threading the run ID through the pipeline means: given any evidence file, a reviewer can determine which run produced it, which code version ran it, and when. This directly addresses F2 (failure strings absent from all code — provenance traceability identifies which code generated which evidence) and F3 (not reproducible with historical code — git SHA in the run ID pins the code version).

### 1.3 Evidence directory naming

Run directories are named:

```
simulation/results/<mission>/<run_id>/
```

Example full path:

```
simulation/results/mission003/mission003-20261227T143022Z-dbd58d7/
```

Inside:

```
simulation/results/mission003/mission003-20261227Z-dbd58d7/
├── raw/
│   ├── standing_run_001_log.csv          # per-step nominal log
│   ├── trial_rows.csv                    # aggregated per-trial rows
│   └── provenance.json                   # full provenance manifest (see 1.5)
├── summary/
│   ├── mission003_validation.json        # generated JSON report
│   ├── mission003_validation.md          # generated Markdown report
│   └── mission003_validation.png         # generated plot
└── _COMPLETE                             # zero-byte completion sentinel (see 1.6)
```

Naming rules:

- Directory names contain only `[a-z0-9-_]` plus the timestamp `T` and `Z` separators, so they are safe on Windows, Linux, and in CI.
- No two runs may share a directory name. The timestamp component makes collisions astronomically unlikely; the existence check (1.6) makes them impossible in practice.
- The mission slug groups all runs of a mission under one folder, preserving the existing flat `simulation/results/` browseability while adding run isolation.

### 1.4 Append-only semantics

Evidence directories are **append-only by construction**:

1. A run writes only into its own fresh `<run_id>/` directory.
2. Before creating the directory, the runner checks whether `simulation/results/<mission>/<run_id>/` already exists. If it does, the runner fails fast with a clear error and writes nothing. This is the overwrite-protection gate.
3. Within a run directory, raw files are written once and never rewritten. If a runner needs to re-emit a raw stream (crash recovery), it writes to a new run ID, never appends to an existing raw file.
4. Summary files may be regenerated from raw files into the same `summary/` subdirectory only as part of the same run; a later run never touches an earlier run's `summary/`.
5. Historical evidence is never deleted. The only permitted operation on a completed run directory is read.

This directly addresses the Mission 006 incident: "Task 5 overwrote historical working-tree evidence with regenerated results" becomes impossible because no run may target an existing destination.

### 1.5 Provenance manifest

Every run directory contains `raw/provenance.json`, a complete, machine-readable record of the evidence's origin. Manifest fields:

| Field | Meaning |
|---|---|
| `run_id` | Unique run identifier (1.2) |
| `mission` | Mission slug |
| `timestamp_utc` | ISO-8601 UTC start timestamp |
| `git_commit` | Full `git rev-parse HEAD` SHA |
| `git_dirty` | Boolean: `true` if `git status --porcelain` reports any tracked-file modification or untracked evidence-relevant file |
| `git_dirty_files` | List of dirty file paths when `git_dirty` is true |
| `config_path` | Canonical config path used (`requirements/atlas01_config.json`) |
| `config_sha256` | SHA-256 of the config file bytes |
| `model_path` | Simulation model path used (`simulation/mujoco/atlas01.xml`) |
| `model_sha256` | SHA-256 of the generated model file bytes (when applicable) |
| `scenario_path` | Scenario/specification file path, if a scenario file drives the run |
| `scenario_sha256` | SHA-256 of the scenario file bytes |
| `generated_by` | Runner script path that produced the evidence |
| `runner_version` | Git SHA of the runner script (same as `git_commit` in a single-repo model; recorded separately for clarity) |
| `environment` | Python version, platform, MuJoCo version, NumPy version, matplotlib version (when used) |
| `command_line` | Full `sys.argv` used to invoke the run |
| `exit_code` | Process exit code (0 on success, non-zero on failure) |
| `started_at_utc` / `finished_at_utc` | Wall-clock start and finish |
| `wall_time_s` | Elapsed seconds |
| `complete` | Boolean: true only if the `_COMPLETE` sentinel was written (1.6) |
| `evidence_files` | List of relative paths to every file written by the run |
| `raw_files` | List of files under `raw/` |
| `summary_files` | List of files under `summary/` |

The manifest is written last, after all raw and summary files are written successfully, and immediately before the `_COMPLETE` sentinel. A manifest without a sentinel means the run crashed mid-write (1.6).

This strengthens F4: instead of "config hash match is weak corroboration," the full manifest binds evidence to code (git commit), tree state (dirty flag), scenario, environment, and invocation — not just config.

### 1.6 Incomplete-run detection and completion sentinel

A run is complete only when a zero-byte sentinel file `raw/_COMPLETE` exists in the run directory. The runner writes it as the final action, after the provenance manifest and all evidence files are flushed to disk.

Detection rules:

- Directory exists, no `_COMPLETE` → incomplete/crashed run. Evidence is suspect; must not be treated as valid evidence. A later run may not reuse the directory (existence check still applies).
- Directory exists with `_COMPLETE` → complete, immutable evidence. Read-only thereafter.
- Directory does not exist → safe to create and run.

This addresses "Partial/crashed runs masquerading as complete" and gives tests a crisp, file-system-level signal for incomplete-run detection.

---

## 2. Threat model

Threats addressed by this architecture:

| ID | Threat | Control |
|---|---|---|
| T1 | **Silent overwriting of historical evidence** (the Mission 006 incident) | Run-specific directories (`<mission>/<run_id>/`) + existence-check-before-write + fail-safe on destination reuse + append-only semantics. A run can never target an existing destination. |
| T2 | **Evidence generated from uncommitted/dirty working tree** | Provenance manifest records `git_dirty` and `git_dirty_files`. Evidence from a dirty tree is flagged; policy may reject or quarantine dirty-tree evidence. |
| T3 | **Evidence generated from modified config/scenario/schema without detection** | Manifest records `config_sha256` and `scenario_sha256`; tests compare evidence manifest hashes against current config/scenario and reject mismatches. |
| T4 | **Evidence from an earlier/later code version mistaken for current** | Run ID embeds short git SHA; manifest records full `git_commit`. Every evidence file is traceable to an exact commit. |
| T5 | **Partial/crashed runs masquerading as complete** | `_COMPLETE` sentinel written only after all evidence and the manifest are flushed. Absence of sentinel = incomplete. |
| T6 | **Manual alteration of committed evidence** | Append-only + read-only historical directories + manifest hash chain (future: per-file sha256 in manifest) makes silent alteration detectable. |
| T7 | **Config hash copied into fabricated evidence (weak corroboration)** | Full provenance manifest (code commit, dirty state, scenario hash, environment, command line, exit code, completion sentinel) instead of config hash alone. This is the F4 remediation. |

Threats explicitly out of scope for this architecture (noted for honesty):

- Physical validation of the robot ("A simulation is not physical validation").
- Deliberate insider compromise of git history or the file system outside this repo.
- Reproducibility across different machines/paths (absolute paths embedded in evidence are a known audit observation, addressed separately).

---

## 3. Proposed changes

### 3.1 `scripts/atlas_core.py` — run ID generation, git fingerprint capture, provenance manifest helpers

Add a provenance submodule (or functions) to `atlas_core.py`, the existing zero-dependency core utilities module that every runner already imports (`import atlas_core as core`). Proposed additions:

- `generate_run_id(mission_slug: str) -> str` — builds `<mission_slug>-<utc_timestamp>-<short_git_sha>`. Uses `datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")` and `git rev-parse --short HEAD` (fallback `unknown` if git unavailable).
- `capture_git_fingerprint() -> dict` — returns `{"commit": full_sha, "dirty": bool, "dirty_files": [paths]}` via `git rev-parse HEAD` and `git status --porcelain`.
- `config_sha256(path)` — already exists; keep, reuse for provenance.
- `file_sha256(path)` — generic file hash helper for model/scenario hashing.
- `build_provenance_manifest(...) -> dict` — assembles the full manifest dictionary (1.5 fields) from captured inputs; does not write to disk.
- `write_provenance_manifest(run_dir, manifest)` — writes `raw/provenance.json` with LF endings, UTF-8, no BOM, sorted keys, indent 2.
- `is_run_complete(run_dir) -> bool` — checks for `raw/_COMPLETE` sentinel.
- `mark_run_complete(run_dir)` — writes the zero-byte `raw/_COMPLETE` sentinel.
- `evidence_destination_exists(mission, run_id) -> bool` — checks `simulation/results/<mission>/<run_id>/` existence for the overwrite-protection gate.

All new functions are pure or thin I/O wrappers, consistent with `atlas_core.py`'s existing style (module-level constants, type hints, docstrings, SI units, no third-party imports beyond `hashlib`/`json`/`pathlib`/`subprocess`).

### 3.2 `scripts/run_mission002_standing.py` and `scripts/run_mission003_validation.py` — run-specific directories, exit codes, timestamps, complete logs

Both runners already write JSON/MD/CSV/PNG to `simulation/results/` with fixed names and return `0` only on overall pass. Proposed changes:

- Generate a run ID at the start of `main()` via `core.generate_run_id("mission002")` / `core.generate_run_id("mission003")`.
- Compute output root as `simulation/results/<mission>/<run_id>/` (not the flat `RESULTS_DIR`).
- Perform the overwrite-protection existence check before creating anything; fail fast with a non-zero exit and clear message if the destination exists.
- Create `raw/` and `summary/` subdirectories.
- Write per-step logs and trial rows into `raw/` (renamed raw equivalents of existing CSV outputs).
- Write generated JSON/MD/PNG into `summary/`.
- Capture start/finish UTC timestamps and wall time.
- Capture the git fingerprint via `core.capture_git_fingerprint()` and record `git_dirty` / `git_dirty_files` in the payload.
- Build and write the provenance manifest into `raw/provenance.json` via `core.write_provenance_manifest`.
- Write the `_COMPLETE` sentinel last.
- Preserve existing exit-code semantics: exit 0 only when all criteria and repeatability pass; exit non-zero on failure or incomplete evidence. Keep the existing `try/except` failure-recording behavior so crashed runs record failure reasons rather than silently producing passing evidence.
- Keep the `--out-dir` override for testing, but default it to the run-specific directory; when overridden, apply the same existence check and provenance rules under the override root.

Note: `run_mission003_validation.py` reads Mission 003 baseline evidence for comparison. That baseline remains at its historical flat path (`simulation/results/mission_003_baseline.json`) and is read-only; the new validation run writes to its own run-specific directory. Cross-run comparison reads historical evidence by path; it never writes into it.

### 3.3 `scripts/validate_config.py` and `scripts/validate_scenarios.py` — emit provenance manifests

- `scripts/validate_config.py` already exists (15 structural checks, optional `--json`/`--report`). It does not write a tracked report unless asked. Proposed change: when it emits a JSON/Markdown report, it writes to a run-specific directory under `simulation/results/validation/<run_id>/` with `raw/` and `summary/` subdirectories, captures the git fingerprint and config sha256, writes a provenance manifest and `_COMPLETE` sentinel, and applies the existence-check overwrite protection. This is additive: existing invocation patterns (no `--report`) are unchanged.
- `scripts/validate_scenarios.py` **does not exist in the current repo** (confirmed by glob). The evidence_integrity_plan.md lists it as an inspection target, but no such file is present. Proposed handling: do not invent a new module with no caller (orphan risk). Instead, map scenario validation to the existing validator pattern: if scenario-driven validation is needed, extend `validate_config.py` with an optional `--scenario` path argument that hashes the scenario file into the provenance manifest, or create `scripts/validate_scenarios.py` only in a later implementation task that also provides its first caller. For this proposal, `scripts/validate_scenarios.py` is listed as "not present; map to `validate_config.py` or create with first caller in implementation phase."

### 3.4 `experiments/runner/*` — does not exist; map to existing runners

The evidence_integrity_plan.md references `experiments/runner/runner.py` and `experiments/runner/evidence.py`. These **do not exist in the current repo** (confirmed by glob). There is no `experiments/` directory at all. Proposed handling:

- Do not create `experiments/runner/` in this proposal (no implementation, and creating it would be an orphan module with no producer/consumer in scope).
- Map the "runner" concept to the existing mission runners (`scripts/run_mission002_standing.py`, `scripts/run_mission003_validation.py`, `scripts/run_mission003_baseline.py`) which already perform run, evidence write, and exit-code reporting.
- If a future implementation phase wants a shared runner library, the natural location is `scripts/` alongside the existing runners (consistent with repo layout), not a new `experiments/` tree. That decision belongs to the implementation task, not this proposal.

### 3.5 Output directory structure

Target structure (the single required convention):

```
simulation/results/<mission>/<run_id>/
├── raw/
│   ├── <run-specific per-step logs>.csv
│   ├── <run-specific trial rows>.csv
│   ├── provenance.json
│   └── _COMPLETE
└── summary/
    ├── <generated JSON report>
    ├── <generated Markdown report>
    └── <generated plots>.png
```

Historical flat files under `simulation/results/` (`mission_002_standing.*`, `mission_003_baseline.*`, `mission_003_validation.*`, `foundational_checks.*`, `validation_summary.json`) are **not moved or renamed**. They remain as historical evidence. New runs use the run-specific structure. This satisfies "Read-only on existing evidence files — never modify or delete historical results."

### 3.6 Evidence overwrite protection: existence check before write, fail-safe on destination reuse

The overwrite-protection gate is implemented once, in `atlas_core.evidence_destination_exists(mission, run_id)`, and called by every runner before directory creation:

```
if evidence_destination_exists(mission, run_id):
    fail(f"evidence destination already exists: simulation/results/{mission}/{run_id}/; refusing to overwrite")
```

Failure mode: non-zero exit, no files written, clear stderr message. This is fail-safe, not fail-soft: the runner never proceeds into an existing directory, never appends, never overwrites.

A re-run with the same mission produces a different run ID (different timestamp), hence a different directory, so re-runs are safe and historical evidence is preserved. The only way to collide is to run twice in the same second on the same commit — prevented by the existence check regardless.

---

## 4. Acceptance criteria

Testable statements defining when the controls are working. Each is verifiable by automated test (see Section 5).

1. **Overwrite prevention:** Re-running an experiment whose evidence destination already exists fails with a non-zero exit and writes no files; existing historical evidence remains byte-identical.
2. **Provenance required:** Evidence without valid provenance (missing `run_id`, `git_commit`, or `config_sha256` in its manifest) is rejected by the evidence validator / CI gate.
3. **Determinism:** Re-running an experiment on the same commit with the same inputs produces byte-identical raw results and byte-identical summaries (modulo timestamps embedded in file names, not file contents).
4. **Historical recoverability:** After new runs are added, all previously written evidence directories remain intact, readable, and byte-identical; no historical path is reused or rewritten.
5. **Config hash detection:** Evidence whose manifest `config_sha256` differs from the hash of `requirements/atlas01_config.json` at validation time is rejected.
6. **Missing provenance rejection:** Evidence whose provenance manifest lacks any required field (`run_id`, `git_commit`, `git_dirty`, `config_sha256`, `scenario_sha256` when applicable, `exit_code`, `complete`) is rejected.
7. **Incomplete run detection:** A run directory without `raw/_COMPLETE` is treated as incomplete and never accepted as valid evidence.
8. **Dirty-tree flagging:** Evidence produced from a dirty working tree has `git_dirty == true` in its manifest and lists the dirty files.

---

## 5. Testing strategy

Automated tests to be added under `tests/` (following the existing pytest convention, `testpaths = tests`, 39→110 tests already passing). Each test maps to an acceptance criterion:

| Test | Acceptance criterion | What it verifies |
|---|---|---|
| `test_evidence_overwrite_prevention` | C1 | Calls the overwrite-protection helper against an existing destination; asserts failure and no writes. |
| `test_evidence_hash_mismatch_detection` | C5 | Computes `config_sha256` of the canonical config, writes a manifest with a different hash, asserts rejection. |
| `test_evidence_missing_provenance_rejection` | C6 | Builds manifests missing each required field in turn; asserts rejection for each. |
| `test_incomplete_run_detection` | C7 | Creates a run directory with evidence files but no `_COMPLETE` sentinel; asserts `is_run_complete` is False and evidence is rejected. |
| `test_reproducible_report_generation` | C3 | Runs a runner twice (same commit, same inputs), compares raw and summary bytes between run directories; asserts identity (excluding file-name timestamps). |
| `test_historical_versus_new_evidence_comparison` | C4 | Records hashes of historical evidence, adds a new run, re-hashes historical evidence; asserts byte-identity preserved. |
| `test_dirty_tree_flagging` | C8 | Runs with a tracked-file modification present; asserts `git_dirty == true` and the modified file appears in `git_dirty_files`. |
| `test_run_id_uniqueness_and_format` | C1, C4 | Generates two run IDs in quick succession; asserts both match the `<mission>-<timestamp>-<sha>` pattern and differ. |
| `test_provenance_manifest_completeness` | C2, C6 | Validates that a complete run directory's manifest contains all required fields and `complete == true`. |

Tests use temporary output roots (via `--out-dir` override or monkeypatched `RESULTS_DIR`) so they never write into `simulation/results/` historical paths. Historical evidence is read-only in tests.

---

## 6. Implementation plan

Five phases. No phase begins without the previous phase's acceptance criteria passing and separate authorization (per the binding restrictions in Section 0).

- **Phase 1 — Run ID generation + provenance capture helpers.** Library code in `scripts/atlas_core.py` (or a new module in `scripts/` if preferred): `generate_run_id`, `capture_git_fingerprint`, `file_sha256`, `build_provenance_manifest`, `write_provenance_manifest`, `evidence_destination_exists`, `is_run_complete`, `mark_run_complete`. Unit-tested in isolation. No runner changes yet.
- **Phase 2 — Run-specific output directories with overwrite protection.** Update `scripts/run_mission002_standing.py`, `scripts/run_mission003_validation.py`, and `scripts/run_mission003_baseline.py` to generate run IDs, write to `simulation/results/<mission>/<run_id>/` with `raw/` and `summary/`, perform the existence-check-before-write, capture timestamps/exit codes, write raw and summary separately, write `_COMPLETE`. Existing flat historical paths untouched.
- **Phase 3 — Provenance manifest generation (validators).** `scripts/validate_config.py` emits provenance manifests for its reports; decision on `scripts/validate_scenarios.py` (create with first caller, or map to `validate_config.py --scenario`).
- **Phase 4 — Tests for all acceptance criteria.** The test suite from Section 5, run with `python -m pytest -q`; must pass alongside the existing suite.
- **Phase 5 — Integration and regression testing against Mission 002/003 evidence.** Run the new runners against Mission 002/003 scenarios, verify historical `mission_002_standing.*` and `mission_003_*.*` files are byte-identical before and after, verify new run-specific directories are well-formed, verify the full existing suite still passes.

Each phase produces a reviewable artifact (code or tests) and is followed by a code-review and security-audit cycle before the next phase.

---

## 7. Addressing Security Auditor findings F1-F5

| Finding | Statement | Control in this architecture |
|---|---|---|
| F1 | Committed nominal evidence reports schema-validation failures that no committed code can produce | Provenance manifest proves the exact code+config+scenario state at evidence generation time (`git_commit`, `config_sha256`, `scenario_sha256`, `generated_by`). Any failure string in evidence can be traced to the runner version that wrote it. |
| F2 | Failure strings absent from all code | Run-specific directories + `generated_by` + full `git_commit` in every manifest provide traceability: given any evidence file, identify exactly which code version generated it. |
| F3 | Not reproducible with historical code | Run ID embeds the short git SHA; manifest records the full commit. Reproducing historical evidence means checking out that commit; run-specific directories guarantee historical evidence is never overwritten by a new run. |
| F4 | Config hash match is weak corroboration only | Replaces config-hash-only corroboration with the full provenance manifest: code commit, dirty-worktree state, scenario hash, environment versions, command line, exit code, and completion sentinel. |
| F5 | Delay/combined non-repeatability is separate, reproducible issue | Out of scope for evidence integrity per se; addressed by separate raw-per-step logs and deterministic run IDs so the delay/non-repeatability can be isolated and reproduced from raw logs. |

---

## 8. Implementation restrictions (binding)

These restrictions apply to any later implementation of this proposal and are restated here for traceability:

1. Read-only on existing evidence files — never modify or delete historical results.
2. No modification of `requirements/atlas01_config.json`.
3. No modification of Mission 006 worktree (`robs-mission-006` at `fa76005`).
4. No commits, pushes, or merges (this proposal only).
5. No implementation until separately authorized.
6. Preserve all historical evidence and Git references.
7. Windows PowerShell 5.1 shell; commands ASCII-only; file writes UTF-8 no BOM, LF line endings.

---

## Decision requested

This proposal is the deliverable for Task 2 of the Evidence Integrity investigation plan. The consumer is the user approval gate at Task 5. No implementation should begin until this architecture is approved. Please review and approve, or return requested changes.
