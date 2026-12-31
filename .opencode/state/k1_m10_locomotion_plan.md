# K1-M10 Locomotion Integration Plan

Categories: FEATURE. R8 evidence stays frozen as the checkpoint. The animation clips are references for joint patterns only; physical walking is proven solely by MuJoCo metrics.

## Facts found during investigation

No gait or walking controller exists in control/. The balance module is fixed-foot only and classifies contact loss as stepping_required. The standing module states no walking claim. The bridge in simulation/mannequin_bridge.py overlays waist, neck and arm targets through StandingController.target_rad and leaves leg targets at the standing zero. Its conversion helpers bone_quat_to_joint_angle and load_clip_csv already handle the Anim_Walk rows in presentation/black-mannequin/exports/joint_dump.csv (624 rows, every frame, loop f1 equals f24). The atlas config lists hip_pitch limits [-0.52, 2.09] rad, knee_pitch [0, 2.35], ankle_pitch [-0.79, 0.44], leg segment lengths 0.44 m thigh and 0.40 m shin, height target 1.7 m and locomotion speed target 0.5 m/s. The walk pattern swings hips about ±18 degrees, giving a stride near 0.52 m per 1 s cycle, close to the 0.5 m/s target. StandingController owns rate-limited PD torque with config gains and clamps. RecoveryController in control/balance.py exposes the same compute(data, dt) interface with COM feedback added over the PD base.

## Frozen pass criteria for the walking proof (fixed before any M10 run)

One run is 6 s of walking at stride frequency 1.0 Hz followed by a 0.5 s velocity ramp-down and a 2 s stop observation (8.5 s total). Five identical trials run back to back.

- The run completes all steps with no fall: maximum pelvis tilt below 15 degrees and pelvis z at or above 0.75 m on every step after the first 0.5 s.
- Forward distance during the 6 s walk phase is at least 2.0 m, mean velocity between 0.3 and 0.7 m/s.
- Stepping is real: each foot is off the ground for a measurable swing on at least 80 percent of its cycles, swing foot z peaks at or above 0.03 m above stance height, and neither foot stays in contact for more than 95 percent of walk-phase steps.
- Stance slip stays small: median horizontal speed of a foot in contact is below 0.08 m/s.
- Stop works: within 2 s after the ramp ends, tilt is below 5 degrees and root horizontal speed is below 0.05 m/s, held to run end.
- Repeated trials agree: the 5 identical trials produce identical headline metrics (deterministic sim), and R8 regression stays green (bridge tests 15 plus detailed overlay tests 32).

If the gait fails these numbers, the outcome is reported as FAIL with the measured values. The numbers above do not get edited after results are seen. Gait parameter tuning iterations are allowed and must be logged in the run report.

## Task 1 - gait controller and walk mode in the bridge (Software Engineer)

Create control/gait.py containing a GaitController that owns a phase clock and produces leg target angles per joint from the Anim_Walk leg rows of joint_dump.csv, converted with the bridge conversion helpers extended to leg joints in simulation/mannequin_bridge.py (conversion reuse, R8 overlay behavior unchanged by default). The controller applies a 0.5 s amplitude ramp at start and stop so targets leave and return to the standing zero smoothly. It writes leg targets into the same StandingController.target_rad the bridge already uses; the engineer reads RecoveryController.compute in control/balance.py and either uses it for the legs during walk or documents with measured evidence why StandingController alone suffices. Pelvis forward progress comes from foot friction against the moving target pattern (the pattern is an in-place treadmill cycle, so stance feet move backward relative to the pelvis); if slip metrics show this fails, the engineer adds the smallest root-motion compensation the physics supports and logs it. Arms keep the idle clip overlay during walk for counter-swing consistency only if it does not degrade the frozen criteria; otherwise arms stay at standing zero and the report says so. Add simulation/mannequin_bridge.py run_walk entry point reusing the existing loader and metrics helpers (_tilt_deg, _contact_flags, _resolve_scene). Canonical config and MJCF files stay read-only.

## Task 2 - walking evidence runner and gait tests (Software Engineer)

Create scripts/run_m10_walking.py following the run-specific evidence pattern of scripts/run_mission002_standing.py: a unique run directory under simulation/results with raw log CSV, provenance manifest, summary JSON and markdown, and the completion sentinel written last only on clean exit. It runs the frozen 5-trial protocol and computes every frozen criterion from logged pelvis position, tilt, foot positions and contacts, including distance, mean velocity, swing clearance per leg, stance slip speed, contact fractions, stop-settle time and trial-to-trial agreement. Create tests/test_gait.py covering phase advancement, ramp start and stop returning targets to zero, leg conversion synthetic quaternion cases with signs matching the R8 sign table extension, and metrics computation on synthetic logs. Run the tests and the evidence runner, and report pass or FAIL per frozen criterion with measured values, plus the requested R8 regression rerun.

## Task 3 - viewer command path to the live simulation (Software Engineer)

Create presentation/black-mannequin/viewer/server.py using only the Python standard library. It serves the viewer folder, accepts POST /command with a JSON body naming action idle, wave, walk or stop plus a velocity field, validates the fields, and exposes GET /state returning the latest simulation state and the last command. A simulation thread steps the Task 1 gait runner in small chunks so commands take effect while it runs. Modify presentation/black-mannequin/viewer/index.html to load exports/mannequin_animated.glb from the parent folder, play clips through a three.js AnimationMixer state machine driven by the buttons and by WASD keys that POST walk or stop commands, and render a status panel showing commanded action, pelvis position, tilt, foot contacts and forward speed from GET /state polling. The panel labels the GLB clip as the commanded-action visualization and the numbers as the actual physics state, because browser clip playback is not physics. Prove the path with curl or equivalent: POST walk, then repeated GET /state shows pelvis x increasing, then POST stop shows speed settling, with exact outputs in the report.

## Task 4 - review gate (Code Reviewer)

The reviewer reruns the M10 evidence runner and the R8 bridge tests, checks the frozen criteria against bridge_metrics and walk summary values, confirms canonical files carry no diff, and confirms the viewer command path by its own POST and GET calls. Approval requires walking criteria green or an honest FAIL report with criteria unedited; a FAIL with clean evidence is a valid completed milestone outcome, a weakened threshold is not.

## Files allowed and protections

New or edited files are control/gait.py, simulation/mannequin_bridge.py, scripts/run_m10_walking.py, tests/test_gait.py, presentation/black-mannequin/viewer/server.py, presentation/black-mannequin/viewer/index.html, and run outputs under simulation/results plus presentation/black-mannequin/exports. The files requirements/atlas01_config.json, simulation/mujoco/atlas01.xml, control/standing.py and control/balance.py stay read-only. R8 artifacts and metrics stay byte-stable except bridge_metrics.json which reruns may regenerate identically.
