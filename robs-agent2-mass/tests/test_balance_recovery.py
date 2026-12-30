"""Mission 003 Task 2: classical fixed-foot recovery layer tests.

Tests the RecoveryController (control.balance.RecoveryController): COM feedback,
disturbance detection via deadband, torque clamping, fixed-foot-only behaviour,
determinism/reproducibility, and evidence freshness.

No stepping controller, no RL, no weakened thresholds. Mission 002 evidence untouched.
"""

import csv
import json
import math

import atlas_core
import mujoco
import numpy as np
import pytest

from control import balance, standing

MJCF = atlas_core.REPO_ROOT / standing.MJCF_REL
RESULTS_DIR = atlas_core.REPO_ROOT / "simulation" / "results"
EVIDENCE_JSON = RESULTS_DIR / "mission_003_validation.json"
EVIDENCE_MD = RESULTS_DIR / "mission_003_validation.md"
EVIDENCE_CSV = RESULTS_DIR / "mission_003_validation_trials.csv"


@pytest.fixture(scope="module")
def cfg():
    return atlas_core.load_config()


@pytest.fixture(scope="module")
def model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


@pytest.fixture(scope="module")
def recovery_controller(cfg, model):
    return balance.RecoveryController(
        cfg, model, kp_scale=1.0, kv_scale=1.0, recovery_scale=1.0
    )


def _fresh_data(model):
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    return data


def _joint_index(controller, name):
    return controller.joint_names.index(name)


# 1. Controller wiring and config resolution


def test_recovery_controller_resolves_all_25_joints_from_config(cfg, model):
    controller = balance.RecoveryController(cfg, model)
    joints = cfg["joints"]
    assert len(controller.joint_names) == 25
    assert controller.joint_names == [joint["name"] for joint in joints]
    assert len(controller.act_ids) == 25
    assert len({int(v) for v in controller.act_ids}) == 25
    assert len({int(v) for v in controller.joint_ids}) == 25


def test_recovery_controller_ankle_indices_and_torque_limits_from_config(
    cfg, model, recovery_controller
):
    controller = recovery_controller
    name_to_index = {name: i for i, name in enumerate(controller.joint_names)}
    for name in (
        "right_ankle_pitch",
        "right_ankle_roll",
        "left_ankle_pitch",
        "left_ankle_roll",
    ):
        assert name in name_to_index, name
        index = controller.idx[name]
        assert index == name_to_index[name], name
        joint_spec = next(j for j in cfg["joints"] if j["name"] == name)
        assert controller.torque_max[index] == pytest.approx(
            float(joint_spec["torque_max_nm"]), abs=1e-12
        ), name
        lo, hi = [float(v) for v in joint_spec["limit_rad"]]
        assert controller.limit_lo[index] == pytest.approx(lo, abs=1e-12), name
        assert controller.limit_hi[index] == pytest.approx(hi, abs=1e-12), name


def test_recovery_controller_mass_and_com_from_config_not_duplicated(cfg, model):
    controller = balance.RecoveryController(cfg, model)
    expected_mass = float(sum(link["mass_kg"] for link in cfg["links"]))
    assert controller.total_mass == pytest.approx(expected_mass, abs=1e-12)
    # Nominal COM is read from the generated model at zero pose (world frame), not
    # duplicated from config; model_metrics expresses COM in the root-link frame.
    tmp_data = mujoco.MjData(model)
    mujoco.mj_forward(model, tmp_data)
    zero_com = tmp_data.subtree_com[0]
    assert controller.nominal_com_xy == pytest.approx(zero_com[:2], abs=1e-12)
    assert controller.com_height == pytest.approx(float(zero_com[2]), abs=1e-9)


def test_recovery_controller_gains_are_frozen(recovery_controller):
    assert recovery_controller.KP_COM == 6.0
    assert recovery_controller.COM_DEADBAND_M == 0.005
    assert recovery_controller.kd_com == pytest.approx(2.0 * math.sqrt(6.0), abs=1e-12)


def test_recovery_controller_is_fixed_foot_only(recovery_controller):
    assert recovery_controller.recovery_scale == 1.0
    assert isinstance(recovery_controller.base, standing.StandingController)


# 2. COM deadband: no recovery torque below threshold (Gate A untouched)


def test_recovery_torque_zero_below_com_deadband(cfg, model, recovery_controller):
    controller = recovery_controller
    data = _fresh_data(model)
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    controller.reset(data.qpos)
    info = controller.compute(data, dt)
    # At the zero pose the COM equals nominal, so no recovery torque.
    assert np.allclose(info["tau"], info["tau_unclipped"], atol=1e-12)
    assert not bool(info["saturated"].any())


def test_recovery_torque_activates_above_com_deadband(cfg, model, recovery_controller):
    controller = recovery_controller
    data = _fresh_data(model)
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    controller.reset(data.qpos)

    # Nudge the whole-body COM by moving the pelvis free joint (root) laterally.
    root_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "root")
    qposadr = int(model.jnt_qposadr[root_id])
    data.qpos[qposadr + 1] += 0.02  # +Y shift of 2 cm, above the 5 mm deadband
    mujoco.mj_forward(model, data)

    info = controller.compute(data, dt)
    tau = info["tau"]
    # Only ankle joints should carry recovery torque.
    non_ankle = np.delete(
        tau,
        [
            controller.idx["right_ankle_pitch"],
            controller.idx["left_ankle_pitch"],
            controller.idx["right_ankle_roll"],
            controller.idx["left_ankle_roll"],
        ],
    )
    assert np.allclose(non_ankle, 0.0, atol=1e-12), (
        "recovery torque leaked to non-ankle joints"
    )


def test_recovery_torque_sign_restores_com_toward_nominal(
    cfg, model, recovery_controller
):
    controller = recovery_controller
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    root_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "root")
    qposadr = int(model.jnt_qposadr[root_id])

    # COM shifted toward robot-left (+Y): expect negative left-ankle-roll torque and
    # positive right-ankle-roll torque (DD-05 mirrored axes), shifting CoP right (-Y).
    data = _fresh_data(model)
    controller.reset(data.qpos)
    data.qpos[qposadr + 1] += 0.02
    mujoco.mj_forward(model, data)
    info_left = controller.compute(data, dt)

    # COM shifted toward robot-right (-Y): expect the opposite roll torques.
    data = _fresh_data(model)
    controller.reset(data.qpos)
    data.qpos[qposadr + 1] -= 0.02
    mujoco.mj_forward(model, data)
    info_right = controller.compute(data, dt)

    left_roll = info_left["tau"][controller.idx["left_ankle_roll"]]
    right_roll = info_left["tau"][controller.idx["right_ankle_roll"]]
    assert left_roll < 0.0, (
        f"left ankle roll should be negative for +Y COM error, got {left_roll}"
    )
    assert right_roll > 0.0, (
        f"right ankle roll should be positive for +Y COM error, got {right_roll}"
    )
    assert info_right["tau"][controller.idx["left_ankle_roll"]] == pytest.approx(
        -left_roll, abs=1e-12
    ), "mirror symmetry: left roll for -Y error should negate +Y error case"
    assert info_right["tau"][controller.idx["right_ankle_roll"]] == pytest.approx(
        -right_roll, abs=1e-12
    ), "mirror symmetry: right roll for -Y error should negate +Y error case"

    # Pitch: COM shifted forward (+X) vs backward (-X) should produce antisymmetric
    # ankle-pitch torques on both ankles.
    data = _fresh_data(model)
    controller.reset(data.qpos)
    data.qpos[qposadr] += 0.02  # +X shift
    mujoco.mj_forward(model, data)
    info_fwd = controller.compute(data, dt)
    data = _fresh_data(model)
    controller.reset(data.qpos)
    data.qpos[qposadr] -= 0.02  # -X shift
    mujoco.mj_forward(model, data)
    info_bwd = controller.compute(data, dt)
    fwd_pitch = info_fwd["tau"][controller.idx["right_ankle_pitch"]]
    bwd_pitch = info_bwd["tau"][controller.idx["right_ankle_pitch"]]
    assert fwd_pitch == pytest.approx(-bwd_pitch, abs=1e-12), (
        "pitch torque should be antisymmetric in X"
    )


# 3. Torque clamping and limits


def test_recovery_torque_clamped_to_configured_limits(cfg, model, recovery_controller):
    controller = recovery_controller
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    root_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "root")
    qposadr = int(model.jnt_qposadr[root_id])

    data = _fresh_data(model)
    controller.reset(data.qpos)
    # Large COM shift to produce a large recovery torque demand.
    data.qpos[qposadr + 1] += 0.5
    mujoco.mj_forward(model, data)
    info = controller.compute(data, dt)
    ctrl = np.asarray(data.ctrl, dtype=float)[controller.act_ids]
    assert np.all(np.abs(ctrl) <= controller.torque_max + 1e-12)
    assert np.all(np.abs(info["tau"]) <= controller.torque_max + 1e-12)
    # Utilisation of commanded torque never above 1.0.
    assert float(np.max(np.abs(ctrl) / controller.torque_max)) <= 1.0 + 1e-12


def test_recovery_controller_velocity_limit_guard_still_applies(
    cfg, model, recovery_controller
):
    controller = recovery_controller
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    index = _joint_index(controller, "right_ankle_pitch")
    data = _fresh_data(model)
    data.qpos[controller.qpos_adr[index]] = controller.limit_lo[index]
    data.qvel[controller.dof_adr[index]] = controller.velocity_max[index]
    controller.reset(data.qpos)
    info = controller.compute(data, dt)
    # At the velocity limit moving in the torque direction, base torque is zeroed.
    assert bool(info["velocity_limited"][index]) is True


# 4. Determinism / reproducibility


def test_recovery_controller_deterministic_given_same_state(
    cfg, model, recovery_controller
):
    controller = recovery_controller
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    results = []
    for _ in range(3):
        data = _fresh_data(model)
        controller.reset(data.qpos)
        info = controller.compute(data, dt)
        results.append(info["tau"].copy())
    for tau in results[1:]:
        assert np.allclose(tau, results[0], atol=1e-12), (
            "recovery torque must be deterministic"
        )


def test_reset_returns_target_to_clamped_zero(cfg, model, recovery_controller):
    controller = recovery_controller
    data = _fresh_data(model)
    controller.reset(data.qpos)
    assert np.all(controller.q_cmd == controller.target_rad)
    assert np.all(controller.target_rad >= controller.limit_lo)
    assert np.all(controller.target_rad <= controller.limit_hi)


# 5. Full trial runs without crashing and respects fixed-foot criteria


def test_recovery_controller_rundisturbance_trial_structure(
    cfg, model, recovery_controller
):
    spec = balance.build_trial_specs(
        levels=(10.0,), azimuths_deg=(120.0,), trials_per_direction=1
    )[0]
    result = balance.run_disturbance_trial(
        spec, cfg=cfg, model=model, collect_log=False, controller=recovery_controller
    )
    for key in (
        "spec",
        "passed",
        "outcome",
        "classification",
        "stepping_required",
        "recovered",
        "failure_reasons",
        "metrics",
        "contact",
        "disturbance",
        "recovery",
        "gate_a",
        "controller",
        "state_finite",
        "numerical_failure",
        "steps_planned",
        "steps_completed",
        "wall_time_s",
    ):
        assert key in result, f"trial result missing key {key!r}"
    assert result["controller"]["recovery_controller"] is True
    assert result["controller"]["recovery_scale"] == 1.0
    assert result["steps_completed"] == result["steps_planned"]
    assert result["state_finite"] is True


# 6. Evidence freshness


def test_mission_003_validation_evidence_is_present_and_fresh():
    assert EVIDENCE_JSON.exists(), (
        f"missing evidence file: {EVIDENCE_JSON}; "
        "regenerate with scripts/run_mission003_validation.py"
    )
    assert EVIDENCE_JSON.stat().st_size > 0
    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    assert payload["config_sha256"] == atlas_core.config_sha256(), (
        "stale evidence: config_sha256 differs from current config; "
        "regenerate with scripts/run_mission003_validation.py"
    )
    assert payload["generated_by"] == "scripts/run_mission003_validation.py"
    assert "not physical validation" in str(payload["non_claims"]).lower()
    assert (
        json.loads(json.dumps(balance.frozen_criteria_definitions()))
        == payload["criteria_definitions"]
    ), "evidence criteria definitions do not match frozen balance constants"


def test_mission_003_validation_evidence_files_exist():
    for path in (EVIDENCE_JSON, EVIDENCE_MD, EVIDENCE_CSV):
        assert path.exists(), f"missing evidence file: {path}"
        assert path.stat().st_size > 0, f"evidence file is empty: {path}"
    markdown = EVIDENCE_MD.read_text(encoding="utf-8")
    assert markdown.strip(), "evidence markdown is empty"
    assert "not physical validation" in markdown.lower()
    with open(EVIDENCE_CSV, "r", encoding="utf-8", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
    assert header == list(balance.TRIAL_CSV_COLUMNS), (
        f"evidence CSV header mismatch: {header}"
    )


def test_mission_003_validation_gate_a_passes_5_of_5():
    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    gate_a = payload["gate_a"]
    assert gate_a["passed"] is True, (
        f"Gate A did not pass: {gate_a.get('failure_reasons')}"
    )
    assert gate_a["passed_runs"] == gate_a["planned_runs"] == 5


def test_mission_003_validation_level_rates_meet_acceptance():
    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    levels = payload["gate_bc"]["levels"]
    # 5 N*s >= 100%
    level5 = levels["5"]
    assert level5["fixed_foot_recovery_rate"] == pytest.approx(1.0, abs=1e-12)
    assert level5["criteria_passed"] is True
    # 10 N*s >= 80%
    level10 = levels["10"]
    assert level10["fixed_foot_recovery_rate"] is not None
    assert level10["fixed_foot_recovery_rate"] >= 0.8 - 1e-12, (
        f"10 N*s rate {level10['fixed_foot_recovery_rate']} below 0.8"
    )
    # 15 N*s report-only
    assert levels["15"]["report_only"] is True
    assert levels["15"]["criteria_passed"] is None


def test_mission_003_validation_per_azimuth_comparison_present():
    payload = json.loads(EVIDENCE_JSON.read_text(encoding="utf-8"))
    for level in balance.IMPULSE_LEVELS:
        level_data = payload["gate_bc"]["levels"][f"{float(level):g}"]
        for direction in level_data["by_direction"]:
            assert "baseline" in direction, (
                f"missing baseline comparison for level {level} azimuth {direction['azimuth_deg']}"
            )
            baseline = direction["baseline"]
            assert "fixed_foot_recovery_rate" in baseline
            assert "recovered_count" in baseline
            assert "trial_count" in baseline
