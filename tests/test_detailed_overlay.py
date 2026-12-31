"""Phase B Task B2: detailed-actuator overlay tests.

Exercises (a) detailed model load + forceranges + shortfall report,
(b) 10 s standing on the detailed model against the standing 18 criteria,
(c) residential composite + detailed actuators stepping 2 s,
(d) actuator-variation x0.9 standing (scenario-sourced factor), and
(e) the frozen 15 N s pelvis impulse recovery check, and
(f) fail-fast input-validation/atomicity regressions (Security Auditor).

Standing/impulse outcomes are reported exactly (pass or fail per frozen
criterion); these tests assert the measured structure and verdict logic,
and recompute the impulse verdict from the frozen thresholds, rather
than asserting a hoped-for physical PASS.
"""

import copy
import hashlib
import json
from pathlib import Path

import atlas_core
import mujoco
import numpy as np
import pytest

from simulation.detailed import overlay

REPO_ROOT = atlas_core.REPO_ROOT
MJCF_PATH = REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"
CONFIG_PATH = REPO_ROOT / "requirements" / "atlas01_config.json"
VARIATION_PATH = REPO_ROOT / "requirements" / "scenarios" / "actuator_variation.json"

EXPECTED_CRITERIA = {
    "finite_simulation_state",
    "steps_completed",
    "pelvis_z_mean_m",
    "pelvis_z_max_deviation_m",
    "pelvis_vertical_drift_m",
    "pelvis_horizontal_drift_m",
    "pelvis_max_tilt_deg",
    "torso_max_tilt_deg",
    "max_joint_limit_violation_rad",
    "both_feet_contact_fraction",
    "non_foot_floor_contact_steps_window",
    "right_foot_slip_m",
    "left_foot_slip_m",
    "max_command_excess_nm",
    "max_applied_excess_nm",
    "max_utilisation_window",
    "max_hinge_speed_window_rad_s",
    "max_hinge_speed_excess_over_velocity_max_rad_s",
}


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _actuator_id(model, joint_name):
    return mujoco.mj_name2id(
        model, mujoco.mjtObj.mjOBJ_ACTUATOR, f"{joint_name}_actuator"
    )


@pytest.fixture(scope="module")
def detailed_model(cfg):
    return overlay.load_detailed_model(cfg)


@pytest.fixture(scope="module")
def detailed_standing(cfg):
    return overlay.run_detailed_standing(overlay.load_detailed_model(cfg), cfg)


@pytest.fixture(scope="module")
def varied_standing(cfg):
    return overlay.run_detailed_standing(
        overlay.load_detailed_model(cfg, scale=0.9), cfg, scale=0.9
    )


# (a) Detailed model loads; forceranges equal candidate peaks; shortfalls reported.


def test_detailed_model_forceranges_equal_candidate_peaks(cfg, detailed_model):
    assert detailed_model.nu == 25
    for joint in cfg["joints"]:
        candidate = overlay.candidate_for_joint(joint["name"])
        aid = _actuator_id(detailed_model, joint["name"])
        assert aid >= 0, joint["name"]
        assert float(detailed_model.actuator_forcerange[aid, 1]) == pytest.approx(
            candidate["peak_nm"], abs=1e-12
        ), joint["name"]
        assert float(detailed_model.actuator_forcerange[aid, 0]) == pytest.approx(
            -candidate["peak_nm"], abs=1e-12
        ), joint["name"]


def test_detailed_overlay_is_in_memory_only_and_hashes_unchanged(cfg):
    mjcf_before = _sha256(MJCF_PATH)
    config_before = _sha256(CONFIG_PATH)
    assert (
        mjcf_before
        == "0e567ef7fd6abea23b2a3bcfc9dd1605e9e31222a461cab82d226fa88edad968"
    )
    assert (
        config_before
        == "83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8"
    )
    overlay.apply_detailed_actuators(mujoco.MjModel.from_xml_path(str(MJCF_PATH)), cfg)
    assert _sha256(MJCF_PATH) == mjcf_before
    assert _sha256(CONFIG_PATH) == config_before


def test_detailed_overlay_replaces_armature_and_damping(cfg, detailed_model):
    for joint in cfg["joints"]:
        candidate = overlay.candidate_for_joint(joint["name"])
        joint_id = mujoco.mj_name2id(
            detailed_model, mujoco.mjtObj.mjOBJ_JOINT, joint["name"]
        )
        assert joint_id >= 0, joint["name"]
        dof_id = int(detailed_model.jnt_dofadr[joint_id])
        assert 0 <= dof_id < int(detailed_model.nv), joint["name"]
        assert float(detailed_model.dof_armature[dof_id]) == pytest.approx(
            candidate["output_referred_armature_kg_m2"], abs=1e-15
        ), joint["name"]
        assert float(detailed_model.dof_damping[dof_id]) == pytest.approx(
            overlay.MODELLED_CANDIDATE_DAMPING_NMS_PER_RAD, abs=1e-15
        ), joint["name"]
    # AK10-9 datasheet value: 1002 gcm^2 motor-side x 9^2 output-referred.
    assert overlay.candidate_for_joint("right_hip_pitch")[
        "output_referred_armature_kg_m2"
    ] == pytest.approx(1002e-7 * 81, rel=1e-12)
    # AK80-9 rotor inertia absent in B1: documented 0.0, never invented.
    assert (
        overlay.candidate_for_joint("neck_yaw")["output_referred_armature_kg_m2"] == 0.0
    )


def test_shortfall_report_shows_continuous_and_peak_gaps(cfg):
    rows = overlay.torque_shortfall_report(cfg)
    assert [row["joint"] for row in rows] == [joint["name"] for joint in cfg["joints"]]
    for row in rows:
        required = row["config_torque_max_nm"]
        if required >= 20.0:
            assert row["continuous_meets_config"] is False, row
            assert row["continuous_shortfall_nm"] > 0.0, row
        if required >= 60.0:
            assert row["peak_meets_config"] is False, row
            assert row["peak_shortfall_nm"] > 0.0, row
    # Neck/wrist groups (5/8 Nm) are the only R1-satisfying groups.
    satisfying = {row["joint"] for row in rows if row["continuous_meets_config"]}
    assert satisfying == {
        "neck_yaw",
        "neck_pitch",
        "right_wrist_roll",
        "left_wrist_roll",
    }


def test_detailed_overlay_keeps_robot_robot_collision_filtered(cfg, detailed_model):
    canonical = mujoco.MjModel.from_xml_path(str(MJCF_PATH))
    assert np.array_equal(detailed_model.geom_contype, canonical.geom_contype)
    assert np.array_equal(detailed_model.geom_conaffinity, canonical.geom_conaffinity)


# (b) 10 s standing on the detailed model, same 18 criteria, reported exactly.


def test_detailed_standing_reports_all_18_criteria(cfg, detailed_standing):
    result = detailed_standing
    assert result["metrics"]["steps_completed"] == 5000
    assert result["metrics"]["steps_planned"] == 5000
    rows = result["criteria"]
    assert len(rows) == 18
    assert {row["name"] for row in rows} == EXPECTED_CRITERIA
    for row in rows:
        assert row["measured"] is not None, row["name"]
        assert isinstance(row["passed"], bool), row["name"]
    # Verdict consistency: passed iff every reported criterion passed.
    assert result["passed"] == bool(
        result["state_finite"] and all(row["passed"] for row in rows)
    )
    # Torque is clipped to candidate peaks, never to config torque_max.
    log = result["log"]
    commanded = np.asarray(log["max_commanded_torque_nm"], dtype=float)
    peaks = overlay.candidate_peaks(cfg)
    assert float(np.max(commanded)) <= float(np.max(peaks)) + 1e-9


# (c) Residential composite + detailed actuators: loads, steps 2 s finite.


def test_residential_detailed_steps_2s_finite_with_contact_fraction(cfg):
    model = overlay.load_detailed_residential(cfg)
    assert model.nu == 25
    for joint in cfg["joints"]:
        candidate = overlay.candidate_for_joint(joint["name"])
        aid = _actuator_id(model, joint["name"])
        assert aid >= 0, joint["name"]
        assert float(model.actuator_forcerange[aid, 1]) == pytest.approx(
            candidate["peak_nm"], abs=1e-12
        ), joint["name"]
        assert float(model.actuator_forcerange[aid, 0]) == pytest.approx(
            -candidate["peak_nm"], abs=1e-12
        ), joint["name"]
    result = overlay.run_detailed_residential(model, cfg)
    assert result["state_finite"] is True
    assert result["steps_completed"] == result["steps_planned"] == 1000
    for key in (
        "both_feet_floor_contact_fraction",
        "both_feet_environment_contact_fraction",
    ):
        value = result[key]
        assert value is not None and 0.0 <= value <= 1.0, key
    assert np.all(np.isfinite(np.asarray(result["log"]["pelvis_z_m"])))


# (d) Actuator variation x0.9 (scenario torque factor) standing, reported.


def test_actuator_variation_factor_is_scenario_supported():
    scenario = json.loads(VARIATION_PATH.read_text(encoding="utf-8"))
    block = scenario["parameter_ranges"]["actuator_variation"]
    assert float(block["variation_percent"]) == pytest.approx(10.0)
    assert "torque_max_nm" in block["parameters"]
    assert block["torque_limits_enforced"] is True


def test_detailed_standing_at_0p9_scale(cfg, varied_standing):
    model_peaks = overlay.candidate_peaks(cfg, scale=0.9)
    rows = varied_standing["criteria"]
    assert {row["name"] for row in rows} == EXPECTED_CRITERIA
    assert varied_standing["actuator_scale"] == pytest.approx(0.9)
    commanded = np.asarray(
        varied_standing["log"]["max_commanded_torque_nm"], dtype=float
    )
    assert float(np.max(commanded)) <= float(np.max(model_peaks)) + 1e-9
    assert varied_standing["passed"] == bool(
        varied_standing["state_finite"] and all(row["passed"] for row in rows)
    )


# (e) Frozen 15 N s pelvis impulse recovery (thresholds never adjusted).


def test_impulse_thresholds_are_the_frozen_values():
    assert overlay.IMPULSE_N_S == pytest.approx(15.0)
    assert overlay.IMPULSE_ONSET_S == pytest.approx(2.0)
    assert overlay.IMPULSE_DURATION_S == pytest.approx(0.05)
    assert overlay.IMPULSE_TRIAL_DURATION_S == pytest.approx(12.0)
    assert overlay.IMPULSE_PELVIS_Z_RANGE_M == (0.880, 0.920)
    assert overlay.IMPULSE_MAX_TILT_FINAL_DEG == pytest.approx(5.0)
    assert overlay.IMPULSE_BOTH_FEET_FRACTION_FINAL == pytest.approx(0.95)
    assert overlay.IMPULSE_NON_FOOT_STEPS_FINAL == 0


def test_impulse_recovery_verdict_matches_frozen_thresholds(cfg):
    result = overlay.run_detailed_impulse_recovery(
        overlay.load_detailed_model(cfg), cfg
    )
    assert result["integrated_impulse_magnitude_ns"] == pytest.approx(15.0, abs=1e-6)
    assert result["steps_completed"] == result["steps_planned"] == 6000
    z_lo, z_hi = overlay.IMPULSE_PELVIS_Z_RANGE_M
    recomputed = bool(
        result["state_finite"]
        and result["pelvis_z_final_m"] is not None
        and z_lo <= result["pelvis_z_final_m"] <= z_hi
        and result["max_tilt_final_2s_deg"] is not None
        and result["max_tilt_final_2s_deg"] <= overlay.IMPULSE_MAX_TILT_FINAL_DEG
        and result["both_feet_contact_fraction_final_2s"] is not None
        and result["both_feet_contact_fraction_final_2s"]
        >= overlay.IMPULSE_BOTH_FEET_FRACTION_FINAL
        and result["non_foot_floor_contact_steps_final_2s"] is not None
        and result["non_foot_floor_contact_steps_final_2s"]
        <= overlay.IMPULSE_NON_FOOT_STEPS_FINAL
    )
    assert result["passed"] == recomputed
    assert result["checks"]["pelvis_z_final_in_range"] == bool(
        result["pelvis_z_final_m"] is not None
        and z_lo <= result["pelvis_z_final_m"] <= z_hi
    )


# (f) Security-hardening regressions: fail-fast validation, atomic apply.


def _snapshot_ranges(model):
    return (
        model.actuator_forcerange.copy(),
        model.actuator_ctrlrange.copy(),
        model.dof_armature.copy(),
        model.dof_damping.copy(),
    )


def _assert_ranges_unchanged(model, snapshot):
    current = (
        model.actuator_forcerange,
        model.actuator_ctrlrange,
        model.dof_armature,
        model.dof_damping,
    )
    for now, before in zip(current, snapshot, strict=True):
        assert now.tobytes() == before.tobytes()


@pytest.mark.parametrize("bad_scale", [10.1, float("inf"), float("nan"), 0.0, -1.0])
def test_scale_cap_rejects_unbounded_or_nonpositive(cfg, bad_scale):
    with pytest.raises(ValueError):
        overlay.candidate_peaks(cfg, scale=bad_scale)


def test_scale_at_cap_is_allowed(cfg):
    peaks = overlay.candidate_peaks(cfg, scale=10.0)
    assert float(np.max(peaks)) == pytest.approx(530.0)


def test_apply_rejects_over_cap_scale_without_writing(cfg):
    model = mujoco.MjModel.from_xml_path(str(MJCF_PATH))
    snapshot = _snapshot_ranges(model)
    with pytest.raises(ValueError):
        overlay.apply_detailed_actuators(model, cfg, scale=10.1)
    _assert_ranges_unchanged(model, snapshot)


def test_apply_rejects_nonfinite_peak_without_writing(cfg, monkeypatch):
    monkeypatch.setitem(overlay._CANDIDATES["AK10-9"], "peak_nm", float("inf"))
    model = mujoco.MjModel.from_xml_path(str(MJCF_PATH))
    snapshot = _snapshot_ranges(model)
    with pytest.raises(ValueError):
        overlay.apply_detailed_actuators(model, cfg)
    _assert_ranges_unchanged(model, snapshot)
    with pytest.raises(ValueError):
        overlay.candidate_peaks(cfg)


def test_apply_is_atomic_when_25th_joint_is_bogus(cfg):
    model = mujoco.MjModel.from_xml_path(str(MJCF_PATH))
    snapshot = _snapshot_ranges(model)
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["joints"][-1]["name"] = "bogus_joint_xyz"
    with pytest.raises(ValueError):
        overlay.apply_detailed_actuators(model, bad_cfg)
    _assert_ranges_unchanged(model, snapshot)


def test_resolve_rejects_non_hinge_and_out_of_range_dof(cfg):
    model = mujoco.MjModel.from_xml_path(str(MJCF_PATH))
    with pytest.raises(ValueError, match="not a MuJoCo hinge"):
        overlay._resolve(model, "root")
    joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "waist_yaw")
    assert joint_id >= 0
    model.jnt_dofadr[joint_id] = int(model.nv)
    with pytest.raises(ValueError, match="dof_id"):
        overlay._resolve(model, "waist_yaw")
    resolved_joint, resolved_act, resolved_dof = overlay._resolve(model, "neck_yaw")
    assert resolved_joint >= 0 and resolved_act >= 0
    assert 0 <= resolved_dof < int(model.nv)


def test_check_cfg_rejects_duplicate_joint_names(cfg):
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["joints"][3]["name"] = bad_cfg["joints"][0]["name"]
    with pytest.raises(ValueError, match="unique"):
        overlay.candidate_peaks(bad_cfg)
    with pytest.raises(ValueError, match="unique"):
        overlay.torque_shortfall_report(bad_cfg)


def test_check_cfg_rejects_non_string_joint_name(cfg):
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["joints"][0]["name"] = 123
    with pytest.raises(ValueError, match="str"):
        overlay.candidate_peaks(bad_cfg)


@pytest.mark.parametrize("bad_torque", [float("nan"), float("inf"), float("-inf")])
def test_check_cfg_rejects_nonfinite_torque(cfg, bad_torque):
    bad_cfg = copy.deepcopy(cfg)
    bad_cfg["joints"][0]["torque_max_nm"] = bad_torque
    with pytest.raises(ValueError, match="finite"):
        overlay.candidate_peaks(bad_cfg)
    with pytest.raises(ValueError, match="finite"):
        overlay.torque_shortfall_report(bad_cfg)


@pytest.mark.parametrize("bad_duration", [0.0, -1.0, float("inf"), float("nan"), 120.1])
def test_run_detailed_residential_rejects_invalid_duration(
    cfg, detailed_model, bad_duration
):
    with pytest.raises(ValueError, match="duration_s"):
        overlay.run_detailed_residential(detailed_model, cfg, duration_s=bad_duration)


def test_missing_actuator_cannot_false_pass_on_last_actuator_plateau(
    detailed_model,
):
    # -1 would index the last actuator (53.0 Nm AK10-9 plateau); call sites
    # in this file assert aid >= 0 before indexing, as here.
    assert _actuator_id(detailed_model, "bogus_joint_xyz") < 0
    assert float(detailed_model.actuator_forcerange[detailed_model.nu - 1, 1]) == (
        pytest.approx(53.0)
    )
