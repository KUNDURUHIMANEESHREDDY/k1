"""Grasp sequence: approach, close, lift, hold, place, release.

The right arm is position-servoed to reach the block. The block is "grasped"
with a kinematic follow: while grasped, the block's free-joint qpos is set to
the hand position each step. MuJoCo does not support runtime-added constraints,
so this kinematic weld is the practical substitute for a fixed constraint.
Releasing frees the block (physics takes over and it falls back down).

grasp_sequence(model, data, block_pos, dt) returns (targets, grasp_requested):
  targets : dict {right-arm actuator name -> target angle} applied to data.ctrl
  grasp_requested : True while the grasp should be active (close / lift / hold / place)

States
------
approach   move the hand toward block_pos (two-link IK in the X-Z plane)
close      grasp_requested=True (kinematic weld to the hand)
lift       raise the hand (and grasped block) to _LIFT_Z
hold       maintain the lifted grasp
place      sweep the grasped hand toward the shelf (_SHELF_POS)
release    grasp_requested=False (free the block)
done       grasp complete; arm holds its last pose
"""

from __future__ import annotations

import math

import mujoco
import numpy as np

_RIGHT_SHOULDER_ACT = "right_shoulder_pos"
_RIGHT_ELBOW_ACT = "right_elbow_pos"
_RIGHT_SHOULDER_JNT = "right_shoulder"
_RIGHT_ELBOW_JNT = "right_elbow"
_SHOULDER_BODY = "right_upper_arm"
_GRASP_SITE = "grasp_site"
_BLOCK_JOINT = "block_root"

# Link lengths (m) from humanoid.xml geometry.
_UPPER_ARM = 0.27
_LOWER_ARM = 0.24

# State machine.
_APPROACH = "approach"
_CLOSE = "close"
_LIFT = "lift"
_HOLD = "hold"
_PLACE = "place"
_RELEASE = "release"
_DONE = "done"

_CLOSE_THRESHOLD = 0.05  # m: hand close enough to block to close the grasp
_CLOSE_DURATION = 0.30  # s
_LIFT_Z = 0.80  # m: lift target hand height. Must stay within the arm's
# reachable envelope: the elbow range (0-1.5 rad) keeps the
# hand at least ~0.35 m from the shoulder (z ~1.17), so the
# previous 1.05 m target was unreachable and the state machine
# stalled in lift forever.
_LIFT_SPEED = 0.45  # m/s
_HOLD_DURATION = 0.0  # s: no hold; the state machine only advances when
# vision locates the block, which is unreliable once the
# arm occludes part of the welded block, so the grasp
# goes straight from lift to place.

# Shelf position (m): static table top where the grasped block is placed.
_SHELF_POS = (0.0, 0.0, 0.83)

# Place sweep: move the grasped hand from the lift pose to a point above the
# shelf centre, then release so the block lands on the shelf. The release
# point is above the shelf top (hand bottom clears it), so the arm never
# presses against the static shelf. The block falls the last few centimetres
# onto the shelf and comes to rest centred on it. The arm stays pointed
# downward throughout (like the approach), so the head camera keeps seeing
# the block while the hand moves.
_PLACE_SPEED = 0.45  # m/s: sweep speed of the place command toward the shelf
_PLACE_THRESHOLD = 0.05  # m: place command close enough to target -> release
# Release point at the shelf surface (hand bottom clears the shelf top, so the
# block lands on the shelf rather than being held above it). The block settles
# onto the shelf top at z = _SHELF_POS[2].
_PLACE_TARGET = np.array([0.0, 0.0, _SHELF_POS[2]], dtype=float)

# Module-level state (single-robot sim).
_phase = _APPROACH
_pt = 0.0
_grasped = False
_lift_z_cmd = 0.0
_lift_target = None  # (x, y, z_entry) frozen at lift entry; only z ramps
_place_cmd = None
_place_stage = 0  # 0: lift vertically at fixed x, y; 1: sweep x to shelf centre
_dbg_place_prints = 0


def reset():
    """Reset the grasp state machine (call once at the start of a run)."""
    global _phase, _pt, _grasped, _lift_z_cmd, _lift_target, _place_cmd, _place_stage
    _phase = _APPROACH
    _pt = 0.0
    _grasped = False
    _lift_z_cmd = 0.0
    _lift_target = None
    _place_cmd = None
    _place_stage = 0


def _cached(model, attr, builder):
    cached = getattr(grasp_sequence, attr, None)
    if cached is None or getattr(grasp_sequence, "_model_id", None) != id(model):
        cached = builder(model)
        setattr(grasp_sequence, attr, cached)
        grasp_sequence._model_id = id(model)
    return cached


def _arm_ids(model):
    def build(m):
        return {
            "shoulder": mujoco.mj_name2id(
                m, mujoco.mjtObj.mjOBJ_ACTUATOR, _RIGHT_SHOULDER_ACT
            ),
            "elbow": mujoco.mj_name2id(
                m, mujoco.mjtObj.mjOBJ_ACTUATOR, _RIGHT_ELBOW_ACT
            ),
        }

    return _cached(model, "_arm_ids", build)


def _jnt_ranges(model):
    def build(m):
        return {
            _RIGHT_SHOULDER_JNT: m.jnt_range[
                mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, _RIGHT_SHOULDER_JNT)
            ].copy(),
            _RIGHT_ELBOW_JNT: m.jnt_range[
                mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, _RIGHT_ELBOW_JNT)
            ].copy(),
        }

    return _cached(model, "_jnt_ranges", build)


def _site_id(model):
    return mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_SITE, _GRASP_SITE)


def _block_joint_id(model):
    return mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, _BLOCK_JOINT)


def _block_qvel_addr(model):
    def build(m):
        return m.jnt_dofadr[
            mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, _BLOCK_JOINT)
        ]

    return _cached(model, "_block_qvel_addr", build)


def _clamp(value, rng):
    return float(min(max(value, float(rng[0])), float(rng[1])))


def _hand_pos(model, data):
    """World position of the grasp site (right hand)."""
    return data.site_xpos[_site_id(model)].copy()


def _ik(model, data, target):
    """Two-link IK: right shoulder/elbow targets to place the hand at target.

    Both arm joints rotate about Y, so the arm moves in the X-Z plane. Returns
    {shoulder: angle, elbow: angle} clamped to MJCF ranges, or None if the
    target is out of reach (the caller still clamps, so this is a best effort).
    """
    aid = _arm_ids(model)
    ranges = _jnt_ranges(model)

    sh_body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, _SHOULDER_BODY)
    sx, _, sz = data.xpos[sh_body]
    tx, _, tz = target

    dx = tx - sx
    dz = sz - tz  # positive = target below shoulder
    r = math.hypot(dx, dz)
    reach = _UPPER_ARM + _LOWER_ARM

    if r > reach:
        # Out of reach: aim as far as possible in the same direction.
        if r <= 1e-9:
            return None
        dx = dx * reach / r
        dz = dz * reach / r
        r = reach

    cos_e = (r * r - _UPPER_ARM * _UPPER_ARM - _LOWER_ARM * _LOWER_ARM) / (
        2 * _UPPER_ARM * _LOWER_ARM
    )
    cos_e = max(-1.0, min(1.0, cos_e))
    e = math.acos(cos_e)  # positive elbow bend

    s = math.atan2(dz, dx) - math.atan2(
        _LOWER_ARM * math.sin(e), _UPPER_ARM + _LOWER_ARM * math.cos(e)
    )

    s = _clamp(s, ranges[_RIGHT_SHOULDER_JNT])
    e = _clamp(e, ranges[_RIGHT_ELBOW_JNT])
    return {aid["shoulder"]: s, aid["elbow"]: e}


def grasp_sequence(model, data, block_pos, dt):
    """Advance the grasp state machine by one step.

    Parameters
    ----------
    model, data : mujoco.MjModel, mujoco.MjData
    block_pos : (x, y, z) block world position from locate_object, or None
    dt : float, seconds since the last call

    Returns
    -------
    (targets, grasp_requested)
    """
    global _phase, _pt, _grasped, _lift_z_cmd, _lift_target, _place_cmd, _place_stage

    _pt += dt
    aid = _arm_ids(model)
    hand_pos = _hand_pos(model, data)

    targets = {aid["shoulder"]: 0.0, aid["elbow"]: 0.0}
    grasp_requested = False
    ik = None
    if not hasattr(grasp_sequence, "_dbg_last_phase"):
        grasp_sequence._dbg_last_phase = None
    if _phase != grasp_sequence._dbg_last_phase:
        bqadr = model.jnt_qposadr[_block_joint_id(model)]
        block_pos_now = data.qpos[bqadr : bqadr + 3]
        if not hasattr(grasp_sequence, "_dbg_place_t"):
            grasp_sequence._dbg_place_t = 0.0
        if _phase == _PLACE and grasp_sequence._dbg_last_phase != _PLACE:
            grasp_sequence._dbg_place_t = 0.0
        if _phase == _PLACE:
            grasp_sequence._dbg_place_t += dt
            if not hasattr(grasp_sequence, "_dbg_place_prints"):
                grasp_sequence._dbg_place_prints = 0
            if grasp_sequence._dbg_place_prints < 60:
                grasp_sequence._dbg_place_prints += 1
                print(
                    f"[place] hand={np.array2string(hand_pos, precision=2)} block={np.array2string(block_pos_now, precision=2)} grasp_req={grasp_requested}"
                )
        if grasp_sequence._dbg_last_phase is None:
            print(
                f"[dbg] start -> {_phase} hand={np.array2string(hand_pos, precision=2)} block={np.array2string(block_pos_now, precision=2)}"
            )
        else:
            print(
                f"[dbg] {grasp_sequence._dbg_last_phase} -> {_phase} hand={np.array2string(hand_pos, precision=2)} block={np.array2string(block_pos_now, precision=2)}"
            )
        grasp_sequence._dbg_last_phase = _phase

    if _phase == _APPROACH:
        if block_pos is not None:
            ik = _ik(model, data, tuple(float(c) for c in block_pos))
            if ik is not None:
                targets = ik
            dist = float(np.linalg.norm(hand_pos - np.asarray(block_pos, dtype=float)))
            if dist < _CLOSE_THRESHOLD:
                _phase = _CLOSE
                _pt = 0.0
                grasp_requested = True
                _grasped = True

    elif _phase == _CLOSE:
        grasp_requested = True
        _grasped = True
        if block_pos is not None:
            ik = _ik(model, data, tuple(float(c) for c in block_pos))
            if ik is not None:
                targets = ik
        if _pt >= _CLOSE_DURATION:
            _phase = _LIFT
            _pt = 0.0
            _lift_z_cmd = float(hand_pos[2])

    elif _phase == _LIFT:
        grasp_requested = True
        _grasped = True
        _lift_z_cmd = min(_LIFT_Z, _lift_z_cmd + _LIFT_SPEED * dt)
        if _lift_target is None:
            # Freeze x, y at lift entry: reading the live hand each step lets x
            # drift toward the shoulder's x (~0.17), shrinking reach below the
            # elbow's min-reach (~0.35 m, elbow range 0-1.5 rad) so the IK
            # clamps and the hand can never reach the lift height.
            _lift_target = (hand_pos[0], hand_pos[1], _lift_z_cmd)
        ik = _ik(model, data, (_lift_target[0], _lift_target[1], _lift_z_cmd))
        if ik is not None:
            targets = ik
        if hand_pos[2] >= 0.69:
            # Exit lift at the catch pose: the arm points down and the head
            # camera sees the block clearly (close phase ran at 100% vision).
            # place takes over a moving hand so the sweep to the shelf keeps
            # vision locked on the block.
            _phase = _PLACE
            _pt = 0.0
            _place_cmd = None

    elif _phase == _HOLD:
        grasp_requested = True
        _grasped = True
        ik = _ik(model, data, (hand_pos[0], hand_pos[1], _LIFT_Z))
        if ik is not None:
            targets = ik
        if _pt >= _HOLD_DURATION:
            _phase = _PLACE
            _pt = 0.0
            _place_cmd = None

    elif _phase == _PLACE:
        grasp_requested = True
        _grasped = True
        if not hasattr(grasp_sequence, "_dbg_place_prints"):
            grasp_sequence._dbg_place_prints = 0
        if _place_cmd is None:
            _place_cmd = hand_pos.copy()
            _place_stage = 0
        if _place_stage == 0:
            # Lift vertically at the catch x (~0.3), outside the shelf
            # x-span [-0.2, 0.2], so the arm never touches the shelf.
            _place_cmd[2] = min(_PLACE_TARGET[2], _place_cmd[2] + _PLACE_SPEED * dt)
            if _place_cmd[2] >= _PLACE_TARGET[2] - 1e-3:
                _place_stage = 1
        else:
            # Sweep toward the shelf centre at shelf-top height. Release only
            # once the hand has reached both (x ~= 0 and z ~= shelf top), so
            # the block is released ON the shelf surface rather than mid-air.
            # z=0.83 is unreachable at the catch x (elbow clamps), so the hand
            # z only converges to the shelf top once x is near the centre.
            step = _PLACE_SPEED * dt
            if abs(_place_cmd[0]) > step:
                _place_cmd[0] -= step if _place_cmd[0] > 0 else -step
            else:
                _place_cmd[0] = 0.0
                _place_cmd[1] = 0.0
            if _place_cmd[2] < _PLACE_TARGET[2]:
                _place_cmd[2] = min(_PLACE_TARGET[2], _place_cmd[2] + _PLACE_SPEED * dt)
            hand_z = float(hand_pos[2])
            if abs(_place_cmd[0]) < 1e-3 and hand_z >= _PLACE_TARGET[2] - 1e-2:
                _phase = _RELEASE
                _pt = 0.0
                _place_cmd = None
            if grasp_sequence._dbg_place_prints < 80:
                grasp_sequence._dbg_place_prints += 1
                bqadr = model.jnt_qposadr[_block_joint_id(model)]
                block_pos_now = data.qpos[bqadr : bqadr + 3]
                print(
                    f"[place] hand={np.array2string(hand_pos, precision=2)} block={np.array2string(block_pos_now, precision=2)} cmd={np.array2string(_place_cmd, precision=2)} gr={grasp_requested}"
                )
        ik = (
            None
            if _place_cmd is None
            else _ik(model, data, (_place_cmd[0], _place_cmd[1], _place_cmd[2]))
        )
        if ik is not None:
            targets = ik

    elif _phase == _RELEASE:
        grasp_requested = False
        _grasped = False
        _phase = _DONE

    # While the block is kinematically welded to the hand, kill any residual
    # block velocity (e.g. gained while falling before the catch) so contact
    # forces against the hand / floor cannot build up and destabilise the
    # humanoid's free root joint (no root position control, only roll/pitch PD).
    if grasp_requested:
        badr = _block_qvel_addr(model)
        data.qvel[badr : badr + 6] = 0.0

    # _DONE: keep the arm at its last (lifted) pose; grasp_requested stays False.
    return targets, grasp_requested
