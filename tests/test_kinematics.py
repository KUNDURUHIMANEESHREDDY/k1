"""Zero-pose kinematics: geometry the config is supposed to produce, checked numerically."""

import numpy as np
import pytest


def test_standing_height_is_the_design_target(metrics):
    assert metrics["height_m"] == pytest.approx(1.70, abs=1e-6)


def test_root_height_above_ground_is_derived_from_geometry(cfg):
    import atlas_core
    assert atlas_core.root_height_offset(cfg) == pytest.approx(0.90, abs=1e-9)
    assert atlas_core.model_metrics(cfg)["min_m"][2] == pytest.approx(-0.90, abs=1e-9)


def test_vertical_ledger_of_the_leg_chain(transforms):
    """Knee at 0.46 m, hip at 0.90 m, ankle at 0.06 m above the ground plane... in world terms."""
    ground = 0.90  # root link height above the ground plane
    assert transforms["right_thigh_link"][2, 3] + ground == pytest.approx(0.90, abs=1e-9)   # hip centre
    assert transforms["right_shin_link"][2, 3] + ground == pytest.approx(0.46, abs=1e-9)    # knee centre
    assert transforms["right_ankle_link"][2, 3] + ground == pytest.approx(0.06, abs=1e-9)   # ankle centre


def test_shoulder_and_head_landmarks(transforms):
    ground = 0.90
    shoulder = transforms["right_shoulder_link"]
    assert shoulder[2, 3] + ground == pytest.approx(1.385, abs=1e-9)
    assert shoulder[1, 3] == pytest.approx(-0.20, abs=1e-9)
    assert transforms["left_shoulder_link"][1, 3] == pytest.approx(+0.20, abs=1e-9)
    neck_z = transforms["neck_link"][2, 3] + ground
    assert neck_z == pytest.approx(1.44, abs=1e-9)
    head_centre = transforms["head"][:3, 3] + np.array([0.01, 0.0, 0.14])
    assert head_centre[2] + ground == pytest.approx(1.58, abs=1e-9)


def test_left_right_geometry_is_mirrored(transforms):
    for name in transforms:
        if not name.startswith("right_"):
            continue
        mirror = transforms.get("left_" + name[len("right_"):])
        assert mirror is not None, name
        expected = transforms[name][:3, 3] * np.array([1.0, -1.0, 1.0])
        assert np.allclose(mirror[:3, 3], expected, atol=1e-12), name


def test_whole_body_com_sits_inside_the_foot_support(metrics):
    com = metrics["com_m"]
    assert abs(com[1]) < 1e-9, "COM should be laterally centred at the zero pose"
    assert -0.10 <= com[0] <= 0.14, "COM x should lie within the foot footprint (-0.10 to +0.14 m)"


def test_zero_pose_is_upright(transforms):
    for name, matrix in transforms.items():
        rotation = matrix[:3, :3]
        assert np.allclose(rotation, np.eye(3), atol=1e-12), f"{name} is rotated at the zero pose"