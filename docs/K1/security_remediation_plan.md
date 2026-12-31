# K1 Security Remediation Plan (preparation only)

**Repository:** KUNDURUHIMANEESHREDDY/k1 (ATLAS-01), release v0.1-alpha  
**Branch:** main (working tree at C:\Users\himan\Downloads\robs)  
**Prepared by:** Agent 3 — Security Auditor  
**Status:** Preparation only — proposed changes for Coordinator review and approval. No cleanup executed, no file deleted, no Git history rewritten, no commit, no push.  
**Source audit:** docs/K1/main_branch_security_provenance_audit.md (unchanged, preserved as-is)

---

## 1. Executive summary

The read-only security audit identified six remediation areas. All six areas are non-credential issues: repository hygiene, provenance, and instruction/state conflicts. Each area below lists confirmed findings, proposed remediation diffs (read-only proposals), unresolved questions, and risks.

| # | Remediation area | Status | Confirmed issue? |
|---|------------------|--------|------------------|
| 1 | IsaacLab upstream commit provenance | Unverifiable (gap) | None |
| 2 | Committed absolute host paths | Confirmed | Yes — multiple files |
| 3 | .claude-flow/ automation state tracked | Confirmed policy violation | Yes — 8 files tracked |
| 4 | Tracked .env* template credential exposure | Unconfirmed — masked values | None confirmed |
| 5 | Repository instruction/state conflicts | Confirmed | Yes — 3 conflicts |
| 6 | This plan document | Preparation only | N/A |

---

## 2. Confirmed issues vs unresolved questions

### Confirmed issues (ready for remediation proposals)

**C1 — IsaacLab provenance unverifiable.**

Commit 2a2b5b6367727fb7c1949e4d08d0c440a896bfb2 is absent locally (`git cat-file -t` returns fatal bad object). The commit is not a ref tip upstream (`git ls-remote` on https://github.com/isaac-sim/IsaacLab returns empty; not a branch, tag, or PR head). IsaacLab was imported as a gitlink then converted to 4,501 plain tracked files in commit 197cbd3; no submodule remains. This is a gap.

**C2 — Committed absolute host filesystem paths.**

Host paths are committed across .claude-flow/, .handoff/, simulation/results/, tests/, and multiple docs under docs/, K1/, documentation/, mechanical/, presentation/. Examples include C:\Users\himan\Downloads\robs, C:\Users\himan\.claude\projects\..., C:\Users\himan\k1-cad-validation-runner\..., C:/Users/himan/Downloads/robs-mission-003, and C:\Users\himan\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe.

**C3 — .claude-flow/ automation state tracked (policy violation).**

Eight committed JSON files exist: auto-memory-store.json, classic-loop.json, graph-state.json, intelligence-snapshot.json, pending-insights.jsonl, ranked-context.json, policy/state.json, sessions/current.json. Root AGENTS.md and IsaacLab/AGENTS.md state that generated plans, scratch files, and agent artifacts should not be committed. .litopencode/ is already gitignored; .claude-flow/ is not.

**C4 — Repository instruction/state conflicts (3).**

Root AGENTS.md domain-docs section references a missing root glossary file and missing docs/adr/. .claude-flow/policy/state.json references non-existent pre-ADR-324. .handoff/HANDOFF.md describes stale mission-003 branch/worktree state; current branch is main.

### Unresolved questions (require Coordinator decision before remediation)

**U1 — .env* template credential exposure (3 files masked).**

IsaacLab/docker/.env.base, .env.cloudxr-runtime, and docker/cluster/.env.cluster have values masked behind PII redaction markers in this environment, so placeholder vs real credential could not be confirmed. CLUSTER_LOGIN has no example hint and is most suspicious. A reviewer with unmasked access should confirm these contain only placeholder/example values.

**U2 — Tracking status of robs-mission-007/ and robs-agent2-mass/ subdirectories.**

Memory evidence suggests tracked as regular directories merged into main; not independently verified via git ls-files.

**U3 — Tracking status of presentation/black-mannequin/ files.**

Audit notes three untracked directories under presentation/. Confirm whether MCP_SETUP.md, blender/build_rig.py, and blender/build_clips.py are tracked or untracked before including or excluding them from path sanitization.

**U4 — .opencode/state/current_plan.md handling.**

Dirty/uncommitted; contains host paths. Decide whether to sanitize now, commit then sanitize, or leave as-is (not yet in commit history).

**U5 — IsaacLab imported test example paths.**

IsaacLab/source/isaaclab/test/utils/test_assets.py and isaaclab_rl/test/test_template_generator.py contain C:/Users/user/... example paths. These are imported upstream test fixtures, not real host paths. Decide whether to sanitize or leave.

**U6 — Root AGENTS.md domain-docs: Option A (update text to reflect reality) vs Option B (create missing root glossary + docs/adr/ incl. ADR-324).**

**U7 — .claude-flow/policy/state.json: replace pre-ADR-324 with N/A now, remove migratedFrom field, or leave moot after Step 3 untracking.**

**U8 — .handoff/HANDOFF.md: mark stale/archived, update to current main, or move to archive path.**

---

## 3. Proposed remediation per area (diffs for approval)

### Area 1 — IsaacLab upstream commit provenance

**Finding:** Provenance to 2a2b5b6... is unverifiable. Commit is not a ref tip upstream; local object absent.

**Proposed remediation:** No file changes. Document the gap and define a future verification step outside this read-only scope:

```
Future verification (requires fetch, outside this read-only scope):
  git fetch https://github.com/isaac-sim/IsaacLab 2a2b5b6367727fb7c1949e4d08d0c440a896bfb2
  git ls-tree -r --full-tree 2a2b5b6367727fb7c1949e4d08d0c440a896bfb2 > /tmp/upstream_tree.txt
  git ls-tree -r --full-tree HEAD -- IsaacLab/ > /tmp/imported_tree.txt
  diff /tmp/upstream_tree.txt /tmp/imported_tree.txt   # account for IsaacLab/ path prefix
```

**Risk:** If the upstream commit does not exist even as a dangling object, the import's provenance to that exact revision cannot be established; document as a known gap.

---

### Area 2 — Committed absolute host path sanitization

**Finding:** Host paths committed across .claude-flow/, .handoff/, simulation/results/, tests/, docs/, K1/, documentation/, mechanical/, presentation/.

**Proposed remediation:** Replace each host path with a placeholder. Exact before/after diffs below are read-only proposals; none executed.

**Replacement convention:**
- C:\Users\himan\Downloads\robs → <REPO_ROOT>
- C:\Users\himan\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe → <FREECAD_CMD>
- C:\Users\himan\.claude\projects\C--Users-himan-Downloads-robs\memory\... → <CLAUDE_MEMORY_DIR>/...
- C:\Users\himan\k1-cad-validation-runner\... → <EXTERNAL_RUNNER_DIR>/...
- C:/Users/himan/Downloads/robs-mission-XXX → <REPO_ROOT>-mission-XXX
- C:\Users\himan\Downloads\mannequin.glb → <EXTERNAL_ASSET_DIR>/mannequin.glb
- C:\Users\himan\Downloads\robs-agent2-mass → <REPO_ROOT>-agent2-mass
- C:\Users\himan\AppData\Local\Temp\opencode\... → <TEMP_DIR>/...

**Specific diffs:**

.claude-flow/sessions/current.json line 5:
- oldString: "cwd": "C:\\Users\\himan\\Downloads\\robs"
- newString: "cwd": "<REPO_ROOT>"

.claude-flow/data/auto-memory-store.json (lines 5, 10, 19, 24, 33, 38, 47, 57, 82):
- C:\\Users\\himan\\.claude\\projects\\C--Users-himan-Downloads-robs\\memory\\freecad-runtime-discovery.md → <CLAUDE_MEMORY_DIR>/freecad-runtime-discovery.md
- C:\\Users\\himan\\k1-cad-validation-runner\\k1_cad_validator.py → <EXTERNAL_RUNNER_DIR>/k1_cad_validator.py
- C:\\Users\\himan\\k1-cad-validation-runner\\run_k1_cad_validation.py → <EXTERNAL_RUNNER_DIR>/run_k1_cad_validation.py
- C:\\Users\\himan\\k1-cad-validation-runner/ → <EXTERNAL_RUNNER_DIR>/
- C:\\Users\\himan/Downloads/robs → <REPO_ROOT>
- C:\\Users\\himan\\.claude\\projects\\C--Users-himan-Downloads-robs\\memory → <CLAUDE_MEMORY_DIR>

.claude-flow/data/ranked-context.json (lines 7, 38, 68): same replacements as above.

.handoff/HANDOFF.md:
- Lines 16, 21, 78, 99: C:/Users/himan/Downloads/robs-mission-003 → <REPO_ROOT>-mission-003
- Line 163: C:\Users\himan\Downloads\robs-mission-003 → <REPO_ROOT>-mission-003
- Line 247: C:/Users/himan/Downloads/robs → <REPO_ROOT>
- Line 260: C:\Users\himan\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe → <FREECAD_CMD>

simulation/results/validation_summary.json line 2:
- oldString: "config": "C:\\Users\\himan\\Downloads\\robs\\requirements\\atlas01_config.json"
- newString: "config": "<REPO_ROOT>/requirements/atlas01_config.json"

simulation/results/foundational_checks.json lines 9, 11:
- oldString: C:\\Users\\himan\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\freecadcmd.exe
- newString: <FREECAD_CMD>

tests/test_mechanical_interference.py line 29:
- oldString: r"C:\Users\himan\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe"
- newString: r"<FREECAD_CMD>"

mechanical/drawings/INDEX.md line 3, and all docs/mechanical/*.md line 3:
- oldString: **Repository:** `C:\Users\himan\Downloads\robs\`
- newString: **Repository:** `<REPO_ROOT>\`

docs/mechanical/mass_budget.md line 4:
- oldString: **Branch:** `agent-2-mass-budget` (isolated worktree at `C:\Users\himan\Downloads\robs-agent2-mass\`)
- newString: **Branch:** `agent-2-mass-budget` (isolated worktree at `<REPO_ROOT>-agent2-mass\`)

docs/r7-task1-visual-acceptance-report.md line 26, docs/r7-task1-mannequin-viewer-implementation-report.md line 17:
- oldString: Source `C:\Users\himan\Downloads\mannequin.glb\`
- newString: Source `<EXTERNAL_ASSET_DIR>/mannequin.glb\`

docs/r7-task1-mannequin-viewer-implementation-report.md line 42:
- oldString: cd C:\Users\himan\Downloads\robs\presentation\mannequin
- newString: cd <REPO_ROOT>/presentation/mannequin

docs/mission_005_*.md files:
- C:/Users/himan/Downloads/robs-mission-005 → <REPO_ROOT>-mission-005

presentation/black-mannequin/MCP_SETUP.md (if tracked — see U3):
- C:\Users\himan\AppData\Local\Programs\FreeCAD 26.3\bin\freecadcmd.exe --version → <FREECAD_CMD> --version
- C:\Users\himan\AppData\Roaming\Blender Foundation\Blender\5.3\scripts\addons → <BLENDER_ADDONS_DIR>
- C:\Users\himan\tools\freecad-mcp → <EXTERNAL_TOOLS_DIR>/freecad-mcp
- C:\Users\himan\AppData\Roaming\FreeCAD\v26-3\Mod → <FREECAD_USER_DIR>/Mod
- C:\Users\himan\AppData\Roaming\FreeCAD\v26-3\Mod\FreeCADMCP → <FREECAD_USER_DIR>/Mod/FreeCADMCP
- C:\Users\himan\AppData\Roaming\FreeCAD\v26-3\freecad_mcp_settings.json → <FREECAD_USER_DIR>/freecad_mcp_settings.json
- C:\Users\himan\.config\opencode\opencode.json.bak → <OPENCODE_CONFIG_DIR>/opencode.json.bak
- C:/Users/himan/.config/opencode/opencode.json → <OPENCODE_CONFIG_DIR>/opencode.json

presentation/black-mannequin/blender/build_rig.py line 301:
- oldString: filepath="C:/Users/himan/Downloads/robs/presentation/black-mannequin/blender/mannequin_rigged.blend"
- newString: filepath="<REPO_ROOT>/presentation/black-mannequin/blender/mannequin_rigged.blend"

presentation/black-mannequin/blender/build_clips.py lines 283, 286:
- filepath="C:/Users/himan/Downloads/robs/presentation/black-mannequin/exports/mannequin_animated.glb" → <REPO_ROOT>/presentation/black-mannequin/exports/mannequin_animated.glb
- filepath="C:/Users/himan/Downloads/robs/presentation/black-mannequin/blender/mannequin_animated.blend" → <REPO_ROOT>/presentation/black-mannequin/blender/mannequin_animated.blend

**Excluded from sanitization (audit preserved unchanged):**
- docs/K1/main_branch_security_provenance_audit.md — this audit report must remain unchanged per controls.
- IsaacLab imported test example paths (C:/Users/user/..., C:\Users\me\.venv\...) — see U5.

---

### Area 3 — .claude-flow/ automation state untracking

**Finding:** Eight committed JSON files violate repo convention against committing agent artifacts.

**Proposed remediation:**

1. git rm --cached on 8 files (index only; working tree untouched):
   - .claude-flow/data/auto-memory-store.json
   - .claude-flow/data/classic-loop.json
   - .claude-flow/data/graph-state.json
   - .claude-flow/data/intelligence-snapshot.json
   - .claude-flow/data/pending-insights.jsonl
   - .claude-flow/data/ranked-context.json
   - .claude-flow/policy/state.json
   - .claude-flow/sessions/current.json

2. Root .gitignore diff. Current "Local tooling state" section (verbatim):
```
# Local tooling state
.litopencode/
```
Proposed newString:
```
# Local tooling state
.claude-flow/
.litopencode/
```

**Impact:** Files remain in Git history (no rewrite); working-tree files stay on disk; after change they appear as untracked/ignored.

---

### Area 4 — Tracked .env* template credential exposure

**Finding:** Six of seven candidate .env* files exist. Three teleop files are clean config flags. Three docker files have masked values (UNCLEAR classification). No credential values exposed in this report.

**Proposed remediation:** No file changes yet. Awaiting U1 resolution (reviewer confirmation of masked values). If confirmed placeholder-only, no action needed. If real credentials found, rotate and sanitize outside this read-only scope.

**Files inspected:**
- IsaacLab/docker/.env.base — UNCLEAR (3 masked values: UBUNTU_BASE_IMAGE, DOCKER_ISAACLAB_PATH, DOCKER_USER_HOME)
- IsaacLab/docker/.env.cloudxr-runtime — UNCLEAR (2 masked values; ACCEPT_EULA=Y is template)
- IsaacLab/docker/cluster/.env.cluster — UNCLEAR (6 masked values incl. CLUSTER_LOGIN with no example hint; REMOVE_CODE_COPY_AFTER_JOB=false is template)
- IsaacLab/source/isaaclab_teleop/isaaclab_teleop/avp-cloudxr.env — clean (config flags only)
- IsaacLab/source/isaaclab_teleop/isaaclab_teleop/cloudxr-standalone.env — clean (config flags only)
- IsaacLab/source/isaaclab_teleop/isaaclab_teleop/cloudxrjs-cloudxr.env — clean (config flags only)
- tools/template/templates/external/docker/.env.base — does not exist

---

### Area 5 — Repository instruction/state conflicts

**5a — Root AGENTS.md domain-docs references missing files.**

Current (lines 13–15):
```
### Domain docs

Single-context layout: root GLOSSARY.md + docs/adr/. See docs/agents/domain.md.
```

Option A (recommended — update to reflect reality):
```
### Domain docs

Single-context layout: domain documentation lives in docs/agents/domain.md; no root glossary file and no docs/adr/ directory exist in this repository.
```

Option B — create missing files to match documented layout (requires creating root glossary + docs/adr/ incl. ADR-324; out of scope for this diff).

**5b — .claude-flow/policy/state.json pre-ADR-324 reference.**

Current (line 4):
```
  "migratedFrom": "pre-ADR-324; capabilities=none-detected",
```

Option A: "migratedFrom": "N/A; capabilities=none-detected",  
Option B: remove migratedFrom field entirely.

**Moot note:** If Area 3 (.claude-flow/ untracking) proceeds, correcting this file is moot — it would no longer be tracked.

**5c — .handoff/HANDOFF.md stale mission-003 state.**

Current (lines 1–8):
```
# HANDOFF: Mission 003 Task 1 baseline harness and Mission 002 preservation

Auto-handoff marker: ses_d4d349d97ffdYjDwMpM5TgaTzO 2026-12-27T05:09:52.360Z

**Written**: 2026-12-27
**Status**: at-checkpoint
**Branch**: mission-003
```

Surgical option (mark stale/archived, do not delete):
```
# HANDOFF: Mission 003 Task 1 baseline harness and Mission 002 preservation — STALE / ARCHIVED

Auto-handoff marker: ses_d4d349d97ffdYjDwMpM5TgaTzO 2026-12-27T05:09:52.360Z

**Written**: 2026-12-27
**Status**: superseded — describes branch mission-003 in worktree C:/Users/himan/Downloads/robs-mission-003; current branch is main
**Branch**: mission-003 (stale; not current main)
```

**5d — IsaacLab/AGENTS.md "do not commit to main" note.**
Minor/note only; imported upstream doc; no diff proposed unless Coordinator wants reconciliation.

---

## 4. Risks and controls

| Risk | Mitigation |
|------|------------|
| Sanitizing paths breaks references that tests or scripts depend on | Review each diff; prefer placeholders that preserve structure; run python -m pytest -q after any execution |
| Removing .claude-flow/ from tracking leaves stale history | History is preserved (no rewrite); document that past commits still contain the files |
| .env* masked values turn out to be real credentials | U1 blocks action; rotation required if confirmed (outside read-only scope) |
| Editing HANDOFF.md loses historical context | Surgical option only marks as stale; does not delete or rewrite |
| docs/K1/main_branch_security_provenance_audit.md accidentally modified | Explicitly excluded from all edits; preserved unchanged |

---

## 5. Decision items awaiting Coordinator approval

1. Area 2: Approve the sanitization diffs above (all files, or subset)?
2. Area 3: Approve git rm --cached plus .gitignore addition for .claude-flow/?
3. Area 5a: Option A (update AGENTS.md text) or Option B (create missing files)?
4. Area 5b: Option A (N/A), Option B (remove field), or moot after Area 3?
5. Area 5c: Mark stale/archived, update to current main, or move to archive?
6. U2/U3/U4: Confirm tracking status of robs-mission-007/, robs-agent2-mass/, presentation/; decide .opencode/state/current_plan.md handling.
7. U1: Reviewer to confirm masked .env* values are placeholder-only.

---

## 6. Deferred / out of scope for this preparation

- Execution of any sanitization diff, untracking, or edit (awaits approval).
- Git history rewrite or commit/push.
- Upstream IsaacLab commit fetch (prohibited by read-only constraint; network available but fetch not permitted).
- Full SHA-256 re-verification of all 89 LFS objects (sampled only; git lfs verify can complete if required).
- Creation of missing ADR files or root glossary (Option B for Area 5a — requires new file creation).
- Rotation of any real credentials found in .env* files (requires U1 confirmation first).

---

## 7. Next step

Upon Coordinator approval of specific areas and options, the approved diffs will be executed as a separate execution milestone, not part of this preparation. The audit report docs/K1/main_branch_security_provenance_audit.md remains unchanged throughout.
