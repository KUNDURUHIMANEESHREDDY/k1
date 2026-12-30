"""Canonical config: structure, kinematic graph, symmetry, provisional claims."""

import pytest

import atlas_core
import validate_config


def test_all_structural_checks_pass(cfg):
    checks = validate_config.run_all(cfg)
    failures = [(c["name"], c["detail"]) for c in checks if not c["ok"]]
    assert not failures, f"validation failures: {failures}"


def test_dof_count_and_group_allocation(cfg):
    groups = {}
    for joint in cfg["joints"]:
        groups.setdefault(joint["group"], []).append(joint["name"])
    assert len(cfg["joints"]) == 25
    assert {k: len(v) for k, v in groups.items()} == {
        "leg_left": 6, "leg_right": 6, "arm_left": 5, "arm_right": 5, "waist": 1, "neck": 2,
    }


def test_kinematic_graph_is_a_tree_rooted_at_pelvis(cfg):
    order = atlas_core.topological_joints(cfg)
    children = {joint["child"] for joint in order}
    assert len(order) == len(cfg["joints"])
    assert cfg["frames"]["root_link"] not in children
    assert len(children) == len(cfg["links"]) - 1


def test_mirror_rule_holds_for_every_left_right_pair(cfg):
    joints = atlas_core.joint_map(cfg)
    left = [name for name in joints if name.startswith("left_")]
    assert len(left) == 11
    for name in left:
        right = joints.get("right_" + name[len("left_"):])
        assert right is not None, name
        assert right["origin_m"][1] == -joints[name]["origin_m"][1]
        assert right["axis"] == [-joints[name]["axis"][0], joints[name]["axis"][1], -joints[name]["axis"][2]]
        assert right["limit_rad"] == joints[name]["limit_rad"]
        assert right["torque_max_nm"] == joints[name]["torque_max_nm"]


def test_dataclass():
    pass

def test_mass_budget_and_com_band(cfg, metrics):
    assert metrics["total_mass_kg"] == pytest.approx(47.3, abs=1e-9)
    assert metrics["total_mass_kg"] <= cfg["design_targets"]["mass_budget_kg"]
    ratio = (metrics["com_m"][2] - metrics["min_m"][2]) / metrics["height_m"]
    assert 0.45 <= ratio <= 0.60


def test_no_external_assets_anywhere_in_the_config(cfg):
    text = (atlas_core.DEFAULT_CONFIG).read_text(encoding="utf-8")
    assert ".stl" not in text.lower() and ".dae" not in text.lower() and ".obj" not in text.lower()
    for link in cfg["links"]:
        for prim in link["visual"] + link["collision"]:
            assert prim["type"] in ("box", "cylinder", "sphere")


def test_config_never_claims_validation(cfg):
    state = cfg["meta"]["validation_state"]
    for key, value in state.items():
        for word in ("MEASURED", "VALIDATED", "CERTIFIED", "TESTED"):
            assert word not in value.upper(), f"{key}={value}"
    assert "PROVISIONAL" in cfg["meta"]["status"]


def test_declared_torque_beats_static_load_case(cfg):
    rows = validate_config.torque_table(cfg)
    assert len(rows) == 25
    for row in rows:
        assert row["ok"], f"{row['joint']} declared {row['declared_nm']} N*m < required {row['requirement_nm']} N*m"

def test_cameras_sit_outside_the_head_geometry(cfg):
    """A camera inside its own link's solid would render from inside opaque geometry."""
    head = atlas_core.link_map(cfg)["head"]
    sphere = head["visual"][0]
    cameras = [s for s in cfg["sensors"] if s["type"] == "camera"]
    assert len(cameras) == 2
    for sensor in cameras:
        offset = [sensor["origin_m"][i] - sphere["origin"][i] for i in range(3)]
        distance = sum(v * v for v in offset) ** 0.5
        assert distance > sphere["radius"], f"{sensor['name']} is {sphere['radius'] - distance:.4f} m inside the head"
        assert sensor["look_axis"] == [1, 0, 0], sensor["name"]
    baseline = abs(cameras[0]["origin_m"][1] - cameras[1]["origin_m"][1])
    assert abs(baseline - 0.070) < 1e-9, f"stereo baseline drifted to {baseline} m"


def test_validator_rejects_a_camera_buried_in_its_own_link(cfg):
    import copy

    broken = copy.deepcopy(cfg)
    for sensor in broken["sensors"]:
        if sensor["name"] == "camera_head_left":
            sensor["origin_m"] = [0.01, 0.0, 0.14]  # dead centre of the head sphere
    result = validate_config.check_camera_clearance(broken)
    assert not result["ok"], "validator failed to flag a camera at the centre of the head"
    assert "camera_head_left" in result["detail"]
