# Plan — robs humanoid simulator (MuJoCo v1, Isaac Lab v2 target)

## Status
Greenfield FEATURE (pivoted from PyBullet single-arm plan). Python 3.11.9, pip works. **MuJoCo 4.2.0 installed & verified** (mujoco + mujoco.viewer + glfw + pyopengl all import). Isaac Lab / Isaac Sim NOT installed — heavy NVIDIA Omniverse download, can't verify here; documented as v2 port target.

## User decisions (locked)
- Simulators: **both MuJoCo (v1, verified) + Isaac Lab (v2 target)**
- Robot: **full humanoid** — bipedal, "everything like a human" (arms, legs, torso, head, sensors)
- Conditions: **real physics** — actuator torque/speed caps, battery mass, center of gravity, domain randomization
- First demo task: **walk to object → vision locate → grasp → lift → place on shelf → release** (locomotion + vision + manipulation on one body)
- Baseline brain: **integrated AI/vision** — scripted walking + camera-based object detection + scripted grasp for v1 (learned policy = v2 replacement)
- Buyer demo: OEMs / Physical AI labs; goal = first paying customer / pre-seed

## Investigation Report

### Conventions in scope
No AGENTS.md, no .agents/skills/, no docs/_invariants/ (greenfield). Local conventions being established:
- modules in snake_case under robs/
- MuJoCo: mujoco.MjModel.from_xml_path / from_xml_string, mujoco.MjData, mujoco.viewer.launch_passive, mj_step in a timed loop
- Hard Rule 5: every new module exposes one producer function consumed by a script in the same task
- XML models (MJCF/URDF) live under robs/models/

### Existing objects this change extends
None (greenfield). PyBullet plan in current_plan.md is superseded in full.

### Genuinely new surface
- requirements.txt (mujoco, numpy, opencv-python-headless for vision)
- robs/__init__.py
- robs/sim.py — MuJoCo model load, step loop, viewer launch/close
- robs/models/humanoid.xml — bipedal humanoid MJCF: joints, actuators, IMU, camera, torso/head/limbs, real masses + COM
- robs/scene.py — ground plane, object block, shelf, camera/light placement
- robs/locomotion.py — gait pattern producing joint targets to walk to a target
- robs/vision.py — camera image -> object position (color-based CV detection)
- robs/grasp.py — IK-ish grasp: approach, close fixed constraint on object, lift
- robs/demo_pick_place.py — full task: walk → locate → grasp → lift → place → release
- robs/run_sim.py — entry main() wiring sim+scene+humanoid+demo
- robs/bom.yaml — off-the-shelf BOM (motors, sensors, compute) matching the simulated model
- robs/isaac/humanoid.usd + robs/isaac/porting.md — Isaac Lab USD skeleton + porting doc (v2; unverified until Isaac Sim installed)

### Stored vs derived vs projected
- Stored: MuJoCo body/joint positions, actuator states, object/shelf poses (live in physics server)
- Derived: end-effector pose (site positions), object pixel->world via camera model, gait joint targets
- Projected: BOM spec sheet maps simulated actuator specs to real part numbers

### Producers and consumers
- Task 1: Producer init_sim in sim.py; Consumer main in run_sim.py
- Task 2: Producer load_humanoid (from humanoid.xml); Consumer sim loop / demo
- Task 3: Producer build_scene in scene.py; Consumer run_sim.py / demo
- Task 4: Producer walk_to in locomotion.py; Consumer demo_pick_place.py
- Task 5: Producer locate_object in vision.py + grasp in grasp.py; Consumer demo_pick_place.py
- Task 6: Producer run_pick_place in demo_pick_place.py; Consumer main in run_sim.py (runs full demo)
- Task 7: Producer constrained model (humanoid.xml edits) + bom.yaml; Consumer sim verifies torque/speed caps respected
- Task 8: Producer usd_export skeleton in isaac/; Consumer porting.md (v2, blocked on Isaac Sim install)

### Open questions for the user
None blocking v1. Isaac Lab v2 is documented but unverifiable until they install NVIDIA Isaac Sim/Omniverse.

## Tasks (numbered; v1 tasks 1-7 are the shippable flagship demo)

1. Scaffold project + core MuJoCo sim loop. Create requirements.txt, robs/__init__.py, robs/sim.py (init_sim, step, close), robs/run_sim.py (main: load empty model, viewer, step N seconds, close). Verifies MuJoCo GUI opens & closes cleanly. — DONE (Code Reviewer APPROVED; minor docstring/import/opencv findings to clean up during Task 2 edits).
2. Humanoid body XML. Create robs/models/humanoid.xml (bipedal MJCF: torso, head, 2 arms, 2 legs with revolute joints, actuators, IMU + camera sensors, realistic masses/COM). load_humanoid returns model+data. EDIT robs/sim.py (load_humanoid + path detection in init_sim). EDIT robs/run_sim.py (use load_humanoid instead of empty model; clean up Task 1 review findings). **ACCEPTANCE: torso holds z≈0.95 and COM x≈0 for the full 5s (measured over time, not just at t=0). REJECTED once for collapse at 0.06s — must achieve standing stability before Task 3.**
3. Scene + objects. Create robs/scene.py (build_scene: ground plane, object block, table/shelf, overhead light, camera aimed at workspace). Wire into run_sim.py.
4. Locomotion policy. Create robs/locomotion.py (walk_to: gait pattern computes joint position targets to move base toward a target). Producer/consumer with demo.
5. Vision + grasp. Create robs/vision.py (locate_object: camera image -> object world position via color threshold) and robs/grasp.py (approach target, fixed-constraint grasp, lift, release). Opencv-python-headless for image processing. — CODE DELIVERED (vision 700/700 block detection, torso stable, exit 0). BLOCKER: block on floor at z=0.06 below arm reach (~0.66); locomotion too slow (~1.5cm/5s) to reach block at x=1.0. Grasp→lift can't complete until fixed.
5.5. FIX block reachability + locomotion speed. EDIT robs/scene.py (make block static, place at arm-reachable height z≈0.72). EDIT robs/locomotion.py (increase gait step amplitude so base reaches block in ~4s). **ACCEPTANCE: python robs/run_sim.py shows humanoid walk→locate→grasp→lift block, torso z≈0.95, exit 0.**
6. Full pick-and-place demo. Create robs/demo_pick_place.py (run_pick_place: walk to object → vision locate → grasp → lift → place on shelf → release). Edit run_sim.py main() to run demo.
7. Physics constraints + BOM spec sheet. Edit humanoid.xml (actuator torque/speed limits, add battery mass link to match real COM). Create robs/bom.yaml (off-the-shelf motors/sensors/compute part numbers mirroring simulated actuators). Verifies sim respects torque/speed caps.
8. Isaac Lab port target (v2). Create robs/isaac/humanoid.usd skeleton + robs/isaac/porting.doc (MJCF→USD conversion path, Isaac Lab task setup). Marked unverified until Isaac Sim installed; does not block v1.

## Conventions that apply (local, being established)
- mujoco.viewer.launch_passive for GUI; viewer.close() balanced
- mj_step in a timed loop (real-time-ish), never a single step
- snake_case modules under robs/; XML models under robs/models/
- vision uses opencv-python-headless (headless, no GUI backend needed)

## Failure modes to avoid
- Viewer window closes immediately (keep viewer running loop, not script exit)
- Humanoid falls over on load (stiff enough PD gains, feet contact, reasonable COM)
- Vision threshold fails under MuJoCo lighting (tune HSV range, log object pixel coords to verify)
- Fixed-constraint grasp jitters/drops object (constraint stiffness/damping, only grasp when close)
- Torque/speed caps violated by gait targets (clamp targets to actuator limits in locomotion.py)

## Out of scope
- Isaac Lab runtime verification (needs Isaac Sim install — v2), learned neural policies (v2), multi-robot, ROS2 integration, hardware manufacturing, video recording.

---
**Old PyBullet plan fully superseded.** Awaiting your approval to begin delegating Task 1.
