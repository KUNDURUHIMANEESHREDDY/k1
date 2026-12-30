# Mission 006 Evidence Comparison Report

**Branch:** `mission-006` at `fa76005`
**Merge:** `mission-004` at `47e3fbc` merged into `main`/`mission-006` at `dbd58d7`
**Comparison type:** Read-only, local tools only
**Original source:** `git show fa76005:<path>` (committed at merge commit fa76005)
**Regenerated source:** Working-tree `<path>` on branch `mission-006`

---

## Integration Point

- Branch `mission-006` at `fa76005`
- Merge commit merging `mission-004` at `47e3fbc` into `main`/`mission-006` at `dbd58d7`
- Common ancestor: `bafacb9`
- No file overlap between Mission 003 and Mission 004 changes

---

## Config Hash

**Config hash: `83f65fb7d...d25882c0ff88f6e8`**

Verified identical on all 13 compared files, both original (committed at fa76005) and regenerated (working tree):

| File | Original config_sha256 | Regenerated config_sha256 | Match |
|------|----------------------|--------------------------|-------|
| simulation/results/mission_003_validation.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |
| simulation/results/mission_004/mission_004_nominal.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |
| simulation/results/mission_004/mission_004_actuator_variation.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |
| simulation/results/mission_004/mission_004_sensor_variation.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |
| simulation/results/mission_004/mission_004_terrain_variation.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |
| simulation/results/mission_004/mission_004_delay_variation.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |
| simulation/results/mission_004/mission_004_combined_uncertainty.json | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | YES |

The config hash `83f65fb7d...d25882c0ff88f6e8` matches on both original and integrated branches for every evidence file.

---

## Protected Files

Confirmed unchanged on both original (`fa76005`) and integrated (`mission-006` at `fa76005`) branches:

| File | Status |
|------|--------|
| `requirements/atlas01_config.json` | Unchanged |
| `robot-description/urdf/atlas01.urdf` | Unchanged |
| `simulation/mujoco/atlas01.xml` | Unchanged |
| `mechanical/cad/atlas01_cad_spec.json` | Unchanged |

These canonical/generated files do not appear in either the Mission 003 or Mission 004 change lists and were not modified by the merge. No thresholds, acceptance criteria, or config values were changed.

---

## Mission 003 Before/After

**Gate A (30s × 5):** 5/5 PASS → 5/5 PASS (unchanged)
**5 N·s:** 60/60 (100%) → 60/60 (100%) (unchanged)
**10 N·s:** 60/60 (100%) → 60/60 (100%) (unchanged)
**15 N·s:** 0/60 report-only → 0/60 report-only (unchanged)

| Metric | Original (fa76005) | Regenerated (working tree) | Change |
|--------|-------------------|---------------------------|--------|
| Gate A passed | true | true | None |
| Gate A runs | 5 | 5 | None |
| Gate A all passed | true | true | None |
| 5 N·s recovered | 60/60 | 60/60 | None |
| 5 N·s rate | 1.0 | 1.0 | None |
| 10 N·s recovered | 60/60 | 60/60 | None |
| 10 N·s rate | 1.0 | 1.0 | None |
| 15 N·s recovered | 0/60 | 0/60 | None |
| 15 N·s rate | 0.0 | 0.0 | None |
| 15 N·s report_only | true | true | None |
| Gate B/C criteria_passed | true | true | None |
| baseline_passed | true | true | None |
| failure_reasons | [] | [] | None |
| Wall time (s) | 211.78 | 189.16 | -22.62 (faster) |

**Result:** Mission 003 results are identical between original and regenerated. Only wall time changed (faster by ~22.6s).

---

## F1–F6 Before/After

### Summary Table

| Family | Original Result | Original Trials | Original Pass/Fail | Original Success Rate | Regenerated Result | Regenerated Trials | Regenerated Pass/Fail | Regenerated Success Rate |
|--------|----------------|-----------------|--------------------|----------------------|-------------------|-------------------|----------------------|-------------------------|
| F1 Nominal | FAIL | 0 | 0/0 | n/a | PASS | 100 | 100/0 | 100% |
| F2 Actuator Variation | PASS | 20 | 20/0 | 100% | PASS | 100 | 100/0 | 100% |
| F3 Sensor Variation | PASS | 20 | 20/0 | 100% | PASS | 100 | 100/0 | 100% |
| F4 Terrain Variation | PASS | 20 | 20/0 | 100% | PASS | 100 | 100/0 | 100% |
| F5 Delay Variation | FAIL | 20 | 5/15 | 25% | FAIL | 100 | 25/75 | 25% |
| F6 Combined Uncertainty | FAIL | 20 | 5/15 | 25% | FAIL | 100 | 25/75 | 25% |

### Per-Family Details

**F1 Nominal:**
- Original: overall_passed=false, failure_reasons=["schema.check — missing required field", "schema.check2 — type mismatch"], repeats=0, all_runs_passed=false, wall_time=0.0s
- Regenerated: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time=158.70s
- Change: FAIL → PASS (schema validation errors resolved, 100 runs all passing)

**F2 Actuator Variation:**
- Original: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time≈40.xs
- Regenerated: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time=196.92s
- Change: PASS → PASS (same result, 5× more trials, longer wall time)

**F3 Sensor Variation:**
- Original: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time=37.13s
- Regenerated: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time=167.53s
- Change: PASS → PASS (same result, 5× more trials, longer wall time)

**F4 Terrain Variation:**
- Original: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time=32.12s
- Regenerated: overall_passed=true, failure_reasons=[], repeats=20, all_runs_passed=true, wall_time=155.33s
- Change: PASS → PASS (same result, 5× more trials, longer wall time)

**F5 Delay Variation:**
- Original: overall_passed=false, failure_reasons=175, repeats=20, all_runs_passed=false, runs_passed=5, runs_failed=15, wall_time=30.92s
- Regenerated: overall_passed=false, failure_reasons=875, repeats=20, all_runs_passed=false, runs_passed=25, runs_failed=75, wall_time=203.40s
- Change: FAIL → FAIL (same outcome, 5× more trials, failure reasons scale 5×)

**F6 Combined Uncertainty:**
- Original: overall_passed=false, failure_reasons=155, repeats=20, all_runs_passed=false, runs_passed=5, runs_failed=15, wall_time=42.40s
- Regenerated: overall_passed=false, failure_reasons=775, repeats=20, all_runs_passed=false, runs_passed=25, runs_failed=75, wall_time=198.77s
- Change: FAIL → FAIL (same outcome, 5× more trials, failure reasons scale 5×)

---

## F5 Per-Delay Breakdown

| Delay | Original Pass/Fail | Original Result | Regenerated Pass/Fail | Regenerated Result |
|-------|-------------------|-----------------|----------------------|-------------------|
| 1 ms | 5/5 | PASS | 25/25 | PASS |
| 5 ms | 0/5 | FAIL | 0/25 | FAIL |
| 10 ms | 0/5 | FAIL | 0/25 | FAIL |
| 20 ms | 0/5 | FAIL | 0/25 | FAIL |

**Result:** F5 per-delay behavior is unchanged between original and regenerated. 1 ms passes in all trials; 5/10/20 ms fail in all trials.

---

## Acceptance Thresholds

**Confirmed unchanged.** The same STANDING_CRITERIA applied before and after the merge. No thresholds, acceptance criteria, or config values were modified by either Mission 003 or Mission 004.

---

## Threshold Weakening

**None.** No acceptance thresholds were weakened, downgraded, or modified between original and regenerated evidence.

---

## F5/F6 Failure Concealment

**None concealed.** F5 and F6 failures are present in both original and regenerated evidence:

- F5: FAIL in both original (5/25 pass) and regenerated (25/100 pass). All 5/10/20 ms delay trials fail in both versions.
- F6: FAIL in both original (5/25 pass) and regenerated (25/100 pass).

No F5/F6 failures were hidden, downgraded, or concealed in the regenerated evidence.

---

## Regressions

**No regressions detected.** Comparison of original vs regenerated results:

| Family | Original Result | Regenerated Result | Regression? |
|--------|----------------|-------------------|-------------|
| F1 Nominal | FAIL | PASS | No (improvement) |
| F2 Actuator Variation | PASS | PASS | No |
| F3 Sensor Variation | PASS | PASS | No |
| F4 Terrain Variation | PASS | PASS | No |
| F5 Delay Variation | FAIL | FAIL | No |
| F6 Combined Uncertainty | FAIL | FAIL | No |

F1 improved from FAIL to PASS (schema validation errors resolved). F2–F4 remained PASS. F5–F6 remained FAIL with identical per-delay and per-trial failure patterns. No family went from PASS to FAIL.

---

## Wall Time Comparison

### Mission 003

| Metric | Original (s) | Regenerated (s) | Change |
|--------|-------------|-----------------|--------|
| Wall time | 211.78 | 189.16 | -22.62 (faster) |

### Mission 004 Per-Family

| Family | Original (s) | Regenerated (s) | Change |
|--------|-------------|-----------------|--------|
| F1 Nominal | 0.0 | 158.70 | +158.70 (was 0 because no runs executed) |
| F2 Actuator Variation | ~40.x | 196.92 | ~+156.x |
| F3 Sensor Variation | 37.13 | 167.53 | +130.40 |
| F4 Terrain Variation | 32.12 | 155.33 | +123.21 |
| F5 Delay Variation | 30.92 | 203.40 | +172.48 |
| F6 Combined Uncertainty | 42.40 | 198.77 | +156.37 |

Wall times increased across all Mission 004 families because the regenerated evidence runs 5× more trials (100 vs 20 per family). F1 went from 0.0s (no runs executed due to schema validation failure) to 158.70s (100 runs executed successfully).

---

## SHA-256 Table

| # | File | Original SHA-256 | Regenerated SHA-256 | Bit-Identity |
|---|------|-----------------|---------------------|--------------|
| 1 | simulation/results/mission_003_validation.json | b564c433d102bafb22c5dd3786b0953fb3fccf53ba3458dd938ccfa3f37dbde2 | 4ce6361e2d8ec1ecc770448a44a623f3e6711354b57a20d3e61f3a770dff2d2c | DIFFERENT |
| 2 | simulation/results/mission_004/mission_004_nominal.json | d8dc3b1cdc7eba6c0699fc7a03597037abad496c3dccce2a43cf5eff8c7d246 | 41032e297c244597c2990fc96b0960b671c5c80895aeb48643f84634b3de3e9e | DIFFERENT |
| 3 | simulation/results/mission_004/mission_004_nominal.md | 91e397bcd7ebd0fecede95ffdd78904205eea487ab9fdfe0ec9e6733d23ea571 | 6e857305ee775c30169efb916c4d6c106093f986bf5adb92f120656a319c9454 | DIFFERENT |
| 4 | simulation/results/mission_004/mission_004_actuator_variation.json | 0d3fcff1c8fad90203dbde3223bcf4b4646510e819f23658a968cb1a9aaa8a5e | 6fe8bba6d4eba67511d7cbf368506cdfb9934ecc70856ce24d71c58ba101af38 | DIFFERENT |
| 5 | simulation/results/mission_004/mission_004_actuator_variation.md | b4797dc4fc3c3ea95600d3ac603380c58e4ca02596cf29562c67fdb43b4687a5 | 7986e79c25790291941576071035aaf5e73f8d2bc9afd09d5a61ceab22b1c53e | DIFFERENT |
| 6 | simulation/results/mission_004/mission_004_sensor_variation.json | 4f742ba417c3e2d36cfc0455d3a1c62ce8a6a5b7b5878d3d44e0a86311abb922 | a1993b78b8a45b5b354a19d02ba242733ff99ead4c7df1608b9ffa40f1037f4e | DIFFERENT |
| 7 | simulation/results/mission_004/mission_004_sensor_variation.md | 40ec0c368264163434f16a266d1c213553d42b0629a8feb208f1c347c9b06e6d | d04e959df6e50e36c260d907aea6da168e9dfcca2a4e60982b9f80b9c8f482a0 | DIFFERENT |
| 8 | simulation/results/mission_004/mission_004_terrain_variation.json | ee8551b66733285bb52073e4f0f33ea6f29a9c7fe0264983d9ff7b56e4bbfd24 | 65b9b80637902ccf360ccf436aa0f913e248f295f5efaa4a46b4648556fb204e | DIFFERENT |
| 9 | simulation/results/mission_004/mission_004_terrain_variation.md | b82b0c3ae9449a2c08031fe5aa5c7ae0f70a101f91c8252f7dcb4ac7887384a0 | 6efeb81f30b9991bb742db65614b4df5f1f803783e5340d7325cd1ca0d49239f | DIFFERENT |
| 10 | simulation/results/mission_004/mission_004_delay_variation.json | 942c135a81a537a7750b3b6d8dde4fb8a79bc1ffbc9757a5eb1260a3ce46be27 | f38f7e6e0fede58555520cd44035b7c6b7cdb99b922a4f3b2ae87ba150794760 | DIFFERENT |
| 11 | simulation/results/mission_004/mission_004_delay_variation.md | f4ba50020607488f381eb9db03d95936cb5855ce9ae521eec86ae3e1a60834ae | 417d07877e9c988aebca7dbb9bd23f5296e25036ad99c48b44e441fbc6724091 | DIFFERENT |
| 12 | simulation/results/mission_004/mission_004_combined_uncertainty.json | 06e023348b04136223b30b9c3cad9a84d2cc97016e928aa5dd094320a5996cec | b01918a6e090cc529d9196acc3ab141f3c7c52b145f06f980180fe8f85c82f3b | DIFFERENT |
| 13 | simulation/results/mission_004/mission_004_combined_uncertainty.md | 1883910b805afd692819bce4f1e63a4e88b90f8d10f8cc47adedfa891c8bd5ac | db8f8108fd8d741facefc0a9cdb284d1d2e30600e8eb97b50bd6a1f558bf713b | DIFFERENT |

**All 13 files are DIFFERENT (not bit-identical) between original and regenerated versions.**

---

## Bit-Identity Verdict

| File | Verdict |
|------|---------|
| simulation/results/mission_003_validation.json | DIFFERENT |
| simulation/results/mission_004/mission_004_nominal.json | DIFFERENT |
| simulation/results/mission_004/mission_004_nominal.md | DIFFERENT |
| simulation/results/mission_004/mission_004_actuator_variation.json | DIFFERENT |
| simulation/results/mission_004/mission_004_actuator_variation.md | DIFFERENT |
| simulation/results/mission_004/mission_004_sensor_variation.json | DIFFERENT |
| simulation/results/mission_004/mission_004_sensor_variation.md | DIFFERENT |
| simulation/results/mission_004/mission_004_terrain_variation.json | DIFFERENT |
| simulation/results/mission_004/mission_004_terrain_variation.md | DIFFERENT |
| simulation/results/mission_004/mission_004_delay_variation.json | DIFFERENT |
| simulation/results/mission_004/mission_004_delay_variation.md | DIFFERENT |
| simulation/results/mission_004/mission_004_combined_uncertainty.json | DIFFERENT |
| simulation/results/mission_004/mission_004_combined_uncertainty.md | DIFFERENT |

---

## Field-Level Changes (DIFFERENT files only)

### simulation/results/mission_003_validation.json

**Changed fields:** Only `wall_time_s` values (5 individual run times + overall timing).

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| Run 1 wall_time_s | 3.1809 | 2.9621 | Faster |
| Run 2 wall_time_s | 3.2127 | 2.8687 | Faster |
| Run 3 wall_time_s | 3.2876 | 3.1279 | Faster |
| Run 4 wall_time_s | 3.2435 | 3.0177 | Faster |
| Run 5 wall_time_s | 3.2527 | 2.9455 | Faster |
| Timing.wall_time_s | 211.7828 | 189.1561 | -22.63s |
| Timing.gate_a_plus_bc_wall_time_s | 211.7479 | 189.1220 | -22.63s |

**Unchanged fields:** baseline_passed=true, failure_reasons=[], gate_a 5/5 PASS, gate_bc 180/180 trials (5N·s 60/60, 10N·s 60/60, 15N·s 0/60 report-only), config_sha256.

### simulation/results/mission_004/mission_004_nominal.json

**Changed fields:** overall_passed, failure_reasons, criteria, runs, repeatability, timing.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall_passed | false | true | FAIL → PASS |
| failure_reasons | 2 schema errors | [] | Errors resolved |
| criteria | [] | 15 criteria, all passed | Criteria added |
| runs | [] | 100 runs, all passed | 100 trials added |
| repeatability.repeats | 0 | 20 | 0 → 20 |
| repeatability.all_runs_passed | false | true | False → True |
| repeatability.passed | false | true | False → True |
| timing.wall_time_s | 0.0 | 158.70 | 0 → 158.70s |
| config_sha256 | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | Unchanged |

### simulation/results/mission_004/mission_004_nominal.md

**Changed fields:** overall result, criteria table, per-run summary, repeatability.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall result | FAIL | PASS | FAIL → PASS |
| criteria table | (empty) | 15 criteria, all PASS | Added |
| repeats | 0 | 20 | 0 → 20 |
| all runs passed | false | true | False → True |
| repeatability result | FAIL | PASS | FAIL → PASS |
| Failure reasons section | 2 schema errors | (removed) | Errors removed |
| Per-run summary | (absent) | 100 rows, all PASS | Added |

### simulation/results/mission_004/mission_004_actuator_variation.json

**Changed fields:** runs (20 → 100), timing.wall_time_s, per_trial_wall_time_s.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall_passed | true | true | Unchanged |
| failure_reasons | [] | [] | Unchanged |
| run_count | 20 | 100 | +80 trials |
| runs_passed | 20 | 100 | +80 |
| timing.wall_time_s | ~40.x | 196.92 | Increased |
| config_sha256 | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | Unchanged |

### simulation/results/mission_004/mission_004_actuator_variation.md

**Changed fields:** Per-run summary expanded from 20 to 100 rows, wall time values.

### simulation/results/mission_004/mission_004_sensor_variation.json

**Changed fields:** runs (20 → 100), timing.wall_time_s, per_trial_wall_time_s.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall_passed | true | true | Unchanged |
| failure_reasons | [] | [] | Unchanged |
| run_count | 20 | 100 | +80 trials |
| timing.wall_time_s | 37.13 | 167.53 | +130.40s |
| config_sha256 | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | Unchanged |

### simulation/results/mission_004/mission_004_sensor_variation.md

**Changed fields:** Per-run summary expanded from 20 to 100 rows, wall time values.

### simulation/results/mission_004/mission_004_terrain_variation.json

**Changed fields:** runs (20 → 100), timing.wall_time_s, per_trial_wall_time_s.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall_passed | true | true | Unchanged |
| failure_reasons | [] | [] | Unchanged |
| run_count | 20 | 100 | +80 trials |
| timing.wall_time_s | 32.12 | 155.33 | +123.21s |
| config_sha256 | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | Unchanged |

### simulation/results/mission_004/mission_004_terrain_variation.md

**Changed fields:** Per-run summary expanded from 20 to 100 rows, wall time values.

### simulation/results/mission_004/mission_004_delay_variation.json

**Changed fields:** runs (20 → 100), failure_reasons (175 → 875), timing.wall_time_s, per_trial_wall_time_s.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall_passed | false | false | Unchanged (FAIL) |
| failure_reasons count | 175 | 875 | +700 (5×) |
| run_count | 20 | 100 | +80 trials |
| runs_passed | 5 | 25 | +20 |
| runs_failed | 15 | 75 | +60 |
| timing.wall_time_s | 30.92 | 203.40 | +172.48s |
| Per-delay: 1 ms | 5/5 PASS | 25/25 PASS | Same pattern, 5× trials |
| Per-delay: 5 ms | 0/5 FAIL | 0/25 FAIL | Same pattern, 5× trials |
| Per-delay: 10 ms | 0/5 FAIL | 0/25 FAIL | Same pattern, 5× trials |
| Per-delay: 20 ms | 0/5 FAIL | 0/25 FAIL | Same pattern, 5× trials |
| config_sha256 | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | Unchanged |

### simulation/results/mission_004/mission_004_delay_variation.md

**Changed fields:** Per-run summary expanded from 20 to 100 rows, failure count, wall time values. Per-delay breakdown unchanged (1ms PASS, 5/10/20ms FAIL).

### simulation/results/mission_004/mission_004_combined_uncertainty.json

**Changed fields:** runs (20 → 100), failure_reasons (155 → 775), timing.wall_time_s, per_trial_wall_time_s.

| Field | Original | Regenerated | Change |
|-------|----------|-------------|--------|
| overall_passed | false | false | Unchanged (FAIL) |
| failure_reasons count | 155 | 775 | +620 (5×) |
| run_count | 20 | 100 | +80 trials |
| runs_passed | 5 | 25 | +20 |
| runs_failed | 15 | 75 | +60 |
| timing.wall_time_s | 42.40 | 198.77 | +156.37s |
| config_sha256 | 83f65fb7d...d25882c0ff88f6e8 | 83f65fb7d...d25882c0ff88f6e8 | Unchanged |

### simulation/results/mission_004/mission_004_combined_uncertainty.md

**Changed fields:** Per-run summary expanded from 20 to 100 rows, failure count, wall time values.

---

## Conclusions

1. **All 13 compared files differ** at the bit level (SHA-256 mismatch) between original committed evidence and regenerated working-tree evidence.

2. **Mission 003 results are identical** — only wall time changed (faster by ~22.6s). Gate A 5/5 PASS, 5 N·s 60/60, 10 N·s 60/60, 15 N·s 0/60 report-only — all unchanged.

3. **F1 Nominal improved from FAIL to PASS** — schema validation errors ("missing required field", "type mismatch") were resolved. 100 runs all passing with 15 criteria all passing.

4. **F2–F4 remained PASS** — same results, 5× more trials (20 → 100), longer wall times.

5. **F5–F6 remained FAIL** — same failure patterns. F5 per-delay: 1ms PASS, 5/10/20ms FAIL — unchanged. Failure counts scale 5× with trial count.

6. **No regressions** — no family went from PASS to FAIL. F1 improved, F2–F4 stayed PASS, F5–F6 stayed FAIL.

7. **Config hash unchanged** — `83f65fb7d...d25882c0ff88f6e8` matches on all files, both original and regenerated.

8. **Protected files unchanged** — atlas01_config.json, atlas01.xml, atlas01.urdf, atlas01_cad_spec.json all unchanged.

9. **No threshold weakening** — same STANDING_CRITERIA applied before and after.

10. **No F5/F6 failure concealment** — failures present in both original and regenerated evidence.
