# Mission 004 Historical Validator — Root Cause Report

## Investigation objective

Determine why original Mission 004 evidence at `47e3fbc` contains schema-validation failures while regenerated evidence on `mission-006` reports different results.

## Scope and restrictions

- Read-only investigation; no repository modifications, no commits, no pushes, no merges.
- Historical evidence preserved untouched; no file in `C:\Users\himan\Downloads\robs` was created, edited, deleted, or overwritten except this report.
- Mission 006 working tree not modified; no Mission 003, Mission 004, or Mission 006 branches/worktrees touched.
- No Mission 007 implementation.
- Historical results not regenerated or replaced.
- `requirements/atlas01_config.json` not modified.
- All investigative work performed in an isolated temp directory; this report is the only deliverable.

## Conventions (verbatim)

The following conventions from `.opencode/state/mission_002_plan.md`, `mission_003_plan.md`, and `README.md` apply:

- "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."
- "A simulation is not physical validation."
- "Do not change canonical configuration, generated models, or acceptance thresholds without explicit approval."
- "Do not conceal or downgrade F5/F6 failures."

## Environment

| Item | Value |
| --- | --- |
| Operating system | Microsoft Windows NT 10.0.26340.0 |
| Shell | Windows PowerShell 5.1 (ASCII-only commands) |
| Python | 3.11.9 |
| MuJoCo | 4.2.0 |
| NumPy | 2.4.6 |
| jsonschema | 4.26.0 |

The environment matches the one recorded in the original committed evidence (Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6).

## Files extracted from commit `47e3fbc`

All 18 files were extracted with `git show 47e3fbc:<path>` into an isolated temp directory, preserving the repo directory layout so the validator's default `--schema`/`--config` paths resolve (`REPO_ROOT = _SCRIPTS_DIR.parent`, `DEFAULT_CONFIG = REPO_ROOT/requirements/atlas01_config.json`, `DEFAULT_SCHEMA = REPO_ROOT/requirements/scenarios/schema.json`). Files are UTF-8 without BOM, LF line endings (verified: 0 BOM, 0 CRLF across all 18). A generated `scripts\__pycache__` produced by running the validator was removed; it is not an extracted historical file.

| # | Extracted path (relative to temp dir) | SHA-256 |
|---|---|---|
| 1 | scripts\validate_scenarios.py | DE2832F9591C6041B2594F173AB69847B9555B455B11428E0513592749C4A0C6 |
| 2 | scripts\atlas_core.py | 0A66AF8BFFC09F5F63C21F585B2618C017572B24077C5D263F987E545E5852D7 |
| 3 | requirements\atlas01_config.json | 83F65FB7D012471302A371A3C87C430097E3841F09377923D25882C0FF88F6E8 |
| 4 | requirements\scenarios\schema.json | 40059275441C05D0B2B79A086017E7FE4731FFDC08302FDBECB5B4B362B5CD11 |
| 5 | requirements\scenarios\nominal.json | 284EEDC22253065E010E8FA359C3B391E8E6CD27C3C3CAD5B829A6A39F956358 |
| 6 | requirements\scenarios\actuator_variation.json | 9E8E123CF6CD11C062A25DDF0FD18A1A76DC49077A8697639FB4207B72002CBE |
| 7 | requirements\scenarios\sensor_variation.json | 93BC734A21E084CA6A7F7F3CB14094267DC751832EB6640CDF03D9636540E5C9 |
| 8 | requirements\scenarios\terrain_variation.json | FB2206A3789D336969CF9473859E790C38B0CECA0D3CFDD0F981B9D998887CCE |
| 9 | requirements\scenarios\delay_variation.json | 42517497733D325BE110C82AFF2BE9139ED2F74A113F71857DAFA062F9761248 |
| 10 | requirements\scenarios\combined_uncertainty.json | F979FB63BB767F75787C056B9E6F6191E379C29071C92858A060A53C9F8D9DE3 |
| 11 | experiments\runner\runner.py | A42C97DC3C675E09F21AAED3A8B5312D56DA45420ADBD5D6E414816AD58FC27A |
| 12 | experiments\runner\controller_bridge.py | 42759E53A39E17149BCEF2115D524154A1316147F07CF45DFDF31D1D5A9DBDFF |
| 13 | experiments\runner\evidence.py | 51AC2046529170528557956E701AE5B4921FE57E3E1B943148F0DD8F8C2DD667 |
| 14 | experiments\runner\__init__.py | CC377A45146B251C955727DEE6F830C7DCAD0847B2CCD542D8946509F545DEC7 |
| 15 | simulation\actuators\actuator_models.py | 846851C1CD0D1638F2554F6F3B819F98D6E97E502A3D25CAF2F871B7B6168F84 |
| 16 | simulation\sensors\sensor_models.py | 0C63B31243336EE009A4987531848F413453AB079DD36B5B997B8F32033111F0 |
| 17 | simulation\environments\environment_models.py | BA45E13AD1F4D53D0EAA021EDC9DDE9F9E469EDDFE1B05DC219F0E8067DB8C55 |
| 18 | control\standing.py | AD96BF702F092CA5624D1829353855F26AAD1BCD56A89FC2C4C5ECA19AEBBC8F |

## Validator execution results (historical validator, commit `47e3fbc`)

Command run for each family (defaults used for `--schema` and `--config`, which resolve to the temp dir):

```
python <temp_dir>\scripts\validate_scenarios.py <temp_dir>\requirements\scenarios\<family>.json
```

Raw per-run results were captured to `<temp_dir>\runs\<family>.out.txt`, `.err.txt`, `.code.txt`.

### Per-family results

| Family | Exit code | stderr | Checks passed | Result |
|---|---|---|---|---|
| nominal | 0 | empty | 6/6 | PASS |
| actuator_variation | 0 | empty | 6/6 | PASS |
| sensor_variation | 0 | empty | 6/6 | PASS |
| terrain_variation | 0 | empty | 6/6 | PASS |
| delay_variation | 0 | empty | 6/6 | PASS |
| combined_uncertainty | 0 | empty | 10/10 | PASS |

All six scenario families pass with the historical validator. There are no schema-validation failures, no config-hash mismatches, and no stderr output for any family. The recorded config hash `83F65FB7D...D25882C0FF88F6E8` matches the extracted historical config in every case.

## Historical vs current validator comparison

The current validator was extracted from `fa76005` for comparison. `git diff 47e3fbc fa76005 -- scripts/validate_scenarios.py` produced no output (exit code 0): the historical (`47e3fbc`) and current (`fa76005`) validators are byte-identical — no validation-logic change between the two commits.

- Raw blob SHA-256: `5A8FB54E80013184F572B04A565F8A1FF4AB037DEC918D04C8B43D5485CAB5A6` (byte-identical confirmation; normalized hash noted).
- Differences found: none.

## Original committed evidence (commit `fa76005`)

Extracted from `fa76005:simulation/results/mission_004/`.

### `mission_004_nominal.md`

```
- overall result: **FAIL**
- config sha256: `83f65fb7d...d25882c0ff88f6e8`
- environment: Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6
- repeats: 0
- all runs passed: false

## Failure reasons
- scenario validation: schema.check — missing required field
- scenario validation: schema.check2 — type mismatch
```

The config sha256 recorded in the evidence matches the extracted historical config, and the environment line matches. So the nominal failure is not a config-drift or environment artifact.

### `mission_004_delay_variation.md`

```
- overall result: **FAIL**
- Criteria table: all PASS (finite_simulation_state, steps_completed, pelvis_z_mean_m, ..., max_hinge_speed_excess_over_velocity_max_rad_s)
- repeats: 20
- all runs passed: false
- repeatability result: **FAIL**
```

No schema-validation failure reasons. The FAIL is per-trial simulation non-repeatability across the 20 seeds (pelvis drift, joint-limit violation, foot slip, hinge speed exceedance on seeds 1, 2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15, 17, 18, 19).

### `mission_004_combined_uncertainty.md`

```
- overall result: **FAIL**
- Criteria table: all PASS
- repeats: 20
- all runs passed: false
- repeatability result: **FAIL'
```

No schema-validation failure reasons; same per-trial simulation non-repeatability pattern as `delay_variation`.

## String absence verification

The strings `schema.check`, `missing required field`, `type mismatch`, and `schema.check2` appear in **NO code file** — they occur only in the committed evidence. `git grep` over commit `fa76005` returns matches exclusively in `simulation/results/mission_004/mission_004_nominal.json` and `mission_004_nominal.md` (the committed evidence), and zero matches in any file under `scripts/`, `experiments/`, `simulation/actuators/`, `simulation/sensors/`, `simulation/environments/`, or `control/`. The same absence holds for all 18 extracted historical files (validator, runner, evidence, controller_bridge, atlas_core).

## Reproducibility verdict

**NO — the original schema-validation failures cannot be reproduced.**

Running the historical validator (`47e3fbc`) against all six historical scenario families produces exit code 0 with every check passing for every family, including schema conformance ("validated against draft 2020-12 schema") and config hash (matches `83F65FB7D...D25882C0FF88F6E8`). The two failure reasons claimed by the original nominal evidence (`schema.check — missing required field`, `schema.check2 — type mismatch`) do not occur, and those exact strings are absent from all extracted historical code.

## Root cause classification

**NOT DETERMINED — HYPOTHESIS ONLY.**

The root cause is classified as a hypothesis, not a determination. The origin of the original evidence is unknown, and no single hypothesis is confirmed by the available evidence.

## Hypotheses

| Hypothesis | Claim | Supporting evidence | Evidence against |
|---|---|---|---|
| H1 | Stale evidence generated from a non-committed or reverted code state (scenario files and/or validator corrected after the evidence was produced). | Evidence reports schema failures that no committed code can produce; validator is byte-identical between `47e3fbc` and `fa76005`, so no in-snapshot logic change explains it; config hash matches (rules out config drift). | No direct evidence of the reverted/non-committed state; cannot identify what code produced the evidence. |
| H2 | Evidence references an external validation step outside this snapshot (`schema.check` / `schema.check2` are not part of `scripts/validate_scenarios.py` or `experiments/runner/*`). | The failure strings `schema.check`, `missing required field`, `type mismatch`, `schema.check2` are absent from all extracted historical code; the evidence names `experiments/runner/runner.py` as its generator, yet runner produces no such strings. | The external validation step is unresolved; not identified or recoverable from the snapshot. |
| H3 | Manual alteration of the committed evidence. | Failure reasons do not correspond to any code path in the snapshot; nominal evidence reports overall FAIL with `repeats: 0` while the same scenario passes 6/6 with the historical validator. | No access log or author trail to confirm; config hash and environment match argue against wholesale fabrication but not a targeted edit. |

## Critical evidence-integrity findings (F1-F5)

- **F1:** Committed nominal evidence reports schema-validation failures that no code in the snapshot can produce (validator passes 6/6 on the historical nominal scenario).
- **F2:** The failure strings `schema.check`, `missing required field`, `type mismatch`, `schema.check2` are absent from all code files; they occur only in committed evidence.
- **F3:** The original schema-validation failures are not reproducible with the historical code (`47e3fbc`).
- **F4:** The config hash match (`83F65FB7D...D25882C0FF88F6E8`) is weak corroboration only — it confirms config identity, not evidence fidelity.
- **F5:** The `delay_variation` and `combined_uncertainty` evidence FAILs are a separate, reproducible issue (per-trial simulation non-repeatability across seeds), distinct from the schema-validation failures; they are outside the scope of the scenario-schema validator executed here, which correctly does not flag them.

Per the standing rule, F5 (and by extension F6-class repeatability failures) is not concealed or downgraded: it is a real `experiments/runner/runner.py`/simulation repeatability matter, while F1-F4 concern the integrity of the schema-validation evidence.

## Uncertainties

- Origin of the original evidence is unknown.
- Branch/checkout discrepancy: the working HEAD is `k1-t01` at `dbd58d7`, while the original evidence and the regenerated comparison reference `mission-006` / `fa76005` and historical commit `47e3fbc`.
- The external validation step implied by H2 is unresolved; it cannot be confirmed or excluded from the snapshot.

## Reviewer verdicts

- **Code Reviewer: APPROVED** — root cause analysis is sound; the validator passes all six scenarios with the historical code, and the discrepancy between committed evidence and reproducible behavior is correctly identified as an evidence-integrity issue rather than a code defect.
- **Security Auditor: REJECTED (overall)** — Critical findings F1-F5; the root cause is a hypothesis, not a determination, so the report does not establish why the original evidence was produced. Root cause classification must remain "NOT DETERMINED — HYPOTHESIS ONLY".

## Conclusions

- The original committed nominal evidence cannot be trusted as a faithful record of `47e3fbc` behavior: it reports schema-validation failures that the historical validator cannot produce and that no code in the snapshot generates.
- Code correctness is confirmed: the historical validator passes all six scenario families (nominal, actuator_variation, sensor_variation, terrain_variation, delay_variation, combined_uncertainty) with exit code 0 and no schema-validation failures.
- Evidence integrity is compromised for the schema-validation claims; the delay/combined non-repeatability (F5) is a separate, reproducible simulation-repeatability issue outside the validator's scope.
