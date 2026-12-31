"""Blender mannequin clip -> ATLAS-01 MuJoCo bridge (wave/idle overlay proof).

Simulated overlay only. Not physical validation, and no walking claim: leg
targets stay on the zero-pose StandingController while waist, neck and arm
targets are overlaid from Blender clips. Canonical config/MJCF are read-only
inputs: every joint axis, limit and gain is resolved from
requirements/atlas01_config.json through control.standing.StandingController.

Frame mapping (robot-from-Blender)
----------------------------------
The Blender model faces -Y and the atlas robot faces +X. Robot coordinates
from Blender coordinates:

    X_r = -Y_b
    Y_r = +X_b
    Z_r = +Z_b

i.e. v_r = M v_b with M = [[0,-1,0],[1,0,0],[0,0,1]] (det +1, rotation about
Z by +90 deg). Atlas left limbs sit at Blender +X (verified in the rig task,
presentation/black-mannequin/blender/build_rig.py).

Angle conversion
----------------
joint_dump.csv quaternions are Blender *local pose* rotations (wxyz). For
each joint the rotation vector is projected onto one local bone axis:
pitch joints about local X, limb-axis yaw joints (incl. waist/neck yaw,
whose bones point along global Z) about local Y, and roll joints about
local Z. The per-joint (axis, sign) table below is derived by mapping each
config axis a_r into Blender coords a_b = M^T a_r and checking alignment
with the bone's local axis at rest, and cross-checked against the rig's
empirical sign conventions recorded in
presentation/black-mannequin/blender/build_clips.py (forward raise /
elbow flexion = negative local X, knee flexion = positive local X,
neck nod forward = positive local X, positive local-Y yaw turns the face
toward Blender +X = robot-left). Angles are wrapped to [-pi, pi] and
clamped to the joint's configured limit_rad.

Clip sequencing for the proof run: Anim_Idle then Anim_Wave, split evenly
over --seconds (default 8 s -> idle 0-4 s, wave 4-8 s). Within a segment,
per-joint angles come from np.interp over the clip sample times, which
holds the end values outside the sampled range.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
for _dir in (_REPO_ROOT, _SCRIPTS_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

import atlas_core as core  # noqa: E402
from control import standing  # noqa: E402
from control.balance import RecoveryController  # noqa: E402
from control.gait import LEG_JOINTS, GaitController  # noqa: E402

CONFIG_PATH = _REPO_ROOT / "requirements" / "atlas01_config.json"
MODEL_PATH = _REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"
DEFAULT_CLIP_CSV = (
    _REPO_ROOT / "presentation" / "black-mannequin" / "exports" / "joint_dump.csv"
)
DEFAULT_METRICS_PATH = DEFAULT_CLIP_CSV.parent / "bridge_metrics.json"
DEFAULT_CLIP_SEQUENCE = ("Anim_Idle", "Anim_Wave")

# Predefined fall definition, fixed before any run and never tuned after
# seeing results: tilt above FALL_TILT_DEG at any step, or pelvis z below
# FALL_PELVIS_Z_M at any step.
FALL_TILT_DEG = 45.0
FALL_PELVIS_Z_M = 0.4

# Joints whose StandingController targets are overlaid from the clips.
# Leg targets are untouched (zero-pose standing target).
OVERLAY_JOINTS = (
    "waist_yaw",
    "neck_yaw",
    "neck_pitch",
    "right_shoulder_pitch",
    "right_shoulder_roll",
    "right_shoulder_yaw",
    "right_elbow_pitch",
    "right_wrist_roll",
    "left_shoulder_pitch",
    "left_shoulder_roll",
    "left_shoulder_yaw",
    "left_elbow_pitch",
    "left_wrist_roll",
)

# Per-joint (local axis index into the rotation vector [x, y, z], sign).
# Derivation: config axis a_r mapped to Blender a_b = M^T a_r (see module
# docstring); sign = +1 when a_b aligns with the bone's local axis at rest,
# -1 when antialigned. Pitch rows cross-checked empirically against
# build_clips.py; yaw/wrist rows likewise (positive local-Y yaw turns the
# face toward robot-left = atlas-positive for waist/neck yaw).
BLENDER_AXIS_SIGN = {
    "waist_yaw": (1, 1),  # local Y (bone along +Z_b)
    "neck_yaw": (1, 1),
    "neck_pitch": (0, 1),  # nod forward = +X (empirical)
    "right_shoulder_pitch": (0, -1),  # forward raise = -X (empirical)
    "right_shoulder_roll": (2, 1),
    "right_shoulder_yaw": (1, 1),
    "right_elbow_pitch": (0, -1),  # flexion = -X (empirical)
    "right_wrist_roll": (1, 1),
    "left_shoulder_pitch": (0, -1),
    "left_shoulder_roll": (2, -1),
    "left_shoulder_yaw": (1, -1),
    "left_elbow_pitch": (0, -1),
    "left_wrist_roll": (1, -1),
    # Leg rows (M10 gait extension of the R8 sign table, same frame mapping):
    # hip pitch forward swing = -local X, knee flexion = +local X, ankle
    # pitch toe-up (dorsiflexion) = -local X; yaw/roll mirrored for left leg
    # (signs flip with the mirrored axes), per axis_right = (-ax, ay, -az).
    "right_hip_yaw": (1, 1),
    "right_hip_roll": (2, 1),
    "right_hip_pitch": (0, -1),  # forward swing = -X (empirical)
    "right_knee_pitch": (0, 1),  # flexion = +X (empirical)
    "right_ankle_pitch": (0, -1),  # toe-up = -X (empirical)
    "right_ankle_roll": (2, 1),
    "left_hip_yaw": (1, -1),
    "left_hip_roll": (2, -1),
    "left_hip_pitch": (0, -1),
    "left_knee_pitch": (0, 1),
    "left_ankle_pitch": (0, -1),
    "left_ankle_roll": (2, -1),
}


class _PelvisRelativeRecoveryController(RecoveryController):
    """RecoveryController with pelvis-relative COM feedback, for walking.

    The stock controller measures COM error/velocity against a fixed world
    nominal (standing at the origin), so forward walking reads as a growing
    COM disturbance and the ankle torque brakes the gait (measured worse
    than StandingController alone; see run_walk tuning log in the M10 task
    report). This adapter keeps the same DD-02 ankle mapping, gains and
    deadband, but measures error/velocity relative to the pelvis body
    position, which is invariant to forward travel. balance.py is unchanged.
    """

    def __init__(self, cfg, model, pelvis_body):
        super().__init__(cfg, model)
        self._pelvis_body = int(pelvis_body)
        import mujoco as _mujoco

        tmp = _mujoco.MjData(model)
        _mujoco.mj_forward(model, tmp)
        pelvis_xy = np.asarray(tmp.xpos[self._pelvis_body], dtype=float)[:2]
        self._nominal_rel_xy = self.nominal_com_xy - pelvis_xy
        self._prev_rel_xy = None

    def reset(self, qpos=None):
        super().reset(qpos)
        self._prev_rel_xy = None

    def _recovery_torque(self, data, dt):
        com_xy = np.asarray(data.subtree_com[0], dtype=float)[:2]
        pelvis_xy = np.asarray(data.xpos[self._pelvis_body], dtype=float)[:2]
        rel_xy = com_xy - pelvis_xy
        if self._prev_rel_xy is None:
            rel_vel = np.zeros(2, dtype=float)
        else:
            rel_vel = (rel_xy - self._prev_rel_xy) / float(dt)
        self._prev_rel_xy = rel_xy.copy()
        err = rel_xy - self._nominal_rel_xy
        if float(np.linalg.norm(err)) < self.COM_DEADBAND_M:
            return np.zeros(len(self.joint_names), dtype=float)
        acc_des = -self.KP_COM * err - self.kd_com * rel_vel
        gain = self.recovery_scale * self.total_mass * self.com_height / 2.0
        tau = np.zeros(len(self.joint_names), dtype=float)
        tau[self.idx["right_ankle_pitch"]] = gain * acc_des[0]
        tau[self.idx["left_ankle_pitch"]] = gain * acc_des[0]
        tau[self.idx["left_ankle_roll"]] = gain * acc_des[1]
        tau[self.idx["right_ankle_roll"]] = -gain * acc_des[1]
        return tau


def _joint_limits(cfg, joint_name):
    for joint in cfg["joints"]:
        if joint["name"] == joint_name:
            lo, hi = joint["limit_rad"]
            return float(lo), float(hi)
    raise ValueError(f"joint {joint_name!r} not found in config")


def _rotation_vector_wrapped(quat_wxyz):
    """Rotation vector (rad, components in [-pi, pi]) of a wxyz quaternion."""
    q = np.asarray(quat_wxyz, dtype=float).reshape(4)
    norm = float(np.linalg.norm(q))
    if norm == 0.0 or not np.isfinite(norm):
        raise ValueError(f"quaternion must be finite and non-zero, got {quat_wxyz!r}")
    q = q / norm
    if q[0] < 0.0:  # shortest rotation: wrap angle into [-pi, pi]
        q = -q
    vec = q[1:4]
    sin_half = float(np.linalg.norm(vec))
    if sin_half < 1e-12:
        return np.zeros(3)
    angle = 2.0 * float(np.arctan2(sin_half, q[0]))
    return vec / sin_half * angle


def bone_quat_to_joint_angle(quat_wxyz, joint_name, cfg):
    """Convert one Blender local-pose quaternion (wxyz) to an atlas joint angle.

    Projects the wrapped rotation vector onto the joint's Blender local axis
    (BLENDER_AXIS_SIGN), then clamps to the joint's configured limit_rad.
    """
    if joint_name not in BLENDER_AXIS_SIGN:
        raise ValueError(f"no Blender axis/sign mapping for joint {joint_name!r}")
    lo, hi = _joint_limits(cfg, joint_name)
    axis_index, sign = BLENDER_AXIS_SIGN[joint_name]
    rotvec = _rotation_vector_wrapped(quat_wxyz)
    angle = sign * float(rotvec[axis_index])
    return float(np.clip(angle, lo, hi))


def load_clip_csv(path):
    """Load joint_dump.csv into {clip: {bone: {"times", "quats"}}} sorted by time.

    Quaternions are normalized on load and stored in wxyz order.
    """
    path = Path(path)
    grouped = {}
    with open(path, encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        required = {"clip", "time_s", "bone", "quat_w", "quat_x", "quat_y", "quat_z"}
        missing = required - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path} is missing columns {sorted(missing)}")
        for row in reader:
            times = float(row["time_s"])
            quat = np.array(
                [
                    float(row["quat_w"]),
                    float(row["quat_x"]),
                    float(row["quat_y"]),
                    float(row["quat_z"]),
                ],
                dtype=float,
            )
            norm = float(np.linalg.norm(quat))
            if norm == 0.0 or not np.isfinite(norm):
                raise ValueError(f"non-finite/zero quaternion in {path}: {row}")
            grouped.setdefault(row["clip"], {}).setdefault(row["bone"], []).append(
                (times, quat / norm)
            )
    clips = {}
    for clip_name, bones in grouped.items():
        clips[clip_name] = {}
        for bone, samples in bones.items():
            samples.sort(key=lambda item: item[0])
            times = []
            quats = []
            for t_value, quat in samples:
                if times and t_value == times[-1]:  # de-duplicate, keep last
                    quats[-1] = quat
                    continue
                times.append(t_value)
                quats.append(quat)
            clips[clip_name][bone] = {
                "times": np.asarray(times, dtype=float),
                "quats": np.asarray(quats, dtype=float),
            }
    return clips


def _clip_joint_angles(clips, clip_name, joint_name, cfg):
    """(times, clamped atlas angles) for one clip/joint from loaded clip data."""
    if clip_name not in clips:
        raise ValueError(
            f"clip {clip_name!r} not in clip data (have {sorted(clips)})"
        )
    bones = clips[clip_name]
    if joint_name not in bones:
        raise ValueError(f"clip {clip_name!r} has no bone {joint_name!r}")
    entry = bones[joint_name]
    angles = np.array(
        [
            bone_quat_to_joint_angle(quat, joint_name, cfg)
            for quat in entry["quats"]
        ],
        dtype=float,
    )
    return entry["times"], angles


def run_bridge(
    cfg=None,
    clip_csv=None,
    seconds=8.0,
    clip_sequence=DEFAULT_CLIP_SEQUENCE,
    collect_log=True,
):
    """Run StandingController with clip overlay on waist/neck/arm joints only.

    Returns a metrics dict (JSON-serializable except the optional "log").
    `fallen` uses the predefined FALL_TILT_DEG / FALL_PELVIS_Z_M thresholds;
    `passed` is True only when the run completed without falling.
    """
    import mujoco

    started = time.perf_counter()
    cfg = cfg if cfg is not None else core.load_config()
    clip_csv = Path(clip_csv) if clip_csv else DEFAULT_CLIP_CSV
    seconds = float(seconds)
    if seconds <= 0.0:
        raise ValueError(f"seconds must be positive, got {seconds}")
    sequence = tuple(clip_sequence)
    if not sequence:
        raise ValueError("clip_sequence must name at least one clip")

    clips = load_clip_csv(clip_csv)
    # Pre-convert every overlay joint series once (clamped to config limits).
    series = {
        clip_name: {
            joint_name: _clip_joint_angles(clips, clip_name, joint_name, cfg)
            for joint_name in OVERLAY_JOINTS
        }
        for clip_name in sequence
    }
    segment_s = seconds / len(sequence)

    def overlay_angle(t):
        index = min(int(t / segment_s), len(sequence) - 1) if segment_s > 0 else 0
        clip_name = sequence[index]
        local_t = t - index * segment_s
        return {
            joint_name: float(
                np.interp(local_t, times, angles)
            )
            for joint_name, (times, angles) in series[clip_name].items()
        }

    model = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
    dt = float(model.opt.timestep)
    steps_planned = int(round(seconds / dt))
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)

    controller = standing.StandingController(cfg, model)
    scene = standing._resolve_scene(model)
    pelvis_body = scene["body_pelvis"]
    joint_index = {
        name: controller.joint_names.index(name) for name in controller.joint_names
    }
    overlay_idx = [joint_index[name] for name in OVERLAY_JOINTS]
    hip_pitch_idx = [
        joint_index[name]
        for name in ("right_hip_pitch", "left_hip_pitch")
        if name in joint_index
    ]
    tracked = ("right_shoulder_pitch", "right_elbow_pitch", "neck_yaw")

    controller.reset(data.qpos)

    log = {
        "t_s": [],
        "pelvis_z_m": [],
        "pelvis_tilt_deg": [],
        "right_foot_contact": [],
        "left_foot_contact": [],
        "both_feet_contact": [],
        "right_shoulder_pitch_rad": [],
        "right_elbow_pitch_rad": [],
        "neck_yaw_rad": [],
        "max_abs_hip_pitch_rad": [],
    }

    steps_completed = 0
    fallen = False
    for step_index in range(steps_planned):
        t = step_index * dt
        targets = overlay_angle(t)
        for joint_name, angle in targets.items():
            controller.target_rad[joint_index[joint_name]] = angle
        controller.compute(data, dt)
        mujoco.mj_step(model, data)
        steps_completed = step_index + 1

        pelvis_z = float(np.asarray(data.xpos[pelvis_body], dtype=float)[2])
        tilt = standing._tilt_deg(data, pelvis_body)
        right_contact, left_contact, _non_foot = standing._contact_flags(data, scene)
        qpos = np.asarray(data.qpos, dtype=float)[controller.qpos_adr]

        if collect_log:
            log["t_s"].append(float((step_index + 1) * dt))
            log["pelvis_z_m"].append(pelvis_z)
            log["pelvis_tilt_deg"].append(float(tilt))
            log["right_foot_contact"].append(bool(right_contact))
            log["left_foot_contact"].append(bool(left_contact))
            log["both_feet_contact"].append(bool(right_contact and left_contact))
            for name in tracked:
                log[f"{name}_rad"].append(float(qpos[joint_index[name]]))
            log["max_abs_hip_pitch_rad"].append(
                float(np.max(np.abs(qpos[hip_pitch_idx]))) if hip_pitch_idx else 0.0
            )
        if tilt > FALL_TILT_DEG or pelvis_z < FALL_PELVIS_Z_M:
            fallen = True

    def _series(key):
        return np.asarray(log[key], dtype=float) if log[key] else np.array([])

    pelvis_z = _series("pelvis_z_m")
    tilt = _series("pelvis_tilt_deg")
    both = _series("both_feet_contact")
    metrics = {
        "passed": bool(not fallen and steps_completed == steps_planned),
        "fallen": bool(fallen),
        "fall_definition": {
            "max_tilt_deg": FALL_TILT_DEG,
            "min_pelvis_z_m": FALL_PELVIS_Z_M,
        },
        "clip_csv": str(clip_csv),
        "clip_sequence": list(sequence),
        "segment_duration_s": float(segment_s),
        "seconds": float(seconds),
        "timestep_s": float(dt),
        "steps_planned": int(steps_planned),
        "steps_completed": int(steps_completed),
        "pelvis_z_min_m": float(np.min(pelvis_z)) if pelvis_z.size else None,
        "pelvis_z_max_m": float(np.max(pelvis_z)) if pelvis_z.size else None,
        "pelvis_z_mean_m": float(np.mean(pelvis_z)) if pelvis_z.size else None,
        "max_tilt_deg": float(np.max(tilt)) if tilt.size else None,
        "both_feet_contact_fraction": float(np.mean(both)) if both.size else None,
        "foot_contact_fraction": {
            "right": float(np.mean(_series("right_foot_contact")))
            if log["right_foot_contact"]
            else None,
            "left": float(np.mean(_series("left_foot_contact")))
            if log["left_foot_contact"]
            else None,
        },
        "max_right_shoulder_pitch_rad": (
            float(np.max(_series("right_shoulder_pitch_rad")))
            if log["right_shoulder_pitch_rad"]
            else None
        ),
        "max_right_shoulder_pitch_deg": (
            float(np.degrees(np.max(_series("right_shoulder_pitch_rad"))))
            if log["right_shoulder_pitch_rad"]
            else None
        ),
        "min_right_shoulder_pitch_rad": (
            float(np.min(_series("right_shoulder_pitch_rad")))
            if log["right_shoulder_pitch_rad"]
            else None
        ),
        "max_right_elbow_pitch_rad": (
            float(np.max(_series("right_elbow_pitch_rad")))
            if log["right_elbow_pitch_rad"]
            else None
        ),
        "max_right_elbow_pitch_deg": (
            float(np.degrees(np.max(_series("right_elbow_pitch_rad"))))
            if log["right_elbow_pitch_rad"]
            else None
        ),
        "neck_yaw_range_rad": (
            [
                float(np.min(_series("neck_yaw_rad"))),
                float(np.max(_series("neck_yaw_rad"))),
            ]
            if log["neck_yaw_rad"]
            else None
        ),
        "max_abs_hip_pitch_rad": (
            float(np.max(_series("max_abs_hip_pitch_rad")))
            if log["max_abs_hip_pitch_rad"]
            else None
        ),
        "overlay_joints": list(OVERLAY_JOINTS),
        "axis_sign_table": {
            name: {"axis": int(axis), "sign": int(sign)}
            for name, (axis, sign) in sorted(BLENDER_AXIS_SIGN.items())
        },
        "wall_time_s": float(time.perf_counter() - started),
    }
    if collect_log:
        metrics["log"] = log
    return metrics


def compute_walk_metrics(
    log,
    *,
    walk_end_s,
    ramp_end_s,
    ramp_up_s=0.5,
    initial_pelvis_x_m=None,
):
    """Frozen-list walk metrics from a run_walk log dict (pure, deterministic).

    Distance/velocity are over the walk phase (t <= walk_end_s, i.e. before
    the ramp-down starts). Swing cycles are gait cycles (from the logged
    cumulative phase) fully inside the walk phase; clearance is the cycle's
    foot-z maximum minus the median foot z over that foot's contact steps in
    the walk phase. Stance slip is the median horizontal foot speed over
    contact steps in the walk phase. Stop settle is the earliest time at or
    after ramp_end_s from which tilt < 5 deg and pelvis horizontal speed
    < 0.05 m/s hold for every remaining logged step (None if never).
    """
    def arr(key):
        return np.asarray(log.get(key, []), dtype=float)

    def barr(key):
        return np.asarray(log.get(key, []), dtype=bool)

    t = arr("t_s")
    empty = {
        "forward_distance_walk_phase_m": None,
        "forward_distance_total_m": None,
        "mean_velocity_walk_phase_mps": None,
        "max_tilt_deg": None,
        "max_tilt_after_0p5_s_deg": None,
        "min_pelvis_z_after_0p5_s_m": None,
        "stop_settle_time_s": None,
        "stance_slip_median_mps": None,
    }
    if t.size == 0:
        return empty
    walk_end_s = float(walk_end_s)
    ramp_end_s = float(ramp_end_s)
    pelvis_x = arr("pelvis_x_m")
    pelvis_z = arr("pelvis_z_m")
    tilt = arr("pelvis_tilt_deg")
    x0 = float(pelvis_x[0] if initial_pelvis_x_m is None else initial_pelvis_x_m)
    walk_mask = t <= walk_end_s + 1e-9
    after_half = t > 0.5 + 1e-9
    walk_idx = int(np.count_nonzero(walk_mask)) - 1
    x_walk_end = float(pelvis_x[max(walk_idx, 0)])
    dist_walk = x_walk_end - x0

    def foot_speed(prefix):
        if t.size < 2:
            return np.zeros_like(t)
        vx = np.gradient(arr(f"{prefix}_foot_x_m"), t)
        vy = np.gradient(arr(f"{prefix}_foot_y_m"), t)
        return np.hypot(vx, vy)

    pelvis_speed = np.zeros_like(t)
    if t.size >= 2:
        pelvis_speed = np.hypot(
            np.gradient(pelvis_x, t), np.gradient(arr("pelvis_y_m"), t)
        )

    def finite_or_none(value):
        value = float(value)
        return value if np.isfinite(value) else None

    metrics = {
        "initial_pelvis_x_m": x0,
        "final_pelvis_x_m": float(pelvis_x[-1]),
        "forward_distance_walk_phase_m": finite_or_none(dist_walk),
        "forward_distance_total_m": finite_or_none(float(pelvis_x[-1]) - x0),
        "mean_velocity_walk_phase_mps": (
            finite_or_none(dist_walk / walk_end_s) if walk_end_s > 0 else None
        ),
        "max_tilt_deg": finite_or_none(np.max(tilt)) if tilt.size else None,
        "max_tilt_after_0p5_s_deg": (
            finite_or_none(np.max(tilt[after_half]))
            if np.any(after_half)
            else None
        ),
        "min_pelvis_z_after_0p5_s_m": (
            finite_or_none(np.min(pelvis_z[after_half]))
            if np.any(after_half)
            else None
        ),
        "min_pelvis_z_m": finite_or_none(np.min(pelvis_z)) if pelvis_z.size else None,
        "pelvis_z_final_m": float(pelvis_z[-1]) if pelvis_z.size else None,
    }

    phase = arr("gait_phase_cycles")
    slip_values = []
    per_foot = {}
    for prefix, label in (("right", "right"), ("left", "left")):
        contact = barr(f"{prefix}_foot_contact")
        foot_z = arr(f"{prefix}_foot_z_m")
        speed = foot_speed(prefix)
        contact_walk = contact & walk_mask
        slip = finite_or_none(np.median(speed[contact_walk])) if np.any(contact_walk) else None
        if slip is not None:
            slip_values.append(speed[contact_walk])
        stance_ref = (
            float(np.median(foot_z[contact_walk])) if np.any(contact_walk) else None
        )
        clearances = []
        swings = []
        full_clearances = []
        full_swings = []
        if phase.size == t.size and phase.size:
            n_cycles = int(np.floor(float(phase[walk_mask][-1]))) if np.any(walk_mask) else 0
            for cycle in range(max(n_cycles, 0)):
                in_cycle = walk_mask & (phase >= cycle) & (phase < cycle + 1.0)
                if not np.any(in_cycle):
                    continue
                clearance = (
                    float(np.max(foot_z[in_cycle]) - stance_ref)
                    if stance_ref is not None
                    else None
                )
                swing = bool(np.any(~contact[in_cycle]))
                clearances.append(clearance)
                swings.append(swing)
                if float(t[in_cycle][0]) >= float(ramp_up_s) - 1e-9:
                    full_clearances.append(clearance)
                    full_swings.append(swing)

        def frac_ok(values):
            vals = [v for v in values if v is not None]
            if not vals:
                return None
            return float(np.mean([v >= 0.03 for v in vals]))

        per_foot[label] = {
            "contact_fraction_walk_phase": (
                finite_or_none(np.mean(contact[walk_mask]))
                if np.any(walk_mask)
                else None
            ),
            "contact_fraction_total": finite_or_none(np.mean(contact))
            if contact.size
            else None,
            "stance_slip_median_mps": slip,
            "stance_height_m": stance_ref,
            "swing_clearance_max_m": (
                finite_or_none(max(c for c in clearances if c is not None))
                if any(c is not None for c in clearances)
                else None
            ),
            "swing_cycle_count": int(len(clearances)),
            "swing_fraction": (
                float(np.mean(swings)) if swings else None
            ),
            "clearance_ge_0p03_fraction": frac_ok(clearances),
            "full_amplitude_cycle_count": int(len(full_clearances)),
            "full_amplitude_swing_clearance_max_m": (
                finite_or_none(max(c for c in full_clearances if c is not None))
                if any(c is not None for c in full_clearances)
                else None
            ),
            "full_amplitude_clearance_ge_0p03_fraction": frac_ok(full_clearances),
        }
    metrics["per_foot"] = per_foot
    metrics["stance_slip_median_mps"] = (
        finite_or_none(np.median(np.concatenate(slip_values)))
        if slip_values
        else None
    )

    cond = (tilt < 5.0) & (pelvis_speed < 0.05)
    ramp_idx = int(np.searchsorted(t, ramp_end_s - 1e-9))
    settle = None
    if ramp_idx < t.size:
        bad = np.flatnonzero(~cond[ramp_idx:])
        if bad.size == 0:
            settle = 0.0
        else:
            settle_idx = ramp_idx + int(bad[-1]) + 1
            if settle_idx < t.size:
                settle = float(t[settle_idx] - ramp_end_s)
    metrics["stop_settle_time_s"] = settle
    after_ramp = t >= ramp_end_s - 1e-9
    metrics["max_tilt_after_ramp_deg"] = (
        finite_or_none(np.max(tilt[after_ramp])) if np.any(after_ramp) else None
    )
    metrics["final_pelvis_horizontal_speed_mps"] = (
        finite_or_none(np.mean(pelvis_speed[t >= t[-1] - 0.5 - 1e-9]))
        if t.size
        else None
    )
    return metrics


def run_walk(
    cfg=None,
    clip_csv=None,
    seconds_walk=6.0,
    stop_seconds=2.0,
    stride_frequency_hz=1.0,
    controller_kind="standing",
    arms="zero",
    collect_log=True,
    gait_kwargs=None,
):
    """Run the M10 treadmill gait under physics and return a metrics dict.

    Timeline: gait ramp-up inside the walk phase, ``seconds_walk`` of walking,
    then the gait ramp-down (default 0.5 s), then ``stop_seconds`` of stop
    observation. Leg targets from ``control.gait.GaitController`` are written
    to ``StandingController.target_rad`` every step (rate limiting, PD gains
    and torque clipping stay inside ``compute()``). ``controller_kind`` is
    ``"standing"`` (StandingController) or ``"recovery"`` (pelvis-relative
    RecoveryController adapter, same compute interface and DD-02 ankle
    mapping, COM feedback relative to the pelvis so forward travel is not
    braked; its detached ``target_rad`` copy is synced to the base target).
    ``arms="idle"`` overlays the R8 Anim_Idle clip on the R8
    overlay joints; ``arms="zero"`` leaves them at the standing zero.
    Returned metrics are JSON-serializable (the optional "log" aside).
    """
    import mujoco

    cfg = cfg if cfg is not None else core.load_config()
    clip_csv = Path(clip_csv) if clip_csv else DEFAULT_CLIP_CSV
    seconds_walk = float(seconds_walk)
    stop_seconds = float(stop_seconds)
    if seconds_walk <= 0.0 or stop_seconds < 0.0:
        raise ValueError("seconds_walk must be positive and stop_seconds non-negative")
    if controller_kind not in ("standing", "recovery"):
        raise ValueError(f"unknown controller_kind {controller_kind!r}")
    if arms not in ("zero", "idle"):
        raise ValueError(f"unknown arms mode {arms!r}")
    gait_kwargs = dict(gait_kwargs or {})
    gait_kwargs.setdefault("stride_frequency_hz", float(stride_frequency_hz))
    # Tuned default (M10 Task 1 probe I3, best measured): start the pattern
    # at the hip crossing with the swing knee already flexed, so the 0.5 s
    # ramp-up lifts the swing foot instead of scissoring both planted feet.
    gait_kwargs.setdefault("phase_offset_cycles", 0.25)

    gait = GaitController.from_walk_csv(clip_csv, cfg, **gait_kwargs)
    ramp_down_s = float(gait.ramp_down_s)
    walk_end_s = seconds_walk
    ramp_end_s = walk_end_s + ramp_down_s
    total_s = ramp_end_s + stop_seconds

    idle_series = {}
    if arms == "idle":
        clips = load_clip_csv(clip_csv)
        idle_series = {
            joint: _clip_joint_angles(clips, "Anim_Idle", joint, cfg)
            for joint in OVERLAY_JOINTS
        }

    model = mujoco.MjModel.from_xml_path(str(MODEL_PATH))
    dt = float(model.opt.timestep)
    steps_planned = int(round(total_s / dt))
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)

    if controller_kind == "recovery":
        scene_pre = standing._resolve_scene(model)
        controller = _PelvisRelativeRecoveryController(
            cfg, model, scene_pre["body_pelvis"]
        )
        base_controller = controller.base
    else:
        controller = standing.StandingController(cfg, model)
        base_controller = controller
    scene = standing._resolve_scene(model)
    pelvis_body = scene["body_pelvis"]
    torso_body = scene["body_torso_link"]
    foot_right_body = scene["body_right_foot_link"]
    foot_left_body = scene["body_left_foot_link"]
    joint_index = {
        name: controller.joint_names.index(name) for name in controller.joint_names
    }
    controller.reset(data.qpos)
    initial_pelvis = np.asarray(data.xpos[pelvis_body], dtype=float).copy()

    log = {
        "t_s": [],
        "pelvis_x_m": [],
        "pelvis_y_m": [],
        "pelvis_z_m": [],
        "pelvis_tilt_deg": [],
        "torso_tilt_deg": [],
        "right_foot_x_m": [],
        "right_foot_y_m": [],
        "right_foot_z_m": [],
        "left_foot_x_m": [],
        "left_foot_y_m": [],
        "left_foot_z_m": [],
        "right_foot_contact": [],
        "left_foot_contact": [],
        "gait_phase_cycles": [],
        "gait_amplitude": [],
    }
    steps_completed = 0
    stop_begun = False
    for step_index in range(steps_planned):
        if not stop_begun and gait.time_s >= walk_end_s - 1e-9:
            gait.begin_stop()
            stop_begun = True
        leg_targets = gait.targets()
        for joint_name, angle in leg_targets.items():
            controller.target_rad[joint_index[joint_name]] = angle
            if base_controller is not controller:
                base_controller.target_rad[joint_index[joint_name]] = angle
        if idle_series:
            t_now = float(gait.time_s)
            for joint_name, (times, angles) in idle_series.items():
                controller.target_rad[joint_index[joint_name]] = float(
                    np.interp(t_now, times, angles)
                )
        controller.compute(data, dt)
        mujoco.mj_step(model, data)
        gait.advance(dt)
        steps_completed = step_index + 1

        pelvis_pos = np.asarray(data.xpos[pelvis_body], dtype=float)
        right_pos = np.asarray(data.xpos[foot_right_body], dtype=float)
        left_pos = np.asarray(data.xpos[foot_left_body], dtype=float)
        right_contact, left_contact, _non_foot = standing._contact_flags(data, scene)
        log["t_s"].append(float((step_index + 1) * dt))
        log["pelvis_x_m"].append(float(pelvis_pos[0]))
        log["pelvis_y_m"].append(float(pelvis_pos[1]))
        log["pelvis_z_m"].append(float(pelvis_pos[2]))
        log["pelvis_tilt_deg"].append(float(standing._tilt_deg(data, pelvis_body)))
        log["torso_tilt_deg"].append(float(standing._tilt_deg(data, torso_body)))
        log["right_foot_x_m"].append(float(right_pos[0]))
        log["right_foot_y_m"].append(float(right_pos[1]))
        log["right_foot_z_m"].append(float(right_pos[2]))
        log["left_foot_x_m"].append(float(left_pos[0]))
        log["left_foot_y_m"].append(float(left_pos[1]))
        log["left_foot_z_m"].append(float(left_pos[2]))
        log["right_foot_contact"].append(bool(right_contact))
        log["left_foot_contact"].append(bool(left_contact))
        log["gait_phase_cycles"].append(float(gait.phase_cycles))
        log["gait_amplitude"].append(float(gait.amplitude))

    metrics = compute_walk_metrics(
        log,
        walk_end_s=walk_end_s,
        ramp_end_s=ramp_end_s,
        ramp_up_s=float(gait.ramp_up_s),
        initial_pelvis_x_m=float(initial_pelvis[0]),
    )
    metrics.update(
        {
            "controller_kind": controller_kind,
            "arms_mode": arms,
            "seconds_walk": seconds_walk,
            "stop_seconds": stop_seconds,
            "ramp_up_s": float(gait.ramp_up_s),
            "ramp_down_s": ramp_down_s,
            "total_seconds": float(total_s),
            "timestep_s": float(dt),
            "steps_planned": int(steps_planned),
            "steps_completed": int(steps_completed),
            "stride_frequency_hz": float(gait.stride_frequency_hz),
            "leg_joints": list(LEG_JOINTS),
            "gait_params": {
                "amplitude_scale": float(gait.amplitude_scale),
                "hip_pitch_scale": float(gait.hip_pitch_scale),
                "knee_pitch_scale": float(gait.knee_pitch_scale),
                "ankle_pitch_scale": float(gait.ankle_pitch_scale),
                "yaw_roll_scale": float(gait.yaw_roll_scale),
                "ankle_flat_scale": float(gait.ankle_flat_scale),
                "phase_offset_cycles": float(gait.phase_offset_cycles),
            },
        }
    )
    if collect_log:
        metrics["log"] = log
    return metrics


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seconds",
        type=float,
        default=8.0,
        help="total simulated seconds (default: 8; idle then wave, split evenly)",
    )
    parser.add_argument(
        "--clip-csv",
        default=str(DEFAULT_CLIP_CSV),
        help=f"joint_dump.csv path (default: {DEFAULT_CLIP_CSV})",
    )
    parser.add_argument(
        "--clip-sequence",
        default=",".join(DEFAULT_CLIP_SEQUENCE),
        help="comma-separated clip names in play order (default: Anim_Idle,Anim_Wave)",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_METRICS_PATH),
        help=f"bridge_metrics.json output path (default: {DEFAULT_METRICS_PATH})",
    )
    args = parser.parse_args(argv)
    sequence = tuple(
        name.strip() for name in args.clip_sequence.split(",") if name.strip()
    )
    out_path = Path(args.out)
    try:
        metrics = run_bridge(
            clip_csv=args.clip_csv, seconds=args.seconds, clip_sequence=sequence
        )
        error = None
    except Exception as exc:  # noqa: BLE001 - metrics are reported regardless
        metrics = {
            "passed": False,
            "fallen": None,
            "error": f"{type(exc).__name__}: {exc}",
            "clip_sequence": list(sequence),
            "seconds": float(args.seconds),
            "axis_sign_table": {
                name: {"axis": int(axis), "sign": int(sign)}
                for name, (axis, sign) in sorted(BLENDER_AXIS_SIGN.items())
            },
        }
        error = metrics["error"]

    payload = {key: value for key, value in metrics.items() if key != "log"}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(payload, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    def _fmt(value):
        return "n/a" if value is None else f"{value:.6g}"

    if error is not None:
        print(f"[FAIL] bridge run raised: {error}")
    print(f"passed: {metrics.get('passed')}")
    print(f"fallen: {metrics.get('fallen')}")
    print(
        "pelvis_z_m: "
        f"min={_fmt(metrics.get('pelvis_z_min_m'))} "
        f"max={_fmt(metrics.get('pelvis_z_max_m'))} "
        f"mean={_fmt(metrics.get('pelvis_z_mean_m'))}"
    )
    print(f"max_tilt_deg: {_fmt(metrics.get('max_tilt_deg'))}")
    print(
        "both_feet_contact_fraction: "
        f"{_fmt(metrics.get('both_feet_contact_fraction'))}"
    )
    print(
        "right_shoulder_pitch_deg: "
        f"max={_fmt(metrics.get('max_right_shoulder_pitch_deg'))}"
    )
    print(
        "right_elbow_pitch_deg: "
        f"max={_fmt(metrics.get('max_right_elbow_pitch_deg'))}"
    )
    print(f"neck_yaw_range_rad: {metrics.get('neck_yaw_range_rad')}")
    print(f"max_abs_hip_pitch_rad: {_fmt(metrics.get('max_abs_hip_pitch_rad'))}")
    print(f"metrics: {out_path}")
    return 0 if metrics.get("passed") else 1


if __name__ == "__main__":
    sys.exit(main())
