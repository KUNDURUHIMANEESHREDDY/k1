# Mission 006 Compatibility Plan — Merging Mission 004 into Mission 006

**Branch:** `mission-006` at `dbd58d7` (same commit as `main`)
**Branch point:** `bafacb9` — common ancestor of Mission 003 (`main` at `dbd58d7`) and Mission 004 (`mission-004` at `47e3fbc`)
**Purpose:** Read-only inspection and conflict/compatibility plan. No files were modified during this task. The merge itself (Task 2) is out of scope.

## Conventions that apply

Quoted verbatim from `.opencode/state/mission_003_plan.md`, `mission_002_plan.md`, and `README.md`:

- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."
- "A simulation is not physical validation."
- "Work on a separate branch; no push or merge without approval."
- "Do not change canonical configuration, generated models, or acceptance thresholds without explicit approval."
- "Do not conceal or downgrade F5/F6 failures."

## Branch point

`bafacb9` — common ancestor of both missions. Both Mission 003 and Mission 004 branch from this commit.

## Mission 003 commits

From `git log --oneline bafacb9..dbd58d7`:

| Commit | Subject |
|--------|---------|
| `dbd58d7` | feat(balance): add fixed-foot disturbance recovery validation |

Mission 003 is a single commit on `main` at `dbd58d7`.

## Mission 004 commits

From `git log --oneline bafacb9..47e3fbc`:

| Commit | Subject |
|--------|---------|
| `47e3fbc` | Mission 004 robustness-testing framework - design and implementation complete |

Mission 004 is a single commit on `mission-004` at `47e3fbc`.

## Files changed by Mission 003

From `git diff --stat bafacb9..dbd58d7` (15 files, 30752 insertions, 2 deletions):

| File | Lines changed | Summary |
|------|---------------|---------|
| `.opencode/state/mission_003_plan.md` | 279 (+) | Mission 003 plan: design gates, frozen thresholds, acceptance criteria |
| `README.md` | 1 (+), 1 (-) | Test count updated 65 -> 110 |
| `control/balance.py` | 1514 (+) | Mission 003 fixed-foot recovery controller: RecoveryController, disturbance injector, scoring, Gate A/B/C evaluation |
| `docs/validation/mission_003_report.md` | 196 (+) | Mission 003 validation report |
| `requirements/RISK_REGISTER.md` | 3 (+), 3 (-) | Risks R-16 modified, R-17..R-20 added (balance/recovery risks) |
| `scripts/run_mission003_baseline.py` | 842 (+) | Mission 003 baseline runner (Mission 002 PD controller over disturbance matrix) |
| `scripts/run_mission003_validation.py` | 861 (+) | Mission 003 validation runner (RecoveryController over disturbance matrix) |
| `simulation/results/mission_003_baseline.json` | 12452 (+) | Baseline trial results (JSON) |
| `simulation/results/mission_003_baseline.md` | 204 (+) | Baseline trial results (markdown) |
| `simulation/results/mission_003_baseline_trials.csv` | 181 (+) | Baseline trial results (CSV) |
| `simulation/results/mission_003_validation.json` | 12515 (+) | Validation trial results (JSON) |
| `simulation/results/mission_003_validation.md` | 183 (+) | Validation trial results (markdown) |
| `simulation/results/mission_003_validation_trials.csv` | 181 (+) | Validation trial results (CSV) |
| `tests/test_balance.py` | 942 (+) | Tests for Mission 003 balance harness |
| `tests/test_balance_recovery.py` | 396 (+) | Tests for Mission 003 recovery controller |

## Files changed by Mission 004

From `git diff --stat bafacb9..47e3fbc` (53 files, 26906 insertions, 1 deletion):

| File | Lines changed | Summary |
|------|---------------|---------|
| `documentation/mission_004_audit.md` | 106 (+) | Mission 004 audit |
| `documentation/mission_004_design.md` | 265 (+) | Mission 004 design |
| `documentation/mission_004_validation.md` | 393 (+) | Mission 004 validation |
| `documentation/simulation_assumptions.md` | 84 (+) | Simulation assumptions documentation |
| `experiments/runner/__init__.py` | 19 (+) | Runner package init |
| `experiments/runner/controller_bridge.py` | 231 (+) | Controller/sensor/delay/actuator/environment variation bridge hooks |
| `experiments/runner/evidence.py` | 424 (+) | Evidence collection for runner |
| `experiments/runner/runner.py` | 1243 (+) | Mission 004 experiment runner |
| `requirements/scenarios/actuator_variation.json` | 312 (+) | Actuator variation scenario spec |
| `requirements/scenarios/combined_uncertainty.json` | 355 (+) | Combined uncertainty scenario spec |
| `requirements/scenarios/delay_variation.json` | 213 (+) | Delay variation scenario spec |
| `requirements/scenarios/nominal.json` | 182 (+) | Nominal scenario spec |
| `requirements/scenarios/schema.json` | 668 (+) | Scenario schema |
| `requirements/scenarios/sensor_variation.json` | 212 (+) | Sensor variation scenario spec |
| `requirements/scenarios/terrain_variation.json` | 212 (+) | Terrain variation scenario spec |
| `scripts/atlas_core.py` | 11 (+/-) | Added `_CONFIG_CACHE` and caching to `load_config` (additive, backward compatible) |
| `scripts/run_mission004_experiments.py` | 253 (+) | Mission 004 experiment entry point |
| `scripts/validate_scenarios.py` | 509 (+) | Scenario validation |
| `simulation/actuators/__init__.py` | 31 (+) | Actuators package init |
| `simulation/actuators/actuator_models.py` | 447 (+) | Actuator models |
| `simulation/environments/__init__.py` | 41 (+) | Environments package init |
| `simulation/environments/environment_models.py` | 325 (+) | Environment models |
| `simulation/results/mission_004/mission_004_actuator_variation.json` | 3349 (+) | Actuator variation results |
| `simulation/results/mission_004/mission_004_actuator_variation.md` | 73 (+) | Actuator variation report |
| `simulation/results/mission_004/mission_004_actuator_variation.png` | binary | Actuator variation chart |
| `simulation/results/mission_004/mission_004_actuator_variation_log.csv` | 1 (+) | Actuator variation log |
| `simulation/results/mission_004/mission_004_combined_uncertainty.json` | 3845 (+) | Combined uncertainty results |
| `simulation/results/mission_004/mission_004_combined_uncertainty.md` | 231 (+) | Combined uncertainty report |
| `simulation/results/mission_004/mission_004_combined_uncertainty.png` | binary | Combined uncertainty chart |
| `simulation/results/mission_004/mission_004_combined_uncertainty_log.csv` | 1 (+) | Combined uncertainty log |
| `simulation/results/mission_004/mission_004_delay_variation.json` | 3905 (+) | Delay variation results |
| `simulation/results/mission_004/mission_004_delay_variation.md` | 251 (+) | Delay variation report |
| `simulation/results/mission_004/mission_004_delay_variation.png` | binary | Delay variation chart |
| `simulation/results/mission_004/mission_004_delay_variation_log.csv` | 1 (+) | Delay variation log |
| `simulation/results/mission_004/mission_004_nominal.json` | 80 (+) | Nominal results |
| `simulation/results/mission_004/mission_004_nominal.md` | 35 (+) | Nominal report |
| `simulation/results/mission_004/mission_004_nominal.png` | binary | Nominal chart |
| `simulation/results/mission_004/mission_004_nominal_log.csv` | 1 (+) | Nominal log |
| `simulation/results/mission_004/mission_004_sensor_variation.json` | 3349 (+) | Sensor variation results |
| `simulation/results/mission_004/mission_004_sensor_variation.md` | 73 (+) | Sensor variation report |
| `simulation/results/mission_004/mission_004_sensor_variation.png` | binary | Sensor variation chart |
| `simulation/results/mission_004/mission_004_sensor_variation_log.csv` | 1 (+) | Sensor variation log |
| `simulation/results/mission_004/mission_004_summary.md` | 16 (+) | Mission 004 summary |
| `simulation/results/mission_004/mission_004_terrain_variation.json` | 3349 (+) | Terrain variation results |
| `simulation/results/mission_004/mission_004_terrain_variation.md` | 73 (+) | Terrain variation report |
| `simulation/results/mission_004/mission_004_terrain_variation.png` | binary | Terrain variation chart |
| `simulation/results/mission_004/mission_004_terrain_variation_log.csv` | 1 (+) | Terrain variation log |
| `simulation/sensors/__init__.py` | 40 (+) | Sensors package init |
| `simulation/sensors/sensor_models.py` | 434 (+) | Sensor models |
| `tests/test_actuator_models.py` | 345 (+) | Actuator model tests |
| `tests/test_environment_models.py` | 328 (+) | Environment model tests |
| `tests/test_mission004_experiments.py` | 301 (+) | Mission 004 experiment tests |
| `tests/test_sensor_models.py` | 288 (+) | Sensor model tests |

## Detailed Mission 003 changes per file

`git diff bafacb9..dbd58d7 -- scripts/atlas_core.py` — **no output**: Mission 003 did not touch `scripts/atlas_core.py`.

`git diff bafacb9..dbd58d7 -- README.md` — changed the pytest test count from 65 to 110 (one line).

`git diff bafacb9..dbd58d7 -- requirements/RISK_REGISTER.md` — added risks R-17 through R-20 and updated R-16 to reference Mission 003 balance/recovery testing as the next step.

All other Mission 003 files are new additions (control/balance.py, run scripts, tests, results, plan, report) with no pre-existing content at `bafacb9`.

## Detailed Mission 004 changes per file

`git diff bafacb9..47e3fbc -- scripts/atlas_core.py` — added a module-level `_CONFIG_CACHE = {}` dict and a cache lookup/store around `json.load(fh)` in `load_config(path)`. The function still returns the same parsed config object; caching is transparent to callers that do not mutate the returned dict. `config_sha256` and other functions unchanged.

`git diff bafacb9..47e3fbc -- experiments/runner/controller_bridge.py` — new file. Imports `mujoco`, `numpy`, and (lazily) `simulation.sensors` / `simulation.environments`. Does **not** import `control` or `control/balance.py`. References the Mission 002 `StandingController` only in docstring comments.

All other Mission 004 files are new additions at `bafacb9` (documentation, experiments/runner, requirements/scenarios, simulation/*, tests/*) with no pre-existing content, except `scripts/atlas_core.py` (modified) as shown above.

## Overlapping files

**None.** No file appears in both the Mission 003 and Mission 004 change lists.

| File | Changed by Mission 003 | Changed by Mission 004 | Conflict risk |
|------|------------------------|------------------------|---------------|
| (none) | — | — | — |

There is no file-level overlap, so there are no textual merge conflicts to resolve.

## Non-overlapping files

All files changed by exactly one mission are safe to merge with auto-resolution:

- **Mission 003 only (15 files):** `control/balance.py`, `README.md`, `requirements/RISK_REGISTER.md`, `scripts/run_mission003_baseline.py`, `scripts/run_mission003_validation.py`, `tests/test_balance.py`, `tests/test_balance_recovery.py`, `docs/validation/mission_003_report.md`, `.opencode/state/mission_003_plan.md`, and `simulation/results/mission_003_*`.
- **Mission 004 only (53 files):** `experiments/runner/*`, `requirements/scenarios/*`, `scripts/atlas_core.py`, `scripts/run_mission004_experiments.py`, `scripts/validate_scenarios.py`, `simulation/actuators/*`, `simulation/environments/*`, `simulation/sensors/*`, `simulation/results/mission_004/*`, `tests/test_actuator_models.py`, `tests/test_environment_models.py`, `tests/test_mission004_experiments.py`, `tests/test_sensor_models.py`, `documentation/*`.

## Config/generated files

**Confirmed unchanged by both missions.**

The following canonical/generated files do **not** appear in either change list and were not modified:

- `requirements/atlas01_config.json` (single source of truth for robot numbers)
- `robot-description/urdf/atlas01.urdf` (generated URDF)
- `simulation/mujoco/atlas01.xml` (generated MJCF)
- `mechanical/cad/atlas01_cad_spec.json` (generated CAD spec)

No thresholds, acceptance criteria, or config values were changed by either mission. Mission 003's thresholds live in `control/balance.py` (frozen constants such as `KP_COM = 6.0`, `COM_DEADBAND_M = 0.005`, `LEVEL_ACCEPTANCE`, `PEAK_UTILISATION_LIMIT`, etc.) and in `.opencode/state/mission_003_plan.md`; these are new files added by Mission 003 only and are untouched by Mission 004.

## Interaction points (no file overlap, but semantic dependencies)

1. **`scripts/atlas_core.py` (Mission 004 only) <- `control/balance.py` (Mission 003 only):**
   - Mission 003's `control/balance.py` does `import atlas_core as core` and calls `core.load_config()` and `core.root_height_offset(cfg)`.
   - Mission 004's change to `scripts/atlas_core.py` adds a `_CONFIG_CACHE` so repeated `load_config(path)` calls return the same cached dict. Return values are identical; callers that do not mutate the config (as `control/balance.py` does not) are unaffected. **Backward compatible, low risk.**

2. **`control/balance.py` (Mission 003) vs `experiments/runner/` (Mission 004):**
   - Different files, no shared code. `experiments/runner/controller_bridge.py` does not import `control` or `control/balance.py`; it references the Mission 002 `StandingController` only in comments.
   - Both missions interact with the generated MuJoCo model and `requirements/atlas01_config.json` at runtime, but neither modifies those files. This is a runtime/integration consideration, not a merge conflict. **Verify by running tests after the merge.**

3. **`README.md` (Mission 003 only):** test count updated 65 -> 110. Mission 004 adds additional test files (`tests/test_actuator_models.py`, `tests/test_environment_models.py`, `tests/test_mission004_experiments.py`, `tests/test_sensor_models.py`). The README figure may need updating after merge to reflect the total test count, but this is documentation only and does not block the merge.

## Merge strategy

**Recommended: standard (non-fast-forward) merge, no rebase.**

- Mission 004 (`47e3fbc`) is **not** an ancestor of `main`/`dbd58d7`, so a fast-forward merge is not possible.
- Rebase of Mission 004 onto main is **not recommended** — it would rewrite Mission 004's original history, violating the "preserve original history" principle.
- Perform a standard merge commit: `git merge 47e3fbc` on the `mission-006` branch (at `dbd58d7`).
- Since there is **no file overlap**, Git should auto-resolve the merge with zero conflicts. The only file touched by both missions indirectly is `scripts/atlas_core.py`, but Mission 003 did not modify it, so there is nothing to conflict on.
- No threshold changes, no config changes, no generated-file changes are required or recommended as part of the merge.

## Risk assessment

| Risk | Severity | Basis |
|------|----------|-------|
| Textual merge conflict | Low | No file overlap between missions; Git auto-resolution expected to succeed. |
| `atlas_core.py` caching breaking `control/balance.py` | Low | Change is purely additive caching; return values identical; `control/balance.py` does not mutate config. |
| Runtime integration (both missions use MuJoCo model + config) | Medium | No file conflict, but both missions exercise the generated model/config. Verify by running `tests/test_balance.py`, `tests/test_balance_recovery.py`, `tests/test_mission004_experiments.py`, and model tests after merge. |
| README test count stale | Low | Mission 003 changed 65 -> 110; Mission 004 adds 4 more test files. Documentation only; update after merge if desired. |
| Threshold/config drift | Low | Neither mission changed `atlas01_config.json`, generated files, or acceptance thresholds. `tests/test_models.py` (config sha256 drift check) should still pass. |
| F5/F6 failure concealment | Low | No F5/F6 failures exist in either mission's changes; nothing to conceal or downgrade. |

## Conflicts anticipated

**None at the file level.** No file was changed by both missions, so there are no conflicting hunks.

The only near-miss interaction is `scripts/atlas_core.py`:
- Mission 004 modified it (added `_CONFIG_CACHE` caching in `load_config`).
- Mission 003 did **not** modify it, but Mission 003's `control/balance.py` imports and depends on `atlas_core`.
- Because Mission 003's version of `scripts/atlas_core.py` is the base (unchanged from `bafacb9`), the merged tree will contain Mission 004's cached version. `control/balance.py` calls `core.load_config()` once per run and reads only; caching is transparent. **No conflict, no resolution needed.**

Recommended resolution approach: proceed with the standard merge; if Git reports any conflict (unexpected given no overlap), inspect the conflicting hunks manually and resolve by keeping both missions' changes (they are in different files or additive). Do not rebase, do not change thresholds, do not modify config.

## Compatibility verdict

**Yes.** Mission 003 and Mission 004 can be merged into the Mission 006 branch without modifying any thresholds, acceptance criteria, canonical configuration, or generated models.

- No file overlap -> no textual merge conflicts.
- `scripts/atlas_core.py` changed by Mission 004 only; change is backward-compatible caching used transparently by Mission 003's `control/balance.py`.
- `requirements/atlas01_config.json`, URDF, MJCF, and CAD spec unchanged by both missions.
- No thresholds changed; frozen design-gate constants in `control/balance.py` and `.opencode/state/mission_003_plan.md` remain intact.
- No F5/F6 failures to conceal or downgrade.

Recommended next step (Task 2): perform the standard merge `git merge 47e3fbc` on the `mission-006` branch, then run the test suite (Tasks 3-5) to confirm runtime compatibility before any push or merge to `main` (which requires Coordinator approval and user sign-off).
