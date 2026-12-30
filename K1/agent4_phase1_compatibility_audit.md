# K1 Agent 4 — Phase 1 Compatibility Audit

**Project:** K1 (formerly ATLAS-01) — Robotics Intelligence & AI workstream
**Phase:** 1 — Model compatibility and joint/actuator mapping
**Status:** Report for review (no implementation yet)
**Branch:** `main` (clean working tree at `f009781`)
**Date:** 2026-12-29

---

## 1. Purpose

Port and assess the existing `robs/` prototype (locomotion, vision, grasp, sim loop) against the canonical K1 MJCF model (`simulation/mujoco/atlas01.xml`). This audit identifies what can be reused, what must be rewritten, what the canonical model lacks, and what would require canonical-model changes. No IK, walking, perception, or grasping code is implemented in this phase.

## 2. Binding conditions

| # | Condition | How this report honors it |
|---|-----------|---------------------------|
| 1 | K1 is the project name; remove ATLAS naming in new docs/interfaces | This report uses K1 throughout; references to the canonical config/file paths are factual, not naming |
| 2 | `requirements/atlas01_config.json` remains canonical; no config/URDF/MJCF changes without approval | No generated files are modified; required canonical changes are listed only, not made |
| 3 | Preserve the existing `robs/` prototype; do not delete or overwrite | Prototype files are treated as read-only reference; nothing under `robs/` is changed |
| 4 | Keep simulation results separate from physical validation | All results described are simulated only |
| 5 | Preserve Mission 003 and Mission 004 failures; do not weaken thresholds | No existing thresholds or evidence are touched |
| 6 | No commits, pushes, or merges without authorization | No git changes are made by this report |
| 7 | Every phase needs tests and an evidence report before the next | Phase 1 tests and evidence format are proposed here; implementation waits for review |

## 3. Models compared

| | Canonical K1 model | `robs/` prototype model |
|---|---|---|
| File | `simulation/mujoco/atlas01.xml` | `robs/models/humanoid.xml` |
| Source | Generated from `requirements/atlas01_config.json` (sha256-checked) | Hand-authored prototype (unrelated to K1 per README) |
| Joints | 26 (1 root free + 25 actuated) | 13 (1 root free + 12 actuated) |
| Actuators | 25 torque motors | 4 root motors + 12 position servos |
| Root actuation | Free joint only (damping=2.0); no translation/orientation actuators | `root_x`, `root_y` force motors; `root_roll`, `root_pitch` torque motors |
| Leg DoF per side | 6 (hip_yaw, hip_roll, hip_pitch, knee_pitch, ankle_pitch, ankle_roll) | 3 (hip, knee, ankle) |
| Arm DoF per side | 5 (shoulder_pitch, shoulder_roll, shoulder_yaw, elbow_pitch, wrist_roll) | 2 (shoulder, elbow) |
| Waist | 1 (waist_yaw) | None |
| Neck | 2 (neck_yaw, neck_pitch) | 1 (neck) |
| Cameras | `camera_head_left`, `camera_head_right` (head-mounted) | `head_cam` (single, head-mounted) |
| Sensors | `imu_torso_acc`, `imu_torso_gyro`, `foot_contact_left`, `foot_contact_right` (touch) | `torso_acc`, `torso_gyro` |
| Sites | `imu_torso_site`, `foot_contact_right_site`, `foot_contact_left_site` | `imu_site`, `camera_site`, `grasp_site` |
| Pelvis/hip height | z = 0.9 m | Torso at z = 0.95 m |
| Grasp site | None | `grasp_site` on right hand |
| Block/shelf scene | None (robot only) | Built dynamically in `robs/scene.py` |

## 4. Joint mapping (prototype → canonical)

Prototype joint names are simplified 3-DoF-per-leg / 2-DoF-per-arm names. Canonical joint names follow the config allocation (12 legs + 10 arms + 1 waist + 2 neck). There is **no exact name match**; mapping is anatomical/functional.

### Legs (6 DoF per side in canonical vs 3 in prototype)

| Prototype | Canonical (right) | Canonical (left) | Notes |
|---|---|---|---|
| `right_hip` / `left_hip` | `right_hip_pitch` / `left_hip_pitch` | | Prototype hip maps to hip_pitch (sagittal swing). Canonical adds hip_yaw and hip_roll per leg. |
| `right_knee` / `left_knee` | `right_knee_pitch` / `left_knee_pitch` | | Direct functional match (1:1). |
| `right_ankle` / `left_ankle` | `right_ankle_pitch` / `left_ankle_pitch` (+ `_roll`) | | Prototype ankle maps to ankle_pitch; canonical adds ankle_roll per leg. |
| — | `right_hip_yaw`, `right_hip_roll` | `left_hip_yaw`, `left_hip_roll` | No prototype counterpart; extra canonical DoFs. |
| — | `right_ankle_roll` | `left_ankle_roll` | No prototype counterpart; extra canonical DoFs. |

**Leg joint limits (canonical, rad):**

| Joint | Range | Prototype range | Compatible? |
|---|---|---|---|
| `right_hip_pitch` / `left_hip_pitch` | -0.52 to 2.09 | -0.8 to 0.8 | Partially — prototype range is narrower and shifted |
| `right_knee_pitch` / `left_knee_pitch` | 0 to 2.35 | -1.2 to 0 | Opposite sign convention; prototype knee negative = flexed, canonical positive = flexed |
| `right_ankle_pitch` / `left_ankle_pitch` | -0.79 to 0.44 | -0.5 to 0.5 | Mostly compatible |
| `right_hip_yaw` / `left_hip_yaw` | -0.61 to 0.61 | — | New |
| `right_hip_roll` / `left_hip_roll` | -0.35 to 0.79 | — | New |
| `right_ankle_roll` / `left_ankle_roll` | -0.44 to 0.44 | — | New |

### Arms (5 DoF per side in canonical vs 2 in prototype)

| Prototype | Canonical (right) | Canonical (left) | Notes |
|---|---|---|---|
| `right_shoulder` / `left_shoulder` | `right_shoulder_pitch` | `left_shoulder_pitch` | Functional match for sagittal motion; canonical adds shoulder_roll and shoulder_yaw |
| `right_elbow` / `left_elbow` | `right_elbow_pitch` | `left_elbow_pitch` | Direct functional match (1:1) |
| — | `right_shoulder_roll`, `right_shoulder_yaw`, `right_wrist_roll` | `left_shoulder_roll`, `left_shoulder_yaw`, `left_wrist_roll` | No prototype counterpart |

**Arm joint limits (canonical, rad):**

| Joint | Range | Prototype range | Compatible? |
|---|---|---|---|
| `right_shoulder_pitch` / `left_shoulder_pitch` | -0.87 to 2.79 | -1.5 to 1.5 | Partially — canonical range much wider |
| `right_elbow_pitch` / `left_elbow_pitch` | 0 to 2.53 | 0 to 2.5 | Compatible |
| `right_shoulder_roll` / `left_shoulder_roll` | -0.35 to 2.62 | — | New |
| `right_shoulder_yaw` / `left_shoulder_yaw` | -1.22 to 1.22 | — | New |
| `right_wrist_roll` / `left_wrist_roll` | -1.57 to 1.57 | — | New |

### Torso / head

| Prototype | Canonical | Notes |
|---|---|---|
| `neck` | `neck_yaw` + `neck_pitch` | Prototype has 1 DoF (yaw-like); canonical has 2 |
| — | `waist_yaw` | No prototype counterpart; new |

## 5. Actuator mapping (prototype → canonical)

### Actuator type mismatch (critical)

| Prototype | Type | Canonical | Type |
|---|---|---|---|
| `right_hip_pos` … `left_ankle_pos` | Position servo (kp/kv, ctrlrange in rad) | `right_hip_pitch_actuator` … `left_ankle_roll_actuator` | Torque motor (ctrlrange in N·m) |
| `right_shoulder_pos`, `right_elbow_pos`, … | Position servo | `right_shoulder_pitch_actuator` … `left_wrist_roll_actuator` | Torque motor |
| `neck_pos` | Position servo | `neck_yaw_actuator`, `neck_pitch_actuator` | Torque motor |
| `root_x`, `root_y` | Force motor | None | **Missing in canonical** |
| `root_roll`, `root_pitch` | Torque motor (about root X/Y) | None | **Missing in canonical** |

**Implication:** The prototype's `walk_to()` returns **joint-position targets** meant for position servos. The canonical model exposes **torque motors only**, so a ported walking controller must compute torque commands (e.g., PD on position error using config gains, mirroring `control/standing.py`'s `StandingController.compute()`), not raw position targets. The existing prototype IK likewise emits joint angles, which must be converted to torque commands.

### Actuator name convention

- Prototype: `<joint>_pos` for position servos; `root_roll`/`root_pitch`/`root_x`/`root_y` for root actuation.
- Canonical: `<joint>_actuator` for all 25 torque motors; no root translation/orientation actuators.

The canonical actuator naming is predictable (`{joint_name}_actuator`), so a ported controller can resolve actuators by name from the config joint list, exactly as `control/standing.py` already does.

### Actuator limits (canonical, N·m)

| Joint | ctrlrange | Prototype servo ctrlrange |
|---|---|---|
| `right_hip_pitch_actuator` / `left_hip_pitch_actuator` | -150 to 150 | -0.8 to 0.8 (rad) |
| `right_knee_pitch_actuator` / `left_knee_pitch_actuator` | -150 to 150 | -1.2 to 0 (rad) |
| `right_ankle_pitch_actuator` / `left_ankle_pitch_actuator` | -100 to 100 | -0.5 to 0.5 (rad) |
| `right_shoulder_pitch_actuator` / `left_shoulder_pitch_actuator` | -40 to 40 | -1.5 to 1.5 (rad) |
| `right_elbow_pitch_actuator` / `left_elbow_pitch_actuator` | -30 to 30 | 0 to 2.5 (rad) |
| `right_wrist_roll_actuator` / `left_wrist_roll_actuator` | -8 to 8 | — |

Units differ (N·m vs rad), confirming that prototype position targets cannot be written directly to canonical actuators.

## 6. Camera and sensor compatibility mapping

### Cameras

| Prototype | Canonical | Compatibility |
|---|---|---|
| `head_cam` (single, pos 0 0.06 0, xyaxes tilted down ~50°, fovy 60) | `camera_head_left` (pos 0.14 0.035 0.14, fovy 60), `camera_head_right` (pos 0.14 -0.035 0.14, fovy 60) | Functional match — stereo pair where prototype had monocular. Vision code using a single camera name must pick one (e.g., `camera_head_left`) or average both. Camera pose differs slightly (prototype at head center; canonical at 0.14 m lateral offset). |

### Sensors

| Prototype | Canonical | Compatibility |
|---|---|---|
| `torso_acc` (accelerometer at `imu_site`) | `imu_torso_acc` (accelerometer at `imu_torso_site`) | Functional match; different site/body names |
| `torso_gyro` (gyro at `imu_site`) | `imu_torso_gyro` (gyro at `imu_torso_site`) | Functional match; different site/body names |
| — | `foot_contact_left`, `foot_contact_right` (touch at foot sites) | **New in canonical** — usable for contact detection in standing/walking gates |
| — | `foot_contact_right_site`, `foot_contact_left_site` | **New sites** — contact points for foot-contact sensing |

## 7. Existing prototype reuse assessment

The prototype consists of 7 Python files. Each is assessed below.

| File | Role | Reusable parts | Must be rewritten for canonical model | Verdict |
|---|---|---|---|---|
| `robs/sim.py` | Timed MuJoCo step loop with passive viewer and `control_cb` | Loop structure, viewer management, `control_cb` pattern | None (model-agnostic) | **Reuse as-is** (can import) |
| `robs/locomotion.py` | `walk_to()` gait: leg joint-position targets per step | Gait state machine (lift/push phases), step-period timing, stop threshold, clamp-to-range logic | Joint names (`right_hip` → `right_hip_pitch`, etc.), output type (position targets → torque commands via PD), 6-DoF leg vs 3-DoF assumptions | **Port algorithm, rewrite interface** |
| `robs/vision.py` | `locate_object()`: color threshold + ray unprojection to resting plane | HSV thresholding, connected-components blob selection, pinhole ray math, plane intersection, camera-y-offset compensation | Camera name (`head_cam` → `camera_head_left`/`camera_head_right`), resting-plane z (0.72 → scene-dependent), no block in canonical model (block must be added to scene) | **Port algorithm, rewrite bindings** |
| `robs/grasp.py` | `grasp_sequence()`: approach/close/lift/hold/place/release state machine + 2-link IK | State machine, IK math (`_ik()` two-link in X-Z plane), grasp-requested/lift/place phases | Joint names (`right_shoulder` → `right_shoulder_pitch`, `right_elbow` → `right_elbow_pitch`), link lengths (0.27/0.24 → canonical link geometry), output targets (position → torque), no `grasp_site` in canonical model, no block object | **Port algorithm, rewrite bindings** |
| `robs/scene.py` | `build_scene()`: loads humanoid.xml, appends block and shelf | Scene-assembly pattern (insert bodies before `</worldbody>`) | XML source (prototype humanoid.xml → canonical atlas01.xml), block/shelf geometry must be defined for K1 scene | **Rewrite for canonical model** |
| `robs/run_sim.py` | `main()`: blends standing PD + locomotion + vision + grasp; runs 12 s | Control-blend pattern (standing + locomotion + grasp per step), end-of-run report | All model-specific IDs and actuator names; standing PD uses prototype root motors (absent in canonical) | **Rewrite for canonical model** |
| `robs/__init__.py` | Package marker | — | — | **Reuse** (empty) |

### Algorithms that port cleanly (model-independent)

- Two-link IK in `robs/grasp.py::_ik()` — pure trigonometry; only link lengths and joint ranges are model-specific.
- Gait state machine in `robs/locomotion.py::walk_to()` — phase timing and step logic; only joint names and output type are model-specific.
- Color-threshold + ray unprojection in `robs/vision.py::locate_object()` — pure CV/geometry; only camera name and resting plane are model-specific.
- Grasp state machine in `robs/grasp.py::grasp_sequence()` — phase transitions; only IK binding and target application are model-specific.

### Code that must be rewritten (model-dependent)

- All actuator ID resolution and `data.ctrl[...]` writes (position-servo IDs → torque-motor IDs).
- Standing PD: prototype uses `root_roll`/`root_pitch`/`root_x`/`root_y` motors; canonical has no root actuators, so torso orientation must be controlled through joint torques only (e.g., hip/ankle strategy, as in Mission 003's `RecoveryController`).
- Scene building: canonical model has no block, shelf, or grasp site; these must be added to a K1-specific scene XML.

## 8. Missing model elements and dependencies

The canonical K1 model, as generated, lacks several elements the prototype assumes:

1. **No grasp site.** `robs/grasp.py` writes to `grasp_site` on the right hand; canonical model has no sites named `grasp_site`. A manipulation-capable port needs a hand grasp site (or an equivalent hand-position read from a link).
2. **No block or shelf objects.** The prototype scene dynamically appends a block (free joint, green box) and shelf; canonical model loads robot only. A perception/grasping test scene must define these objects.
3. **No root translation/orientation actuators.** The prototype holds base x/y at (0,0) and torso upright via `root_x`/`root_y`/`root_roll`/`root_pitch` motors. Canonical relies on joint torques + root damping only. A ported standing controller must use the Mission 002 `StandingController` (joint PD) or a COM/ankle strategy (Mission 003 `RecoveryController`) rather than root actuation.
4. **Single vs stereo camera.** Prototype vision assumes one `head_cam`; canonical has `camera_head_left`/`camera_head_right`. Locate-object code must select one camera (or fuse both).
5. **No end-effector frame.** Canonical hands are rigid boxes with no dedicated grasp frame; IK targets must be computed from link positions (e.g., `right_hand_link`) rather than a grasp site.

## 9. Proposed file changes

All new files are additive; nothing under `robs/`, `control/`, `simulation/`, `scripts/`, or `tests/` is modified.

| Phase | File | Purpose |
|---|---|---|
| 1 | `K1/agent4_phase1_compatibility_audit.md` | This report (audit only) |
| 2 | `K1/agent4_ik.py` | Inverse-kinematics interface: joint-angle targets from end-effector pose, using canonical joint names and limits; unreachable-target handling |
| 2 | `tests/test_agent4_ik.py` | IK tests: valid commands within limits, unreachable targets return None / clamped |
| 3 | `K1/agent4_locomotion.py` | Ported walking controller: torque commands via PD on position error, canonical leg joint names, 6-DoF legs |
| 3 | `tests/test_agent4_locomotion.py` | Walking benchmarks: 10 m course, 80/100 trials target |
| 3 | `K1/agent4_standing.py` | Standing benchmark harness using `control.standing.StandingController` (no root actuators) |
| 3 | `tests/test_agent4_standing.py` | Standing: 95% success over 100 trials |
| 4 | `K1/agent4_vision.py` | Ported perception: color threshold + ray unprojection using `camera_head_left`/`camera_head_right` |
| 4 | `tests/test_agent4_vision.py` | Localisation accuracy on reproducible test scenes, 90% target |
| 5 | `K1/agent4_grasp.py` | Ported grasp state machine + IK, canonical arm joints, torque output |
| 5 | `tests/test_agent4_grasp.py` | Grasp success, 80% over 100 trials |
| 6 | `K1/agent4_pipeline.py` | Integrated perception → planning → control loop |
| 6 | `tests/test_agent4_pipeline.py` | End-to-end task completion, 80% target |
| 7 | `K1/agent4_robustness.py` | Noise / environmental variation sweeps |
| 7 | `tests/test_agent4_robustness.py` | Robustness report under sensor noise and terrain variation |
| 7 | `K1/agent4_performance_report.md` | Model-performance report (datasets + results) |

### Scene definition (new, additive)

A K1 test scene is needed for perception/grasping. Options:

- **Option A:** Build a K1 scene XML at runtime (like `robs/scene.py`) that loads `atlas01.xml` and appends a block + shelf + grasp site on the right hand. Additive, no canonical-file change.
- **Option B:** Add a grasp site and block/shelf to the canonical MJCF. Requires config/MJCF change — **not approved for Phase 1**.

**Recommendation:** Option A for Phase 1–6. Defer Option B to a future canonical-model change request.

## 10. Tests required before each phase gate

Per condition 7, each phase needs tests and an evidence report before the next begins:

| Phase | Gate criteria (from mission) | Test approach |
|---|---|---|
| 2 | Joint commands 100% valid within limits; IK handles unreachable targets | Unit tests on `K1/agent4_ik.py` against canonical joint limits; synthetic target sweep |
| 3 | Standing ≥95% over 100 trials; walking 80/100 on 10 m course | Deterministic simulation runs; compare against Mission 002/003 evidence |
| 4 | Localisation ≥90% accuracy on defined test dataset | Reproducible scenes with known block positions; error statistics |
| 5 | Grasping ≥80% over 100 trials | Grasp/lift/place trials on canonical model with block scene |
| 6 | Task completion ≥80% on predefined basic tasks | Integrated pipeline end-to-end runs |
| 7 | Robustness report under sensor noise and environmental variation | Noise injection on camera/IMU; terrain/friction variation; repeatability |

## 11. Canonical-model changes that may be needed (not made here)

The following would require changes to `requirements/atlas01_config.json` and regeneration of URDF/MJCF/CAD. **None are made in Phase 1; listed for a future change request.**

| Item | Why needed | Change required |
|---|---|---|
| Grasp site on right hand | Prototype `grasp.py` and any manipulation code need an end-effector frame | Add `<site name="grasp_site">` to `right_hand_link` in config links; regenerate MJCF |
| Root orientation actuators (`root_roll`, `root_pitch`) | Prototype standing PD uses root torque; canonical has none | Add root roll/pitch torque actuators to config actuation block; regenerate MJCF |
| Root translation actuators (`root_x`, `root_y`) | Prototype holds base x/y via root force; canonical has none | Add root x/y force actuators; regenerate MJCF |
| Single head camera | Prototype vision assumes one `head_cam`; canonical has stereo pair | Add/replace camera in config; regenerate MJCF (or select one camera in code) |

**Alternative (no canonical change):** Achieve equivalent behavior entirely in code — use joint PD for orientation (Mission 002/003 pattern), select `camera_head_left` for vision, compute hand position from `right_hand_link` instead of a grasp site. This avoids config/MJCF changes but sacrifices some prototype fidelity.

## 12. Dependencies

| Dependency | Status | Notes |
|---|---|---|
| `mujoco` 4.2.0 | Installed | Canonical model loads and steps |
| `opencv-python` 5.1.0 | Installed | Prototype vision uses cv2; portable to ported code |
| `numpy` 2.4.6 | Installed | Used by all prototype and canonical code |
| `control/standing.py` | Present | Mission 002 joint-PD controller; base for standing/torque PD |
| `control/balance.py` | Present | Mission 003 COM/ankle recovery; reference for torque-level control |
| `scripts/atlas_core.py` | Present | Config loading, FK validation; useful for IK verification |
| `robs/` prototype | Present (read-only) | Reference algorithms only; not imported directly due to model mismatch |

## 13. Risks and open decisions

| Risk | Mitigation |
|---|---|
| Torque motors vs position servos require retuning gains | Derive PD gains from `actuation.joints` in config (same source as `StandingController`) |
| 6-DoF legs vs prototype 3-DoF gait assumptions | Use only hip_pitch/knee_pitch/ankle_pitch for sagittal walking; keep yaw/roll at zero unless needed |
| No grasp site in canonical model | Compute hand target from `right_hand_link` position; add grasp site only via approved config change |
| Stereo camera vs prototype monocular | Select `camera_head_left` as primary; document the choice |
| Standing without root actuators | Rely on `StandingController` joint PD + ankle/hip strategy; validate against Mission 002 criteria |

## 14. Recommendation for Phase 1

Proceed to Phase 2 (IK + joint-command interface) using **Option A** (runtime scene, no canonical-model changes), with torque-level control derived from config gains. Reuse prototype algorithms (IK, gait, vision unprojection, grasp state machine) but rewrite all model-specific bindings (joint names, actuator IDs, camera names, link lengths).

**No implementation occurs until this report is reviewed and Phase 2 is authorized.** No commits, pushes, or merges are made.

---

*Report ends. Next step: review Phase 1 findings; authorize Phase 2 (IK and joint-command interface) with tests and evidence report.* 