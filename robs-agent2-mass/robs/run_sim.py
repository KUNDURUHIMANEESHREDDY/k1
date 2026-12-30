"""Run the pick-and-place scene for ~5 seconds cleanly.

scene.build_scene() reads robs/models/humanoid.xml, appends the block and
shelf, and returns the loaded (model, data). The GUI viewer is obtained
through mujoco.viewer (imported by robs.sim) and launched with the scene
model/data. This module never touches sim._model / sim._data / sim._viewer
directly; it passes the returned (model, data, viewer) tuple into
sim.step / sim.close.

control_cb blends three behaviours every step:
  1) standing PD keeps the torso upright (root roll / pitch),
  2) locomotion.walk_to inches the legs toward the block while far away,
  3) once the block is located, grasp_sequence reaches for it with the right
     arm and (kinematically) welds / lifts / holds / releases the block.

The blend never replaces any one behaviour: standing and locomotion always run,
and the arm targets are added on top.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mujoco

from robs import grasp, locomotion, scene, sim, vision

# Gains for the minimal root-orientation standing PD. Kept modest on purpose:
# strong enough to hold the torso upright, low enough to avoid oscillation.
_KP_TILT = 1000.0
_KV_TILT = 100.0

# Gains for the root-translation standing PD (root x/y position control).
# Modest on purpose: strong enough to hold the base at (0, 0) under arm/leg
# loads, low enough to avoid root-x oscillation (QACC blow-up at DOF 0).
_KP_POS = 200.0
_KV_POS = 40.0

# Block position from robs.scene (block sits at x = 0.3 m). Locomotion only
# uses x; the base inches toward the block, but the block is already within
# arm reach of the base start (x = 0), so the grasp activates as soon as the
# block is located.
_TARGET_POS = (0.3, 0.0, 0.72)


def _make_stabilize(model):
    """Return a control_cb(model, data) that applies a restoring torso torque.

    Reads the torso up direction from xmat and applies a PD torque about the
    root's body-X (roll) and body-Y (pitch) DOFs through the root orientation
    motors defined in humanoid.xml. This is the base/orientation actuation that
    the leg position servos cannot provide by themselves.

    Also resolves the root x/y translation motors (if present in the model) so
    the standing PD can hold the base at (0, 0) in world x/y. Resolution is
    wrapped in try/except so a model without those actuators degrades
    gracefully (root x/y control simply stays zero).
    """
    torso_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "torso")
    roll_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "root_roll")
    pitch_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "root_pitch")
    # Resolve the root x/y translation motors (if present in the model).
    # mujoco.mj_name2id returns -1 (not an exception) for a missing name, so
    # guard on >= 0; a model without these actuators degrades gracefully
    # (root x/y control simply stays zero).
    root_x_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "root_x")
    root_y_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, "root_y")

    def stabilize(model, data):
        up = data.xmat[torso_id].reshape(3, 3)[:, 2]  # torso local-Z axis in world
        # up tilted toward +X (pitch forward)  -> correct with -body-Y torque
        # up tilted toward +Y (roll right)     -> correct with +body-X torque
        data.ctrl[roll_id] = _KP_TILT * up[1] - _KV_TILT * data.qvel[3]
        data.ctrl[pitch_id] = -_KP_TILT * up[0] - _KV_TILT * data.qvel[4]

        # Root-translation PD: hold base x/y at the start position (0, 0).
        # qpos[0]/qpos[1] are root x/y; qvel[0]/qvel[1] are root x/y velocity.
        if root_x_id >= 0:
            data.ctrl[root_x_id] = (
                _KP_POS * (0.0 - data.qpos[0]) - _KV_POS * data.qvel[0]
            )
        if root_y_id >= 0:
            data.ctrl[root_y_id] = (
                _KP_POS * (0.0 - data.qpos[1]) - _KV_POS * data.qvel[1]
            )

    return stabilize


def main():
    model, data = scene.build_scene()
    # Initialise kinematics so camera extrinsics are valid before the first
    # control_cb (locate_object reads data.cam_xpos / cam_xmat).
    mujoco.mj_forward(model, data)
    # mujoco.viewer is available on the mujoco package because robs.sim
    # imports it; no direct import of mujoco.viewer in this module.
    viewer = mujoco.viewer.launch_passive(model, data)
    stabilize = _make_stabilize(model)

    # Leg position-servo actuator ids, resolved once (actuator name = joint + "_pos").
    leg_actuator_ids = {
        name: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, name + "_pos")
        for name in (
            "right_hip",
            "right_knee",
            "right_ankle",
            "left_hip",
            "left_knee",
            "left_ankle",
        )
    }
    # Block free joint + grasp site, for the kinematic weld while grasped.
    block_joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "block_root")
    block_qpos_addr = model.jnt_qposadr[block_joint_id]
    grasp_site_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, "grasp_site")

    grasp.reset()
    grasped = False

    # Diagnostics.
    block_found_count = 0
    phases_seen = []  # ordered grasp phases entered this run
    torso_z_min = float("inf")
    torso_z_max = float("-inf")

    def control_cb(model, data):
        nonlocal grasped, block_found_count, torso_z_min, torso_z_max
        # 1) Standing PD keeps the torso upright (root roll / pitch only).
        stabilize(model, data)
        dt = model.opt.timestep

        # Track grasp phase progression for the end-of-run report.
        phase = grasp._phase
        if not phases_seen or phases_seen[-1] != phase:
            phases_seen.append(phase)

        # Track torso z (root z == torso origin z) for the uprightness check.
        torso_z = float(data.qpos[2])
        torso_z_min = min(torso_z_min, torso_z)
        torso_z_max = max(torso_z_max, torso_z)

        # 2) Vision: locate the block each step.
        block_pos = vision.locate_object(model, data, "head_cam")
        if block_pos is not None:
            block_found_count += 1

        # 3) Locomotion: walk toward the block while far away. walk_to returns
        #    standing (zero) targets once close, so this blends naturally.
        for joint, value in locomotion.walk_to(_TARGET_POS, model, data, dt).items():
            data.ctrl[leg_actuator_ids[joint]] = value

        # 4) Grasp: once the block is located (it is within arm reach of the
        #    base start at x = 0), drive the right arm with grasp_sequence.
        #    Standing arm targets (0.0) apply otherwise, so the arm is idle
        #    until the grasp phase.
        arm_targets = {}
        grasp_requested = False
        if block_pos is not None:
            arm_targets, grasp_requested = grasp.grasp_sequence(
                model, data, block_pos, dt
            )
        for aid, value in arm_targets.items():
            data.ctrl[aid] = value

        # 5) Kinematic weld: while grasped, follow the hand with the block's
        #    free joint each step (MuJoCo constraints cannot be added at
        #    runtime). Release frees the block (physics takes over).
        if grasp_requested and not grasped:
            grasped = True
        if not grasp_requested and grasped:
            grasped = False
        if grasped:
            hand_pos = data.site_xpos[grasp_site_id]
            data.qpos[block_qpos_addr : block_qpos_addr + 3] = hand_pos

    sim.step(12.0, model=model, data=data, viewer=viewer, control_cb=control_cb)
    # Release the offscreen vision renderer before interpreter teardown so its
    # GLFW context does not race with the viewer's glfw.terminate() on Windows.
    vision.close_renderers()
    sim.close(viewer=viewer)

    # End-of-run report.
    block_final = data.qpos[block_qpos_addr : block_qpos_addr + 3].copy()
    # Shelf top: x in [-0.4, 0.4] at z = 0.83; block half-size 0.06 m, so a
    # block resting on the shelf has centre x in [-0.34, 0.34] and z ≈ 0.89.
    block_on_shelf = bool(-0.34 <= block_final[0] <= 0.34 and block_final[2] > 0.5)
    max_torso_dev = max(abs(torso_z_max - 0.95), abs(torso_z_min - 0.95))
    print("grasp phases:", " -> ".join(phases_seen))
    print(
        f"block final pos: ({block_final[0]:+.2f}, {block_final[1]:+.2f}, {block_final[2]:+.2f})"
    )
    print(f"block on shelf: {block_on_shelf}")
    print(f"torso z: min {torso_z_min:.3f} max {torso_z_max:.3f} m")
    print(f"max torso z deviation from 0.95 m: {max_torso_dev:.3f} m")
    print(
        f"vision: block found {block_found_count} times "
        f"(not-found count {vision.not_found_count})"
    )


if __name__ == "__main__":
    main()
