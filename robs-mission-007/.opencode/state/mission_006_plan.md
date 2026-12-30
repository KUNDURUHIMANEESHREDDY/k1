# Mission 006 - Mission 003 + Mission 004 Integration Validation

Branch: `mission-006`, created from `main` @ `dbd58d7` (no push, no merge without approval).
Worktree: `C:/Users/himan/Downloads/robs-mission-006` (isolated from mission-003 and mission-004 worktrees).
Repo: `C:/Users/himan/Downloads/robs` = `KUNDURUHIMANEESHREDDY/k1` (private).
Mission 003 source: branch `mission-003` at `dbd58d7` (already on `main`).
Mission 004 source: branch `mission-004` at `47e3fbc` (branched from `bafacb9` — diverged from `main`).
Status: Phase 1 (inspection + compatibility plan) in progress. No merge committed yet.

---

## Investigation Report

### Conventions in scope (binding for Mission 006)
- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."
- "A simulation is not physical validation."
- "Work on a separate branch; no push or merge without approval."
- "Do not change canonical configuration, generated models, or acceptance thresholds without explicit approval."
- "Do not conceal or downgrade F5/F6 failures."
- Preserve Mission 003 fixed-foot recovery controller and Mission 004 robustness testing framework.

### Existing objects this change extends (read-only references, never edited on original branches)
- `requirements/atlas01_config.json` — canonical config, unchanged on both mission branches (verified: no diff bafacb9..47e3fbc).
- `simulation/mujoco/atlas01.xml` — generated 25-DoF MJCF, unchanged on both mission branches.
- `control/standing.py` — Mission 002 standing controller (`StandingController`, `run_standing`, `run_repeated`, `evaluate_criteria`, `STANDING_CRITERIA`), unchanged on both mission branches.
- `control/balance.py` — Mission 003 fixed-foot recovery controller (on `main` at `dbd58d7`).
- `scripts/run_mission003_*.py` — Mission 003 validation runners (on `main` at `dbd58d7`).
- `tests/test_balance*.py` — Mission 003 tests (on `main` at `dbd58d7`).
- `experiments/runner/` — Mission 004 experiment runner (on `mission-004` at `47e3fbc`).
- `simulation/actuators/`, `simulation/sensors/`, `simulation/environments/` — Mission 004 variation models (on `mission-004` at `47e3fbc`).
- `scripts/validate_scenarios.py`, `scripts/run_mission004_experiments.py` — Mission 004 scripts (on `mission-004` at `47e3fbc`).
- `requirements/scenarios/` — Mission 004 scenario JSONs (on `mission-004` at `47e3fbc`).

### Genuinely new surface (Mission 006 creates)
- Branch `mission-006` from `main` @ `dbd58d7` ✅ (created)
- Worktree `C:/Users/himan/Downloads/robs-mission-006` ✅ (created)
- Merge commit (merging `mission-004` into `mission-006`) — TBD
- Conflict resolutions — TBD (only if conflicts exist)
- Integration test results — TBD

### Stored vs derived vs projected
- Stored: branch `mission-006`, worktree, merge commit (if any), conflict resolutions (if any).
- Derived: test results from running Mission 003 + Mission 004 suites together.
- Evidence: before/after comparison tables from Mission 003 and Mission 004 original evidence vs integrated results.

### Producers and consumers (each new symbol gets both in the same task)
- Compatibility plan: producer = Software Engineer (Task 1), consumer = Coordinator (for merge decision) and Software Engineer (Task 2 merge).
- Merge commit: producer = Software Engineer (Task 2), consumer = validation tasks (Tasks 3-7).
- Test results: producer = validation tasks, consumer = comparison task (Task 6).
- Review findings: producer = reviewers (Task 8), consumer = final report (Task 9).
- Final report: producer = Coordinator (Task 9), consumer = user approval gate.

### Open questions for the user
1. Worktree path `C:/Users/himan/Downloads/robs-mission-006` — confirmed ✅.
2. Any specific conflict-resolution preferences before the merge is attempted?

### Conventions that apply (most likely to be violated)
- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files ... are never hand-edited" — Bites: merge conflict resolution might be tempted to hand-edit generated MJCF/URDF/CAD spec; must not.
- "A simulation is not physical validation" — Bites: integration results must be labelled simulation-only.
- "Do not change canonical configuration, generated models, or acceptance thresholds without explicit approval" — Bites: conflict resolution might modify config or thresholds; must not.
- "Do not conceal or downgrade F5/F6 failures" — Bites: comparison report must preserve F5/F6 25% pass rates.

### Failure modes to avoid
- Hand-editing generated MJCF/URDF/CAD spec during conflict resolution (config-sha drift fails `tests/test_models.py`).
- Modifying `atlas01_config.json` during merge (violates DD-01).
- Weakening acceptance thresholds to make F5/F6 pass (violates user instruction).
- Concealing F5/F6 failures in comparison report.
- Modifying original `mission-003` or `mission-004` branches.
- Fast-forward assumption — `mission-004` is NOT an ancestor of `main`; merge required, not FF.

### Out of scope
- Pushing or merging into `main` without explicit user approval.
- Modifying original `mission-003` or `mission-004` branches.
- Changing `atlas01_config.json`, generated MJCF/URDF/CAD spec, or acceptance thresholds.
- Rebasing Mission 004 branch directly onto main (preserve original history).
- Production integration beyond evidence gathering.

---

## Task list

### Phase 1 — Inspection & Compatibility Plan

1. **Inspect both commit histories.** Audit files touched by Mission 003 (on `main`/`mission-003`) and Mission 004 (on `mission-004`). Identify overlap, potential conflicts, and integration compatibility. Produce conflict/compatibility plan.
   - Files to read: `git log --stat` on both branches, `git diff bafacb9..dbd58d7` (Mission 003 changes), `git diff bafacb9..47e3fbc` (Mission 004 changes).
   - Files to create: `documentation/mission_006_compatibility.md` (compatibility plan).
   - Producer/consumer: compatibility doc → merge task (Task 2).

### [GATE: Review compatibility plan before proceeding to merge]

### Phase 2 — Integration (Reviewed Merge)

2. **Merge Mission 004 into Mission 006 branch.** Merge `mission-004` at `47e3fbc` into `mission-006` at `dbd58d7`. Resolve conflicts conservatively; document every resolution. Do not modify original branches.
   - Files changed: merge commit on `mission-006` (plus conflict resolution edits if any).
   - Producer/consumer: merge → validation tasks (Tasks 3-7).

### Phase 3 — Validation

3. **Run complete test suite + model/config drift validation.** `python -m pytest -q`, `python scripts/validate_config.py`, `python scripts/generate_models.py --check`, `python scripts/run_foundational_checks.py`. Record exact output and test count.
   - Files changed: none (verification only); evidence in `simulation/results/`.
   - Producer/consumer: test results → comparison task (Task 6).

4. **Re-run Mission 003 standing and disturbance-recovery validation.** `python scripts/run_mission003_standing.py` (or equivalent). Compare with original Mission 003 evidence.
   - Files changed: none (verification only).
   - Producer/consumer: Mission 003 results → comparison task (Task 6).

5. **Re-run Mission 004 F1–F6 using integrated controller.** `python scripts/run_mission004_experiments.py`. Compare with original Mission 004 evidence. Preserve F5/F6 failures.
   - Files changed: none (verification only); evidence regenerated in mission-006 worktree.
   - Producer/consumer: Mission 004 results → comparison task (Task 6).

### Phase 4 — Comparison & Analysis

6. **Compare integrated results with original evidence.** Mission 003 before/after, F1–F6 before/after (including per-delay failures). Config hash and protected-file checks. Document any regressions without weakening thresholds.
   - Files to create: `documentation/mission_006_comparison.md` (comparison report).
   - Producer/consumer: comparison report → review task (Task 8).

### Phase 5 — Independent Reviews

7. **Code Reviewer + Security Auditor review.** Review all Mission 006 changes (merge, conflict resolutions, new docs) against conventions and design intent.
   - Files changed: none (review only).
   - Producer/consumer: review findings → final report (Task 8).

### Phase 6 — Final Report

8. **Produce final integration readiness report.** Exact branch, base commit, merge commit, worktree. Conflict list and resolution rationale. Test output and count. Mission 003 before/after. F1–F6 before/after. Config hash checks. Reviewer findings. Unresolved risks. Changed-file list. Final Git status.
   - Files to create: `documentation/mission_006_report.md` (final report).
   - Producer/consumer: final report → user approval gate.

---

## Decision requested

Branch `mission-006` and worktree `robs-mission-006` created from `main` @ `dbd58d7`. I will now delegate Task 1 (inspection + compatibility plan) to the Software Engineer. No merge has been attempted yet. No commits, push, or merge into `main`.