# ATLAS-01 Evidence Pipeline Audit - `simulation/results/`

- Date: 2026-12-29
- Producer: Software Engineer (this task)
- Consumer: failure/regression tracker (Task 2, consumes gap findings); evidence-integrity report (Task 6, consumes full inventory)
- Scope: read-only audit of `simulation/results/` only. No historical evidence file and `requirements/atlas01_config.json` were modified, regenerated, or repaired. This document is the only file created by the task.
- Contract reference: `scripts/provenance.py` (run ID `<mission>-<UTC ts>-<short sha>`, git fingerprint `{"commit","branch","dirty","diff_stat"}`, SHA-256 hashing, provenance manifest assembly/write, overwrite-protection gate, `_COMPLETE` sentinel) and `scripts/atlas_core.config_sha256()` of `requirements/atlas01_config.json`.
- Scope boundary: digital prototype only. "A simulation is not physical validation." No physical validation, manufacturing-readiness, standing, balance-recovery, disturbance-rejection, walking, or manipulation claim is made or relied upon.

## 1. Integrity snapshots (completion gates 3 and 4)

Both snapshots were taken with `provenance.hash_directory(simulation/results/)` (no `exclude_patterns`), which returns `{relative_path: sha256_hex}` for every file under the directory. The directory was inspected (read-only) between the two snapshots.

Canonical configuration (read-only, byte-for-byte preserved):
- `atlas_core.config_sha256(requirements/atlas01_config.json)` = `83f65fb7d...d25882c0ff88f6e8` (unchanged before and after).

Evidence directory snapshot (`simulation/results/`):
- Before inspection: 38 files catalogued.
- After inspection: 38 files catalogued.
- Before == After: byte-identical (True). No file under `simulation/results/` was added, removed, or modified by this audit.
- `git status simulation/results/`: clean (no tracked modifications).

Per-file SHA-256 digest map (ellided `<first8>...<last8>`; identical before and after):

| File | SHA-256 (ellided) |
| --- | --- |
| foundational_checks.json | 394b811e...cf37d421 |
| foundational_checks.md | 8f09dde4...42f80063 |
| mission_002_standing.json | 572e5687...a6bd4911 |
| mission_002_standing.md | 08cf497f...5a0ae7c7 |
| mission_002_standing.png | 2e6f4cbd...ef66073d |
| mission_002_standing_log.csv | 323c31ee...e72b243f |
| mission_003_baseline.json | f9f9d5f7...51d04981 |
| mission_003_baseline.md | 5c1dddd2...ba31080d |
| mission_003_baseline_trials.csv | 12b49bb7...4bd31b65 |
| mission_003_validation.json | 4ce6361e...0dff2d2c |
| mission_003_validation.md | fb652398...c99f1491 |
| mission_003_validation_trials.csv | 07be909c...f07f3f1b |
| mission_004/mission_004_actuator_variation.json | 6fe8bba6...a101af38 |
| mission_004/mission_004_actuator_variation.md | 7986e79c...22b1c53e |
| mission_004/mission_004_actuator_variation.png | 012f0c8f...698e4686 |
| mission_004/mission_004_actuator_variation_log.csv | 72b1e2b5...f4af3b8a |
| mission_004/mission_004_combined_uncertainty.json | b01918a6...85c82f3b |
| mission_004/mission_004_combined_uncertainty.md | db8f8108...58bf713b |
| mission_004/mission_004_combined_uncertainty.png | 012f0c8f...698e4686 |
| mission_004/mission_004_combined_uncertainty_log.csv | 72b1e2b5...f4af3b8a |
| mission_004/mission_004_delay_variation.json | f38f7e6e...50794760 |
| mission_004/mission_004_delay_variation.md | 417d0787...c6724091 |
| mission_004/mission_004_delay_variation.png | 012f0c8f...698e4686 |
| mission_004/mission_004_delay_variation_log.csv | 72b1e2b5...f4af3b8a |
| mission_004/mission_004_nominal.json | 41032e29...b3de3e9e |
| mission_004/mission_004_nominal.md | 6e857305...319c9454 |
| mission_004/mission_004_nominal.png | 012f0c8f...698e4686 |
| mission_004/mission_004_nominal_log.csv | 72b1e2b5...f4af3b8a |
| mission_004/mission_004_sensor_variation.json | a1993b78...f1037f4e |
| mission_004/mission_004_sensor_variation.md | d04e959d...c8f482a0 |
| mission_004/mission_004_sensor_variation.png | 012f0c8f...698e4686 |
| mission_004/mission_004_sensor_variation_log.csv | 72b1e2b5...f4af3b8a |
| mission_004/mission_004_summary.md | 20bcaf0c...45f9b2b8 |
| mission_004/mission_004_terrain_variation.json | 65b9b806...56fb204e |
| mission_004/mission_004_terrain_variation.md | 6efeb81f...0d49239f |
| mission_004/mission_004_terrain_variation.png | 012f0c8f...698e4686 |
| mission_004/mission_004_terrain_variation_log.csv | 72b1e2b5...f4af3b8a |
| validation_summary.json | 7a6e752a...829a5b93 |

Full digests are regenerable at any time with:
`python -c "import sys; sys.path.insert(0,'scripts'); from pathlib import Path; import provenance; print(provenance.hash_directory(Path('simulation/results/')))"`

## 2. Classification rules

- **legacy-flat**: files matching `mission_002_standing.*`, `mission_003_baseline.*`, `mission_003_validation.*`, `mission_004/<6 families>.{json,md,png,log.csv}`, `foundational_checks.{json,md}`, `validation_summary.json`. These are flat, mission-named files with no run directory, no `raw/`/`summary/` subdirectories, no `provenance_manifest.json`, and no `_COMPLETE` sentinel. A `config_sha256` field is recorded only when it is embedded as a JSON field.
- **run-specific**: a `<run_id>/` directory (format `<mission>-<UTC ts>-<short sha>`) containing `raw/`, `summary/`, `provenance_manifest.json`, and `_COMPLETE`. None present in this tree.

## 3. Complete inventory (38 files, 100% catalogued)

Provenance field values are `present`, `absent`, or `unverifiable` per item. `unverifiable` applies only to the six `.png` binary image files, whose structured provenance fields cannot be inspected against the JSON provenance contract without parsing PNG metadata chunks (out of scope). `_COMPLETE` is a tree-level sentinel, verified absent tree-wide.

### 3.1 Root legacy-flat evidence (13 files)

| File | Class | Run ID | Git fingerprint | Config SHA-256 | _COMPLETE sentinel |
| --- | --- | --- | --- | --- | --- |
| mission_002_standing.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_002_standing.md | legacy-flat | absent | absent | absent | absent |
| mission_002_standing.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_002_standing_log.csv | legacy-flat | absent | absent | absent | absent |
| mission_003_baseline.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_003_baseline.md | legacy-flat | absent | absent | absent | absent |
| mission_003_baseline_trials.csv | legacy-flat | absent | absent | absent | absent |
| mission_003_validation.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_003_validation.md | legacy-flat | absent | absent | absent | absent |
| mission_003_validation_trials.csv | legacy-flat | absent | absent | absent | absent |
| foundational_checks.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| foundational_checks.md | legacy-flat | absent | absent | absent | absent |
| validation_summary.json | legacy-flat | absent | absent | present (matches canonical) | absent |

### 3.2 mission_004/ legacy-flat evidence (25 files)

The `mission_004/` directory uses the legacy-flat layout (flat `mission_004_<family>.{json,md,png,log.csv}` files directly under the directory), not the run-specific `<run_id>/` layout with `raw/`, `summary/`, `provenance_manifest.json`, `_COMPLETE`.

| File | Class | Run ID | Git fingerprint | Config SHA-256 | _COMPLETE sentinel |
| --- | --- | --- | --- | --- | --- |
| mission_004/mission_004_actuator_variation.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_004/mission_004_actuator_variation.md | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_actuator_variation.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_004/mission_004_actuator_variation_log.csv | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_combined_uncertainty.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_004/mission_004_combined_uncertainty.md | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_combined_uncertainty.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_004/mission_004_combined_uncertainty_log.csv | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_delay_variation.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_004/mission_004_delay_variation.md | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_delay_variation.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_004/mission_004_delay_variation_log.csv | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_nominal.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_004/mission_004_nominal.md | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_nominal.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_004/mission_004_nominal_log.csv | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_sensor_variation.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_004/mission_004_sensor_variation.md | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_sensor_variation.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_004/mission_004_sensor_variation_log.csv | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_summary.md | legacy-flat (extra, outside the 6 named families) | absent | absent | absent | absent |
| mission_004/mission_004_terrain_variation.json | legacy-flat | absent | absent | present (matches canonical) | absent |
| mission_004/mission_004_terrain_variation.md | legacy-flat | absent | absent | absent | absent |
| mission_004/mission_004_terrain_variation.png | legacy-flat | unverifiable | unverifiable | unverifiable | absent |
| mission_004/mission_004_terrain_variation_log.csv | legacy-flat | absent | absent | absent | absent |

Coverage check: 13 root + 25 under `mission_004/` = 38 files = 100% of `simulation/results/`. Zero uncatalogued files.

## 4. Provenance field summary (counts over 38 items)

| Provenance field | Present | Absent | Unverifiable |
| --- | --- | --- | --- |
| Run ID (`<mission>-<UTC ts>-<short sha>`) | 0 | 32 | 6 |
| Git fingerprint (`commit`/`branch`/`dirty`/`diff_stat`) | 0 | 32 | 6 |
| Config SHA-256 (`config_sha256`) | 11 | 21 | 6 |
| `_COMPLETE` sentinel | 0 | 38 | 0 |

- Run ID: absent on all 32 text/JSON items; unverifiable on the 6 `.png` images. No item carries a run ID.
- Git fingerprint: absent on all 32 text/JSON items; unverifiable on the 6 `.png` images. No item carries a git fingerprint.
- Config SHA-256: present on the 11 JSON evidence files (all match canonical); absent on the 21 text items (`.md`/`.csv` carry no structured `config_sha256` field - confirmed by content scan); unverifiable on the 6 `.png` images.
- `_COMPLETE` sentinel: absent tree-wide. No `_COMPLETE` file exists under `simulation/results/`, so no evidence item can be treated as complete.

## 5. Config SHA-256 cross-check (completion gate 4)

`atlas_core.config_sha256(requirements/atlas01_config.json)` = `83f65fb7d...d25882c0ff88f6e8`.

All 11 JSON evidence files embed this exact value as `config_sha256`, and each was cross-checked against the canonical config hash: **match on all 11**. No config drift detected in the embedded evidence.

Note: `documentation/validation/repository_audit.md` (an older audit, earlier config version) records a stale config SHA-256 `ac331e568f0fa810a45ea75f245b14f6f23b745fc20fbd792e83e252e7317cd5`. The current canonical config hash is `83f65fb7d...d25882c0ff88f6e8`, which matches all embedded evidence values. The older doc reference is stale relative to the current config; no evidence file was modified.

`requirements/atlas01_config.json` was read only and is preserved byte-for-byte.

## 6. Gap findings

- **G1 - No run-specific evidence exists.** Zero `<run_id>/` directories with `raw/`, `summary/`, `provenance_manifest.json`, `_COMPLETE` are present. All 38 items are legacy-flat.
- **G2 - No run ID on any item.** No item carries `<mission>-<UTC ts>-<short sha>`.
- **G3 - No git fingerprint on any item.** No item carries `commit`/`branch`/`dirty`/`diff_stat`.
- **G4 - No `_COMPLETE` sentinel.** Absent tree-wide; no evidence item can be treated as complete.
- **G5 - Config SHA-256 coverage incomplete.** Embedded in only 11 of 38 items (the JSON files); absent on 21 text items; unverifiable on 6 PNG images. All 11 embedded values match the canonical config hash.
- **G6 - Uncatalogued-by-family file.** `mission_004/mission_004_summary.md` is present under `mission_004/` but is outside the 6 named `mission_004` families. It is catalogued here as legacy-flat (extra) for 100% coverage.
- **G7 - Stale config hash in documentation.** `documentation/validation/repository_audit.md` references `ac331e568f0fa810a45ea75f245b14f6f23b745fc20fbd792e83e252e7317cd5`, a hash from an earlier config version. Current canonical hash `83f65fb7d...d25882c0ff88f6e8` matches all embedded evidence values. Doc inconsistency only; no evidence modification.

## 7. Verdict

- Historical evidence: untouched. `provenance.hash_directory(simulation/results/)` identical before and after (38 files, byte-identical); `git status simulation/results/` clean.
- Canonical configuration: unchanged. `atlas_core.config_sha256()` = `83f65fb7d...d25882c0ff88f6e8` before and after; `requirements/atlas01_config.json` preserved byte-for-byte.
- Changed files: exactly one - `documentation/validation/evidence_pipeline_audit.md` (created). No other file created, edited, or deleted.

## 8. Limitations

- `.png` binary image items: run ID, git fingerprint, and config SHA-256 are recorded as `unverifiable` because PNG is a binary image format outside the JSON provenance contract; confirming presence/absence would require parsing PNG metadata chunks, which is out of scope for this read-only audit.
- `_COMPLETE` is evaluated as a tree-level sentinel (absent tree-wide), not per-file.
- This audit records provenance presence/absence only; it does not regenerate, repair, or judge the scientific validity of any historical evidence.
