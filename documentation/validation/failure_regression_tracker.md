# ATLAS-01 Failure and Regression Tracker

- Document: documentation/validation/failure_regression_tracker.md
- Producer: Software Engineer (this task)
- Consumer: Security Auditor (Task 7 security review); release-readiness checklist (Task 8: zero unresolved critical regressions threshold)
- Status: tracking only. No fixes, no modifications to historical evidence, no test/code/config changes in this task.
- Source documents:
  - documentation/mission_004_validator_root_cause.md (findings F1-F5; root cause classification)
  - documentation/validation/evidence_pipeline_audit.md (gap findings G1-G7; 38-file simulation/results/ inventory)
- Conventions applied:
  - F5/F6-class repeatability failures are recorded as FAIL; not concealed or downgraded (.opencode/state/mission_006_plan.md; root cause report section "Critical evidence-integrity findings (F1-F5)").
  - F1-F4 root cause: NOT DETERMINED - HYPOTHESIS ONLY (root cause report section "Root cause classification"); no hypothesis H1-H3 is confirmed.
  - "A simulation is not physical validation."
  - Additive only: this is the only new file; no existing file modified or deleted.
  - Encoding: ASCII-only, UTF-8 without BOM, LF line endings.

## Tracker entries

| ID | Mission | Detail | Severity | Linked test | Linked artifact | Status | Source document |
|----|---------|--------|----------|-------------|-----------------|--------|-----------------|
| F1 | Mission 004 | Committed nominal evidence reports schema-validation failures (schema.check - missing required field; schema.check2 - type mismatch) that no code in the snapshot can produce; historical validator passes nominal 6/6. | Critical | tests/test_evidence_integrity.py (evidence-integrity acceptance C1-C8; historical tree read-only, never written) | simulation/results/mission_004/mission_004_nominal.md (committed nominal evidence: overall FAIL, repeats: 0) | OPEN - evidence-integrity failure; not resolvable as a code defect | documentation/mission_004_validator_root_cause.md (F1; validator execution results; Root cause classification) |
| F2 | Mission 004 | The failure strings schema.check, missing required field, type mismatch, schema.check2 are absent from all code files; they occur only in committed evidence. | Critical | tests/test_evidence_integrity.py (provenance and evidence-acceptance contract; no unprovenanced evidence is accepted) | simulation/results/mission_004/mission_004_nominal.json (committed evidence containing the failure strings) | OPEN - unresolved; strings verified absent from code, present only in committed evidence | documentation/mission_004_validator_root_cause.md (F2; string absence verification) |
| F3 | Mission 004 | The original schema-validation failures are not reproducible with the historical code (commit 47e3fbc); validator passes all six scenario families, exit code 0. | Critical | tests/test_mission004_experiments.py (Mission 004 per-family experiment runner; exercises the same scenario families) | scripts/validate_scenarios.py (byte-identical between commits 47e3fbc and fa76005; passes all six families) | OPEN - unresolved; failures not reproducible with historical code | documentation/mission_004_validator_root_cause.md (F3; reproducibility verdict) |
| F4 | Mission 004 | The config hash match (83F65FB7D...D25882C0FF88F6E8) is weak corroboration only: it confirms config identity, not evidence fidelity. | Critical | tests/test_config.py (canonical config loading and hash via scripts/atlas_core.config_sha256) | requirements/atlas01_config.json (canonical config; sha256 83f65fb7d...d25882c0ff88f6e8) | OPEN - unresolved; hash match corroborates identity only | documentation/mission_004_validator_root_cause.md (F4) |
| F5 | Mission 004 | The delay_variation and combined_uncertainty evidence FAILs are a separate, reproducible issue: per-trial simulation non-repeatability across the 20 seeds (pelvis drift, joint-limit violation, foot slip, hinge speed exceedance), distinct from the schema-validation failures. | Critical | tests/test_mission004_experiments.py (runner repeatability across seeds; min_seeds default 20) | simulation/results/mission_004/mission_004_delay_variation.md (repeatability result: FAIL, repeats: 20); simulation/results/mission_004/mission_004_combined_uncertainty.md (repeatability result: FAIL, repeats: 20) | FAIL - reproducible delay/combined non-repeatability; recorded, not concealed or downgraded | documentation/mission_004_validator_root_cause.md (F5) |
| F6-class | Mission 004 | F5/F6-class repeatability failures (delay/combined non-repeatability). No distinct F6 finding exists in this repository; the class is represented by F5 and must remain FAIL. | F5/F6 class - recorded as FAIL (no distinct F6 finding; see F5) | tests/test_mission004_experiments.py (Mission 004 runner repeatability across seeds) | simulation/results/mission_004/mission_004_delay_variation.md; simulation/results/mission_004/mission_004_combined_uncertainty.md | FAIL (class) - F5/F6-class repeatability failures are not concealed or downgraded | documentation/mission_004_validator_root_cause.md (F5 and F6-class extension); .opencode/state/mission_006_plan.md (do not conceal or downgrade F5/F6 failures) |
| G1 | Mission 002/003/004 evidence pipeline (Task 1) | No run-specific evidence exists: zero <run_id>/ directories with raw/, summary/, provenance_manifest.json, _COMPLETE. All 38 items are legacy-flat. | Not rated - gap finding; no severity scale assigned in source document | tests/test_evidence_integrity.py (run-directory creation and provenance acceptance C1-C2) | scripts/provenance.py (generate_run_id, create_run_directory, write_provenance_manifest) | OPEN - gap; read-only audit, no remediation applied | documentation/validation/evidence_pipeline_audit.md (G1; section 3 classification rules) |
| G2 | Mission 002/003/004 evidence pipeline (Task 1) | No run ID on any item: no item carries <mission>-<UTC ts>-<short sha>. | Not rated - gap finding; no severity scale assigned in source document | tests/test_evidence_integrity.py (test_run_id_uniqueness_and_format) | scripts/provenance.py (generate_run_id format <mission>-<UTC timestamp>-<short sha>) | OPEN - gap; no item carries a run ID | documentation/validation/evidence_pipeline_audit.md (G2) |
| G3 | Mission 002/003/004 evidence pipeline (Task 1) | No git fingerprint on any item: no item carries commit/branch/dirty/diff_stat. | Not rated - gap finding; no severity scale assigned in source document | tests/test_evidence_integrity.py (test_git_fingerprint_dirty_and_clean_working_trees; test_dirty_tree_flagging) | scripts/provenance.py (get_git_fingerprint) | OPEN - gap; no item carries a git fingerprint | documentation/validation/evidence_pipeline_audit.md (G3) |
| G4 | Mission 002/003/004 evidence pipeline (Task 1) | No _COMPLETE sentinel: absent tree-wide; no evidence item can be treated as complete. | Not rated - gap finding; no severity scale assigned in source document | tests/test_evidence_integrity.py (test_incomplete_run_detection; C7) | simulation/results/ (_COMPLETE absent tree-wide, verified by provenance hash_directory) | OPEN - gap; no _COMPLETE sentinel exists | documentation/validation/evidence_pipeline_audit.md (G4; section 4 provenance field summary) |
| G5 | Mission 002/003/004 evidence pipeline (Task 1) | Config SHA-256 coverage incomplete: embedded in only 11 of 38 items (the JSON files); absent on 21 text items; unverifiable on 6 PNG images. All 11 embedded values match the canonical config hash. | Not rated - gap finding; no severity scale assigned in source document | tests/test_evidence_integrity.py (test_config_hash_detection; C5) | scripts/atlas_core.py (config_sha256); simulation/results/*.json (11 items with matching config_sha256) | OPEN - gap; coverage incomplete but no config drift detected | documentation/validation/evidence_pipeline_audit.md (G5; section 5 config SHA-256 cross-check) |
| G6 | Mission 002/003/004 evidence pipeline (Task 1) | Uncatalogued-by-family file: simulation/results/mission_004/mission_004_summary.md is present under mission_004/ but is outside the 6 named mission_004 families; catalogued as legacy-flat (extra) for 100% coverage. | Not rated - gap finding; no severity scale assigned in source document | tests/test_evidence_integrity.py (test_historical_recoverability; C4 - historical tree hashed read-only) | simulation/results/mission_004/mission_004_summary.md | OPEN - gap; file catalogued, outside the 6 named families | documentation/validation/evidence_pipeline_audit.md (G6) |
| G7 | Mission 002/003/004 evidence pipeline (Task 1) | Stale config hash in documentation: documentation/validation/repository_audit.md references ac331e568f0fa810a45ea75f245b14f6f23b745fc20fbd792e83e252e7317cd5 from an earlier config version; current canonical hash 83f65fb7d...d25882c0ff88f6e8 matches all embedded evidence values. Doc inconsistency only; no evidence modification. | Not rated - gap finding; no severity scale assigned in source document | tests/test_config.py (canonical config hash via scripts/atlas_core.config_sha256) | documentation/validation/repository_audit.md (stale hash reference); requirements/atlas01_config.json (current canonical hash) | OPEN - gap; documentation inconsistency only | documentation/validation/evidence_pipeline_audit.md (G7) |

## Root cause status (F1-F4)

NOT DETERMINED - HYPOTHESIS ONLY.

The root cause of the original schema-validation failures is classified as a hypothesis, not a determination. The origin of the original evidence is unknown, and no single hypothesis is confirmed by the available evidence (H1 stale evidence from a non-committed or reverted code state; H2 external validation step outside the snapshot; H3 manual alteration of the committed evidence). This classification must remain unchanged: F1-F4 root cause must not be stated as determined.

## F5/F6-class repeatability status

F5 is recorded as FAIL. The delay_variation and combined_uncertainty evidence FAILs are reproducible per-trial simulation non-repeatability (repeats: 20), outside the scope of the scenario-schema validator, which correctly does not flag them. Per the standing convention, F5 (and by extension F6-class repeatability failures) is not concealed or downgraded: it is recorded as a failure, not as PASS, and not omitted. No distinct F6 finding exists in this repository; the F5/F6 class is represented by the F5 entry above.

## Linked-reference verification

All tests and artifacts linked above were verified to exist in this repository before this tracker was written:

- tests/test_evidence_integrity.py - EXISTS
- tests/test_config.py - EXISTS
- tests/test_mission004_experiments.py - EXISTS
- scripts/provenance.py - EXISTS
- scripts/validate_config.py - EXISTS
- scripts/validate_scenarios.py - EXISTS
- scripts/atlas_core.py - EXISTS
- experiments/runner/runner.py - EXISTS
- requirements/atlas01_config.json - EXISTS
- requirements/scenarios/schema.json - EXISTS
- simulation/results/mission_004/mission_004_nominal.md - EXISTS
- simulation/results/mission_004/mission_004_nominal.json - EXISTS
- simulation/results/mission_004/mission_004_delay_variation.md - EXISTS
- simulation/results/mission_004/mission_004_combined_uncertainty.md - EXISTS
- simulation/results/mission_004/mission_004_summary.md - EXISTS
- documentation/validation/repository_audit.md - EXISTS

No link points to a test or artifact that does not exist in the repo.

## Additivity and encoding

This tracker is new content only: documentation/validation/failure_regression_tracker.md is the only file created by this task. No historical evidence under simulation/results/, no requirements/atlas01_config.json, and no other existing file was modified, edited, or deleted. File encoding: ASCII-only, UTF-8 without BOM, LF line endings. A simulation is not physical validation.
