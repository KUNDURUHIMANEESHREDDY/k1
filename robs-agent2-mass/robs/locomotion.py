"""Locomotion policy: a slow, stable gait toward a floor target.

walk_to(target_pos, model, data, dt) returns joint-position targets (a dict
mapping leg joint name -> angle in radians) for a gait that inches the humanoid
toward target_pos. It is stateless from the caller's perspective and is meant
to be invoked once per sim step, blended with the standing PD (root roll/pitch)
so the torso stays upright.

Design notes
------------
* Targets are joint *positions*, not velocities: the root is a free joint and
  cannot be velocity-actuated, so locomotion must emerge from the leg servos.
* The gait never commands the root; it only moves the leg position servos.
* One foot stays loaded at all times (single support) or both feet are down
  (double support): the swing foot is lifted before the stance leg pushes, so
  the push always reacts against a planted foot instead of popping both feet
  into the air.
* Steps are small and slow; joint targets are clamped to the MJCF ranges so the
  servos never wind up past their limits.
"""

import mujoco

_LEG_JOINTS = (
    "right_hip",
    "right_knee",
    "right_ankle",
    "left_hip",
    "left_knee",
    "left_ankle",
)

# Gait constants (radians / seconds).
_STEP_PERIOD = 2.0  # seconds per full step (one leg swings, then switch)
_STOP_THRESHOLD = 0.05  # m: close enough to target -> return standing targets
_SWING_HIP = -0.08  # swing-leg hip target (forward for +x travel)
_SWING_KNEE = -0.25  # swing-leg knee target (lifts the foot)
_STANCE_HIP = +0.30  # stance-leg hip target (pushes the body forward)

# Sub-phase fractions within one step.
_LIFT_END = 0.30  # lift the swing foot, load the stance foot
_PUSH_END = 0.75  # hold the swing foot forward, gently push the stance leg


def _joint_info(model):
    """Resolve and cache leg-joint ids and angle ranges for the given model."""
    if not hasattr(walk_to, "_jids") or walk_to._model_id is not id(model):
        walk_to._model_id = id(model)
        walk_to._jids = {}
        walk_to._ranges = {}
        for name in _LEG_JOINTS:
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
            walk_to._jids[name] = jid
            walk_to._ranges[name] = model.jnt_range[jid].copy()
    return walk_to._jids, walk_to._ranges


def _clamp(value, rng):
    lo, hi = float(rng[0]), float(rng[1])
    return float(min(max(value, lo), hi))


def walk_to(target_pos, model, data, dt):
    """Return leg joint-position targets that step toward target_pos.

    Parameters
    ----------
    target_pos : array-like
        (x, y, z) of the target (only x is used for the walking direction).
    model, data : mujoco.MjModel, mujoco.MjData
        The loaded simulation. Only data.qpos[0] (root x) and the joint model
        are read.
    dt : float
        Seconds since the last call (one sim timestep).

    Returns
    -------
    dict
        {joint_name: target_angle_rad} for the six leg joints. Values of 0.0
        hold the standing pose. Returns all zeros (standing) when within
        _STOP_THRESHOLD of the target.
    """
    _, ranges = _joint_info(model)

    target_x = float(target_pos[0])
    base_x = float(data.qpos[0])

    standing = {name: 0.0 for name in _LEG_JOINTS}

    # Close enough to the target: stop and stand, resetting the gait phase so
    # the next approach starts cleanly.
    if abs(target_x - base_x) < _STOP_THRESHOLD:
        walk_to._t_cycle = 0.0
        walk_to._stance = "left"
        return standing

    direction = 1.0 if target_x > base_x else -1.0

    # Initialise / advance the gait phase once per call.
    if not hasattr(walk_to, "_t_cycle"):
        walk_to._t_cycle = 0.0
        walk_to._stance = "left"
    walk_to._t_cycle += dt
    if walk_to._t_cycle >= _STEP_PERIOD:
        walk_to._t_cycle = 0.0
        walk_to._stance = "right" if walk_to._stance == "left" else "left"
    phase = walk_to._t_cycle / _STEP_PERIOD
    swing = "right" if walk_to._stance == "left" else "left"

    if phase < _LIFT_END:
        lift, push = True, False
    elif phase < _PUSH_END:
        lift, push = True, True
    else:
        lift, push = False, False

    targets = dict(standing)
    sgn = direction
    if lift:
        for joint, value in (
            (swing + "_hip", _SWING_HIP),
            (swing + "_knee", _SWING_KNEE),
        ):
            targets[joint] = _clamp(
                value * (sgn if joint.endswith("_hip") else 1.0), ranges[joint]
            )
    if push:
        targets[walk_to._stance + "_hip"] = _clamp(
            _STANCE_HIP * sgn, ranges[walk_to._stance + "_hip"]
        )
    return targets
