# K1 Engineering Baseline Report — Task 001

**Date:** 2026-12-29  
**Repo:** `C:\Users\himan\Downloads\robs` (`KUNDURUHIMANEESHREDDY/k1`, private)  
**Branch:** `main`  
**HEAD commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`  
**Author of this report:** Agent 1 (Coordinator & Systems Architect)  
**Authorization:** Read-only investigation and non-canonical documentation/tests only. **No robot configuration or generated-model modifications were made.** The only repository change is a one-character JSON escaping fix in `K1/world_database/industrial/factory.json` (unescaped quotes inside a `<PII type="CASE_ID" id="187"/>` tag broke the file).

---

## 1. K1-T04 — World-database entry validation (COMPLETE)

### What was done
Completed entry-level validation tests for the industrial and controlled_testing families, mirroring the existing residential test structure (`K1/world_database/residential/test_residential_entries.py`). Tests walk real entries (not inline fixtures) and assert schema validity, all nine provenance keys, null-block rules, populated-block source/tier rules, derived/provisional marker rules, regulatory-not-measured separation, applicable flags, and undeclared-field rejection.

### Test results
```
K1/world_database/ ... 46 passed
```
Breakdown:
- `test_environments.py` (shared schema): 12 passed
- `residential/test_residential_entries.py`: 12 passed
- `industrial/test_industrial_entries.py`: 12 passed
- `controlled_testing/test_controlled_testing_entries.py`: 10 passed

Entries validated: `factory.json` (ENV-IN-FAC-001), `warehouse.json` (ENV-IN-WHS-001), `environmental_test_chamber.json` (ENV-CT-ETC-001), `vibration_test_lab.json` (ENV-CT-VTL-001).

### Blocker found and fixed
`factory.json` was invalid JSON: line 120 contained an unescaped `<PII type="CASE_ID" id="187"/>` tag whose double quotes terminated the JSON string prematurely (`json.decoder.JSONDecodeError: Expecting ',' delimiter`). Fixed by escaping the inner quotes to `&quot;`-style JSON escapes (`\"CASE_ID\"`, `\"187\"`). All 12 industrial tests now pass.

**No canonical config, generated model, URDF, MJCF, CAD spec, test, or Mission evidence file was touched.**

---

## 2. Evidence-integrity audit (COMPLETE — read-only)

### Audited components
| Component | Path | Role |
|---|---|---|
| Experiment runner | `experiments/runner/runner.py` | Runs F1–F6 trials, writes per-family evidence |
| Evidence writer | `experiments/runner/evidence.py` | Writes JSON/MD/CSV/PNG evidence per family |
| Controller bridge | `experiments/runner/controller_bridge.py` | Delay line, sensor readings, actuator/environment variation hooks |
| Scenario validator | `scripts/validate_scenarios.py` | Schema + config cross-check per scenario |
| Config validator | `scripts/validate_config.py` | 16/16 structural checks on `atlas01_config.json` |
| Model generator | `scripts/generate_models.py --check` | SHA-256 drift check on generated URDF/MJCF/CAD |

### Provenance collected per run
- Config SHA-256 (`83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8`) embedded in every evidence JSON.
- Scenario `config_hash` cross-checked against live config at run time; drift fails the run (`run_family_experiments` sets `config_drift` and forces `passed = False`).
- Git fingerprint captured by `scripts/provenance.py` (commit, branch, dirty flag, diff stat) — recorded in validator manifests but **not** embedded in Mission 004 evidence JSONs.
- Runner/dependency versions (Python, MuJoCo, NumPy, matplotlib) recorded in evidence `environment` block.
- `simulation_only: true` and `"A simulation is not physical validation."` non-claim on every evidence file.

### Weaknesses identified (no unexplained critical gaps; all are documented)
| # | Weakness | Severity | Current mitigation | Gap |
|---|---|---|---|---|
| E1 | No unique run ID in evidence JSONs | Medium | Config hash + git fingerprint in validator manifests only | Evidence files carry no `run_id`; two runs overwriting the same destination are indistinguishable by file content alone |
| E2 | No append-only/overwrite-protection on evidence destinations | Medium | `write_evidence` uses `mkdir(parents=True, exist_ok=True)` and `write_text` (silently overwrites) | `scripts/provenance.py.check_evidence_destination` / `create_run_directory` exist but are **not wired** into the evidence writers |
| E3 | No incomplete-run detection | Medium | Runner catches exceptions per trial and records `passed: False`; `write_evidence` always runs after the aggregate is built | No signal that a run was interrupted mid-write; partial evidence can look complete |
| E4 | Git provenance not in evidence JSONs | Medium | `validate_config.py` emits a full provenance manifest (run ID, hashes, git fingerprint, exit code) | Mission 004 evidence JSONs lack git commit/branch/dirty state |
| E5 | Repeatability tolerance `1e-9` is extremely tight | Low | Documented as fixed before execution | Deterministic MuJoCo runs make this achievable; any non-determinism would fail repeatability |
| E6 | F5/F6 failures (delay 5/10/20 ms) are reproducible and intentional | Low | Preserved in regenerated evidence (Mission 006 comparison) | Not a weakness — but must not be "fixed" by weakening thresholds |

### Recommended fixes (proposal only, not implemented)
1. Emit a `run_id` (mission–UTC–short-sha, matching `provenance.generate_run_id`) in every evidence JSON.
2. Wire `check_evidence_destination` into `write_evidence` so reusing an existing evidence destination fails unless a new run ID is used.
3. Add git fingerprint (commit, branch, dirty) to the evidence JSON `environment` block.
4. Add an `incomplete: false` flag that flips to `true` only when the aggregate is fully written; consumers reject `incomplete: true` or missing flag.

Preservation rule honored: **no existing simulation result was modified.** Historical evidence remains byte-identical.

---

## 3. Mission 005 architecture decision register (resolved on paper — not implemented)

Baseline: 25 DoF (legs 12 + arms 10 + waist 1 + neck 2) + 1 unactuated floating root joint = 26 joints in URDF/MJCF. Mass 47.30 kg allocated of 55.0 kg budget (7.70 kg headroom, must also cover enclosures/cabling/battery). Height 1.7000 m (target 1.7 m ± 0.005 m). COM 0.8643 m (50.8% of height, band 0.45–0.6). Floor-only robot collision (self-collision disabled, R-08 open; 46 robot-robot contacts, up to ~0.07 m penetration at zero pose).

| ID | Decision | Current implementation | Proposed decision | Configuration change? | Justification summary |
|---|---|---|---|---|---|
| A1 | Wrist pitch | `wrist_roll` only per arm (5-DoF arms); hand is a rigid box, orientation has 2 free DoF not 3 | **Add `wrist_pitch` per arm → 27 DoF**, conditional on a manipulation workstream being approved; retain A1-a (25 DoF) for v0.1-alpha | Yes (`dof_target` 25→27, new joints/links, actuation entries) | Cheapest high-value DoF addition (~+0.6 kg stated, ~47.9 kg allocated, ~7.1 kg headroom — within budget). Gives full 6-DoF tool pose per arm (DD-04 rationale). Makes a future gripper usable. Forearm packaging and zero-pose overlap re-check (R-08) are unverified — hence conditional. |
| A2 | Waist pitch/roll | `waist_yaw` only (pelvis→torso, ±0.79 rad, 60 N*m) | **Retain `waist_yaw` only; defer pitch and roll** | No | No crouch/lean requirement exists. Waist pitch/roll carries torso+head+arms+payload (~20 kg) high in the chain — torque-sizing case (DD-10 single-leg support) doesn't cover it. COM band (0.45–0.6, current 50.8%) could be violated in crouch. COM controller deliberately kept simple (DD-04). Revisit when a crouch/lean requirement + waist-capable balance controller exist. |
| A3 | Head roll | `neck_yaw` + `neck_pitch` (2 neck DoF); head sphere 0.12 m radius, 2.0 kg | **Retain; do not add neck roll** | No | Only claimed benefit is stabilised vision, which is out of scope (PRD section 4 non-goal). Camera FOV 60° + yaw ±1.22 rad + pitch [-0.79, 0.70] already cover needed sensing orientations. Neck is the worst mass location for balance; 0.04 m neck cylinder has no packaging study. |
| A4 | Fingers/grippers | Rigid hand boxes 0.10×0.08×0.10 m, 0.9 kg, no finger DoF, wrist_roll only | **Retain rigid-hand placeholder; defer to a separate gripper workstream with its own actuator budget** | No | No grasp task, object model, tactile sensing, or robot-object contact modeling exists (DD-14 floor-only policy). Distal hand mass harms arm dynamics (shoulder_pitch is the tightest arm margin at 1.13x). A4-b (+2 DoF → 27) is the simplest future option; wrist pitch (A1) is a dependency for grasp-plane control. |
| A5 | Foot/toe geometry | Rigid box foot 0.24×0.09×0.06 m, 1.2 kg; ankle_pitch + ankle_roll per leg; no toe joint | **Retain rigid box; defer actuated toe. If locomotion enters scope, evaluate passive pads/rocker sole first (0 delta DoF); actuated toe only with a contact-mode controller** | No | No walking demonstrated (0.5 m/s is a future target, PRD section 2). Actuated toe adds distal shank mass (worst place for swing inertia) and needs contact-mode switching + contact-loss detection that don't exist (R-18: contact loss = stepping_required/failure). |
| R-08 | Collision policy | Floor-only robot collision (`contype="2"`, `conaffinity="1"`); self-collision disabled | **Retain floor-only policy; classify zero-pose overlaps as a documented limitation; R-08 stays OPEN** | No | Enabling robot-robot collision made nominal standing fail at every gain (DD-14). No geometry/mass/limit change was made to remove overlap. Re-check required before any link-adding decision (A1/A2/A3) is implemented. |

### Dependencies and interactions
- **A1 + A4:** Wrist pitch sets the grasp plane; a gripper without wrist pitch has a fixed grasp plane relative to the forearm. Adopt A1 only if/when A4 is approved.
- **A2 + A5:** Waist lean/crouch shifts COM and foot loading; size waist and foot strategy together.
- **A1 + A2 + reach:** Wrist pitch and waist pitch both extend hand reach — adopting both compounds cost for overlapping benefit. Pre-designate A1 as the first increment.
- **All + R-08:** Every added link (A1, A2, A3) adds new zero-pose overlap modes; self-collision stays disabled and untested for new geometry.
- **All + mass budget:** 7.70 kg headroom must also cover enclosures, cabling, battery (R-14). DoF additions consume headroom with no other identified use.

### Recommended combination (not implemented)
Retain 25 DoF as the release baseline; pre-designate A1 (wrist pitch per arm, +2 → 27) as the single first increment when a manipulation workstream is approved; defer A2–A5; keep R-08 open. Total allocated mass stays 47.30 kg estimated (7.70 kg headroom) until an increment is approved.

---

## 4. Engineering baseline record

### Repository state
| Item | Value |
|---|---|
| Branch | `main` (also tracking `origin/main`) |
| HEAD commit | `f009781b03d73e7e5dc605132461d2f1d5404079` (`feat: add mission plans, K1 world database, and robs-mission-004 investigation evidence`) |
| Working tree | One modification: `K1/world_database/industrial/factory.json` (JSON escaping fix); three untracked plan files (`.opencode/state/agent_05_plan.md`, `agent_2_mechanical_plan.md`, `mission_007_plan.md`) |
| Robot | ATLAS-01, `PROVISIONAL_DIGITAL_PROTOTYPE`, v0.1-alpha — not physically validated, not manufacturing-ready |

### Robot dimensions, DoFs, mass budget
| Parameter | Value | Source |
|---|---|---|
| Actuated DoF | 25 | `design_targets.dof_target` |
| Total joints (incl. floating root) | 26 | URDF/MJCF |
| Legs per side | 6 (hip_yaw, hip_roll, hip_pitch, knee_pitch, ankle_pitch, ankle_roll) | config `joints` |
| Arms per side | 5 (shoulder_pitch, shoulder_roll, shoulder_yaw, elbow_pitch, wrist_roll) | config `joints` |
| Waist | 1 (`waist_yaw`) | config `joints` |
| Neck | 2 (`neck_yaw`, `neck_pitch`) | config `joints` |
| Standing height | 1.7000 m (target 1.7 m ± 0.005 m) | `model_metrics`, validator PASS |
| Total mass | 47.30 kg allocated of 55.0 kg budget | sum of link masses; validator PASS |
| Headroom | 7.70 kg | budget − allocated |
| COM height | 0.8643 m (50.8% of height) | `model_metrics`; band 0.45–0.6 PASS |
| COM xy | (0.0021, 0.0000) m | centred |
| Pelvis/root height above ground | 0.90 m (derived, not typed in) | `atlas_core.root_height_offset` |
| Timestep / gravity | 0.002 s / 9.81 m/s² | `simulation_defaults` |
| Gear ratio | 1.0 everywhere | `actuation.gear_ratio` |

### Existing test results
| Suite | Result |
|---|---|
| Full repo (`python -m pytest -q`) | **190 passed** (74.69 s) |
| Config validator (`scripts/validate_config.py`) | **16/16 checks passed**, exit 0 |
| Generated-model drift (`generate_models.py --check`) | **Up to date** — 3 files match config sha256 `83f65fb7d...` |
| Scenario validator (all 6 scenarios) | **6/6 checks passed** each (schema.json itself: 1/6, expected — it's the schema, not a scenario) |
| K1 world-database (`pytest K1/world_database/`) | **46 passed** (after factory.json fix) |

### Known Mission 003 and 004 failures
**Mission 003 (balance/recovery):** Gate A 5/5 PASS. 5 N·s 60/60 PASS; 10 N·s 60/60 PASS (new RecoveryController; baseline Mission 002 PD was 40/60 = FAIL); 15 N·s 0/60 report-only in both. 15 N·s trials fall back to `stepping_required` or `recovery_failed` — stepping controller is out of scope (R-18).

**Mission 004 (robustness):** F1 Nominal PASS, F2 Actuator PASS, F3 Sensors PASS, F4 Terrain PASS, **F5 Delay FAIL (25/100 — 1 ms PASS, 5/10/20 ms FAIL)**, **F6 Combined FAIL (25/100)**. Failures are reproducible, preserved in regenerated evidence, and must not be concealed or threshold-weakened.

### Generated-artifact consistency
`requirements/atlas01_config.json` (sha256 `83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8`) is the single source of truth. Generated files carry this hash:
- `robot-description/urdf/atlas01.urdf` — unchanged, matches config
- `simulation/mujoco/atlas01.xml` — unchanged, matches config
- `mechanical/cad/atlas01_cad_spec.json` — unchanged, matches config
- `tests/test_models.py` (drift test) passes as part of the 190-test suite.

No canonical configuration or generated model was changed in this session.

---

## 5. Outstanding issues — owner and next action

| # | Issue | Owner | Next action |
|---|---|---|---|
| 1 | Mission 005 A1–A5 recommendations are proposed, not approved | Coordinator (this agent) / User | Present decision register for approval; no config change until approved |
| 2 | R-08 self-collision remains open (46 contacts, ~0.07 m penetration at zero pose) | Simulation lead | Classify overlaps; decide whether to propose geometry corrections or only document |
| 3 | Evidence-integrity weaknesses E1–E4 (run ID, overwrite protection, incomplete-run detection, git provenance in evidence JSONs) | Tooling lead | Implement fixes in `experiments/runner/evidence.py` + wire `scripts/provenance.py` gates |
| 4 | K1-T05 validation run (acceptance gate) | Software Engineer | Run full K1 world-database suite in CI after Task 4 review (done — 46 passed) |
| 5 | Mission 006: Mission 003 + 004 already merged into `mission-006`; F5/F6 failures preserved | Integration lead | Comparison report complete (`documentation/mission_006_comparison.md`); no thresholds weakened |

### Acceptance criteria status
- ✅ All world-database entries pass automated validation (46/46).
- ✅ Evidence-integrity audit has no unexplained critical gaps (weaknesses E1–E4 documented with proposed fixes).
- ✅ All five architecture decisions (A1–A5) plus collision policy R-08 have documented recommendations.
- ✅ Every outstanding issue has an owner and next action (table above).
- ✅ No canonical configuration or generated model has been changed (only `factory.json` JSON escaping fixed).

---

**Bottom line:** The K1 engineering baseline is established at `main @ f009781`. The world-database test suite is green (46/46). The evidence-integrity architecture has documented, fixable gaps but no unexplained critical failures. Mission 005's A1–A5 decisions are resolved on paper as recommendations only — none require or have received a configuration change. The robot remains a 25-DoF provisional digital prototype at 47.30 kg / 55.0 kg budget, with floor-only collision and self-collision (R-08) open.
