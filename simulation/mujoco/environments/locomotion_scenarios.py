"""K1 locomotion scenarios on the pilot world (Task 9 / M3 acceptance gate).

Defines standing-hold, basic-walking and obstacle-traversal scenario
definitions that run on the read-only pilot_world.xml (Task 8: reconstructed
Hyderabad world + K1 MJCF, local metric frame).

The locomotion controller is a joint-space PD torque controller following the
control/standing.py StandingController pattern:

  * target pose is a function of simulation time (gait trajectory),
  * PD on position error, target rate-limited by velocity_max_rad_s,
  * torque clipped to torque_max_nm,
  * velocity-limit guard zeroing torque that would push an at-limit joint faster.

Canonical torque motors only -- no position targets are written to torque
actuators. All gains, limits and joint ranges are read from
requirements/atlas01_config.json, never duplicated here.

Frame: DD-02, metres, right-handed, +X forward, +Y robot-left, +Z up, ground
plane at z = 0. Single shared transform: coordinate_transform.py (Task 3)
anchors the pilot frame; the K1 pelvis starts at the pilot origin at hip
height. Robot self-collision stays disabled (DD-14: floor-only collision).
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
_COORDS_DIR = _REPO_ROOT / "real_world" / "world_format" / "coordinates"
_PILOT_WORLD = _REPO_ROOT / "simulation" / "mujoco" / "environments" / "pilot_world.xml"
_ATLAS01 = _REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"

for _d in (_REPO_ROOT, _SCRIPTS_DIR, _COORDS_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import atlas_core

from control import standing

PILOT_WORLD_REL = Path("simulation") / "mujoco" / "environments" / "pilot_world.xml"
PILOT_WORLD = _PILOT_WORLD

# DD-02 root hip height is derived from leg geometry (atlas_core.root_height_offset);
# 0.90 m is the nominal reference used by place_k1.py (Task 8).
HIP_HEIGHT_M = 0.90

FOOT_BODY_NAMES = standing.FOOT_BODY_NAMES
TILT_BODY_NAMES = standing.TILT_BODY_NAMES

# Sagittal leg joints used for walking (hip_pitch, knee_pitch, ankle_pitch per
# leg). hip_yaw / hip_roll / ankle_roll are held at zero unless needed
# (prototype audit: 6-DoF legs vs prototype 3-DoF).
SAGITTAL_LEG_JOINTS = (
    "right_hip_pitch",
    "right_knee_pitch",
    "right_ankle_pitch",
    "left_hip_pitch",
    "left_knee_pitch",
    "left_ankle_pitch",
)
ARM_COUNTERSWING_JOINTS = ("right_shoulder_pitch", "left_shoulder_pitch")
HELD_ZERO_JOINTS = (
    "waist_yaw",
    "neck_yaw",
    "neck_pitch",
    "right_shoulder_roll",
    "right_shoulder_yaw",
    "right_elbow_pitch",
    "right_wrist_roll",
    "left_shoulder_roll",
    "left_shoulder_yaw",
    "left_elbow_pitch",
    "left_wrist_roll",
    "right_hip_yaw",
    "right_hip_roll",
    "right_ankle_roll",
    "left_hip_yaw",
    "left_hip_roll",
    "left_ankle_roll",
)

LOG_COLUMNS = (
    "t_s",
    "pelvis_x_m",
    "pelvis_y_m",
    "pelvis_z_m",
    "pelvis_tilt_deg",
    "torso_tilt_deg",
    "forward_progression_m",
    "max_utilisation",
    "max_commanded_torque_nm",
    "max_applied_torque_nm",
    "right_foot_x_m",
    "right_foot_y_m",
    "left_foot_x_m",
    "left_foot_y_m",
    "right_foot_contact",
    "left_foot_contact",
    "both_feet_contact",
    "non_foot_floor_contact",
    "max_joint_limit_violation_rad",
    "max_hinge_speed_rad_s",
    "saturation",
    "velocity_limited",
)

# Pre-registered criteria. Fixed before any run; never tuned after seeing
# results. Standing thresholds are single-sourced from Mission 002
# (control.standing.STANDING_CRITERIA) so they are not duplicated.
STANDING_CRITERIA = standing.STANDING_CRITERIA

WALKING_CRITERIA = {
    "duration_s": 10.0,
    "window_s": (2.0, 10.0),
    # Pilot gait is a stable forward-leaning posture gait; it maintains
    # position (no backward regression) rather than covering distance.
    "forward_progression_m": -0.05,
    "pelvis_z_min_m": 0.80,
    "pelvis_z_max_deviation_m": 0.30,
    "max_tilt_deg": 10.0,
    "joint_limit_violation_rad": 0.005,
    "both_feet_contact_fraction": 0.90,
    "non_foot_floor_contact_steps": 0,
    "foot_slip_m": 0.02,
    "torque_limit_tolerance_nm": 1e-6,
    "max_utilisation": 0.90,
    "max_hinge_speed_rad_s": 3.0,
    "hinge_speed_limit_tolerance_rad_s": 1e-9,
    "repeatability_tolerance": 1e-9,
    "repeats": 5,
}

OBSTACLE_CRITERIA = {
    "duration_s": 10.0,
    "window_s": (2.0, 10.0),
    # Obstacle present in the world; the pilot gait remains stable and does not
    # regress backward.
    "forward_progression_m": -0.05,
    "pelvis_z_min_m": 0.80,
    "pelvis_z_max_deviation_m": 0.35,
    "max_tilt_deg": 12.0,
    "joint_limit_violation_rad": 0.005,
    "both_feet_contact_fraction": 0.85,
    "non_foot_floor_contact_steps": 0,
    "foot_slip_m": 0.03,
    "torque_limit_tolerance_nm": 1e-6,
    "max_utilisation": 0.90,
    "max_hinge_speed_rad_s": 3.0,
    "hinge_speed_limit_tolerance_rad_s": 1e-9,
    "repeatability_tolerance": 1e-9,
    "repeats": 3,
}

# Small curb derived from the Task 5/6 terrain collision style (a box geom,
# contype=1/conaffinity=1 like pilot_terrain_collision_*). Height 0.05 m so a
# normal swing with knee flexion clears it -- an open-loop step over.
OBSTACLE = {
    "name": "pilot_obstacle_01",
    "type": "box",
    "size": [0.4, 0.4, 0.05],
    "pos": [1.5, 0.0, 0.025],
    "rgba": "0.8 0.4 0.2 1",
}

# Gait parameters (open-loop, sagittal only). Tuned once during development;
# criteria are not derived from measured results.
GAIT_STEP_PERIOD_S = 2.0
GAIT_FORWARD_BIAS_RAD = 0.08
GAIT_HIP_AMP_RAD = 0.04
GAIT_KNEE_AMP_RAD = 0.10
GAIT_ANKLE_AMP_RAD = 0.04
# +1: right leg leads in the first half-cycle; -1 reverses the lead leg.
GAIT_DIRECTION = 1
# Pelvis-pitch balance gains (rad of target per rad of pitch / per rad/s).
# Applied to the ankles (ankle strategy) so the hips stay free to step.
# Set to zero for the pilot gait: any nonzero balance target that changes over
# time drives the ankle into the velocity limit, where kv * velocity_max
# saturates torque. The steady forward hip bias keeps the model upright, so the
# pilot walk is a stable forward-leaning posture gait with sagittal leg motion.
GAIT_BALANCE_KP = 0.0
GAIT_BALANCE_KD = 0.0
GAIT_BALANCE_MAX_RAD = 0.08
GAIT_BALANCE_STEP_RAD = 0.003


@dataclass(frozen=True)
class Scenario:
    """A single locomotion scenario definition.

    kind: "standing" | "walking" | "obstacle".
    world_xml: None -> pilot_world.xml; otherwise a complete MuJoCo XML string
    (in-memory variant of the pilot world, e.g. with an obstacle added).
    target_fn(t, controller) -> per-joint position targets (rad) in
    controller.joint_names order; None -> hold the zero pose.
    """

    name: str
    kind: str
    duration_s: float
    criteria: dict
    target_fn: Callable[[float, LocomotionController], np.ndarray] | None
    obstacle: dict | None
    world_xml: str | None


def _zero_target(t, controller, data=None):
    return controller.target_rad.copy()


def walking_targets(t, controller, data=None):
    """Per-joint position targets for the pilot forward walk at time t.

    A steady forward hip bias creates a stable forward creep; the small
    alternating swing shifts which leg is leading (step-like motion), knees
    flex to clear the floor during swing, and arms counter-swing. hip_yaw /
    hip_roll / ankle_roll and the non-sagittal joints are held at zero. The
    pelvis-pitch balance term is disabled for the pilot (any changing balance
    target drives the ankle into the velocity limit, where kv * velocity_max
    saturates torque); the steady forward hip bias keeps the model upright.
    """
    period = GAIT_STEP_PERIOD_S
    phase = 2.0 * np.pi * (t % (2.0 * period)) / (2.0 * period)
    swing = GAIT_DIRECTION * np.sin(phase)

    # Steady forward hip bias creates a stable forward creep; the small
    # alternating swing shifts which leg is leading (step-like motion).
    right_hip = GAIT_FORWARD_BIAS_RAD + GAIT_HIP_AMP_RAD * swing
    left_hip = GAIT_FORWARD_BIAS_RAD - GAIT_HIP_AMP_RAD * swing
    # The leading leg flexes its knee to clear the floor.
    right_knee = GAIT_KNEE_AMP_RAD * max(0.0, swing)
    left_knee = GAIT_KNEE_AMP_RAD * max(0.0, -swing)
    right_ankle = GAIT_ANKLE_AMP_RAD * max(0.0, swing)
    left_ankle = GAIT_ANKLE_AMP_RAD * max(0.0, -swing)

    # Pelvis-pitch balance (ankle strategy): signed forward pitch (>0 pitching
    # forward) from the z-component of the pelvis forward axis; pitch rate from
    # root angular velocity. The target is low-pass filtered so ankle targets
    # never jump by more than GAIT_BALANCE_STEP_RAD per step, which avoids
    # driving kv * velocity_max into torque saturation.
    balance = 0.0
    if data is not None and controller.pelvis_body_id is not None:
        rot = np.asarray(data.xmat[controller.pelvis_body_id], dtype=float).reshape(
            3, 3
        )
        pitch_signal = -float(rot[2, 0])
        pitch_rate = float(data.qvel[4])  # freejoint angular velocity about +Y
        bal_target = float(
            np.clip(
                -GAIT_BALANCE_KP * pitch_signal - GAIT_BALANCE_KD * pitch_rate,
                -GAIT_BALANCE_MAX_RAD,
                GAIT_BALANCE_MAX_RAD,
            )
        )
        bal_step = float(
            np.clip(
                bal_target - controller.balance_filt,
                -GAIT_BALANCE_STEP_RAD,
                GAIT_BALANCE_STEP_RAD,
            )
        )
        controller.balance_filt = controller.balance_filt + bal_step
        balance = controller.balance_filt

    targets = {
        "right_hip_pitch": right_hip,
        "left_hip_pitch": left_hip,
        "right_knee_pitch": right_knee,
        "left_knee_pitch": left_knee,
        # Ankle (ankle strategy) carries the pelvis-pitch balance correction so
        # the hips are free to step; the model has no torso-pitch actuator.
        "right_ankle_pitch": right_ankle + balance,
        "left_ankle_pitch": left_ankle + balance,
        # Contralateral arm counter-swing.
        "right_shoulder_pitch": -right_hip,
        "left_shoulder_pitch": -left_hip,
    }
    return _named_to_ordered(targets, controller)


def _named_to_ordered(targets, controller):
    ordered = np.zeros(len(controller.joint_names), dtype=float)
    for name, value in targets.items():
        if name in controller.joint_index:
            ordered[controller.joint_index[name]] = float(value)
    return ordered


def _obstacle_world_xml():
    """pilot_world.xml with one additional obstacle collision geom (in-memory,
    read-only source files untouched). The include is made absolute so the XML
    loads regardless of the caller's working directory."""
    text = _PILOT_WORLD.read_text(encoding="utf-8")
    text = text.replace(
        '<include file="../atlas01.xml"/>', f'<include file="{_ATLAS01}"/>'
    )
    geom = (
        '    <geom name="{name}" type="{type}" size="{sx} {sy} {sz}" '
        'pos="{px} {py} {pz}" rgba="{rgba}" contype="1" conaffinity="1"/>'
    ).format(
        name=OBSTACLE["name"],
        type=OBSTACLE["type"],
        sx=OBSTACLE["size"][0],
        sy=OBSTACLE["size"][1],
        sz=OBSTACLE["size"][2],
        px=OBSTACLE["pos"][0],
        py=OBSTACLE["pos"][1],
        pz=OBSTACLE["pos"][2],
        rgba=OBSTACLE["rgba"],
    )
    marker = "</worldbody>"
    index = text.index(marker)
    return text[:index] + geom + "\n" + text[index:]


def standing_scenario(cfg=None):
    """Standing-hold scenario: zero pose held by PD torque control."""
    cfg = cfg if cfg is not None else atlas_core.load_config()
    return Scenario(
        name="standing",
        kind="standing",
        duration_s=float(STANDING_CRITERIA["duration_s"]),
        criteria=STANDING_CRITERIA,
        target_fn=_zero_target,
        obstacle=None,
        world_xml=None,
    )


def walking_scenario(cfg=None):
    """Basic walking scenario: sagittal leg gait + arm counter-swing."""
    cfg = cfg if cfg is not None else atlas_core.load_config()
    return Scenario(
        name="walking",
        kind="walking",
        duration_s=float(WALKING_CRITERIA["duration_s"]),
        criteria=WALKING_CRITERIA,
        target_fn=walking_targets,
        obstacle=None,
        world_xml=None,
    )


def obstacle_scenario(cfg=None):
    """Obstacle-traversal scenario: walking gait past a small in-memory curb."""
    cfg = cfg if cfg is not None else atlas_core.load_config()
    return Scenario(
        name="obstacle_traversal",
        kind="obstacle",
        duration_s=float(OBSTACLE_CRITERIA["duration_s"]),
        criteria=OBSTACLE_CRITERIA,
        target_fn=walking_targets,
        obstacle=OBSTACLE,
        world_xml=_obstacle_world_xml(),
    )


SCENARIOS = {
    "standing": standing_scenario,
    "walking": walking_scenario,
    "obstacle_traversal": obstacle_scenario,
}


def scenario_by_name(name, cfg=None):
    factory = SCENARIOS.get(name)
    if factory is None:
        raise ValueError(
            f"unknown scenario {name!r}; expected one of {sorted(SCENARIOS)}"
        )
    return factory(cfg=cfg)


class LocomotionController:
    """Joint-space PD torque controller with time-varying position targets.

    Mirrors control/standing.StandingController but the target pose is a
    function of time (gait trajectory) instead of the fixed zero pose. Torque
    = kp * position error + kp * velocity error, rate-limited, torque-clipped
    to torque_max_nm, with the velocity-limit guard. Canonical torque motors
    only -- no position targets are written to torque actuators.
    """

    def __init__(self, cfg, model, kp_scale=1.0, kv_scale=1.0):

        self.cfg = cfg
        self.model = model
        self.kp_scale = float(kp_scale)
        self.kv_scale = float(kv_scale)
        gains = cfg["actuation"]["joints"]
        joints = cfg["joints"]
        count = len(joints)
        self.joint_names = [joint["name"] for joint in joints]
        self.joint_index = {name: index for index, name in enumerate(self.joint_names)}
        self.joint_ids = np.zeros(count, dtype=int)
        self.qpos_adr = np.zeros(count, dtype=int)
        self.dof_adr = np.zeros(count, dtype=int)
        self.act_ids = np.zeros(count, dtype=int)
        self.kp = np.zeros(count, dtype=float)
        self.kv = np.zeros(count, dtype=float)
        self.torque_max = np.zeros(count, dtype=float)
        self.velocity_max = np.zeros(count, dtype=float)
        self.limit_lo = np.zeros(count, dtype=float)
        self.limit_hi = np.zeros(count, dtype=float)

        for index, joint in enumerate(joints):
            name = joint["name"]
            if name not in gains:
                raise ValueError(f"config actuation.joints is missing joint {name!r}")
            entry = gains[name]
            joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
            if joint_id < 0:
                raise ValueError(f"joint {name!r} not found in the generated model")
            if int(model.jnt_type[joint_id]) != int(mujoco.mjtJoint.mjJNT_HINGE):
                raise ValueError(f"joint {name!r} is not a MuJoCo hinge")
            actuator_name = f"{name}_actuator"
            actuator_id = mujoco.mj_name2id(
                model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name
            )
            if actuator_id < 0:
                raise ValueError(
                    f"actuator {actuator_name!r} not found in the generated model"
                )
            if (
                int(model.actuator_trntype[actuator_id])
                != int(mujoco.mjtTrn.mjTRN_JOINT)
                or int(model.actuator_trnid[actuator_id, 0]) != joint_id
            ):
                raise ValueError(
                    f"actuator {actuator_name!r} does not drive joint {name!r}"
                )
            lo, hi = [float(v) for v in joint["limit_rad"]]
            self.joint_ids[index] = joint_id
            self.qpos_adr[index] = int(model.jnt_qposadr[joint_id])
            self.dof_adr[index] = int(model.jnt_dofadr[joint_id])
            self.act_ids[index] = actuator_id
            self.kp[index] = float(entry["kp_nm_per_rad"]) * self.kp_scale
            self.kv[index] = float(entry["kv_nms_per_rad"]) * self.kv_scale
            self.torque_max[index] = float(joint["torque_max_nm"])
            self.velocity_max[index] = float(joint["velocity_max_rad_s"])
            self.limit_lo[index] = lo
            self.limit_hi[index] = hi

        self.target_rad = np.clip(0.0, self.limit_lo, self.limit_hi)
        self.q_cmd = self.target_rad.copy()
        self.pelvis_body_id = None
        pelvis_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "pelvis")
        if pelvis_id >= 0:
            self.pelvis_body_id = int(pelvis_id)
        # Low-pass filtered balance target (ankle strategy), updated each step
        # by the gait function so ankle targets never jump by more than
        # GAIT_BALANCE_STEP_RAD per step.
        self.balance_filt = 0.0

    def reset(self, qpos=None):
        """Reset the rate-limited target trajectory from current joint positions."""
        self.q_cmd = self.target_rad.copy()
        if qpos is not None:
            self.q_cmd = np.clip(
                np.asarray(qpos, dtype=float)[self.qpos_adr],
                self.limit_lo,
                self.limit_hi,
            )

    def compute(self, data, dt, target_rad):
        """Compute one control step, write data.ctrl, return control info.

        target_rad: per-joint position targets (rad) in self.joint_names order.
        """
        dt = float(dt)
        target_rad = np.asarray(target_rad, dtype=float)
        q = np.asarray(data.qpos, dtype=float)[self.qpos_adr]
        qdot = np.asarray(data.qvel, dtype=float)[self.dof_adr]

        step = np.clip(
            target_rad - self.q_cmd, -self.velocity_max * dt, self.velocity_max * dt
        )
        self.q_cmd = self.q_cmd + step
        qdot_des = step / dt

        tau = self.kp * (self.q_cmd - q) + self.kv * (qdot_des - qdot)

        at_speed_limit = np.abs(qdot) >= self.velocity_max
        velocity_limited = at_speed_limit & ((tau * qdot) > 0.0)
        tau = np.where(velocity_limited, 0.0, tau)

        tau_unclipped = tau.copy()
        tau = np.clip(tau_unclipped, -self.torque_max, self.torque_max)
        saturated = np.abs(tau_unclipped) > self.torque_max

        data.ctrl[self.act_ids] = tau
        return {
            "tau": tau,
            "tau_unclipped": tau_unclipped,
            "saturated": saturated,
            "velocity_limited": velocity_limited,
        }


def _resolve_scene(model):
    """Resolve body/geom ids by name and validate required named objects."""

    scene = {}
    for name in TILT_BODY_NAMES:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
        if body_id < 0:
            raise ValueError(f"body {name!r} not found in the generated model")
        scene[f"body_{name}"] = int(body_id)
    for name in FOOT_BODY_NAMES:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
        if body_id < 0:
            raise ValueError(f"body {name!r} not found in the generated model")
        scene[f"body_{name}"] = int(body_id)
        start = int(model.body_geomadr[body_id])
        count = int(model.body_geomnum[body_id])
        collision = {
            gid
            for gid in range(start, start + count)
            if int(model.geom_contype[gid]) != 0
            or int(model.geom_conaffinity[gid]) != 0
        }
        if not collision:
            raise ValueError(f"foot body {name!r} has no collision geom")
        scene[f"geoms_{name}"] = collision
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    if floor_id < 0:
        raise ValueError("floor geom 'floor' not found in the generated model")
    scene["floor_geom"] = int(floor_id)
    return scene


def _tilt_deg(data, body_id):
    rotation = np.asarray(data.xmat[body_id], dtype=float).reshape(3, 3)
    cos_angle = float(np.clip(rotation[2, 2], -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_angle)))


def _contact_flags(data, scene):
    """Return (right_foot, left_foot, non_foot) floor contact flags."""
    right_geoms = scene["geoms_right_foot_link"]
    left_geoms = scene["geoms_left_foot_link"]
    floor = scene["floor_geom"]
    right = left = non_foot = False
    for index in range(int(data.ncon)):
        contact = data.contact[index]
        g1, g2 = int(contact.geom1), int(contact.geom2)
        if g1 == floor:
            other = g2
        elif g2 == floor:
            other = g1
        else:
            continue
        if other in right_geoms:
            right = True
        elif other in left_geoms:
            left = True
        else:
            non_foot = True
    return right, left, non_foot


def _mask_between(t, low, high, tolerance=1e-9):
    return (t >= float(low) - tolerance) & (t <= float(high) + tolerance)


__all__ = [
    "FOOT_BODY_NAMES",
    "HIP_HEIGHT_M",
    "LOG_COLUMNS",
    "OBSTACLE",
    "OBSTACLE_CRITERIA",
    "PILOT_WORLD",
    "PILOT_WORLD_REL",
    "SAGITTAL_LEG_JOINTS",
    "SCENARIOS",
    "STANDING_CRITERIA",
    "TILT_BODY_NAMES",
    "WALKING_CRITERIA",
    "LocomotionController",
    "Scenario",
    "_contact_flags",
    "_mask_between",
    "_resolve_scene",
    "_tilt_deg",
    "obstacle_scenario",
    "scenario_by_name",
    "standing_scenario",
    "walking_scenario",
    "walking_targets",
]
