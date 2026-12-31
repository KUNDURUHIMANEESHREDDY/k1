# K1-M10-A - Independent Acceptance Review of the MuJoCo Training-Interface Implementation

- Reviewer: Agent 1 (A1), independent acceptance reviewer - read-only review; no implementation files modified.
- Date: 2026-12-30
- Implementation under review: `simulation/training/mujoco_env.py` (A2), exported by `simulation/training/__init__.py`, tested by `tests/test_mujoco_training_env.py` (A2).
- Contract under review: `docs/K1/ai_training_interface_spec.md` (PROPOSED), sections 2, 3, 4, 6, 7.
- Scope of this review: interface acceptance only. No standing, balance, walking, or manipulation experiments were performed. Zero-action and single-joint probe steps used for verification do not establish any control capability.
- Conventions applied (verbatim): "A simulation is not physical validation." Canonical config (`requirements/atlas01_config.json`) is read-only; generated files carry the config sha256 and `tests/test_models.py` fails on drift; all K1 work is additive-only; provisional != manufacturing-ready; UTF-8 no BOM, LF endings.

Verdict summary: **REVIEWABLE_WITH_LIMITATIONS** (detail in sections 6-7). Not PASS, because two spec-level safety items remain unresolved (section 5, L1-L2). Not FAIL, because all eight acceptance criteria as charged are met, five cleanly and three with stated limitations.

---

## 1. Implementation review

### 1.1 Files and structure

- `simulation/training/mujoco_env.py` - one class, `MuJoCoTrainingEnv`, 695 lines. Module docstring (lines 1-52) states the contract source (spec sections 2/3/4/6), the provisional status of actuation and sensors, and an explicit list of unresolved PROPOSED decisions. This self-disclosure is accurate against the code (verified below) and is a strength of the submission.
- `simulation/training/__init__.py` - re-exports only `MuJoCoTrainingEnv` (16 lines). No other public surface is introduced; no existing file is modified by the package.
- `tests/test_mujoco_training_env.py` - 25 tests (A2). Reviewed independently in section 3; A1 did not rely on these tests as the sole acceptance basis.

### 1.2 Construction and model binding

- Defaults resolve repo-root-relative paths from `__file__`: MJCF `simulation/mujoco/atlas01.xml`, config `requirements/atlas01_config.json` (lines 62-70, 153-156). Loading is `MjModel.from_xml_path` + `MjData` (lines 158-159). A grep of the file for `open(`, `write`, `save`, `to_xml`, `from_xml_string` returns no matches: the wrapper contains no file-writing path at all.
- All robot numbers come from the config via `scripts/atlas_core` (`load_config`, `config_sha256`, `root_height_offset`); nothing is duplicated. Joint order, limits, `torque_max_nm`, and `velocity_max_rad_s` are read per joint at construction (lines 207-260).
- Construction-time validation is thorough: exactly 25 config hinge joints; each joint exists in the MJCF and is a hinge; each `{joint}_actuator` exists, is joint-transmission, and drives its named joint; `model.nu == 25`; actuator name order matches `config.joints` order; floor geom, collision foot geoms, and the four numeric sensors (`imu_torso_acc`, `imu_torso_gyro`, `foot_contact_left`, `foot_contact_right`) must exist, else `ValueError` (lines 199-315). Two minor robustness gaps, neither triggered by the canonical model: body ids for `torso_link`/feet are stored without a `< 0` check (lines 279-281), and sensor dims are read but not asserted equal to the expected 3/3/1/1 (lines 301-315). See L8.
- Reproducibility metadata is captured at construction from the loaded model/config (lines 183-195): config sha256, MuJoCo version, timestep, gravity magnitude, integrator name, floor friction, `simulation_only: True`. Values are read from the model, not hard-coded, so drift between config and MJCF would surface here.

### 1.3 reset()

`reset(options=None)` (lines 336-415) implements spec section 3.1: `mj_resetData`, root free joint set to `[0, 0, root_height_offset]` with unit quaternion `(1,0,0,0)`, `qvel` zeroed, hinged joints at 0 rad, optional PROPOSED `initial_pose` validated for shape (25,), finiteness, and position limits, then `mj_forward`. Returns `(observation, info)` where info adds `reset`, `reset_semantics`, `seed`, `scenario_id`, `initial_pose`. The seed is stored and a `numpy` RNG is created, but the RNG is never consumed anywhere in the file - reproducibility rests on deterministic reset, not on seeded randomness (see L8). Seed type is not validated (a string seed raises `TypeError` from `default_rng`, probed in section 3.3).

### 1.4 step()

`step(action)` (lines 419-485) flow: `_validate_action` -> write `data.ctrl[act_ids]` -> one `mj_step` -> observation assembly -> termination/truncation evaluation -> reward -> info with per-step metrics. One `mj_step` per call at the model timestep (0.002 s) matches spec section 3.1; A1 probe confirmed `data.time` advances 0.002 per step.

- Observation assembly (lines 514-577) reads hinge qpos/qvel by resolved addresses, root qpos/qvel segments, IMU and touch values from `data.sensordata` by resolved sensor addresses. Scalar fields: `torso_tilt` from `arccos(xmat[2,2])` of `torso_link`; foot contacts as `sensordata > 0.0` booleans. Pelvis indices `qpos[0:3]`/`[3:7]`/`qvel[0:6]` assume the root is the first joint - true for the canonical model (verified in section 4), fragile in general (L8).
- Termination (lines 611-625): pelvis_z below fall threshold, joint-limit violation above tolerance, any non-foot floor contact, **or non-finite qpos/qvel/ctrl**. The first three map to spec section 4.2; the fourth is added semantics not in section 4.2 (L6). Truncation: `step_count >= max_episode_steps` (line 445). Terminated and truncated can both be `True` (probed; spec silent on precedence, L6).
- Reward (lines 627-657): weighted sum of the six section 4.1 terms with concrete placeholder weights `{r_upright 1.0, r_height 1.0, r_progress 0.5, r_effort 0.1, r_contact 0.5, r_limits 1.0}` (lines 88-95). `r_contact` is binary both-feet (proposed form was contact fraction plus foot-slip penalty) and `r_limits` is violation-magnitude only (proposed form included proximity) - simplifications beyond the spec text, L5.
- Info (lines 448-484) carries the section 3.1 metric names: `pelvis_z_m`, `torso_tilt_rad`, contact flags, `max_utilisation`, commanded/applied torque maxima, joint-limit violation, `max_hinge_speed_rad_s`, `max_command_excess_nm` (hard-coded 0.0, truthful because actions are validated), `max_applied_excess_nm`, `timestep_s`, `time_s`, `step`, `terminated`, `truncated`, `reward`. Missing versus spec section 6.2: the metric `max_hinge_speed_excess_over_velocity_max_rad_s` is not reported (L2).
- Introspection helpers `action_space()` / `observation_space()` return plain dicts documenting shapes/units/limits (lines 677-695). The class does not subclass `gymnasium.Env` and `reset()` takes the seed inside `options` rather than as a Gymnasium `seed=` keyword. Spec section 3 defines exactly this `reset(options=None)` signature and calls the contract "gymnasium-style", so this conforms to the spec as written; downstream trainer code expecting a real Gymnasium API would need an adapter (noted, not scored against A2).

### 1.5 Action validation

`_validate_action` (lines 489-510) rejects, with `ValueError`: non-1-D or wrong-length shapes; non-finite (NaN/+/-Inf) values; any component with `|action| > torque_max_nm` (boundary equality allowed). Validation precedes any state mutation: A1 probe confirmed rejected actions do not advance `step_count` or `data.time`. Conversion via `np.asarray(action, dtype=float)` occurs before checks, which admits exotic-but-coercible inputs: complex arrays (imaginary part silently discarded, `ComplexWarning`), numeric strings, and booleans are all accepted (probed, section 3.3; L3).

---

## 2. Spec conformance

Criterion-by-criterion against the eight charged acceptance criteria and spec sections 2/3/4/6/7. "PASS" here means independent verification by A1 (probe + tests + code reading), not merely A2's tests passing.

| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | API: `reset()`/`step()` conform to spec §3 signatures and semantics | PASS | Signatures and returns match §3.1 exactly: `reset(options=None) -> (observation, info)`; `step(action) -> (observation, reward, terminated, truncated, info)`. Seed/scenario/initial_pose via `options` per §3.1. One `mj_step` per `step()` at 0.002 s (time probe). step-before-reset is undefined by the spec and works only incidentally via model `qpos0` (L6). |
| 2 | Model: loads canonical `simulation/mujoco/atlas01.xml` read-only, never writes it | PASS | Default path resolves to the canonical MJCF; config via `atlas_core.load_config`. No write path exists in the file (grep, §1.2). Config and MJCF sha256 unchanged across A1 probe operations (§4). Note: constructor accepts alternate paths; the canonical default is what tests/probes exercised - caller-supplied paths are the caller's responsibility. |
| 3 | Interface: exactly 25 actuated joints and 25 actuators | PASS | Probe: `nu=25, njnt=26 (1 free root + 25 hinge), nq=32, nv=31`. Code additionally asserts config hinge count = 25, actuator count = joint count, name/order/transmission match (§1.2). |
| 4 | Reset: reproducible initial state, documented semantics | PASS | Zero pose, pelvis z = 0.9000000000000001 m at reset (probe), unit quaternion, zero velocities; A2 test `test_reset_reproducible_initial_state` passes and A1 accepts the mechanism on code reading (`mj_resetData` + fixed pose is seed-independent deterministic). `reset_semantics` string documents the pose in info. Minor: seed RNG unused, seed type unvalidated (L8). |
| 5 | Step: action validation, simulation advancement, returned observations | REVIEWABLE_WITH_LIMITATIONS | Advancement and shapes conform (§2.1 O1-O11; numeric vector 69 = 25+25+3+4+3+3+3+3). Deviations: torso tilt is an unsigned `arccos` proxy from body orientation, not the spec's bridge-derived signed IMU tilt (§2.1 O9; L4); sensors are raw `sensordata` with no §1.2 imperfection pipeline (that step is "optional" in the spec; L7); foot-contact threshold `> 0.0` is implementer-chosen where the spec is silent (L6); non-finite-state termination and simultaneous terminated+truncated are added/undefined semantics (L6). Validation itself is criterion 6. |
| 6 | Safety: reject malformed/non-finite/out-of-range actions with ValueError | REVIEWABLE_WITH_LIMITATIONS | Core cases PASS: wrong shape, NaN, +/-Inf, out-of-range (both signs) rejected with `ValueError`, no time/step advancement, exact-limit values allowed. Two qualifications: (a) rejection **deviates from spec §6.1/§6.4**, which prescribe clipping `command[i] = clip(...)` - the implementation follows the charged acceptance criterion ("reject ... with ValueError") and documents the choice (module docstring lines 33-35), but the spec text was not amended (L1). (b) Exotic coercible inputs (complex, numeric strings, bools) are accepted rather than rejected as malformed (L3). Additionally, the §6.2 velocity-limit guard (zero torque driving a joint past `velocity_max_rad_s` at its limit) is **not implemented** - probed hinge speed 8.74 rad/s vs 6.0 rad/s neck max under sustained max torque (L2). |
| 7 | Integrity: canonical hash unchanged (`generate_models.py --check`) | PASS | `--check` exits 0, all 3 generated files match config sha256 (prefix `83f65fb7d012` as printed). A1 probe: config and MJCF hashes identical before/after reset/step/rejection operations. `tests/test_models.py`: 15 passed. See §4. |
| 8 | Regression: existing suite + new tests pass | PASS | `tests/test_mujoco_training_env.py`: 25 passed. Full `tests/`: 253 passed (includes the 25 new tests and `tests/test_models.py`). Exact commands/results in §3. |

Spec sections without findings: §3.2 episode configuration values all match the model/config actually loaded (timestep 0.002, gravity 9.81, `implicitfast`, friction [1.0, 0.5, 0.1] - probed from `model.opt` and `repro_info`); §3.3 reproducibility fields are all present in info (config sha256, MuJoCo version, timestep, seed when provided, `simulation_only: true`); §7.2 Isaac Lab is correctly not claimed (empty directory, no compatibility asserted). `max_episode_steps=5000` mirrors `nominal.json` as the spec proposes; `fall_threshold_m=0.40` is an implementer-chosen concrete value for a spec item marked "TBD" - labeled PROPOSED in code, correctly not tuned against results, but it is invented semantics that must be frozen before any evaluation use (L5).

---

## 3. Test execution evidence

### 3.1 Commands run by A1 (exact) and results

Environment: Python 3.11.9, MuJoCo 4.2.0, NumPy 2.4.6, Windows (repo checkout at `C:\Users\himan\Downloads\robs`).

| Command | Result |
|---|---|
| `python -m pytest tests/test_mujoco_training_env.py -q` | **25 passed in 0.95s** |
| `python -m pytest tests/ -q` | **253 passed in 148.38s** (exit 0). The previously reported ~540s full-suite time did not recur; the full suite was feasible and was run complete, including the 25 new tests. No subsetting was needed. |
| `python -m pytest tests/test_models.py -q` | **15 passed in 0.40s** (model-drift guard, run separately to name the result explicitly) |
| `python scripts/generate_models.py --check` | **exit 0** - "up to date: 3 generated files match config sha256 83f65fb7d012..." |

### 3.2 What A2's 25 tests establish (reviewed, not re-trusted blindly)

Model binding (nu/njnt/nq/nv, timestep/gravity/integrator, friction vs config, ctrlrange vs `torque_max_nm`); action/observation space shapes and limits; zero-pose reset values; reset reproducibility bit-exact across steps; reproducibility metadata contents; `initial_pose` acceptance and out-of-limit rejection; zero-action step validity, time advancement (0.002/0.004), observation shapes/dtypes/finiteness; rejection of wrong-shape, NaN, +/-Inf, and out-of-range actions with exact-limit acceptance; fall termination (via raised threshold), joint-limit termination (via direct qpos perturbation), truncation at `max_episode_steps=1`; per-step info metric presence; config-hash stability across operations.

Gaps in test coverage (none block acceptance; each was probed independently by A1 where feasible): no complex/string/bool action cases; no velocity-guard test (the guard does not exist, L2); no torso-tilt value check against the sensor bridge (tilt is only shape/zero-checked, L4); no sensor-value validation against `sensor_models.py` (shapes and finiteness only); no step-before-reset, term+trunc precedence, bad-seed-type, or alternate-model-path cases (L6, L8).

### 3.3 A1 independent probe (beyond A2's tests)

A throwaway stdin probe exercising the public API directly. Salient results:

- Model: `nu=25, njnt=26, nq=32, nv=31, nsensor=4`; timestep 0.002; gravity `[0, 0, -9.81]`; integrator `mjINT_IMPLICITFAST`; sensor dims `{imu_torso_acc: 3, imu_torso_gyro: 3, foot_contact_left: 1, foot_contact_right: 1}`.
- Reset: pelvis z 0.9000000000000001, tilt 0.0, contacts False/False; info seed/scenario/`simulation_only`/timestep/gravity/integrator/friction all as spec §3.3. First zero-action step: `data.time` 0.002, reward -3.92e-05 (finite), not terminated/truncated. (This is an interface probe, not a standing result; no control claim is made or implied.)
- Rejections leave state untouched (step_count and time unchanged): negative out-of-range, -Inf, scalar, ragged list, None elements - all `ValueError`.
- **Accepted as valid (findings):** complex action `[1j, 0, ...]` - accepted with `ComplexWarning`, imaginary part discarded; numeric-string array - accepted; boolean array - accepted. (L3)
- `step()` before any `reset()` on a fresh env: accepted, pelvis z 0.89996 after one step, not terminated - i.e., it silently relies on model `qpos0`, semantics the spec does not define. (L6)
- Simultaneous termination+truncation: with `max_episode_steps=1` and fall threshold 0.95, one step returns `terminated=True, truncated=True`. Spec silent on precedence. (L6)
- Bad seed type (`seed="abc"`): raises `TypeError`, not `ValueError`. (L8)
- **Velocity guard absent:** neck held at max torque (5.0 N*m) for 50 steps reached `max_hinge_speed_rad_s` 8.74 vs neck `velocity_max_rad_s` 6.0, with no torque zeroing; the §6.2 excess metric key is absent from info. (L2)
- Hashes of `requirements/atlas01_config.json` and `simulation/mujoco/atlas01.xml` identical before and after all probe operations.

---

## 4. Canonical model integrity

- `python scripts/generate_models.py --check` -> exit 0: "up to date: 3 generated files match config sha256 83f65fb7d012..." (prefix as printed by the tool). Generated artifacts (URDF, MJCF, CAD spec) are in sync with the canonical config; no drift.
- A1 probe computed sha256 of `requirements/atlas01_config.json` and `simulation/mujoco/atlas01.xml` before and after construction + reset + steps + rejected actions: both unchanged.
- Code inspection: the wrapper performs no writes of any kind (grep evidence, §1.2); the MJCF is loaded via `MjModel.from_xml_path` only. In-memory `MjData` mutation does not touch disk files.
- `git status --porcelain` at review time shows no modification to any canonical file (config, MJCF, URDF, CAD spec). The only tracked modification in the tree is the pre-existing, unrelated `.opencode/state/current_plan.md`; `simulation/training/`, `tests/test_mujoco_training_env.py`, and `docs/K1/` are untracked/pre-existing worktree content. A1 created no file other than this report.
- `tests/test_models.py` (the repo drift guard) passes standalone (15 passed) and as part of the full suite.

Integrity verdict: **PASS** - criterion 7 satisfied independently of A2's tests.

---

## 5. Limitations and blockers

Severity scale: High = blocks M10-A acceptance; Moderate = must be resolved or formally accepted before the affected claim/use; Low = fix opportunistically; Info = documented repo-wide condition. "Blocks M10?" refers to the K1-M10-A acceptance gate for this interface workstream.

| ID | Limitation / deviation | Severity | Blocks M10-A? |
|---|---|---|---|
| L1 | **Clip vs reject conflict.** Spec §3.1 step 2 and §6.1/§6.4 prescribe clipping actions to `+/-torque_max_nm`; the implementation rejects out-of-range actions with `ValueError`, following the charged acceptance criterion 6. Fail-fast rejection is the safer semantics and is documented in the module docstring, but the spec text now contradicts the code. Downstream trainer code written against the spec's clip semantics would crash on out-of-range actions instead of receiving clipped ones. | Moderate | **No** - criterion 6 as charged mandates rejection. Blocks a clean spec-conformance PASS until the spec owner amends §6.1/§6.4 (recommended) or directs a clip implementation. Must be resolved before the contract is frozen for trainer integration. |
| L2 | **§6.2 velocity guard not implemented.** No at-limit speed guard zeroing torque that would drive a joint past `velocity_max_rad_s`; the scenario metric `max_hinge_speed_excess_over_velocity_max_rad_s` is not reported. Probed excess: 8.74 vs 6.0 rad/s (neck, sustained max torque). MuJoCo actuator force ranges still bound applied torque, so this is a missing proposed guard, not an unbounded-actuation hazard. | Moderate | **No** - §6.2 is explicitly PROPOSED ("Proposed guard"). Blocks any claim that §6 safety is fully implemented; implement or formally defer in the spec before saturated-torque training/evaluation runs. |
| L3 | **Malformed-action coercion gaps.** `np.asarray(dtype=float)` accepts complex (imag discarded), numeric strings, and booleans instead of rejecting them as malformed. All ordinary malformed cases (shape, NaN, +/-Inf, ragged, None, scalar) are correctly rejected with `ValueError` and no state advancement. | Low | No. Fix with an explicit kind/dtype check before trainer integration; add tests. |
| L4 | **Torso tilt is an unsigned proxy.** `arccos(xmat[2,2])` in [0, pi] from `torso_link` orientation replaces the spec §2.1 O9 bridge-derived signed IMU tilt (deg->rad). Sign/direction information is lost. Reward uses `-|tilt|` so reward impact is nil today; any future tilt-based termination or evaluation metric would be affected. Documented as provisional in code. | Low | No. |
| L5 | **PROPOSED constants concretized.** Reward weights (1.0/1.0/0.5/0.1/0.5/1.0), fall threshold 0.40 m, and simplified `r_contact`/`r_limits` forms are implementer choices where the spec says TBD/PROPOSED. They are labeled PROPOSED in code and fixed as constants (good - they cannot drift silently), but they are unvalidated placeholders. Per spec §3.3/Mission 007 discipline they must be frozen before any evaluation and never tuned after seeing results. | Moderate for any future evaluation use; Low for interface acceptance | No for M10-A interface acceptance. Blocks any evaluation/performance claim until pre-registered - none is made here. |
| L6 | **Invented/undefined semantics where the spec is silent:** non-finite-state termination (not in §4.2); terminated+truncated may co-fire; step-before-reset accepted via `qpos0`; foot-contact threshold `> 0.0`. Each is individually reasonable; collectively they are undocumented contract surface. | Low | No. Spec owner should ratify or amend at spec freeze. |
| L7 | **Raw sensors; cameras absent.** No §1.2 sensor-imperfection pipeline (noise/bias/dropout/latency) is applied - the spec marks that step optional, so absence is conforming, but observations are ideal model readings. O12/O13 camera images are absent ("requires future implementation" per spec §2.1) and correctly excluded from the observation and from the 69-float numeric size. | Info | No - both are spec-sanctioned states. |
| L8 | **Robustness minors:** seed RNG created but never used; seed type unvalidated (`TypeError` on string); pelvis qpos/qvel indices hard-coded `[0:7]` assuming root-first layout; `torso_link`/foot body ids and sensor dims not asserted at construction. All verified harmless against the canonical model today. | Low | No. |
| L9 | **Provisional hardware parameters.** Actuation remains `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS` (no supplier data, no hardware selected) and sensor models provisional (`supplier_data = False`), per config - accurately disclosed in the module docstring. Provisional != manufacturing-ready. | Info (repo-wide) | No for this simulation interface; blocks any hardware/manufacturing claim (none made). |

No High-severity findings. No finding blocks M10-A acceptance under the charged criteria; L1 and L2 block a clean PASS today.

---

## 6. Acceptance decision per workstream

Labels: PASS / REVIEWABLE_WITH_LIMITATIONS / FAIL / NOT_REVIEWABLE.

| Workstream | Label | Basis |
|---|---|---|
| Environment API (`reset()`/`step()` contract, §3) | **PASS** | Signatures, returns, metadata, single-step semantics all conform (§2 criterion 1). Undefined corners are tracked as L6 under safety/contract surface, not API shape. |
| Observation & action spaces (§2) | **REVIEWABLE_WITH_LIMITATIONS** | Shapes/units/order conform (69-float numeric vector; 25-torque action). Limitations: unsigned tilt proxy (L4), raw sensors and absent cameras (L7, spec-sanctioned). |
| Canonical model loading & integrity | **PASS** | Read-only load of canonical MJCF, no write path, `--check` clean, hashes stable (§4). |
| Reset & reproducibility (§3.3) | **PASS** | Deterministic zero pose, full metadata, bit-exact reproducibility test passes. Minors in L8 do not affect the outcome. |
| Safety: action validation (§6) | **REVIEWABLE_WITH_LIMITATIONS** | Rejection semantics pass criterion 6 but contradict spec §6.1 clip text (L1); §6.2 velocity guard absent (L2); exotic-input coercion (L3). |
| Reward & termination (§4) | **REVIEWABLE_WITH_LIMITATIONS** | All six proposed terms and all four proposed signals present and functional; concrete values are PROPOSED placeholders with two simplified terms and one added termination (L5, L6). No evaluation claim is supportable yet. |
| Tests & regression | **PASS** | 25/25 new tests; 253/253 full suite; drift guard green (§3). Coverage gaps enumerated in §3.2 do not change the regression verdict. |
| Isaac Lab backend (§7.2) | **NOT_REVIEWABLE** | `IsaacLab/` is an empty directory; the spec claims no compatibility and none was tested. Out of scope for M10-A; not a failure. |

No workstream is FAIL.

---

## 7. Overall M10-A verdict

**REVIEWABLE_WITH_LIMITATIONS**

Rationale: all eight charged acceptance criteria are independently met - criteria 1, 2, 3, 4, 7, 8 cleanly; criteria 5 and 6 with the limitations above. The implementation is a faithful, well-validated realization of the proposed contract over the canonical read-only model, with honest in-code disclosure of its PROPOSED placeholders. It is not a clean PASS because (a) the spec's mandated action clipping (§6.1/§6.4) contradicts the implemented (and criterion-mandated) rejection semantics, and (b) the proposed §6.2 velocity guard is absent. Neither item is a code defect against the criteria A2 was given; both are contract-freeze items for the Coordinator/spec owner.

Conditions to upgrade to PASS:

1. Amend spec §3.1/§6.1/§6.4 to ratify reject-with-`ValueError` semantics (recommended - fail-fast is safer than silent clipping), or direct A2 to implement clipping. One of the two texts must change; code and spec cannot both stand.
2. Implement the §6.2 at-limit velocity guard plus the `max_hinge_speed_excess_over_velocity_max_rad_s` info metric, or formally defer §6.2 in the spec with a tracked successor task.
3. Reject non-real action dtypes (complex, string, bool) explicitly in `_validate_action` and add tests (L3).
4. Record the PROPOSED constants (reward weights, 0.40 m fall threshold, 5000-step horizon) as frozen pre-registration before any evaluation use (L5).

Boundary of this verdict: interface acceptance only. This review establishes no standing, balance, locomotion, grasping, or manipulation capability, no reward quality claim, and no physical validation of any kind. A simulation is not physical validation. Provisional actuation/sensor parameters remain provisional; nothing here is manufacturing-ready or hardware-ready.
