# Legacy Humanoid Integration Audit - ATLAS-01 robs vs K1 Canonical

Project: K1 formerly ATLAS-01 Robotics Intelligence and AI workstream
Deliverable: docs/K1/legacy_humanoid_integration_audit.md the sole deliverable; no other file created or edited
Producer: this task. Consumer: A3 K1-M9 humanoid integration, who decides which legacy capabilities to reuse in the unified K1 humanoid simulation.
Status: Audit only - read-only investigation. No implementation, no migration, no canonical-file changes, no robs changes. No commits, pushes, or merges.
Branches: K1 branch k1-t08 off main; all work local, nothing pushed.

## Binding conditions honored

1 Read-only investigation. Do not modify either workspace. Only this new file is created; nothing under robs or any K1 canonical file config URDF MJCF CAD is touched.
2 Do not copy or migrate controllers. No controller code, PD gains, or grasp code is copied into K1. Reuse is limited to algorithm descriptions; all bindings are rewritten.
3 Do not claim historical results were reproduced. The historical 5-second standing result torso z in [0.9494, 0.9512] is labeled historical only and is explicitly NOT rerun in this session.
4 Do not conflate legacy position-servo actuation with the K1 torque-motor interface. The actuator-type mismatch is treated as a critical incompatibility; legacy position targets cannot drive K1 torque motors.
5 Do not treat legacy humanoid.xml as a drop-in replacement for K1 simulation/mujoco/atlas01.xml. The two models are inventoried and compared as distinct robots; no substitution is proposed.
6 requirements/atlas01_config.json is the single source of truth; URDF/MJCF/CAD are generated and must not be hand-edited. K1 canonical files are observed only; no generated file is edited.
7 Producer/consumer pair: this audit producer to A3 M9 humanoid integration consumer. Sections 9-10 give A3 a recommended read-only integration architecture and migration sequence for decision-making, not implementation.




## 1 Executive summary

The legacy robs prototype ATLAS-01 Day-2 simulation foundation and the current K1 canonical model are two different robots, not two versions of one robot. The legacy model is an approximately 27.8 kg geom-summed approximate humanoid with a torso origin at z = 0.95 m, 11 actuated hinge joints driven by position servos kp/kv ctrlrange in rad plus 4 root force-torque motors root_x root_y root_roll root_pitch that a sim-side standing PD uses to hold the base at 0 0 and the torso upright. The K1 canonical model is a 47.30 kg 1.70 m humanoid generated from requirements/atlas01_config.json with 25 actuated hinge joints, every one a gear 1 torque motor ctrlrange/forcerange +/- torque_max_nm in N m, a free root joint with no root translation or orientation actuators, and damping_root_free_joint 0.0.

Key finding: The legacy position-servo PD controller root roll/pitch/x/y motors plus leg kp/kv position servos does not transfer to the K1 torque-motor interface. K1 has no root actuators and no position servos, so legacy joint-position targets cannot be written to K1 actuators directly. A ported controller must compute torque commands, for example joint PD on position error using actuation.joints config gains, rather than raw position targets.

Reuse boundary: Only model-independent algorithms are reusable as-is in concept: two-link IK, gait phase state machine, color-threshold plus ray-unprojection localization, and grasp state machine. Everything model-specific joint names, actuator IDs, camera names, link lengths, output type, root actuation must be rewritten for K1. No code is copied or migrated; robs is treated as read-only reference.

Evidence posture: The historical 5-second standing result torso z in [0.9494, 0.9512] is labeled historical-from-memory-or-prior-report and was NOT rerun in this investigation. No claim is made that it reproduces on K1.

## 2 Legacy asset inventory robs sub-workspace read-only

All legacy files were read this session. Nothing under robs is modified.

File roles:
- robs/models/humanoid.xml Legacy MuJoCo MJCF. 12 joints: 1 free root plus 11 actuated hinge neck; right/left shoulder, elbow; right/left hip, knee, ankle. 15 actuators: 11 position servos named joint plus _pos with kp/kv ctrlrange in rad plus 4 root motors root_roll root_pitch torque +/- 200 N m; root_x root_y force +/- 1000 N. Sensors torso_acc torso_gyro at imu_site; single head_cam camera; grasp_site on right hand. Torso origin z = 0.95 m. Timestep 0.002 s, gravity 9.81.
- robs/run_sim.py Pick-and-place runner about 5 seconds per docstring; sim.step(12.0) runs 12 seconds. Blends standing PD root roll/pitch/x/y plus locomotion.walk_to plus grasp.grasp_sequence. Gains _KP_TILT=1000/_KV_TILT=100 tilt; _KP_POS=200/_KV_POS=40 base x/y at 0 0. Tracks torso z root z equals torso origin z; prints block_on_shelf, torso z min/max, max torso z deviation from 0.95 m, vision found/not-found counts.
- robs/grasp.py Grasp state machine plus 2-link IK plus kinematic weld. 7 phases: approach close lift hold place release done. IK link lengths _UPPER_ARM=0.27, _LOWER_ARM=0.24 m match XML geometry. _LIFT_Z=0.80 m; _SHELF_POS at x=0, y=0, z=0.83 m. Block: 0.06 m cube, mass 0.25 kg, free joint block_root, at x=0.3, y=0, z=0.72. Kinematic weld: while grasped, block free-joint qpos set to hand position each step; block qvel zeroed. No hold _HOLD_DURATION=0.0 because vision is unreliable once the arm occludes the welded block code comment.
- robs/locomotion.py Gait policy. walk_to returns leg joint-position targets per step. _STEP_PERIOD=2.0 s, _STOP_THRESHOLD=0.05 m, _SWING_HIP=-0.08, _SWING_KNEE=-0.25, _STANCE_HIP=+0.30 rad. Lift/push sub-phases; one foot loaded at all times single support; output clamped to MJCF ranges. Position targets not velocities; root never commanded.
- robs/scene.py Scene builder. Loads humanoid.xml, appends block free joint green box mass 0.25 and shelf top z = 0.83 m static inserted before the closing worldbody tag, loads via mujoco.MjModel.from_xml_string.
- robs/sim.py Timed MuJoCo step loop. step runs mj_step in a timed loop with passive GUI viewer; invokes optional control_cb before every step; model-agnostic loop/viewer management.
- robs/vision.py Perception. locate_object(): HSV threshold green block, connected-components blob selection, pinhole ray unprojection intersected with resting plane _RESTING_Z=0.72 m, camera y-offset compensation _CAMERA_Y_OFFSET=0.06 m. Returns None when block not in view; not_found_count diagnostic. Depends on opencv-python and numpy.

Joint inventory verified from XML: root free, neck, right_shoulder, right_elbow, left_shoulder, left_elbow, right_hip, right_knee, right_ankle, left_hip, left_knee, left_ankle = 11 actuated hinge plus 1 free root 6 unactuated DoFs.

Legacy mass verified by summing geom mass attributes approximate because capsule mass is distributed over the primitive: torso 5.0 + head 2.0 + arms 2.5 per side times 2 + legs 7.9 per side times 2 approximately 27.8 kg.

Legacy height verified by deriving from XML positions: torso origin z = 0.95 m; head center at torso_z + 0.42, head radius 0.09, top of head approximately 1.46 m. No single declared total height.

Legacy joint limits verified from XML: hip +/- 0.8, knee [-1.2, 0], ankle +/- 0.5, shoulder +/- 1.5, elbow [0, 2.5], neck +/- 0.6 rad. Knee sign convention: negative = flexed.




## 3 Current K1 asset inventory read-only canonical

requirements/atlas01_config.json is the single source of truth schema 1.0.0, robot ATLAS-01, release v0.1-alpha, status PROVISIONAL_DIGITAL_PROTOTYPE; config sha256 83f65fb7d... URDF, MJCF, and CAD spec are generated by scripts/generate_models.py, carry the config sha256, and --check confirms they are in sync. None are hand-edited.

Asset list:
- Config source of truth: requirements/atlas01_config.json, hand-written, canonical PROVISIONAL_DIGITAL_PROTOTYPE v0.1-alpha.
- URDF: robot-description/urdf/atlas01.urdf, generated, in sync --check PASS.
- MJCF: simulation/mujoco/atlas01.xml, generated, in sync --check PASS.
- CAD spec: mechanical/cad/atlas01_cad_spec.json, generated, in sync --check PASS.
- Tooling: scripts/generate_models.py, scripts/validate_config.py, tests/test_models.py, scripts/atlas_core.py. Validator 16/16 PASS; tests 15 passed full suite 197 passed historical-from-memory-or-prior-report per agent3 report.

K1 model facts verified from config plus generated MJCF this session:
- 26 links; 25 actuated revolute joints plus 1 free root world to pelvis 6 unactuated DoFs; nq=32, nv=31.
- DoF allocation: legs 12 six per side plus arms 10 five per side plus waist 1 plus neck 2 = 25; dof_target=25 met exactly.
- Height 1.7000 m target 1.7 +/- 0.005 m validator PASS; total mass 47.30 kg budget 55.0 kg headroom 7.70 kg validator PASS; whole-body COM height 0.8643 m ratio 0.508 band 0.45-0.60 PASS; pelvis height above ground 0.9000 m derived from geometry.
- 25 torque motors one per hinge joint named joint plus _actuator; gear=1.0; ctrlrange=forcerange=+/- torque_max_nm in N m; no root translation root_x/root_y or root orientation root_roll/root_pitch actuators; root free joint only with damping_root_free_joint=0.0.
- Actuation parameters: PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS, source ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA; placeholders not supplier data, no hardware selected.
- Sensors: imu_torso_acc, imu_torso_gyro accelerometer plus gyro at imu_torso_site on torso_link; foot_contact_left, foot_contact_right touch at foot sites; camera_head_left, camera_head_right stereo fovy 60 degrees. No grasp_site, no end-effector frame on any hand.
- No block, shelf, or other scene objects; canonical model loads the robot only.
- Collision policy: robot geoms collide with floor only contype 2 conaffinity 1; self-collision disabled; 46 robot-robot contacts with penetration up to about 0.07 m at zero pose historical-from-memory-or-prior-report per agent3 report DD-14; risk R-08 open.

K1 link masses from config summed 47.30 kg: pelvis 5.5, torso_link 7.5, neck_link 0.5, head 2.0, shoulders 0.8 per side, upper arms 1.3 per side, forearms 1.2 per side, hands 0.9 per side, hip yaw/roll links 0.9 per side, thighs 4.0 per side, shins 3.2 per side, ankles 0.7 per side, feet 1.2 per side.

K1 joint limits representative from config/MJCF: hip_pitch [-0.52, 2.09], knee_pitch [0, 2.35], ankle_pitch [-0.79, 0.44], ankle_roll [-0.44, 0.44], hip_roll [-0.35, 0.79], hip_yaw [-0.61, 0.61], shoulder_pitch [-0.87, 2.79], shoulder_roll [-0.35, 2.62], shoulder_yaw [-1.22, 1.22], elbow_pitch [0, 2.53], wrist_roll [-1.57, 1.57], neck_yaw [-1.22, 1.22], neck_pitch [-0.79, 0.70], waist_yaw [-0.79, 0.79] rad.

## 4 Technical comparison quantitative

- Total mass: legacy approximately 27.8 kg geom-summed approximate; K1 47.30 kg summed link masses budget 55.0 kg.
- Declared height: legacy none single; torso origin z = 0.95 m; head top approximately 1.46 m derived. K1 1.7000 m target +/- 0.005 m validator PASS; pelvis z = 0.9000 m derived.
- Actuated joints: legacy 11 hinge position servos; K1 25 hinge torque motors.
- Root joint: legacy 1 free damping 2.0; K1 1 free damping 0.0.
- Total DoF: legacy 11 actuated plus 6 root free; K1 25 actuated plus 6 root free unactuated.
- Legs per side: legacy 3 DoF hip, knee, ankle; K1 6 DoF hip_yaw, hip_roll, hip_pitch, knee_pitch, ankle_pitch, ankle_roll.
- Arms per side: legacy 2 DoF shoulder, elbow; K1 5 DoF shoulder_pitch, shoulder_roll, shoulder_yaw, elbow_pitch, wrist_roll.
- Neck: legacy 1 DoF; K1 2 DoF neck_yaw, neck_pitch.
- Waist: legacy none; K1 1 DoF waist_yaw.
- Actuation: legacy position servos kp/kv ctrlrange rad plus 4 root motors torque +/- 200 force +/- 1000; K1 25 torque motors gear 1 ctrlrange/forcerange +/- torque_max_nm N m.
- Root translation control: legacy root_x/root_y force motors; standing PD holds base at 0 0 _KP_POS=200 _KV_POS=40. K1 none root free joint only.
- Root orientation control: legacy root_roll/root_pitch torque motors; standing PD _KP_TILT=1000 _KV_TILT=100. K1 none root free joint only; torso via joint torques.
- Hip limit: legacy +/- 0.8 rad; K1 hip_pitch [-0.52, 2.09], hip_roll [-0.35, 0.79], hip_yaw [-0.61, 0.61].
- Knee limit: legacy [-1.2, 0] rad negative = flexed; K1 [0, 2.35] rad positive = flexed sign convention flipped.
- Ankle limit: legacy +/- 0.5 rad; K1 ankle_pitch [-0.79, 0.44], ankle_roll [-0.44, 0.44].
- Shoulder limit: legacy +/- 1.5 rad; K1 shoulder_pitch [-0.87, 2.79], shoulder_roll [-0.35, 2.62], shoulder_yaw [-1.22, 1.22].
- Elbow limit: legacy [0, 2.5] rad; K1 [0, 2.53] rad.
- Neck limit: legacy +/- 0.6 rad; K1 neck_yaw [-1.22, 1.22], neck_pitch [-0.79, 0.70].
- Timestep/gravity: both 0.002 s / 9.81 m/s2.
- Sensors: legacy torso_acc torso_gyro imu_site; head_cam monocular. K1 imu_torso_acc imu_torso_gyro imu_torso_site; foot_contact_left/right touch; camera_head_left/right stereo.
- End-effectors/grasp: legacy right hand has grasp_site; block 0.06 cube plus shelf top z 0.83 added dynamically in scene.py. K1 hands rigid boxes 0.10 x 0.08 x 0.10; no grasp_site, no end-effector frame, no block/shelf in canonical model.
- Arm link lengths: legacy upper 0.27 lower 0.24 m from XML plus grasp.py. K1 derived from link geometry offsets shoulder to upper_arm 0.30, upper_arm to forearm 0.27, forearm to hand 0.27 m.
- Simulation result: legacy historical standing torso z in [0.9494, 0.9512] over about 5 seconds historical-from-memory-or-prior-report. K1 no standing/locomotion claim made; simulation is not physical validation verified-during-this-investigation from config claim plus agent3 report.

Actuator unit mismatch critical: Legacy position-servo ctrlrange is in radians joint angles; K1 torque-motor ctrlrange/forcerange is in N m. A legacy joint-position target written to a K1 actuator would be interpreted as torque, which is incorrect and unsafe verified-during-this-investigation from comparing XML actuator blocks.




## 5 Verified versus unverified capabilities

Verified during this investigation read files this session:
- Legacy model structure: 11 actuated hinge joints, 15 actuators 11 position servos plus 4 root motors, sensors, grasp_site, torso origin z = 0.95 m.
- K1 model structure: 25 torque motors gear 1, no root actuators, no grasp_site, stereo cameras, foot-contact sensors, robot-only no block/shelf.
- K1 config validators: dof_target=25 met; mass 47.30 kg less than 55.0 kg budget; height 1.7000 m PASS; COM ratio 0.508 in band 0.45-0.60 PASS; 11 mirror pairs PASS; torque sizing margins 1.00 to 24.00 PASS verified-during-this-investigation from agent3 report read this session.
- Model-loading/stepping consistency tests/test_models.py 15 model tests passed full suite 197 passed test_model_steps_without_numerical_failure PASS; these are simulation-internal consistency checks, not physical validation historical-from-memory-or-prior-report per agent3 report results not rerun this session.

Verified historically from prior reports/memory NOT rerun this session:
- Legacy 5-second standing: torso z in [0.9494, 0.9512] historical only NOT rerun historical-from-memory-or-prior-report.
- Legacy run_sim.py runs the pick-and-place scene for about 5 seconds cleanly per module docstring; note code calls sim.step(12.0) i.e. 12 seconds, an internal inconsistency in the legacy docstring historical-from-memory-or-prior-report.
- Mission 002 standing PASS simulation floor-only collision self-collision disabled; Mission 003 15 N s 0/60; Mission 004 F5/F6 25/100 FAIL rates preserved historical-from-memory-or-prior-report per MEMORY.md.

Unverified or unclear not confirmed in this investigation:
- Whether legacy block_on_shelf actually succeeded in any run; the flag is computed and printed but not observed here.
- Whether legacy vision reliably locates the block; grasp.py comments note vision is unreliable once the arm occludes the welded block; effectiveness not measured.
- Whether the historical standing result generalizes beyond the single historical run or transfers to K1; explicitly not assumed.
- K1 physical validation: none; config status PROVISIONAL_DIGITAL_PROTOTYPE Not physically validated. Not manufacturing-ready. verified-during-this-investigation from config.
- K1 torque adequacy for dynamic locomotion: static-load-case margins only; no duty cycle, thermal, or gearbox data; adequacy unverified verified-during-this-investigation from config note plus agent3 report DD-10.
- K1 self-collision risk: 46 robot-robot contacts with penetration up to about 0.07 m at zero pose; R-08 open historical-from-memory-or-prior-report.

## 6 Reusable components

Reuse is algorithmic, not code; nothing is copied or migrated into K1. robs is read-only reference. Per the agent4 phase-1 audit historical-from-memory-or-prior-report:

Component reuse:
- robs/sim.py timed step loop plus control_cb plus viewer: reuse as-is model-agnostic; nothing must be rewritten.
- robs/grasp.py grasp_sequence state machine plus 2-link IK _ik: port algorithm only. Must rewrite joint names right_shoulder to right_shoulder_pitch; right_elbow to right_elbow_pitch; link lengths 0.27/0.24 to canonical geometry; output type position targets to torque commands via PD; no grasp_site in K1 use right_hand_link position; no block object must be added to runtime scene.
- robs/locomotion.py walk_to gait: port algorithm only. Must rewrite joint names 3-DoF to 6-DoF legs; output type position to torque; 6-DoF leg assumptions use hip_pitch/knee_pitch/ankle_pitch for sagittal walking; keep yaw/roll at zero unless needed.
- robs/vision.py locate_object: port algorithm only. Must rewrite camera name head_cam to camera_head_left/camera_head_right; resting-plane z scene-dependent; no block in canonical model block added to runtime scene.
- robs/scene.py build_scene: port pattern only. Must rewrite XML source humanoid.xml to atlas01.xml; block/shelf geometry for K1 scene.
- robs/run_sim.py main control blend: port pattern only. Must rewrite all model-specific IDs/actuator names; standing PD uses prototype root motors absent in K1 to joint-PD torque control.
- robs/__init__.py: reuse empty package marker; nothing.

Algorithms that port cleanly model-independent: two-link IK; gait phase state machine; color-threshold plus ray unprojection; grasp state machine historical-from-memory-or-prior-report per agent4 report.

Not reusable as-is: position-servo targets; root motors root_x/root_y/root_roll/root_pitch; legacy actuator IDs; legacy joint names; legacy link lengths; legacy grasp_site; legacy block/shelf as canonical objects verified-during-this-investigation.




## 7 Compatibility problems

1 Actuator type mismatch critical: Legacy position servos kp/kv ctrlrange in rad vs K1 torque motors gear 1 ctrlrange/forcerange +/- torque_max_nm in N m. Prototype position targets cannot be written to K1 actuators; they would be interpreted as torque. Must compute torque commands via joint PD using actuation.joints config gains verified-during-this-investigation.
2 No root actuators in K1: Legacy holds base x/y at 0 0 and torso upright via root_x/root_y/root_roll/root_pitch. K1 root is a free joint only damping 0.0. Standing must use joint torques hip/ankle strategy e.g. Mission 002 StandingController joint PD rather than root actuation verified-during-this-investigation.
3 Kinematic mismatch: Legacy 11 actuated joints vs K1 25; per side legs 3 vs 6, arms 2 vs 5; missing waist pitch/roll; neck 1 vs 2. Joint limits and sign conventions differ legacy knee negative = flexed; canonical knee positive = flexed. No exact name match; mapping is anatomical/functional verified-during-this-investigation; sign flip per agent4 report historical-from-memory-or-prior-report.
4 No grasp site/end-effector frame in K1: Hands are rigid boxes; no grasp_site. IK targets must be computed from link positions e.g. right_hand_link; any manipulation grasp site requires an approved config change not made here verified-during-this-investigation.
5 No block/shelf in canonical K1 model: Perception/grasping scenes must be built at runtime additive scene XML loading atlas01.xml; no canonical-file change verified-during-this-investigation.
6 Monocular vs stereo camera: Legacy assumes one head_cam; K1 has camera_head_left/camera_head_right at a different pose lateral offset 0.14 m. Vision code must select one camera e.g. camera_head_left or fuse both verified-during-this-investigation.
7 All K1 parameters provisional: Masses, dimensions, inertias, joint limits, actuator torque/velocity are estimates; actuation source is a placeholder; no hardware selected; no physical validation verified-during-this-investigation from config.
8 Self-collision disabled in K1: Robot can pass through poses a real robot could not reach; 46 robot-robot contacts with penetration up to about 0.07 m at zero pose; R-08 open historical-from-memory-or-prior-report.

## 8 Evidence references

Evidence claims tagged verified-during-this-investigation confirmed by reading the file this session; historical-from-memory-or-prior-report from prior session memory or earlier reports agent3/agent4, MEMORY.md not rerun; unverified-or-unclear not confirmed in this investigation.

Key claims:
1 Legacy: 12 joints 1 free root plus 11 hinge, 15 actuators 11 position servos plus 4 root motors, sensors torso_acc/torso_gyro, grasp_site, torso origin z = 0.95 m, timestep 0.002 s. Source robs/models/humanoid.xml. Tag verified-during-this-investigation.
2 Legacy: standing PD gains _KP_TILT=1000/_KV_TILT=100, _KP_POS=200/_KV_POS=40; sim.step(12.0); tracks torso z; reports block_on_shelf. Source robs/run_sim.py. Tag verified-during-this-investigation.
3 Legacy: grasp state machine 7 phases; IK lengths 0.27/0.24 m; _LIFT_Z=0.80 m; _SHELF_POS z = 0.83 m; block 0.06 cube at x=0.3, y=0, z=0.72; kinematic weld via block qpos. Source robs/grasp.py. Tag verified-during-this-investigation.
4 Legacy: walk_to position targets; _STEP_PERIOD=2.0 s; single-support philosophy. Source robs/locomotion.py. Tag verified-during-this-investigation.
5 Legacy: build_scene appends block plus shelf before closing worldbody tag. Source robs/scene.py. Tag verified-during-this-investigation.
6 Legacy: timed mj_step loop plus passive viewer plus control_cb. Source robs/sim.py. Tag verified-during-this-investigation.
7 Legacy: locate_object HSV threshold plus ray unprojection on resting plane z = 0.72 m; camera y-offset 0.06 m. Source robs/vision.py. Tag verified-during-this-investigation.
8 K1: config is sole hand-written definition; URDF/MJCF/CAD generated, sha256-checked, must not be hand-edited. Source requirements/atlas01_config.json plus scripts/generate_models.py --check. Tag verified-during-this-investigation.
9 K1: 25 actuated plus 1 free root; dof_target=25 met; 26 links; nq=32, nv=31. Source config plus MJCF. Tag verified-during-this-investigation.
10 K1: 25 torque motors gear 1; ctrlrange/forcerange +/- torque_max_nm N m; no root actuators; root damping 0.0. Source simulation/mujoco/atlas01.xml plus config actuation. Tag verified-during-this-investigation.
11 K1: height 1.7000 m PASS; mass 47.30 kg budget 55.0; COM height 0.8643 m ratio 0.508 band 0.45-0.60 PASS; pelvis z = 0.9000 m. Source atlas_core.model_metrics plus validators per agent3 report. Tag verified-during-this-investigation from report read this session.
12 K1: sensors imu_torso_acc/gyro, foot_contact_left/right touch, camera_head_left/right stereo; no grasp_site; no block/shelf. Source MJCF plus config sensors. Tag verified-during-this-investigation.
13 K1: actuation PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS placeholder not supplier data. Source config actuation.status/source/note. Tag verified-during-this-investigation.
14 Historical: legacy standing torso z in [0.9494, 0.9512] about 5 s. Source prior reports/memory. Tag historical-from-memory-or-prior-report.
15 Historical: Mission 002 standing PASS; Mission 003 15 N s 0/60; Mission 004 F5/F6 25/100 FAIL. Source MEMORY.md. Tag historical-from-memory-or-prior-report.
16 Historical: K1 model tests 197 passed; validator 16/16 PASS; torque margins 1.00 to 24.00. Source agent3 report tests/test_models.py, scripts/validate_config.py. Tag historical-from-memory-or-prior-report.
17 Unverified: legacy block_on_shelf success in any run; not observed run_sim.py not executed. Tag unverified-or-unclear.
18 Unverified: legacy vision reliability under arm occlusion; code comment only not measured. Tag unverified-or-unclear.
19 Unverified: K1 dynamic torque adequacy/physical validation; none config not physically validated. Tag unverified-or-unclear.
20 Unverified: whether historical standing transfers to K1; not tested; explicitly not assumed. Tag unverified-or-unclear.




## 9 Recommended integration architecture

Read-only strategy: Keep robs and all K1 canonical files config, URDF, MJCF, CAD untouched. All new code lives in K1-owned locations per the agent4 phase-1 plan K1/agent4_*.py, tests under tests/. robs is imported nowhere; it is reference only.

Architecture flow:
perception camera_head_left or stereo fusion to world block position ray unprojection on resting plane; to planning IK two-link canonical arm joints/limits to end-effector/joint targets; to gait state machine lift/push phases to leg joint targets; to grasp state machine approach/close/lift/hold/place/release to arm targets plus grasp request; to joint-PD torque controller computing torque from position error using config gains kp_nm_per_rad and kv_nms_per_rad; to torque commands to K1 25 torque motors joint plus _actuator gear 1 N m; to K1 MJCF atlas01.xml free root no root actuation; to runtime K1 scene atlas01.xml plus block plus shelf additive no canonical change.

Key architectural decisions:
1 Torque-level control not position servos: Convert legacy position targets to torque commands via joint PD using actuation.joints gains kp_nm_per_rad, kv_nms_per_rad, mirroring the StandingController in control/standing.py. No legacy PD gain values are copied verified-during-this-investigation per agent4 report section 5.
2 No root actuation: Torso orientation and base position controlled through joint torques only hip/ankle strategy. Do not add root_roll/root_pitch/root_x/root_y to K1 unless a future config change is approved verified-during-this-investigation.
3 Single primary camera: Select camera_head_left for vision or fuse stereo; document the choice. Camera pose differs from legacy head_cam verified-during-this-investigation.
4 Hand target from link not grasp site: Compute IK targets from right_hand_link position; K1 has no grasp_site. Add a grasp site only via an approved config change, deferred verified-during-this-investigation.
5 Runtime scene additive: Build a K1 test scene at runtime that loads atlas01.xml and appends block plus shelf Option A per agent4 report. Do not edit canonical MJCF verified-during-this-investigation.
6 Kinematic weld equivalent: While grasped, follow the hand with the block free joint each step; MuJoCo constraints cannot be added at runtime; same practical substitute as legacy. Flag that this bypasses contact physics verified-during-this-investigation from legacy grasp.py applicable to K1 runtime scene.
7 Anatomical/functional mapping not by name: Legacy right_hip to canonical right_hip_pitch; legacy right_shoulder to right_shoulder_pitch; etc. Extra canonical DoFs hip_yaw/roll, ankle_roll, shoulder_roll/yaw, wrist_roll, waist_yaw, neck_pitch start at zero unless needed verified-during-this-investigation per agent4 report section 4.

Not recommended out of scope not done: copying robs controllers/PD gains/grasp code into K1; treating humanoid.xml as a drop-in for atlas01.xml; adding root actuators or a grasp site to canonical K1 in this phase; any physical-validation claim.

## 10 Migration sequence and acceptance tests

Sequence is a recommendation only for A3 K1-M9; nothing is implemented here.

Phase steps and acceptance tests:
1 Harness: load atlas01.xml, step without numerical failure, confirm 25 torque motors gear 1, no root actuators. Acceptance: model loads; all 25 actuators are torque motors with ctrlrange in N m; no root_x/root_y/root_roll/root_pitch actuators present; sha256 of generated files unchanged.
2 IK interface: joint-angle targets from end-effector pose using canonical joint names/limits; unreachable-target handling. Acceptance: 100 percent of valid commands within canonical limits; unreachable targets return None or clamped.
3 Standing: joint-PD torque control no root actuators, hip/ankle strategy. Acceptance: 95 percent or more success over 100 trials Mission 002 criteria; torso stays upright. Historical torso z band [0.9494, 0.9512] labeled historical only; not a pass criterion unless rerun on K1 with joint-PD control.
4 Walking: torque commands via PD on position error, 6-DoF legs. Acceptance: 80/100 trials on a 10 m course.
5 Vision: localization on reproducible test scenes with runtime block. Acceptance: 90 percent or more accuracy on defined dataset; block found rate reported.
6 Grasp: grasp/lift/place with runtime block plus shelf scene. Acceptance: 80 percent or more over 100 trials; block_on_shelf detection.
7 Integrated pipeline: perception to planning to control to grasp. Acceptance: end-to-end task completion 80 percent or more on predefined basic tasks.
8 Robustness: sensor noise, terrain/friction variation. Acceptance: robustness report; per-scenario success rate and failure reason; no aggregate-only percentages.

Interface contract enforced in tests: No legacy joint-position target is ever written directly to a K1 actuator. All K1 actuator writes are torque values in N m derived from joint PD. Legacy actuator names position-servo joint plus _pos and root_x/root_y/root_roll/root_pitch are not referenced in K1 code.

Unresolved questions for A3/Coordinator:
1 Whether to add a grasp_site to K1 via a future approved config change versus computing hand targets from right_hand_link code-only, no canonical change; the latter avoids config/MJCF changes but sacrifices some prototype fidelity.
2 Whether to add root orientation/translation actuators to K1 future change request versus pure joint-PD standing; the latter is recommended for Phase 1-6.
3 K1 torque adequacy for dynamic locomotion is supported only by static-load-case margins 1.00 to 24.00; dynamic/thermal/gearbox data absent; supplier selection required before hardware claims.
4 The historical standing result torso z in [0.9494, 0.9512] was not rerun; if A3 needs it as an acceptance criterion, it must be rerun on K1 with joint-PD torque control, not assumed to transfer.

Report ends: No file under robs or any K1 canonical file was modified. No controller code was copied or migrated. No implementation of the recommended migration architecture was performed. The sole deliverable is this document: docs/K1/legacy_humanoid_integration_audit.md.


