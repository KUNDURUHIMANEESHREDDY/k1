"""Mission 003 baseline harness: frozen constants, injector, scoring, evidence."""

import copy
import csv
import hashlib
import json

import mujoco
import numpy as np
import pytest

import atlas_core
from control import balance

REPO_ROOT = atlas_core.REPO_ROOT
RESULTS_DIR = REPO_ROOT / "simulation" / "results"
EVIDENCE_JSON = RESULTS_DIR / "mission_003_baseline.json"
EVIDENCE_MD = RESULTS_DIR / "mission_003_baseline.md"
EVIDENCE_CSV = RESULTS_DIR / "mission_003_baseline_trials.csv"

MISSION_002_SHA256 = {
    "mission_002_standing.json": (
        "572e568740c66c89d0f1d0b3460df46d1bef887f93421f97497f3fb4a6bd4911"
    ),
    "mission_002_standing.md": (
        "08cf497f20d17d2571d6f3e391102fc448b8acb316a2079f920d47c55a0ae7c7"
    ),
    "mission_002_standing.png": (
        "2e6f4cbd6f09e16e0003a1b67b1e344df371fe7e130737545d16726eef66073d"
    ),
    "mission_002_standing_log.csv": (
        "323c31ee47ca6017f03d178727f0d99ef6ae8a5e6e5085f12120301ce72b243f"
    ),
}
STANDING_PY_SHA256 = "ad96bf702f092ca5624d1829353855f26aad1bcd56a89fc2c4c5eca19aebbc8f"

GATE_A_CRITERIA_NAMES = {
    "peak_pelvis_height_error_m",
    "peak_horizontal_displacement_m",
    "peak_base_roll_deg",
    "peak_base_pitch_deg",
    "joint_limit_violation_steps",
    "non_finite_states",
    "contact_loss_steps",
    "steps_completed",
}

EVIDENCE_TRIAL_OUTCOMES = {
    "recovered",
    "recovery_failed",
    "stepping_required",
    "numerical_failure",
}


@pytest.fixture(scope="module")
def balance_model():
    return mujoco.MjModel.from_xml_path(str(REPO_ROOT / balance.MJCF_REL))


def _short_disturbance_spec(level=5.0, azimuth=0.0, trial_duration=2.0):
    return balance.build_trial_specs(
        levels=(level,),
        azimuths_deg=(azimuth,),
        trials_per_direction=1,
        onset_s=0.5,
        duration_s=0.05,
        trial_duration_s=trial_duration,
    )[0]


def _series(value, t):
    array = np.asarray(value, dtype=float)
    if array.ndim == 0:
        return np.full(t.shape, float(array))
    assert array.shape == t.shape
    return array


def _recovery_log(t, *, height_error=0.0, tilt=0.0, disp=0.0, nominal=0.9):
    t = np.asarray(t, dtype=float)
    return {
        "t_s": t,
        "pelvis_z_m": nominal + _series(height_error, t),
        "base_tilt_deg": _series(tilt, t),
        "horizontal_displacement_m": _series(disp, t),
    }


def _time_grid(dt=0.01, duration=10.0):
    return np.arange(1, int(round(duration / dt)) + 1, dtype=float) * dt


def _gate_a_metrics(**overrides):
    metrics = {
        "peak_pelvis_height_error_m": 0.001,
        "peak_horizontal_displacement_m": 0.001,
        "peak_base_roll_deg": 0.1,
        "peak_base_pitch_deg": 0.1,
        "peak_base_tilt_deg": 0.14,
        "joint_limit_violation_steps": 0,
        "non_finite_states": 0,
        "contact_loss_steps": 0,
        "foot_contact_loss_steps": 0,
        "steps_planned": 15000,
        "steps_completed": 15000,
    }
    metrics.update(overrides)
    return metrics


# 1. Frozen constants and trial specifications


def test_frozen_constants_match_approved_design_gate():
    assert balance.IMPULSE_LEVELS == (5.0, 10.0, 15.0)
    assert balance.AZIMUTH_DEGREES == (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)
    assert balance.TRIALS_PER_DIRECTION == 10
    assert balance.DISTURBANCE_ONSET_S == 5.0
    assert balance.DISTURBANCE_DURATION_S == 0.05
    assert balance.TRIAL_DURATION_S == 10.0
    assert balance.GATE_A_DURATION_S == 30.0
    assert balance.GATE_A_RUNS == 5
    assert balance.RECOVERY_WINDOW_S == 0.5
    assert balance.FINAL_WINDOW_S == 0.5
    assert balance.RECOVERY_TIME_LIMIT_S == 2.0
    assert balance.PELVIS_HEIGHT_TOLERANCE_M == 0.020
    assert balance.ORIENTATION_TOLERANCE_DEG == 2.0
    assert balance.HORIZONTAL_DISPLACEMENT_TOLERANCE_M == 0.030
    assert balance.JOINT_LIMIT_TOLERANCE_RAD == 1e-3
    assert balance.TORQUE_LIMIT_TOLERANCE_NM == 1e-6
    assert balance.PEAK_UTILISATION_LIMIT == 0.95
    assert balance.GATE_A_PELVIS_HEIGHT_MAX_ERROR_M == 0.010
    assert balance.GATE_A_HORIZONTAL_DRIFT_M == 0.010
    assert balance.GATE_A_MAX_ROLL_DEG == 1.0
    assert balance.GATE_A_MAX_PITCH_DEG == 1.0
    assert balance.GATE_A_CONTACT_LOSS_STEPS == 0
    assert balance.GATE_A_NONFINITE_STATES == 0
    assert balance.LEVEL_ACCEPTANCE == {5.0: 1.0, 10.0: 0.8, 15.0: None}


def test_frozen_criteria_definitions_match_constants():
    definitions = balance.frozen_criteria_definitions()
    harness = definitions["harness"]
    assert harness["impulse_levels_ns"] == [5.0, 10.0, 15.0]
    assert harness["azimuth_degrees_ccw_from_plus_x"] == [
        0.0,
        60.0,
        120.0,
        180.0,
        240.0,
        300.0,
    ]
    assert harness["trials_per_direction"] == 10
    assert harness["disturbance_onset_s"] == 5.0
    assert harness["disturbance_duration_s"] == 0.05
    assert harness["trial_duration_s"] == 10.0
    assert harness["gate_a_duration_s"] == 30.0
    assert harness["gate_a_runs"] == 5
    assert harness["peak_utilisation_limit"] == 0.95
    assert definitions["level_acceptance_rates"] == {
        "5": 1.0,
        "10": 0.8,
        "15": None,
    }
    assert "centre of mass" in definitions["definitions"]["disturbance_application"]
    assert "0.5 s" in definitions["definitions"]["recovery_time_s"]


def test_build_trial_specs_is_complete_deterministic_and_unique():
    specs = balance.build_trial_specs()
    assert len(specs) == 180
    assert specs == balance.build_trial_specs()

    ids = [spec["trial_id"] for spec in specs]
    assert len(set(ids)) == 180
    seeds = [spec["seed"] for spec in specs]
    assert len(set(seeds)) == 180

    by_pair = {}
    for spec in specs:
        assert spec["gate"] == "B/C"
        assert spec["impulse_ns"] in balance.IMPULSE_LEVELS
        assert spec["azimuth_deg"] in balance.AZIMUTH_DEGREES
        assert spec["onset_s"] == balance.DISTURBANCE_ONSET_S
        assert spec["duration_s"] == balance.DISTURBANCE_DURATION_S
        assert spec["trial_duration_s"] == balance.TRIAL_DURATION_S
        expected_seed = int.from_bytes(
            hashlib.sha256(spec["trial_id"].encode("utf-8")).digest()[:4], "big"
        )
        assert spec["seed"] == expected_seed
        expected_force = balance.disturbance_force(
            spec["impulse_ns"], spec["azimuth_deg"], spec["duration_s"]
        )
        assert spec["force_n"] == pytest.approx(list(expected_force), abs=1e-12)
        assert spec["force_n"][2] == 0.0
        assert float(np.linalg.norm(spec["force_n"])) == pytest.approx(
            spec["impulse_ns"] / spec["duration_s"], abs=1e-9
        )
        by_pair.setdefault((spec["impulse_ns"], spec["azimuth_deg"]), []).append(spec)

    assert len(by_pair) == 18
    for pair_specs in by_pair.values():
        assert len(pair_specs) == 10
        assert sorted(spec["repeat"] for spec in pair_specs) == list(range(1, 11))
        assert len({spec["trial_id"] for spec in pair_specs}) == 10
        assert len({spec["seed"] for spec in pair_specs}) == 10


def test_build_gate_a_specs_is_deterministic_and_five_runs():
    specs = balance.build_gate_a_specs()
    assert len(specs) == 5
    assert specs == balance.build_gate_a_specs()
    assert len({spec["trial_id"] for spec in specs}) == 5
    assert len({spec["seed"] for spec in specs}) == 5
    for index, spec in enumerate(specs, start=1):
        assert spec["gate"] == "A"
        assert spec["run"] == index
        assert spec["repeat"] == index
        assert spec["trial_duration_s"] == 30.0
        assert spec["impulse_ns"] == 0.0
        assert spec["azimuth_deg"] is None
        assert spec["onset_s"] is None
        assert spec["duration_s"] is None
        assert spec["force_n"] == [0.0, 0.0, 0.0]


def test_build_trial_specs_rejects_invalid_windows():
    with pytest.raises(ValueError):
        balance.build_trial_specs(levels=(), trials_per_direction=1)
    with pytest.raises(ValueError):
        balance.build_trial_specs(trials_per_direction=0)
    with pytest.raises(ValueError):
        balance.build_trial_specs(duration_s=0.0)
    with pytest.raises(ValueError):
        balance.build_trial_specs(onset_s=9.98, duration_s=0.05)
    with pytest.raises(ValueError):
        balance.build_gate_a_specs(runs=0)
    with pytest.raises(ValueError):
        balance.build_gate_a_specs(trial_duration_s=0.0)


def test_disturbance_force_magnitude_direction_and_vertical_zero():
    for level in balance.IMPULSE_LEVELS:
        for azimuth in balance.AZIMUTH_DEGREES:
            force = balance.disturbance_force(level, azimuth)
            assert force.shape == (3,)
            assert force[2] == 0.0
            assert float(np.linalg.norm(force)) == pytest.approx(
                level / balance.DISTURBANCE_DURATION_S, abs=1e-9
            )
            expected_angle = np.radians(azimuth)
            assert force[0] == pytest.approx(
                np.linalg.norm(force) * np.cos(expected_angle), abs=1e-9
            )
            assert force[1] == pytest.approx(
                np.linalg.norm(force) * np.sin(expected_angle), abs=1e-9
            )
    with pytest.raises(ValueError):
        balance.disturbance_force(5.0, 0.0, 0.0)


def test_zyx_roll_pitch_deg_recovers_angles():
    yaw, pitch, roll = np.radians([35.0, -12.0, 7.0])
    cz, sz = np.cos(yaw), np.sin(yaw)
    cy, sy = np.cos(pitch), np.sin(pitch)
    cx, sx = np.cos(roll), np.sin(roll)
    rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]])
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]])
    rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
    rotation = rz @ ry @ rx
    measured_roll, measured_pitch, tilt = balance.zyx_roll_pitch_deg(rotation)
    assert measured_roll == pytest.approx(7.0, abs=1e-9)
    assert measured_pitch == pytest.approx(-12.0, abs=1e-9)
    assert tilt == pytest.approx(np.degrees(np.arccos(rotation[2, 2])), abs=1e-9)


# 2. Disturbance application semantics


def test_set_disturbance_wrench_applies_world_force_at_com_with_zero_moment():
    xml = """
    <mujoco>
      <option gravity="0 0 0" timestep="0.002"/>
      <worldbody>
        <body name="b" pos="0 0 1">
          <freejoint/>
          <inertial pos="0.3 0 0" mass="2" diaginertia="0.1 0.2 0.3"/>
          <geom type="sphere" size="0.05" contype="0" conaffinity="0"/>
        </body>
      </worldbody>
    </mujoco>
    """
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    assert data.xipos[1][0] == pytest.approx(0.3, abs=1e-12)

    balance.set_disturbance_wrench(data, 1, [10.0, 0.0, 0.0])
    assert np.allclose(data.xfrc_applied[1, 0:3], [10.0, 0.0, 0.0])
    assert np.allclose(data.xfrc_applied[1, 3:6], 0.0)
    for _ in range(3):
        mujoco.mj_step(model, data)
    assert data.qvel[0] == pytest.approx(3 * (10.0 / 2.0) * 0.002, abs=1e-12)
    assert data.qvel[1] == pytest.approx(0.0, abs=1e-12)
    assert np.allclose(data.qvel[3:6], 0.0, atol=1e-12)

    # A perpendicular world force at the offset COM must not create a moment.
    data2 = mujoco.MjData(model)
    mujoco.mj_resetData(model, data2)
    mujoco.mj_forward(model, data2)
    balance.set_disturbance_wrench(data2, 1, [0.0, 10.0, 0.0])
    for _ in range(3):
        mujoco.mj_step(model, data2)
    assert data2.qvel[0] == pytest.approx(0.0, abs=1e-12)
    assert data2.qvel[1] == pytest.approx(3 * (10.0 / 2.0) * 0.002, abs=1e-12)
    assert np.allclose(data2.qvel[3:6], 0.0, atol=1e-12)

    # World-frame force orientation does not rotate with the body.
    data3 = mujoco.MjData(model)
    mujoco.mj_resetData(model, data3)
    data3.qpos[3:7] = [np.cos(np.pi / 4), 0.0, 0.0, np.sin(np.pi / 4)]
    mujoco.mj_forward(model, data3)
    balance.set_disturbance_wrench(data3, 1, [10.0, 0.0, 0.0])
    for _ in range(3):
        mujoco.mj_step(model, data3)
    assert data3.qvel[0] == pytest.approx(3 * (10.0 / 2.0) * 0.002, abs=1e-9)
    assert data3.qvel[1] == pytest.approx(0.0, abs=1e-12)

    with pytest.raises(ValueError):
        balance.set_disturbance_wrench(data, 1, [1.0, 2.0])


# 3. Near-limit start measurement


def test_measure_start_near_limits_from_config(cfg):
    result = balance.measure_start_near_limits(cfg)
    joints = cfg["joints"]
    assert result["tolerance_rad"] == 1e-3
    assert result["joint_count"] == len(joints)
    assert len(result["joints"]) == len(joints)
    assert result["near_limit_count"] == sum(
        1 for row in result["joints"] if row["near_limit"]
    )
    assert result["near_limit_joints"] == [
        row["name"] for row in result["joints"] if row["near_limit"]
    ]
    for row, joint in zip(result["joints"], joints):
        lo, hi = [float(value) for value in joint["limit_rad"]]
        assert row["name"] == joint["name"]
        assert row["start_rad"] == 0.0
        assert row["limit_lo_rad"] == lo
        assert row["limit_hi_rad"] == hi
        expected_margin = min(0.0 - lo, hi - 0.0)
        assert row["margin_rad"] == pytest.approx(expected_margin, abs=1e-12)
        assert row["near_limit"] is (expected_margin <= 1e-3)
        assert row["nearest_limit"] in {"lower", "upper"}

    positions = np.zeros(len(joints))
    first = 0
    lo, hi = [float(value) for value in joints[first]["limit_rad"]]
    positions[first] = hi - 5e-4
    second = 1
    lo2, hi2 = [float(value) for value in joints[second]["limit_rad"]]
    positions[second] = 0.5 * (lo2 + hi2)
    custom = balance.measure_start_near_limits(cfg, positions)
    assert custom["joints"][first]["near_limit"] is True
    assert custom["joints"][first]["nearest_limit"] == "upper"
    assert custom["joints"][first]["margin_rad"] == pytest.approx(5e-4, abs=1e-12)
    assert custom["joints"][second]["near_limit"] == (
        min(positions[second] - lo2, hi2 - positions[second]) <= 1e-3
    )

    with pytest.raises(ValueError):
        balance.measure_start_near_limits(cfg, np.zeros(len(joints) - 1))


# 4. Fixed-foot / stepping classification


def test_classify_fixed_foot_requires_both_feet_and_no_non_foot_contact():
    t = np.array([4.9, 5.0, 5.002, 5.004, 5.006])
    both = np.array([True, True, True, True, True])
    non_foot = np.array([True, False, False, False, False])
    clean = balance.classify_fixed_foot(t, both, non_foot, onset_s=5.0)
    assert clean["classification"] == "fixed_foot"
    assert clean["stepping_required"] is False
    assert clean["contact_loss_steps"] == 0
    assert clean["steps_considered"] == 4
    assert clean["first_contact_loss_time_s"] is None

    foot_loss = np.array([True, True, True, False, True])
    result = balance.classify_fixed_foot(t, foot_loss, np.zeros_like(foot_loss))
    assert result["classification"] == "stepping_required"
    assert result["stepping_required"] is True
    assert result["contact_loss_steps"] == 1
    assert result["foot_contact_loss_steps"] == 1
    assert result["non_foot_floor_contact_steps"] == 0
    assert result["first_contact_loss_time_s"] == pytest.approx(5.004)
    assert result["contact_loss_fraction"] == pytest.approx(0.25)

    non_foot_loss = np.array([False, False, True, False, False])
    result = balance.classify_fixed_foot(t, both, non_foot_loss)
    assert result["stepping_required"] is True
    assert result["foot_contact_loss_steps"] == 0
    assert result["non_foot_floor_contact_steps"] == 1
    assert result["first_contact_loss_time_s"] == pytest.approx(5.002)

    empty = balance.classify_fixed_foot(
        t[:1], both[:1], non_foot[:1], onset_s=5.0
    )
    assert empty["steps_considered"] == 0
    assert empty["classification"] == "indeterminate"
    assert empty["stepping_required"] is False

    with pytest.raises(ValueError):
        balance.classify_fixed_foot(t, both[:-1], non_foot)


# 5. Recovery evaluation


def test_evaluate_recovery_stable_from_impulse_end():
    t = _time_grid()
    log = _recovery_log(t)
    result = balance.evaluate_recovery(log, 0.9, 5.05)
    assert result["window_found"] is True
    assert result["recovery_time_s"] == pytest.approx(0.0, abs=1e-9)
    assert result["within_time_limit"] is True
    assert result["recovered"] is True
    assert result["window_start_s"] == pytest.approx(5.05, abs=1e-9)
    assert result["window_end_s"] == pytest.approx(5.55, abs=1e-9)
    assert result["window_max_height_error_m"] == pytest.approx(0.0, abs=1e-12)
    assert result["final_window"]["passed"] is True
    assert result["final_window"]["sample_count"] == 51
    assert result["failure_reasons"] == []


def test_evaluate_recovery_times_window_from_impulse_end():
    t = _time_grid()
    height = np.where(t < 6.0, 0.1, 0.0)
    result = balance.evaluate_recovery(_recovery_log(t, height_error=height), 0.9, 5.05)
    assert result["window_found"] is True
    assert result["window_start_s"] == pytest.approx(6.0, abs=1e-9)
    assert result["recovery_time_s"] == pytest.approx(0.95, abs=1e-9)
    assert result["within_time_limit"] is True
    assert result["recovered"] is True

    late = np.where(t < 7.2, 0.1, 0.0)
    slow = balance.evaluate_recovery(_recovery_log(t, height_error=late), 0.9, 5.05)
    assert slow["window_found"] is True
    assert slow["recovery_time_s"] == pytest.approx(2.15, abs=1e-9)
    assert slow["within_time_limit"] is False
    assert slow["recovered"] is False
    assert any("recovery time" in reason for reason in slow["failure_reasons"])


def test_evaluate_recovery_requires_a_contiguous_window():
    t = _time_grid()
    height = np.zeros_like(t)
    spike_index = int(np.flatnonzero(np.isclose(t, 5.3))[0])
    height[spike_index] = 0.1
    result = balance.evaluate_recovery(_recovery_log(t, height_error=height), 0.9, 5.05)
    assert result["window_found"] is True
    expected_start = t[spike_index + 1]
    assert result["window_start_s"] == pytest.approx(expected_start, abs=1e-9)
    assert result["recovery_time_s"] == pytest.approx(expected_start - 5.05, abs=1e-9)
    assert result["recovered"] is True


def test_evaluate_recovery_requires_final_window_and_trial_limits():
    t = _time_grid()
    disp = np.where(t >= 9.8, 0.05, 0.0)
    final_fail = balance.evaluate_recovery(_recovery_log(t, disp=disp), 0.9, 5.05)
    assert final_fail["window_found"] is True
    assert final_fail["recovered"] is False
    assert final_fail["final_window"]["passed"] is False
    assert any("final-window horizontal displacement" in r for r in final_fail["failure_reasons"])

    stable = _recovery_log(t)
    limited = balance.evaluate_recovery(stable, 0.9, 5.05, trial_limits_hold=False)
    assert limited["window_found"] is True
    assert limited["within_time_limit"] is True
    assert limited["recovered"] is False
    assert any("trial-wide" in reason for reason in limited["failure_reasons"])

    empty = balance.evaluate_recovery(
        {"t_s": [], "pelvis_z_m": [], "base_tilt_deg": [], "horizontal_displacement_m": []},
        0.9,
        5.05,
    )
    assert empty["window_found"] is False
    assert empty["recovered"] is False
    assert empty["final_window"]["passed"] is False
    assert empty["failure_reasons"]


def test_evaluate_recovery_threshold_boundaries():
    t = _time_grid()
    inside = balance.evaluate_recovery(
        _recovery_log(t, height_error=0.019999, tilt=1.999, disp=0.029999),
        0.9,
        5.05,
    )
    assert inside["window_found"] is True
    assert inside["recovered"] is True

    height_over = balance.evaluate_recovery(
        _recovery_log(t, height_error=0.020001), 0.9, 5.05
    )
    assert height_over["window_found"] is False
    assert height_over["recovered"] is False

    tilt_over = balance.evaluate_recovery(_recovery_log(t, tilt=2.001), 0.9, 5.05)
    assert tilt_over["window_found"] is False
    assert tilt_over["recovered"] is False

    disp_over = balance.evaluate_recovery(_recovery_log(t, disp=0.030001), 0.9, 5.05)
    assert disp_over["window_found"] is False
    assert disp_over["recovered"] is False


# 6. Gate A and level acceptance logic


def test_evaluate_gate_a_criteria_pass_and_failures():
    clean = balance.evaluate_gate_a(_gate_a_metrics())
    assert clean["passed"] is True
    assert {row["name"] for row in clean["criteria"]} == GATE_A_CRITERIA_NAMES
    assert all(row["passed"] is True for row in clean["criteria"])

    failing_overrides = {
        "peak_pelvis_height_error_m": 0.011,
        "peak_horizontal_displacement_m": 0.011,
        "peak_base_roll_deg": 1.01,
        "peak_base_pitch_deg": 1.01,
        "joint_limit_violation_steps": 1,
        "non_finite_states": 1,
        "contact_loss_steps": 1,
        "steps_completed": 14999,
    }
    for key, value in failing_overrides.items():
        result = balance.evaluate_gate_a(_gate_a_metrics(**{key: value}))
        assert result["passed"] is False, key
        row = next(row for row in result["criteria"] if row["name"] == key)
        assert row["passed"] is False, key

    missing = balance.evaluate_gate_a(_gate_a_metrics(peak_base_roll_deg=None))
    assert missing["passed"] is False
    row = next(row for row in missing["criteria"] if row["name"] == "peak_base_roll_deg")
    assert row["passed"] is False
    assert row["measured"] is None


def _level_rows(passed_count, total=10):
    return [
        {"passed": index < passed_count, "outcome": "recovered" if index < passed_count else "recovery_failed"}
        for index in range(total)
    ]


def test_evaluate_level_acceptance_thresholds():
    level5_pass = balance.evaluate_level(5.0, _level_rows(10))
    assert level5_pass["passed"] is True
    assert level5_pass["fixed_foot_recovery_rate"] == 1.0
    assert level5_pass["required_rate"] == 1.0
    assert level5_pass["report_only"] is False
    assert balance.evaluate_level(5.0, _level_rows(9))["passed"] is False

    level10_pass = balance.evaluate_level(10.0, _level_rows(8))
    assert level10_pass["passed"] is True
    assert level10_pass["fixed_foot_recovery_rate"] == pytest.approx(0.8)
    assert balance.evaluate_level(10.0, _level_rows(7))["passed"] is False

    level15 = balance.evaluate_level(15.0, _level_rows(0))
    assert level15["report_only"] is True
    assert level15["passed"] is None
    assert level15["required_rate"] is None

    assert balance.evaluate_level(5.0, [])["passed"] is False
    assert balance.evaluate_level(15.0, [])["passed"] is None
    with pytest.raises(ValueError):
        balance.evaluate_level(7.5, _level_rows(10))


# 7. Deterministic short simulations


def test_short_gate_a_simulation_passes(cfg, balance_model):
    spec = balance.build_gate_a_specs(runs=1, trial_duration_s=1.5)[0]
    result = balance.run_disturbance_trial(spec, cfg=cfg, model=balance_model)
    assert result["passed"] is True, result["failure_reasons"]
    assert result["outcome"] == "pass"
    assert result["gate_a"] is not None
    assert result["recovery"] is None
    assert result["steps_completed"] == result["steps_planned"] == 750
    assert {row["name"] for row in result["gate_a"]["criteria"]} == GATE_A_CRITERIA_NAMES
    assert all(row["passed"] for row in result["gate_a"]["criteria"])
    assert result["metrics"]["contact_loss_steps"] == 0
    assert result["metrics"]["non_finite_states"] == 0
    assert result["near_limit_start"]["joint_count"] == len(cfg["joints"])


def test_short_disturbance_simulation_impulse_integral_and_determinism(
    cfg, balance_model
):
    spec = _short_disturbance_spec(level=5.0, azimuth=0.0)
    first = balance.run_disturbance_trial(
        spec, cfg=cfg, model=balance_model, collect_log=True
    )
    second = balance.run_disturbance_trial(spec, cfg=cfg, model=balance_model)

    force = first["disturbance"]["force_world_n"]
    assert force == pytest.approx([100.0, 0.0, 0.0], abs=1e-9)
    assert first["disturbance"]["applied_moment_nm"] == [0.0, 0.0, 0.0]
    assert first["disturbance"]["active_steps_planned"] == 25
    assert first["disturbance"]["active_steps_applied"] == 25
    assert first["disturbance"]["onset_step"] == 250
    impulse = first["disturbance"]["integrated_impulse_world_ns"]
    assert impulse == pytest.approx([5.0, 0.0, 0.0], abs=1e-9)
    assert first["disturbance"]["integrated_impulse_magnitude_ns"] == pytest.approx(
        5.0, abs=1e-9
    )

    log = first["log"]
    t = np.asarray(log["t_s"], dtype=float)
    fx = np.asarray(log["disturbance_force_x_n"], dtype=float)
    fy = np.asarray(log["disturbance_force_y_n"], dtype=float)
    active_indices = np.flatnonzero(fx > 0.0)
    assert active_indices.tolist() == list(range(250, 275))
    assert np.allclose(fx[active_indices], 100.0)
    assert np.allclose(fy, 0.0)
    dt = float(balance_model.opt.timestep)
    assert float(np.sum(fx) * dt) == pytest.approx(5.0, abs=1e-9)
    assert t[active_indices[0]] == pytest.approx(0.502, abs=1e-9)
    assert t[active_indices[-1]] == pytest.approx(0.55, abs=1e-9)
    assert result_matches_contact(first)
    assert first["passed"] is True, first["failure_reasons"]

    assert second["passed"] == first["passed"]
    assert second["outcome"] == first["outcome"]
    for key in (
        "peak_pelvis_height_error_m",
        "peak_base_orientation_deg",
        "peak_horizontal_displacement_m",
        "recovery_time_s",
        "peak_utilisation",
        "contact_loss_steps",
    ):
        assert second["metrics"][key] == first["metrics"][key], key
    assert second["disturbance"]["integrated_impulse_world_ns"] == first[
        "disturbance"
    ]["integrated_impulse_world_ns"]
    assert second["passed"] == balance.run_disturbance_trial(
        spec, cfg=cfg, model=balance_model
    )["passed"]


def result_matches_contact(result):
    assert result["stepping_required"] == (
        result["metrics"]["contact_loss_steps"] > 0
    )
    assert result["classification"] in {"fixed_foot", "stepping_required"}
    if result["classification"] == "fixed_foot":
        assert result["stepping_required"] is False
    else:
        assert result["stepping_required"] is True
    return True


def test_disturbance_trial_with_near_limit_measurement(cfg, balance_model):
    spec = _short_disturbance_spec(level=5.0, azimuth=0.0)
    result = balance.run_disturbance_trial(spec, cfg=cfg, model=balance_model)
    near = result["near_limit_start"]
    assert near["joint_count"] == len(cfg["joints"])
    assert result["metrics"]["near_limit_count"] == near["near_limit_count"]
    assert result["metrics"]["near_limit_joints"] == near["near_limit_joints"]
    assert near["near_limit_count"] == len(near["near_limit_joints"])


def test_invalid_disturbance_spec_raises_before_simulation(cfg, balance_model):
    spec = _short_disturbance_spec(level=5.0, azimuth=0.0)
    broken = dict(spec)
    broken["forced_azimuth"] = None
    broken["azimuth_deg"] = None
    broken.pop("force_n", None)
    with pytest.raises(ValueError):
        balance.run_disturbance_trial(broken, cfg=cfg, model=balance_model)

    mismatched = dict(spec)
    mismatched["force_n"] = [1.0, 2.0, 3.0]
    with pytest.raises(ValueError):
        balance.run_disturbance_trial(mismatched, cfg=cfg, model=balance_model)


# 8. Failure handling


def test_controller_exception_becomes_numerical_failure(monkeypatch, cfg, balance_model):
    class BoomController:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("injected controller failure")

    monkeypatch.setattr(balance.standing, "StandingController", BoomController)
    result = balance.run_disturbance_trial(
        _short_disturbance_spec(), cfg=cfg, model=balance_model
    )
    assert result["passed"] is False
    assert result["numerical_failure"] is True
    assert result["state_finite"] is False
    assert result["outcome"] == "numerical_failure"
    assert any("RuntimeError: injected controller failure" in r for r in result["failure_reasons"])
    assert result["metrics"]["steps_completed"] == 0


def test_non_finite_state_becomes_numerical_failure(
    monkeypatch, cfg, balance_model
):
    def nan_step(model, data):
        data.qpos[0] = np.nan

    monkeypatch.setattr(mujoco, "mj_step", nan_step)
    result = balance.run_disturbance_trial(
        _short_disturbance_spec(), cfg=cfg, model=balance_model
    )
    assert result["passed"] is False
    assert result["numerical_failure"] is True
    assert result["state_finite"] is False
    assert result["outcome"] == "numerical_failure"
    assert result["metrics"]["non_finite_states"] == 1
    assert result["metrics"]["steps_completed"] == 1
    assert any("non-finite" in r for r in result["failure_reasons"])


# 9. Evidence freshness and Mission 002 preservation


def test_mission_003_baseline_evidence_is_present_fresh_and_complete(cfg):
    assert EVIDENCE_JSON.exists()
    assert EVIDENCE_MD.exists()
    assert EVIDENCE_CSV.exists()
    assert EVIDENCE_JSON.stat().st_size > 0
    assert EVIDENCE_MD.stat().st_size > 0
    assert EVIDENCE_CSV.stat().st_size > 0

    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    assert balance.baseline_evidence_issues(payload, cfg) == []
    assert payload["generated_by"] == "scripts/run_mission003_baseline.py"
    assert payload["config_sha256"] == atlas_core.config_sha256()
    assert "not physical validation" in payload["non_claims"].lower()
    assert payload["criteria_definitions"] == balance.frozen_criteria_definitions()
    assert set(payload["environment"]) >= {"python", "platform", "mujoco", "numpy"}
    assert payload["environment"]["mujoco"]
    assert payload["environment"]["numpy"]

    gate_a = payload["gate_a"]
    assert gate_a["run_count"] == 5
    assert gate_a["planned_runs"] == 5
    assert len(gate_a["runs"]) == 5
    assert gate_a["passed"] == (gate_a["passed_runs"] == 5)
    for run in gate_a["runs"]:
        assert {row["name"] for row in run["criteria"]} == GATE_A_CRITERIA_NAMES
        assert run["metrics"]["steps_planned"] == 15000
        assert run["metrics"]["steps_completed"] == 15000
        assert run["metrics"]["non_finite_states"] == 0

    gate_bc = payload["gate_bc"]
    assert gate_bc["trial_count"] == 180
    assert gate_bc["planned_trial_count"] == 180
    expected_specs = balance.build_trial_specs()
    expected_by_id = {spec["trial_id"]: spec for spec in expected_specs}
    trials = gate_bc["trials"]
    assert len(trials) == 180
    assert {row["trial_id"] for row in trials} == set(expected_by_id)
    for row in trials:
        spec = expected_by_id[row["trial_id"]]
        assert row["seed"] == spec["seed"]
        assert row["impulse_ns"] == spec["impulse_ns"]
        assert row["azimuth_deg"] == spec["azimuth_deg"]
        assert row["repeat"] == spec["repeat"]
        assert row["onset_s"] == spec["onset_s"]
        assert row["duration_s"] == spec["duration_s"]
        assert row["trial_duration_s"] == spec["trial_duration_s"]
        assert row["outcome"] in EVIDENCE_TRIAL_OUTCOMES
        assert row["disturbance_impulse_magnitude_ns"] == pytest.approx(
            row["impulse_ns"], abs=1e-9
        )
        assert row["steps_planned"] == 5000
    assert any(row["classification"] == "stepping_required" for row in trials)
    assert any(row["outcome"] == "recovery_failed" for row in trials)
    assert any(row["outcome"] == "recovered" for row in trials)

    for level in balance.IMPULSE_LEVELS:
        entry = gate_bc["levels"][f"{float(level):g}"]
        rows = [row for row in trials if row["impulse_ns"] == level]
        assert entry["trial_count"] == len(rows) == 60
        assert entry["recovered_count"] == sum(1 for row in rows if row["passed"])
        assert entry["fixed_foot_recovery_rate"] == pytest.approx(
            entry["recovered_count"] / 60.0
        )
        assert len(entry["by_direction"]) == 6
        assert sum(d["trial_count"] for d in entry["by_direction"]) == 60
        assert entry["report_only"] is (level == 15.0)
        if level == 15.0:
            assert entry["criteria_passed"] is None
        else:
            assert entry["criteria_passed"] is (
                entry["fixed_foot_recovery_rate"] >= entry["required_rate"] - 1e-12
            )
    assert payload["baseline_passed"] is (
        gate_a["passed"]
        and all(
            gate_bc["levels"][f"{float(level):g}"]["criteria_passed"] is not False
            for level in balance.IMPULSE_LEVELS
        )
    )

    near = payload["near_limit_start"]
    default_near = balance.measure_start_near_limits(cfg)
    assert near["trials_measured"] == 185
    assert near["near_limit_joints"] == default_near["near_limit_joints"]
    assert len(near["joints"]) == len(cfg["joints"])
    assert sum(row["trials_at_or_near_limit"] for row in near["joints"]) == (
        near["trials_with_any_near_limit"] * len(near["near_limit_joints"])
    )
    for row in near["joints"]:
        assert row["trials_at_or_near_limit"] in {0, 185}
        expected_fraction = 1.0 if row["near_limit"] else 0.0
        assert row["trial_fraction"] == pytest.approx(expected_fraction)
        baseline_row = next(
            item for item in default_near["joints"] if item["name"] == row["name"]
        )
        assert row["limit_lo_rad"] == baseline_row["limit_lo_rad"]
        assert row["limit_hi_rad"] == baseline_row["limit_hi_rad"]
        assert row["margin_rad"] == pytest.approx(baseline_row["margin_rad"])
        assert row["near_limit"] == baseline_row["near_limit"]

    assert set(payload["evidence_files"]) == {
        "simulation/results/mission_003_baseline.json",
        "simulation/results/mission_003_baseline.md",
        "simulation/results/mission_003_baseline_trials.csv",
    }


def test_mission_003_baseline_evidence_issues_detects_staleness(cfg):
    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))

    stale = copy.deepcopy(payload)
    stale["config_sha256"] = "0" * 64
    assert any("config_sha256" in issue for issue in balance.baseline_evidence_issues(stale))

    missing_trial = copy.deepcopy(payload)
    missing_trial["gate_bc"]["trials"].pop()
    assert balance.baseline_evidence_issues(missing_trial)

    wrong_seed = copy.deepcopy(payload)
    wrong_seed["gate_bc"]["trials"][0]["seed"] = -1
    assert any("seed" in issue for issue in balance.baseline_evidence_issues(wrong_seed))

    wrong_defs = copy.deepcopy(payload)
    wrong_defs["criteria_definitions"]["harness"]["impulse_levels_ns"] = [1.0, 2.0]
    assert any(
        "criteria_definitions" in issue
        for issue in balance.baseline_evidence_issues(wrong_defs)
    )

    no_non_claims = copy.deepcopy(payload)
    no_non_claims["non_claims"] = "Standing validated on hardware."
    assert any(
        "not physical validation" in issue
        for issue in balance.baseline_evidence_issues(no_non_claims)
    )

    wrong_generator = copy.deepcopy(payload)
    wrong_generator["generated_by"] = "scripts/other.py"
    assert any(
        "generated_by" in issue
        for issue in balance.baseline_evidence_issues(wrong_generator)
    )

    short_gate_a = copy.deepcopy(payload)
    short_gate_a["gate_a"]["runs"] = short_gate_a["gate_a"]["runs"][:4]
    assert any("gate_a" in issue for issue in balance.baseline_evidence_issues(short_gate_a))

    no_near = copy.deepcopy(payload)
    no_near["near_limit_start"] = {}
    assert any(
        "near_limit_start" in issue for issue in balance.baseline_evidence_issues(no_near)
    )

    no_files = copy.deepcopy(payload)
    no_files["evidence_files"] = []
    assert any(
        "evidence_files" in issue for issue in balance.baseline_evidence_issues(no_files)
    )


def test_mission_003_evidence_csv_and_markdown_are_consistent(cfg):
    with open(EVIDENCE_CSV, "r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        raw_rows = list(reader)
    assert header == list(balance.TRIAL_CSV_COLUMNS)
    assert len(raw_rows) == 180

    records = {row[0]: dict(zip(header, row)) for row in raw_rows}
    specs = {spec["trial_id"]: spec for spec in balance.build_trial_specs()}
    assert set(records) == set(specs)
    for trial_id, spec in specs.items():
        record = records[trial_id]
        assert int(record["seed"]) == spec["seed"]
        assert float(record["impulse_ns"]) == spec["impulse_ns"]
        assert float(record["azimuth_deg"]) == spec["azimuth_deg"]
        assert int(record["repeat"]) == spec["repeat"]
        assert float(record["disturbance_impulse_magnitude_ns"]) == pytest.approx(
            spec["impulse_ns"], abs=1e-9
        )
        assert record["outcome"] in EVIDENCE_TRIAL_OUTCOMES
        assert record["classification"] in {"fixed_foot", "stepping_required"}
        assert record["passed"] in {"true", "false"}

    markdown = EVIDENCE_MD.read_text(encoding="utf-8")
    assert "not physical validation" in markdown.lower()
    assert "Gate A" in markdown
    assert "Gate B/C" in markdown
    assert "REPORT-ONLY" in markdown
    for level in balance.IMPULSE_LEVELS:
        assert f"{float(level):g}" in markdown
    for joint in cfg["joints"]:
        assert joint["name"] in markdown


def test_mission_002_evidence_and_standing_controller_are_byte_identical():
    for name, expected in MISSION_002_SHA256.items():
        path = RESULTS_DIR / name
        assert path.exists(), f"missing Mission 002 evidence file {name}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == expected, f"Mission 002 evidence modified: {name}"
    standing_path = REPO_ROOT / "control" / "standing.py"
    assert hashlib.sha256(standing_path.read_bytes()).hexdigest() == STANDING_PY_SHA256
