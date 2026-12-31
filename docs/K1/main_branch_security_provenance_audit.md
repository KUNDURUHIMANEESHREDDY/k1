# Main-branch security & provenance audit — IsaacLab import

Repository: KUNDURUHIMANEESHREDDY/k1 (ATLAS-01), release v0.1-alpha. Branch audited: main, working tree at C:\Users\himan\Downloads\robs. Role: Agent 3 — Security Auditor. Nature of work: read-only investigation only; no files deleted, no upstream source rewritten, no Git history changed. Deliverable: docs/K1/main_branch_security_provenance_audit.md.

## Scope and method

Inspected on branch main: the entire IsaacLab/ imported source tree; the original gitlink commit 2a2b5b6367727fb7c1949e4d08d0c440a896bfb2; license files and third-party component notices; .claude-flow/ committed state; .handoff/HANDOFF.md; agent plans and repository instructions.

Read-only searches performed: git log, git show, git cat-file, git ls-tree, git ls-files --stage, git lfs ls-files/status, LFS working-tree content sampling, LFS hash verification, a tracked-file scan for host paths and credential patterns, and license-header sampling.

Working-tree state at audit time: clean except .opencode/state/current_plan.md modified-but-uncommitted, and three untracked directories under presentation/.

## IsaacLab revision match

The imported IsaacLab files cannot be verified as matching the intended upstream revision 2a2b5b6367727fb7c1949e4d08d0c440a896bfb2 from local evidence. git cat-file -t on that SHA returns fatal: could not get object info, and git show returns bad object, so the commit is not present in this clone and no byte-for-byte comparison is possible locally.

Commit 197cbd31082843608da8c246351c1c4b82cef5ae, "convert IsaacLab gitlink to plain tracked files," shows IsaacLab changed from mode 160000 (a gitlink, shown as -1 line) to 4,501 plain tracked files. IsaacLab was therefore imported as a gitlink pinned to an upstream commit, then converted to a plain tracked directory. git ls-files --stage shows no mode-160000 entries anywhere in the tree, and neither .gitmodules nor .git/config contains an IsaacLab submodule entry, so IsaacLab is now a regular directory rather than a submodule.

The import is present as a 4,501-file plain tree, but the revision it was intended to represent is unavailable locally, so provenance to exactly 2a2b5b6... is a gap. Obtaining the upstream IsaacLab objects for that commit from the upstream remote and comparing git ls-tree output against the imported tree would close it.

## Licensing notices

Licensing notices are preserved for the IsaacLab import. IsaacLab/LICENSE is BSD-3-Clause, Copyright (c) 2022-2026 The Isaac Lab Project Developers, with SPDX-License-Identifier: BSD-3-Clause. IsaacLab/LICENSE-mimic is Apache License 2.0. IsaacLab/.github/LICENSE_HEADER.txt and LICENSE_HEADER_MIMIC.txt are matching BSD-3-Clause and Apache-2.0 source header templates. Sampled IsaacLab source files (for example source/isaaclab/actuators/newton/adapter.py, kernels.py, physx_runtime.py) carry the BSD-3-Clause SPDX header matching LICENSE.

IsaacLab/.github/workflows/license-check.yaml runs a CI Python dependency license check on pull requests using pip-licenses, and license-exceptions.json records the reviewed dependency license exceptions policy. tools/check_licenses.py is the local license-checking tool. docs/licenses/assets/ holds third-party robot and asset component notices (unitree BSD 3-Clause, plus allegro-hand, anymal, franka, kinova, kuka, robotiq, shadow-hand, unitree-isaac-sim, universal-robots, utah-teapot, valkyrie, and NIST/custom factory-acknowledgments terms). docs/licenses/dependencies/ holds third-party Python dependency license texts such as absl-py Apache 2.0.

No gap in license preservation was found for the import itself. The root of the main repository has no LICENSE file; licensing is scoped to the IsaacLab/ subtree, consistent with IsaacLab being an imported upstream project.

## Git LFS pointers and assets

Git LFS pointers are tracked and the assets are present locally. Git LFS 3.8.1 is installed. IsaacLab/.gitattributes declares LFS filters for .usd, .usda, .psd, .hdr, .dae, .mtl, .obj, .gif, .mp4, .webp, .pt, .jit, .hdf5, and golden-image PNGs under source/_isaaclab_testing/test/rendering/golden_images/**. git lfs ls-files lists 89 LFS-tracked objects.

Working-tree sampling of LFS-tracked files shows real binary content, not pointer stubs: PNG magic bytes and WEBP magic bytes were observed, and no version https://git-lfs.github.com/ pointer text appeared in place of content. Hash verification confirms integrity: IsaacLab/docs/source/_static/actuators/delay-clip.webp has SHA-256 1027f7a08dc392cda3106fc190820388e7c26a39bd3defb106f9ead39d2ebc7a, matching the LFS OID prefix 1027f7a08d reported by git lfs ls-files. git lfs status reports no missing, uncommitted, or to-be-pushed LFS objects. Full SHA-256 re-verification of all 89 objects was not performed; git lfs verify or git lfs pull --dry-run can complete that check if required.

## Committed paths, credentials, and private information

Host absolute filesystem paths are committed; no API-key or private-key patterns were found in tracked text.

The committed .claude-flow automation-state JSON files contain host absolute paths. auto-memory-store.json stores content and metadata.sourceFile entries such as C:\Users\himan\.claude\projects\C--Users-himan-Downloads-robs\memory\freecad-runtime-discovery.md and C:\Users\himan\k1-cad-validation-runner\k1_cad_validator.py and C:\Users\himan\k1-cad-validation-runner\run_k1_cad_validation.py. graph-state.json, intelligence-snapshot.json, and ranked-context.json reproduce the same host paths and insight text. sessions/current.json contains cwd: C:\Users\himan\Downloads\robs, platform: win32, and a session ID. classic-loop.json contains session UUIDs and timestamps.

.handoff/HANDOFF.md also embeds a host absolute local path: C:/Users/himan/Downloads/robs-mission-003, the Mission 003 worktree location, plus an auto-handoff marker with a session ID and timestamp, subagent session IDs, branch mission-003, and commit bafacb9.

Tracked .env template files exist under IsaacLab/docker/ (.env.base, .env.cloudxr-runtime, docker/cluster/.env.cluster) and IsaacLab/source/isaaclab_teleop/ (avp-cloudxr.env, cloudxr-standalone.env, cloudxrjs-cloudxr.env) plus tools/template/templates/external/docker/.env.base. Their values are masked in this environment, so whether they hold production credentials could not be confirmed or denied from the available output; a reviewer should confirm they contain only placeholder or example values.

A tracked-file scan for C:\Users, C:/Users, sk-, AKIA, private-key blocks, api_key, secret_key, and password returned no confirmed credential or path matches in tracked text; earlier binary-JPG hits were false positives, and flask-license.txt and teleop-task-goals.fixed.rst had no matching lines.

## Automation state in the repository

Automation state files do not belong in the repository under the repo's own convention, yet .claude-flow/ is tracked. The directory holds eight committed JSON files: auto-memory-store.json, classic-loop.json, graph-state.json, intelligence-snapshot.json, pending-insights.jsonl, ranked-context.json, policy/state.json, and sessions/current.json. These were introduced into history through merge commits including 6631940, 52ec3b1, and 9a495a9.

Both root AGENTS.md and IsaacLab/AGENTS.md state: "Preserve unrelated workspace changes and do not commit generated plans, scratch files, or agent artifacts." .claude-flow/ is Claude Flow automation state (memory store, graph state, session state, intelligence snapshot, ranked context, policy state), which is exactly agent artifacts. policy/state.json reports mode: legacy and migratedFrom: pre-ADR-324; capabilities=none-detected.

By contrast, .litopencode/ is correctly excluded through root .gitignore, showing the project already distinguishes local tooling state from committed source. This indicates .claude-flow/ should likewise be removed from tracking and gitignored. No deletion was performed as part of this read-only audit.

## Conflicts between repository instructions and actual state

Repository instructions conflict with actual project state in several places.

Root AGENTS.md domain docs section says: "Single-context layout: root GLOSSARY.md + docs/adr/. See docs/agents/domain.md." Neither GLOSSARY.md at root nor docs/adr/ exists, so the documented domain-doc layout does not match the repository.

.claude-flow/policy/state.json references migratedFrom: pre-ADR-324, but ADR-324 does not exist because docs/adr/ is absent.

.handoff/HANDOFF.md describes work on branch mission-003 in worktree C:/Users/himan/Downloads/robs-mission-003 with Task 1 subagent result pending under session ses_d4a186d81ffew6WPgSWlwUTdVJ. The current branch is main, so the handoff describes a different session, branch, and worktree that are not the present state: a staleness conflict rather than an active instruction.

.opencode/state/current_plan.md is modified-but-uncommitted even though it is the file the Coordinator uses as the active plan, leaving the plan itself in an uncommitted state.

IsaacLab/AGENTS.md instructs "Work on a feature branch; do not commit directly to main," yet visible history includes direct commits and pushes to main (for example 6631940 Push all K1-M9 Agent 3 work... to main). Because IsaacLab/AGENTS.md is an imported upstream document, this is a minor note rather than a confirmed conflict for the importing repo.

## Summary

IsaacLab revision match: cannot be verified locally because commit 2a2b5b6... is absent from the clone; IsaacLab is a 4,501-file plain tree converted from a gitlink in 197cbd3, with no submodule remaining. Licensing: preserved, with LICENSE files, SPDX headers, header templates, CI license checks, an exceptions policy, and third-party asset and dependency notices. LFS: intact, 89 tracked objects, real content present, hash verified on a sample. Committed private information: host absolute paths are present in committed .claude-flow/ and .handoff/HANDOFF.md; no API-key or private-key patterns detected in tracked text; .env templates unconfirmed because values are masked. Automation state: .claude-flow/ is tracked despite the AGENTS.md rule against committing agent artifacts. Instructions vs. state: root AGENTS.md references missing domain-doc files, policy/state.json references missing ADR-324, HANDOFF.md holds stale mission-003 state, and current_plan.md is dirty and uncommitted.

## Recommendations

No changes were made during this read-only audit. Recommended follow-ups: fetch the upstream IsaacLab objects for 2a2b5b6... and compare git ls-tree against the imported tree; review and sanitize or remove the committed host absolute paths in .claude-flow/ and .handoff/HANDOFF.md; add .claude-flow/ to root .gitignore and git rm --cached its tracked files; have a reviewer confirm tracked .env* templates hold no production credentials; reconcile root AGENTS.md domain-doc references with actual files, correct the pre-ADR-324 reference, and retire the stale mission-003 HANDOFF.md state; and decide whether to commit the dirty .opencode/state/current_plan.md as part of the plan record.
