# K1 Security Decision Review — Section 5 of Remediation Plan

**Repository:** KUNDURUHIMANEESHREDDY/k1 (ATLAS-01), release v0.1-alpha  
**Branch:** main (working tree at C:\Users\himan\Downloads\robs)  
**Reviewer:** QA / Code Reviewer (independent review of Security Auditor preparation)  
**Source documents reviewed:**  
- docs/K1/security_remediation_plan.md (Agent 3 preparation, read-only)  
- docs/K1/main_branch_security_provenance_audit.md (preserved audit, read-only)  
**Status:** Review only. All file access was read-only. The only file this review creates is docs/K1/security_decision_review.md. All other files stay untouched. Credential values stay out of all text; only file paths and classifications appear. Remediation waits for explicit user authorization of each decision.

---

## 1. Review scope and method

This review covers Section 5 (seven decision items) of docs/K1/security_remediation_plan.md against supporting evidence in Sections 2–4 of the same plan and the preserved audit document docs/K1/main_branch_security_provenance_audit.md. All file access in this review was read-only. This review creates only the new review document; every other file remains present.

---

## 2. Decision-by-decision review

### Decision 1 — Area 2: Approve the sanitization diffs above (all files, or subset)?

**Subject:** Committed absolute host path sanitization across .claude-flow/, .handoff/, simulation/results/, tests/, docs/, K1/, documentation/, mechanical/, presentation/.

**Recommendation: APPROVE WITH SCOPE CONTROL (confirmed subset).**

**Technical justification:** C2 is a confirmed issue — host absolute filesystem paths are committed in tracked files across multiple directories (audit document, lines 39-41; remediation plan C2). Sanitizing with placeholders (<REPO_ROOT>, <FREECAD_CMD>, etc.) removes host leakage while preserving file structure and functionality. Approve sanitization for the confirmed subset: .claude-flow/ sessions/current.json and auto-memory-store.json, .handoff/HANDOFF.md, simulation/results/validation_summary.json and foundational_checks.json, tests/test_mechanical_interference.py, docs/mechanical/*.md, docs/r7-task1-*.md, docs/mission_005_*.md. Scope limit: presentation/ files wait for U3 tracking confirmation, IsaacLab test example paths wait for U5 resolution, and docs/K1/main_branch_security_provenance_audit.md stays unchanged.

**Supporting evidence and affected files:**
- Confirmed: .claude-flow/sessions/current.json, .claude-flow/data/auto-memory-store.json, .claude-flow/data/ranked-context.json, .handoff/HANDOFF.md (audit lines 39-41; plan lines 114-132)
- Confirmed: simulation/results/validation_summary.json, simulation/results/foundational_checks.json, tests/test_mechanical_interference.py (plan lines 134-144)
- Confirmed: docs/mechanical/*.md, docs/r7-task1-*.md, docs/mission_005_*.md (plan lines 146-163)
- Conditional: presentation/black-mannequin/* (plan lines 165-181) — gated on U3
- Outside this decision: docs/K1/main_branch_security_provenance_audit.md (preserved unchanged per controls), IsaacLab source/isaaclab/test/... example paths (gated on U5)

**Risks and required safeguards:**
- Sanitizing simulation/results/ changes committed evidence files. Confirm that tests and scripts use these paths only as data prior to editing. Run python -m pytest -q after execution (outside this scope).
- tests/test_mechanical_interference.py uses the FreeCAD path as a runtime default. Confirm an environment-variable override exists prior to replacing with a placeholder.
- If Decision 2 approves Area 3 untracking, .claude-flow/ files become untracked and ignored. Skip path sanitization for .claude-flow/ files in that case. Sequence Decision 2 before Decision 1.
- Placeholders must preserve structure including quotes and escape sequences so JSON, Python, and Markdown consumers keep working.

**Clarification / owner approval required:** User approval to sanitize each subset; Coordinator to confirm which files are in-scope given U2/U3/U5 outcomes.

---

### Decision 2 — Area 3: Approve git rm --cached plus .gitignore addition for .claude-flow/?

**Subject:** Remove .claude-flow/ automation-state JSON files from Git tracking (index only) and add .claude-flow/ to root .gitignore.

**Recommendation: APPROVE.**

**Technical justification:** C3 is a confirmed policy violation — .claude-flow/ holds 8 committed automation-state JSON files that root AGENTS.md and IsaacLab/AGENTS.md say should not be committed (audit lines 49-53; plan C3). git rm --cached is index-only: working-tree files stay on disk, history is preserved (no rewrite), and the .litopencode/ precedent shows the project already excludes local tooling state via .gitignore. This is the lowest-risk path to compliance.

**Supporting evidence and affected files:**
- 8 files: .claude-flow/auto-memory-store.json, classic-loop.json, graph-state.json, intelligence-snapshot.json, pending-insights.jsonl, ranked-context.json, policy/state.json, sessions/current.json (plan lines 195-203)
- .gitignore "Local tooling state" section currently contains only .litopencode/ (plan lines 205-209)
- Introduced into history via merge commits 6631940, 52ec3b1, 9a495a9 (plan line 191)

**Risks and required safeguards:**
- After git rm --cached, .claude-flow/ files become untracked. Apply the .gitignore addition in the same change so git status shows them as ignored.
- Preserve all working-tree files. git rm --cached removes files from the index only and leaves working-tree files on disk.
- If Decision 2 is approved, skip Decision 1 path sanitization for .claude-flow/ files, since those files will be untracked.

**Clarification / owner approval required:** User approval to proceed with Area 3 execution (git rm --cached + .gitignore edit).

---

### Decision 3 — Area 5a: Option A (update AGENTS.md text) or Option B (create missing files)?

**Subject:** Root AGENTS.md domain-docs section references missing root glossary file and missing docs/adr/.

**Recommendation: APPROVE Option A.**

**Technical justification:** C4 is a confirmed conflict (audit lines 59-60). Option A updates AGENTS.md to reflect actual repository state (domain documentation lives in docs/agents/domain.md; no root glossary or docs/adr/ exists). It is surgical, single-file, and aligns documentation with reality without adding new surface. Option B requires creating new files (root glossary, docs/adr/, ADR-324) which is out of scope for this preparation, adds new project surface, and contradicts the preparation-only boundary.

**Supporting evidence and affected files:**
- Root AGENTS.md lines 13-15 (audit line 59; plan lines 242-247)
- docs/agents/domain.md exists (referenced by AGENTS.md, itself references the same missing files)

**Risks and required safeguards:**
- Editing AGENTS.md changes project guidance. Coordinator should confirm the revised wording is acceptable.
- docs/agents/domain.md also references the missing files; treat that reference as a separate follow-up outside this decision.

**Clarification / owner approval required:** User approval to edit root AGENTS.md (Option A wording).

---

### Decision 4 — Area 5b: Option A (N/A), Option B (remove field), or moot after Area 3?

**Subject:** .claude-flow/policy/state.json references non-existent pre-ADR-324.

**Recommendation: DEFER pending Decision 2.**

**Technical justification:** This decision depends on Decision 2. If Area 3 untracks .claude-flow/, policy/state.json becomes untracked and correcting it no longer applies, since history stays preserved while the file exits tracking. If Decision 2 rejects Area 3, correct policy/state.json with Option A ("migratedFrom": "N/A; capabilities=none-detected"), which preserves more information than Option B (remove the field entirely). Sequence Decision 2 before Decision 4 to avoid wasted effort or conflict.

**Supporting evidence and affected files:**
- .claude-flow/policy/state.json line 4 (audit line 61; plan lines 258-268)
- ADR-324 does not exist because docs/adr/ is absent (audit line 61)

**Risks and required safeguards:**
- Editing policy/state.json while simultaneously untracking .claude-flow/ is contradictory and wasteful.
- Removing the field (Option B) destroys historical provenance information. Option A preserves the field with an honest value if correction is needed.

**Clarification / owner approval required:** Sequence Decision 2 before Decision 4. If Decision 2 is approved, Decision 4 needs no editing since policy/state.json becomes untracked.

---

### Decision 5 — Area 5c: Mark stale/archived, update to current main, or move to archive?

**Subject:** .handoff/HANDOFF.md describes stale mission-003 branch/worktree state; current branch is main.

**Recommendation: APPROVE surgical mark-stale/archived option.**

**Technical justification:** C4 is a confirmed conflict (audit line 63). The surgical option marks the document as stale/superseded and keeps all existing content intact, preserving it as audit evidence of the historical session. The stale marker reports actual state only and avoids asserting current-main information that may be wrong. Moving to an archive path adds complexity (stub + archive file) beyond an in-place stale marker.

**Supporting evidence and affected files:**
- .handoff/HANDOFF.md lines 1-8 (audit line 63; plan lines 270-292)
- Current branch is main; handoff describes branch mission-003, worktree C:/Users/himan/Downloads/robs-mission-003, subagent ses_d4a186d81ffew6WPgSWlwUTdVJ pending

**Risks and required safeguards:**
- Only header/status lines change; document body preserved intact as historical record.
- Keep all working-tree files present, including .handoff/HANDOFF.md.
- Report actual state only. The stale marker describes the discrepancy honestly.

**Clarification / owner approval required:** User approval to mark HANDOFF.md as stale/archived (header/status line edits only).

---

### Decision 6 — U2/U3/U4: Confirm tracking status of subdirectories; decide .opencode/state/current_plan.md handling.

**Subject:** Tracking status of robs-mission-007/, robs-agent2-mass/, presentation/black-mannequin/; handling of dirty/uncommitted .opencode/state/current_plan.md.

**Recommendation: DEFER all three until tracking confirmed via git ls-files.**

**Technical justification:** U2 and U3 are tracking-status unknowns that gate which files Decision 1's sanitization subset includes. Confirm tracking status before including any file, so tracked files stay covered and untracked files stay out of scope. U4 concerns .opencode/state/current_plan.md, which is dirty/uncommitted and contains host paths. Since current_plan.md is not yet in commit history, handle it as a separate item rather than part of the audit's committed-evidence review. It remains the active Coordinator plan file. User direction decides whether to sanitize, commit-then-sanitize, or leave as-is.

**Supporting evidence and affected files:**
- U2: robs-mission-007/, robs-agent2-mass/ — memory evidence suggests tracked as regular directories; not verified via git ls-files (plan U2)
- U3: presentation/black-mannequin/ — audit notes three untracked directories under presentation/; MCP_SETUP.md, blender/build_rig.py, blender/build_clips.py tracking unconfirmed (plan U3)
- U4: .opencode/state/current_plan.md modified-but-uncommitted (audit line 65; plan U4)

**Risks and required safeguards:**
- Running git ls-files to confirm tracking is read-only and safe.
- Preserve main_branch_security_provenance_audit.md unchanged. current_plan.md may be edited with user decision since preservation covers only the audit document.
- Wait for U3 to resolve tracking status before including presentation/ files in Decision 1.

**Clarification / owner approval required:** User direction on current_plan.md; Coordinator to run git ls-files for U2/U3 before Decision 1 execution.

---

### Decision 7 — U1: Reviewer to confirm masked .env* values are placeholder-only.

**Subject:** IsaacLab/docker/.env.base, .env.cloudxr-runtime, docker/cluster/.env.cluster contain masked values; CLUSTER_LOGIN has no example hint.

**Recommendation: DEFER (requires human reviewer with unmasked access).**

**Technical justification:** U1 is a credential-exposure question that remains UNCLEAR. Three docker .env files have values masked behind PII redaction markers in this environment; confirm placeholder vs real credential (audit line 43; plan Area 4). CLUSTER_LOGIN has no example hint and is most suspicious. This review reports file paths and classifications only; credential values stay out of all text. If real credentials are confirmed, rotation is required outside read-only scope. If placeholder-only, no action is needed at this time. Defer any future .env* credential action until U1 resolves; the remediation plan proposes no .env* action now.

**Supporting evidence and affected files:**
- IsaacLab/docker/.env.base — UNCLEAR (3 masked values: UBUNTU_BASE_IMAGE, DOCKER_ISAACLAB_PATH, DOCKER_USER_HOME)
- IsaacLab/docker/.env.cloudxr-runtime — UNCLEAR (2 masked values; ACCEPT_EULA=Y is template)
- IsaacLab/docker/cluster/.env.cluster — UNCLEAR (6 masked values incl. CLUSTER_LOGIN; REMOVE_CODE_COPY_AFTER_JOB=false is template)
- IsaacLab/source/isaaclab_teleop/*.env — clean (config flags only, no action needed)

**Risks and required safeguards:**
- Treat credential values as protected. Report only file paths and classifications.
- Rotate any real credentials found and sanitize (outside read-only scope, requires separate authorization).
- Decision 7 stands apart from the execution path for Decisions 1-6. Approving or deferring Decision 7 does not affect those decisions.

**Clarification / owner approval required:** Reviewer/user with unmasked access to confirm classification; no remediation action proposed at this time.

## 3. Dependencies between decisions

| Dependent decision | Depends on | Relationship |
|---|---|---|
| Decision 1 (.claude-flow/ path sanitization) | Decision 2 (Area 3 untracking) | If Decision 2 is approved, skip .claude-flow/ path sanitization in Decision 1 (files become untracked). If Decision 2 is rejected, include .claude-flow/ paths in Decision 1 sanitization. |
| Decision 4 (policy/state.json correction) | Decision 2 (Area 3 untracking) | If Decision 2 is approved, Decision 4 needs no action (policy/state.json becomes untracked). If Decision 2 is rejected, apply Option A to policy/state.json. |
| Decision 1 (sanitization subset) | Decision 6 (U2/U3 tracking confirmation) | Wait for git ls-files to confirm tracking of robs-mission-007/, robs-agent2-mass/, presentation/ before finalizing Decision 1 file scope. |
| Decision 1 (current_plan.md) | Decision 6 (U4) | current_plan.md handling requires user direction independent of other decisions. |
| Any future .env* credential action | Decision 7 (U1) | Resolve U1 before any future .env* credential action. |

**Execution order recommendation:** Decision 2 → Decision 4 → Decision 6 → Decision 1 → Decision 3 → Decision 5 → Decision 7 (informational, no execution).

## 4. Preservation checks

- Local working state: Decision 2 (git rm --cached) is index-only; working-tree files stay on disk. All decisions keep working-tree files present.
- Credentials: Decision 7 defers until confirmed. This review and source documents report file paths and classifications only; credential values stay out of all text.
- Audit evidence: docs/K1/main_branch_security_provenance_audit.md stays unchanged in both the remediation plan and this review; remains byte-identical. docs/K1/security_remediation_plan.md is also preserved unchanged per strict boundaries.
- Project functionality: Sanitization placeholders preserve structure. Re-run tests after execution (outside this scope). All functionality stays present.
- Git history: All decisions preserve commit history unchanged; past commits retain original content.

## 5. Summary of recommendations

| # | Subject | Recommendation |
|---|---------|----------------|
| 1 | Area 2 host-path sanitization diffs | APPROVE with scope control (subset; exclude audit doc, IsaacLab test examples, presentation/ pending U3) |
| 2 | Area 3 .claude-flow/ untracking + .gitignore | APPROVE |
| 3 | Area 5a root AGENTS.md domain-docs | APPROVE Option A (update text to reflect reality) |
| 4 | Area 5b policy/state.json pre-ADR-324 | DEFER pending Decision 2 (no action if Area 3 approved) |
| 5 | Area 5c HANDOFF.md stale state | APPROVE surgical mark-stale/archived option |
| 6 | U2/U3/U4 tracking + current_plan.md | DEFER until git ls-files confirms tracking; user direction on current_plan.md |
| 7 | U1 .env* masked credential values | DEFER (human reviewer with unmasked access required; no action proposed) |

## 6. Boundaries respected

- All actions in this review are read-only.
- docs/K1/main_branch_security_provenance_audit.md stays unmodified.
- docs/K1/security_remediation_plan.md stays unmodified.
- All repository files remain present and unchanged except the new review document.
- IsaacLab history stays as-is; no fetch or replace occurs.
- This review reports file paths and classifications only; credential values stay out of all text.
- No commit or push occurs.
- docs/K1/security_decision_review.md is the only new repository file.

Remediation waits for explicit user authorization of the relevant decisions above.
