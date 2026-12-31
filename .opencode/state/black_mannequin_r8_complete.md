# Black mannequin R8 completion note

The rig has the pelvis bone plus the 25 atlas bones with procedural skin weights, saved in presentation/black-mannequin/blender/mannequin_rigged.blend. Pose tests showed the elbow bending 40 degrees and the shoulder raising without tearing.

Clips idle, wave and walk live in presentation/black-mannequin/blender/mannequin_animated.blend. Exports are presentation/black-mannequin/exports/mannequin_animated.glb with 3 animations and presentation/black-mannequin/exports/joint_dump.csv with 1,612 rows. Walk frames 1 and 24 match exactly, and the swing ankle clears the stance ankle by about 8.4 cm at mid-swing.

The bridge in simulation/mannequin_bridge.py converts bone quaternions to atlas joint angles with a documented sign table, clamps to config limits, and overlays waist, neck and arm targets through StandingController.target_rad while the legs keep the standing target. Tests in tests/test_mannequin_bridge.py pass 15 of 15, and the detailed overlay regression passes 32 of 32. The 8 second proof run in presentation/black-mannequin/exports/bridge_metrics.json shows pelvis z between 0.8996 and 0.9000 m, maximum tilt 1.58 degrees, both feet in contact 100 percent of steps, right shoulder pitch peaking at 69.2 degrees, right elbow at 49.2 degrees, neck yaw reaching -10 degrees, and hips near zero. Code Reviewer approved R8 after an independent re-run. Canonical config and MJCF files carry no diff.

Deferred follow-ups are a MuJoCo walking gait controller using the walk rows of joint_dump.csv, and optional viewer or AI commander layers on top. This note exists because current_plan.md was replaced by a concurrent digital-twin plan while R8 was in flight, and that file was left untouched.
