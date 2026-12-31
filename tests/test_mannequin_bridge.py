"""Tests for simulation/mannequin_bridge.py (Blender clip -> atlas overlay).

Synthetic quaternion cases are constructed from known axis/angle rotations
(mathutils-free: wxyz quaternions built directly). Expected signs follow
the bridge sign table, which is itself anchored to the clip's empirical
conventions in presentation/black-mannequin/blender/build_clips.py:
forward shoulder raise / elbow flexion = negative local X in Blender =
positive atlas angle; knee flexion = positive local X in Blender =
positive atlas angle; positive local-Y yaw turns toward robot-left.
"""

import math
from pathlib import Path

import atlas_core
import numpy as np
import pytest

from simulation.mannequin_bridge import (
    BLENDER_AXIS_SIGN,
    bone_quat_to_joint_angle,
    load_clip_csv,
)

REPO_ROOT = atlas_core.REPO_ROOT
CLIP_CSV = (
    REPO_ROOT / "presentation" / "black-mannequin" / "exports" / "joint_dump.csv"
)


def axis_quat(axis, degrees):
    """wxyz quaternion for a rotation of `degrees` about unit `axis` (tuple)."""
    half = math.radians(degrees) / 2.0
    s = math.sin(half)
    return np.array([math.cos(half), axis[0] * s, axis[1] * s, axis[2] * s])


def limits(cfg, joint_name):
    for joint in cfg["joints"]:
        if joint["name"] == joint_name:
            return joint["limit_rad"]
    raise KeyError(joint_name)


X = (1.0, 0.0, 0.0)
Y = (0.0, 1.0, 0.0)


# ---- pitch-axis sign/magnitude per joint type -----------------------------


def test_shoulder_pitch_forward_raise_is_positive(cfg):
    # Blender forward raise = -70 deg about local X -> atlas +70 deg.
    angle = bone_quat_to_joint_angle(
        axis_quat(X, -70.0), "right_shoulder_pitch", cfg
    )
    assert angle == pytest.approx(math.radians(70.0), abs=1e-9)
    # Mirror joint carries the same anatomical sign convention.
    angle_left = bone_quat_to_joint_angle(
        axis_quat(X, -70.0), "left_shoulder_pitch", cfg
    )
    assert angle_left == pytest.approx(math.radians(70.0), abs=1e-9)


def test_shoulder_pitch_backward_raise_is_negative(cfg):
    angle = bone_quat_to_joint_angle(
        axis_quat(X, 30.0), "right_shoulder_pitch", cfg
    )
    assert angle == pytest.approx(math.radians(-30.0), abs=1e-9)


def test_elbow_pitch_flexion_is_positive(cfg):
    # Blender elbow flexion = negative local X -> atlas positive flexion.
    angle = bone_quat_to_joint_angle(
        axis_quat(X, -45.0), "right_elbow_pitch", cfg
    )
    assert angle == pytest.approx(math.radians(45.0), abs=1e-9)


def test_knee_pitch_flexion_is_positive(cfg):
    # Blender knee flexion = positive local X -> atlas positive flexion.
    angle = bone_quat_to_joint_angle(
        axis_quat(X, 60.0), "right_knee_pitch", cfg
    )
    assert angle == pytest.approx(math.radians(60.0), abs=1e-9)
    angle_left = bone_quat_to_joint_angle(
        axis_quat(X, 60.0), "left_knee_pitch", cfg
    )
    assert angle_left == pytest.approx(math.radians(60.0), abs=1e-9)


def test_neck_yaw_positive_turns_toward_robot_left(cfg):
    angle = bone_quat_to_joint_angle(axis_quat(Y, 25.0), "neck_yaw", cfg)
    assert angle == pytest.approx(math.radians(25.0), abs=1e-9)
    # Wave clip turns neck toward the raised right hand: negative local Y.
    angle_wave = bone_quat_to_joint_angle(axis_quat(Y, -10.0), "neck_yaw", cfg)
    assert angle_wave == pytest.approx(math.radians(-10.0), abs=1e-9)


def test_neck_pitch_nod_forward_is_positive(cfg):
    angle = bone_quat_to_joint_angle(axis_quat(X, 15.0), "neck_pitch", cfg)
    assert angle == pytest.approx(math.radians(15.0), abs=1e-9)


# ---- normalization, wrap, clamping -----------------------------------------


def test_quaternion_is_normalized(cfg):
    quat = axis_quat(X, -70.0) * 3.5  # scaled, not unit
    angle = bone_quat_to_joint_angle(quat, "right_shoulder_pitch", cfg)
    assert angle == pytest.approx(math.radians(70.0), abs=1e-9)


def test_angle_wraps_beyond_pi(cfg):
    # +270 deg about X == -90 deg about X; shoulder pitch sign is -1, and
    # -90 deg Blender X wraps inside the shoulder limit [-0.87, 2.79] only
    # after conversion: atlas = +90 deg = 1.57 rad, within the limit.
    angle = bone_quat_to_joint_angle(
        axis_quat(X, 270.0), "right_shoulder_pitch", cfg
    )
    assert angle == pytest.approx(math.radians(90.0), abs=1e-9)
    # Knee pitch sign is +1; 270 deg about X wraps to -90 deg, which is
    # below the knee lower limit 0, so it clamps to 0.
    knee = bone_quat_to_joint_angle(axis_quat(X, 270.0), "right_knee_pitch", cfg)
    assert knee == pytest.approx(0.0, abs=1e-12)


def test_clamping_beyond_limit_rad(cfg):
    lo, hi = limits(cfg, "right_shoulder_pitch")
    # -170 deg Blender X -> +170 deg atlas = 2.97 rad > hi (2.79) -> clamped.
    angle = bone_quat_to_joint_angle(
        axis_quat(X, -170.0), "right_shoulder_pitch", cfg
    )
    assert angle == pytest.approx(hi, abs=1e-12)
    # +170 deg Blender X -> -170 deg atlas < lo (-0.87) -> clamped.
    angle_lo = bone_quat_to_joint_angle(
        axis_quat(X, 170.0), "right_shoulder_pitch", cfg
    )
    assert angle_lo == pytest.approx(lo, abs=1e-12)
    # Elbow lower limit is 0: backward bend clamps to 0.
    elbow = bone_quat_to_joint_angle(
        axis_quat(X, 40.0), "right_elbow_pitch", cfg
    )
    assert elbow == pytest.approx(0.0, abs=1e-12)


def test_zero_quaternion_rejected(cfg):
    with pytest.raises(ValueError):
        bone_quat_to_joint_angle(
            np.array([0.0, 0.0, 0.0, 0.0]), "right_shoulder_pitch", cfg
        )


def test_unknown_joint_rejected(cfg):
    with pytest.raises(ValueError):
        bone_quat_to_joint_angle(axis_quat(X, 10.0), "pelvis", cfg)


def test_sign_table_covers_every_config_joint(cfg):
    config_joints = {joint["name"] for joint in cfg["joints"]}
    assert set(BLENDER_AXIS_SIGN) == config_joints
    for axis_index, sign in BLENDER_AXIS_SIGN.values():
        assert axis_index in (0, 1, 2)
        assert sign in (1, -1)


# ---- CSV loading ------------------------------------------------------------


def test_load_clip_csv_row_counts_and_bones():
    clips = load_clip_csv(CLIP_CSV)
    assert set(clips) == {"Anim_Idle", "Anim_Wave", "Anim_Walk"}

    total_rows = sum(
        len(entry["times"])
        for bones in clips.values()
        for entry in bones.values()
    )
    assert total_rows == 1612

    walk = clips["Anim_Walk"]
    walk_rows = sum(len(entry["times"]) for entry in walk.values())
    assert walk_rows == 624
    assert len(walk) == 26  # pelvis + 25 atlas bones
    n_frames = len(next(iter(walk.values()))["times"])
    assert n_frames == 24
    for entry in walk.values():
        assert len(entry["times"]) == n_frames
        assert np.allclose(np.linalg.norm(entry["quats"], axis=1), 1.0)


def test_load_clip_csv_wave_shoulder_peak(cfg):
    clips = load_clip_csv(CLIP_CSV)
    entry = clips["Anim_Wave"]["right_shoulder_pitch"]
    angles = [
        bone_quat_to_joint_angle(quat, "right_shoulder_pitch", cfg)
        for quat in entry["quats"]
    ]
    assert max(angles) == pytest.approx(math.radians(70.0), abs=1e-3)
    assert min(angles) == pytest.approx(0.0, abs=1e-3)


def test_load_clip_csv_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_clip_csv(tmp_path / "does_not_exist.csv")
