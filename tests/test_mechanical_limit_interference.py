# tests/test_mechanical_limit_interference.py
#
# Automated tests for the joint-limit-pose interference mode of
# mechanical/cad/verify_mechanical.py (Task 8 follow-on). Drives
# verify_mechanical.py under FreeCAD headless and asserts:
#   - the zero-pose verdict is unchanged when --limit-pose is absent
#     (regression pin against the verified contract)
#   - --limit-pose (or ATLAS01_LIMIT_POSE=1) runs, exits 0, and emits a
#     structured limit_pose section alongside the unchanged zero-pose verdict
#   - every actuated joint is tested at both its lower and upper limit_rad,
#     read from requirements/atlas01_config.json (not hardcoded)
#   - joints lacking usable limit information are reported as skipped, not
#     assigned invented limits
#
# These tests pin the new limit-pose contract. They do NOT fail on the
# documented zero-pose overlaps themselves: R-08 deliberately accepts joint
# interpenetration, and the acceptance criterion is "no unresolved critical
# interference" (Task 8 gate), not zero overlap.
#
# Run: python -m pytest tests/test_mechanical_limit_interference.py -q
#   (requires FreeCAD 26.3 on PATH as freecadcmd, or set FREECADCMD;
#    the --limit-pose flag is passed through with --pass)

import json
import os
import shutil
import subprocess
import sys

import pytest

# Auto-discover the FreeCAD command-line binary portably: honour the FREECADCMD
# environment variable first, then search PATH via shutil.which. No host-specific
# path is hard-coded; if neither source yields a binary, FreeCAD is reported as
# unavailable and the tests skip rather than failing on a missing executable.
FREECADCMD = os.environ.get("FREECADCMD") or shutil.which("freecadcmd")


def _require_freecadcmd():
    """Skip when the FreeCAD CLI is not available on this machine."""
    if not FREECADCMD:
        pytest.skip(
            "FreeCAD CLI not available: set the FREECADCMD environment variable "
            "or add freecadcmd to PATH"
        )


VERIFY_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "mechanical", "cad", "verify_mechanical.py",
)
CONFIG = os.path.abspath(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "requirements", "atlas01_config.json",
    )
)

LIMIT_ARGS = ["--pass", "--limit-pose"]  # freecadcmd needs --pass to forward flags to the script


def load_config():
    with open(CONFIG, "r", encoding="utf-8") as fh:
        return json.load(fh)


def run_verifier(extra_args=(), env_extra=None):
    """Run verify_mechanical.py under FreeCAD headless; return the parsed JSON report."""
    _require_freecadcmd()
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    result = subprocess.run(
        [FREECADCMD, VERIFY_SCRIPT, *extra_args],
        capture_output=True, text=True, env=env,
    )
    # FreeCADCmd prints a banner before the verdict line; find the JSON line.
    verdict = None
    for line in result.stdout.splitlines():
        if line.startswith("ATLAS_MECH_INTERFERENCE "):
            verdict = json.loads(line[len("ATLAS_MECH_INTERFERENCE "):])
            break
    assert verdict is not None, (
        "verify_mechanical.py did not emit ATLAS_MECH_INTERFERENCE verdict.\n"
        "stdout: %s\nstderr: %s" % (result.stdout, result.stderr)
    )
    return verdict


@pytest.mark.interference
def test_zero_pose_unchanged_without_flag():
    """Default (no --limit-pose) reproduces the pinned zero-pose contract exactly."""
    verdict = run_verifier()
    assert verdict["ok"] is True
    assert verdict["errors"] == []
    assert verdict["overlap_pairs"] == 33
    assert verdict["joint_adjacent_count"] == 15   # accepted by-design interpenetration
    assert verdict["near_joint_2hop_count"] == 8   # near joints, review-adjacent
    assert verdict["non_adjacent_count"] == 10     # flagged for review
    assert verdict["r08_reference"]["contacts_quoted"] == 46
    assert verdict["r08_reference"]["penetration_quoted_m"] == 0.07
    assert "limit_pose" not in verdict  # no limit-pose section in default mode


@pytest.mark.interference
def test_limit_pose_cli_flag_runs_and_exits_zero():
    verdict = run_verifier(LIMIT_ARGS)
    assert verdict["ok"] is True
    assert verdict["errors"] == []
    # Zero-pose verdict is still reported in the same line, unchanged.
    assert verdict["overlap_pairs"] == 33
    assert verdict["joint_adjacent_count"] == 15
    assert verdict["non_adjacent_count"] == 10

    lp = verdict["limit_pose"]
    assert lp["enabled"] is True
    assert lp["joints_in_config"] == 25
    assert lp["joints_with_limits"] == 25
    assert lp["poses_tested"] == 50  # 25 actuated joints x {lower, upper}


@pytest.mark.interference
def test_limit_pose_env_var_runs():
    """ATLAS01_LIMIT_POSE=1 enables limit-pose mode without a CLI flag."""
    verdict = run_verifier([], env_extra={"ATLAS01_LIMIT_POSE": "1"})
    assert verdict["ok"] is True
    lp = verdict["limit_pose"]
    assert lp["enabled"] is True
    assert lp["poses_tested"] == 50


@pytest.mark.interference
def test_limit_pose_structured_output():
    """Every pose carries tested angle, counts and collisions; every config joint is present."""
    cfg = load_config()
    config_joints = {j["name"] for j in cfg["joints"]}
    verdict = run_verifier(LIMIT_ARGS)
    lp = verdict["limit_pose"]

    poses = lp["poses"]
    assert len(poses) == 50
    reported = {p["joint"] for p in poses}
    assert reported == config_joints

    for pose in poses:
        assert set(pose.keys()) >= {
            "joint", "limit", "angle_rad", "skipped", "skip_reason",
            "overlap_pairs", "joint_adjacent_count", "near_joint_2hop_count",
            "non_adjacent_count", "max_common_volume_m3",
            "max_non_adjacent_common_volume_m3", "overlaps",
        }
        if pose["skipped"]:
            assert pose["skip_reason"], "skipped joints must report why"
            assert pose["angles_tested"] == []
            continue
        assert pose["limit"] in ("lower", "upper")
        assert isinstance(pose["angle_rad"], float)
        assert pose["skip_reason"] is None
        assert pose["overlap_pairs"] >= 0
        assert isinstance(pose["overlaps"], list)
        for o in pose["overlaps"]:
            assert o["common_volume_m3"] > 0
            assert "link_a" in o and "link_b" in o


@pytest.mark.interference
def test_limit_pose_covers_lower_and_upper_for_every_joint():
    verdict = run_verifier(LIMIT_ARGS)
    lp = verdict["limit_pose"]
    by_joint = {}
    for pose in lp["poses"]:
        if pose.get("skipped"):
            continue
        by_joint.setdefault(pose["joint"], {})[pose["limit"]] = pose["angle_rad"]

    cfg = load_config()
    for joint in cfg["joints"]:
        jname = joint["name"]
        assert jname in by_joint, "joint %r missing from limit-pose output" % jname
        assert set(by_joint[jname].keys()) == {"lower", "upper"}, jname


@pytest.mark.interference
def test_limits_read_from_config_not_hardcoded():
    """Pose angles equal the config limit_rad values, including asymmetric ones."""
    cfg = load_config()
    limits = {j["name"]: [float(v) for v in j["limit_rad"]] for j in cfg["joints"]}
    verdict = run_verifier(LIMIT_ARGS)
    lp = verdict["limit_pose"]
    by_joint = {}
    for pose in lp["poses"]:
        if pose.get("skipped"):
            continue
        by_joint.setdefault(pose["joint"], {})[pose["limit"]] = pose["angle_rad"]

    for jname, lim in limits.items():
        assert jname in by_joint, jname
        assert by_joint[jname]["lower"] == pytest.approx(lim[0]), jname
        assert by_joint[jname]["upper"] == pytest.approx(lim[1]), jname

    # Spot checks: asymmetric limits prove values are driven by config, not mirrored/invented.
    assert by_joint["neck_pitch"]["lower"] == pytest.approx(-0.79)
    assert by_joint["neck_pitch"]["upper"] == pytest.approx(0.7)
    assert by_joint["right_elbow_pitch"]["lower"] == pytest.approx(0.0)
    assert by_joint["right_elbow_pitch"]["upper"] == pytest.approx(2.53)
    assert by_joint["waist_yaw"]["lower"] == pytest.approx(-0.79)
    assert by_joint["waist_yaw"]["upper"] == pytest.approx(0.79)


@pytest.mark.interference
def test_limit_pose_kinematic_tree_moves_links():
    """Driving joints to limits must change the overlap picture versus the zero pose:
    a flat (all-identical) pose report would indicate a broken tree traversal."""
    zero = run_verifier()
    verdict = run_verifier(LIMIT_ARGS)
    lp = verdict["limit_pose"]
    changed = [p for p in lp["poses"]
               if not p.get("skipped") and p["overlap_pairs"] != zero["overlap_pairs"]]
    assert len(changed) > 0, "no limit pose changed the overlap count vs the zero pose"
    # Mirror symmetry: left/right counterparts of the same joint agree.
    for pair in (("right_shoulder_pitch", "left_shoulder_pitch"),
                 ("right_hip_roll", "left_hip_roll"),
                 ("right_knee_pitch", "left_knee_pitch")):
        a = {p["joint"]: p for p in lp["poses"] if not p.get("skipped")}
        assert a[pair[0]]["overlap_pairs"] == a[pair[1]]["overlap_pairs"], pair


@pytest.mark.interference
def test_limit_pose_no_unreported_failures():
    """Every tested pose either reports collisions or an explicit failure; none crash silently."""
    verdict = run_verifier(LIMIT_ARGS)
    lp = verdict["limit_pose"]
    for pose in lp["poses"]:
        if pose.get("skipped"):
            continue
        if pose.get("failed"):
            assert "failure" in pose and pose["failure"]
        else:
            assert "overlaps" in pose


pytestmark = pytest.mark.interference
