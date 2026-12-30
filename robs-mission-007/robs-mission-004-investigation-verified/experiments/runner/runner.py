"""Deterministic MuJoCo experiment runner for Mission 004.

Loads a validated scenario JSON, executes single/repeated/sweep trials using the
existing config-driven standing controller (``control.standing.StandingController``,
consumed unchanged) as the control base, and writes per-trial evidence under
``simulation/results/mission_004/`` via :mod:`experiments.runner.evidence`.

The runner defines the integration points (actuator, sensor, delay, terrain) that
Tasks 6-8 plug into through :mod:`experiments.runner.controller_bridge`. In Task 5
the variations pass through unmodified (nominal = no variation) except control /
actuation delay, which is applied and documented per trial.

No robot numbers are hard-coded: all nominal values (gains, torque limits, velocity
limits, joint ranges, sensor placements, link geometry, timestep) are read at
runtime from ``requirements/atlas01_config.json`` via ``atlas_core.load_config()``.
The generated MJCF ``simulation/mujoco/atlas01.xml`` and the canonical config are
never edited. Evidence carries ``"A simulation is not physical validation."`` and
makes no physical-validation claim.
"""

from __future__ import annotations

import copy
import itertools
import json
import sys
import time
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core
import validate_scenarios

from control import standing
from experiments.runner.controller_bridge import (
    apply_actuator_variation,
    apply_delay,
    apply_environment_variation,
    apply_sensor_readings,
    reset_delay_line,
)
from simulation.actuators.actuator_models import (
    apply_actuator_variation_to_command,
    apply_actuator_variation_to_model,
)
from simulation.sensors.sensor_models import apply_all_sensor_variations

DEFAULT_CONFIG = _REPO_ROOT / "requirements" / "atlas01_config.json"
DEFAULT_SCHEMA = _REPO_ROOT / "requirements" / "scenarios" / "schema.json"
MJCF_REL = Path("simulation") / "mujoco" / "atlas01.xml"
MJCF_PATH = MJCF_REL.as_posix()
DEFAULT_OUTPUT_DIR = _REPO_ROOT / "simulation" / "results" / "mission_004"

NON_CLAIMS = "A simulation is not physical validation."


def _load_json_file(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _trial_id(scenario, seed, combo=None):
    base = scenario.get("scenario_id") or scenario.get("family") or "trial"
    tag = f"-{combo}" if combo is not None else ""
    return f"{base}-s{int(seed)}{tag}"


def _delay_steps_for(requested_delay_ms, dt):
    """Actual simulated delay in timesteps, rounded at runtime from config dt."""
    return round(float(requested_delay_ms) / (float(dt) * 1000.0))


def _extract_delay_ms(scenario, dt):
    """Delay level (ms) declared by a delay_variation scenario; 0 for nominal."""
    blocks = scenario.get("parameter_ranges") or {}
    dv = blocks.get("delay_variation") or {}
    requested = dv.get("requested_ms") or []
    if requested:
        return float(requested[0])
    return 0.0


def _resolve_variation_blocks(scenario):
    """Resolve per-family variation blocks, lifting combined_uncertainty sub-blocks.

    For the ``combined_uncertainty`` family the variation blocks are nested under
    ``parameter_ranges.combined_uncertainty.{actuator,sensor,delay,terrain}``; this
    flattens them so the rest of the runner treats every family uniformly.
    """
    blocks = scenario.get("parameter_ranges") or {}
    combined = blocks.get("combined_uncertainty") or {}
    return {
        "actuator_variation": blocks.get("actuator_variation") or combined.get("actuator"),
        "sensor_variation": blocks.get("sensor_variation") or combined.get("sensor"),
        "terrain_variation": blocks.get("terrain_variation") or combined.get("terrain"),
        "delay_variation": blocks.get("delay_variation") or combined.get("delay"),
    }


def _build_actuator_variation_spec(block):
    """Convert a scenario actuator_variation block to a {joint: {parameter: factor}} spec.

    ``factor`` is ``1 - variation_percent / 100`` (a symmetric reduction). Returns the
    spec plus the kp/kv controller gain scales for any varied kp/kv parameters. When the
    block names no targets, torque_max_nm is varied on every joint so the variation
    reaches the control command.
    """
    if not block:
        return None, 1.0, 1.0
    percent = float(block.get("variation_percent", 0.0))
    factor = 1.0 - percent / 100.0
    cfg = core.load_config()
    joint_names = [joint["name"] for joint in cfg["joints"]]
    spec = {}
    kp_scale = 1.0
    kv_scale = 1.0
    for target in block.get("targets", []):
        joint = target.get("joint")
        parameter = target.get("parameter")
        if joint not in joint_names:
            continue
        spec.setdefault(joint, {})[parameter] = factor
        if parameter == "kp_nm_per_rad":
            kp_scale = factor
        if parameter == "kv_nms_per_rad":
            kv_scale = factor
    if not spec:
        for joint in joint_names:
            spec[joint] = {"torque_max_nm": factor}
    return spec, kp_scale, kv_scale


def _environment_spec_from_block(block, seed):
    """Convert a scenario terrain_variation block to an environment spec.

    Values are drawn deterministically from the declared [min, max] ranges using the
    seed, so each seed exercises a different point in the range. Unknown terrain
    geometry names fall back to the nominal plane.
    """
    if not block:
        return None
    fraction = (int(seed) % 100) / 100.0
    spec = {}
    friction = block.get("friction")
    if isinstance(friction, list) and len(friction) == 2:
        lo, hi = float(friction[0]), float(friction[1])
        value = lo + fraction * (hi - lo)
        spec["friction"] = {
            "friction_slide": value,
            "friction_spin": value,
            "friction_roll": value,
        }
    slope = block.get("slope_deg")
    if isinstance(slope, list) and len(slope) == 2:
        lo, hi = float(slope[0]), float(slope[1])
        spec["slope_deg"] = lo + fraction * (hi - lo)
    geometry = block.get("geometry")
    if isinstance(geometry, str) and geometry:
        terrain_type = geometry if geometry in ("plane", "box", "ramp") else "plane"
        spec["terrain"] = {"type": terrain_type}
    payload = block.get("payload_kg")
    if isinstance(payload, list) and len(payload) == 2:
        lo, hi = float(payload[0]), float(payload[1])
        spec["payload"] = {
            "mass_kg": lo + fraction * (hi - lo),
            "link": "torso_link",
        }
    return spec or None


def _evaluate_acceptance_rules(metrics, rules):
    """Evaluate per-family acceptance rules against one trial's metrics.

    Returns ``(all_passed, details)``. A missing or non-finite measurement fails the
    rule rather than passing silently.
    """
    details = []
    all_passed = True
    for name, rule in (rules or {}).items():
        metric = rule.get("metric")
        operator = rule.get("operator")
        threshold = rule.get("threshold")
        measured = metrics.get(metric)
        ok = False
        if measured is not None and operator in ("<=", ">=", "==") and threshold is not None:
            try:
                value = float(measured)
                thr = float(threshold)
                if operator == "<=":
                    ok = value <= thr
                elif operator == ">=":
                    ok = value >= thr
                else:
                    ok = value == thr
            except (TypeError, ValueError):
                ok = False
        if not ok:
            all_passed = False
        details.append(
            {
                "name": name,
                "metric": metric,
                "operator": operator,
                "threshold": threshold,
                "measured": measured,
                "passed": bool(ok),
            }
        )
    return all_passed, details


def _run_one_trial(
    scenario,
    seed,
    config,
    config_hash,
    scenario_source,
    trial_id,
    collect_log=False,
    delay_ms_override=None,
):
    """Execute one deterministic standing trial and return the per-trial result dict.

    All four variation bridges are wired so the variations actually affect the
    simulation: actuator variation scales the control command, sensor noise/bias/
    dropout/latency/frequency reshapes the readings that reach the log + metrics
    pipeline, control/actuation delay shifts when the command is applied, and
    environment (terrain) variation modifies the in-memory model before the step loop.
    """
    cfg = config
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    duration = float(standing.STANDING_CRITERIA["duration_s"])
    planned_steps = round(duration / dt)
    steps_planned = planned_steps
    nominal = float(core.root_height_offset(cfg))
    model_path = MJCF_PATH
    seed = int(seed)

    blocks = _resolve_variation_blocks(scenario)
    actuator_variation = blocks.get("actuator_variation") or None
    sensor_variation = blocks.get("sensor_variation") or None
    terrain_variation = blocks.get("terrain_variation") or None

    if delay_ms_override is not None:
        delay_ms = float(delay_ms_override)
    else:
        delay_ms = _extract_delay_ms(scenario, dt)
    delay_steps = _delay_steps_for(delay_ms, dt)

    model = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / MJCF_REL))
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)

    # Bridge: environment variation applied to the in-memory model before the step
    # loop (friction, slope, terrain geometry, payload independently configurable).
    environment_spec = _environment_spec_from_block(terrain_variation, seed)
    environment_check = apply_environment_variation(model, environment_spec)

    # Bridge: actuator variation applied to the in-memory model (torque range /
    # damping / armature) and to the control command below.
    actuator_spec, kp_scale, kv_scale = _build_actuator_variation_spec(actuator_variation)
    if actuator_spec:
        apply_actuator_variation_to_model(model, actuator_spec)
    actuator_check = apply_actuator_variation(model, actuator_variation)

    controller = standing.StandingController(cfg, model, kp_scale=kp_scale, kv_scale=kv_scale)
    act_ids = controller.act_ids

    family = scenario.get("family", "nominal")

    # Fresh delay buffer per trial so delay state never leaks between trials.
    reset_delay_line()

    # The step log is always built (needed for metrics); it is returned to the
    # caller only when collect_log=True (used by run_repeated/run_sweep for the
    # nominal CSV evidence).
    log = {column: [] for column in standing.LOG_COLUMNS}

    failure_reasons = []
    state_finite = True
    simulation_ok = True
    steps_completed = 0
    saturation_steps = 0
    velocity_limited_steps = 0
    initial_xy = None
    max_command_excess_nm = None
    max_applied_excess_nm = None
    max_commanded_applied_diff_nm = None
    max_command_utilisation_overall = None
    max_applied_utilisation_overall = None
    max_hinge_speed_excess_overall = None
    wall_start = time.perf_counter()

    try:
        root_body_name = cfg["frames"]["root_link"]
        root_id = int(
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, root_body_name)
        )
        pelvis_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "pelvis"))
        right_foot_id = int(
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "right_foot_link")
        )
        left_foot_id = int(
            mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "left_foot_link")
        )

        if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
            raise FloatingPointError("initial state is non-finite at reset")
        controller.reset(data.qpos)

        for step_index in range(planned_steps):
            # Bridge: raw sensor readings (IMU tilt, foot contact) are read first,
            # then all sensor variations (noise -> bias -> dropout -> latency ->
            # frequency) are composed and fed into the step log + metrics pipeline,
            # so imperfect readings reach the controller/metrics inputs.
            raw_readings = apply_sensor_readings(data, None)
            readings = apply_all_sensor_variations(
                raw_readings, sensor_variation, seed=seed, step_index=step_index, dt=dt
            )

            control = controller.compute(data, dt)
            current_tau = np.asarray(control["tau"], dtype=float).copy()

            # Bridge: actuator variation scales the control command, then the
            # control/actuation delay bridge shifts when it is applied.
            ctrl_command = current_tau
            if actuator_spec:
                ctrl_command = apply_actuator_variation_to_command(
                    current_tau, actuator_spec
                )
            delayed_tau = apply_delay(ctrl_command, delay_steps)
            data.ctrl[act_ids] = delayed_tau

            mujoco.mj_step(model, data)
            steps_completed = step_index + 1
            t = steps_completed * dt

            finite_now = (
                np.all(np.isfinite(data.qpos))
                and np.all(np.isfinite(data.qvel))
                and np.all(np.isfinite(data.qacc))
                and np.all(np.isfinite(data.ctrl))
                and np.all(np.isfinite(data.actuator_force))
                and np.isfinite(data.time)
            )
            if not finite_now:
                state_finite = False
                simulation_ok = False
                failure_reasons.append(
                    f"non-finite simulation state at t={t:.3f} s (step {steps_completed})"
                )
                break

            ctrl = np.asarray(data.ctrl, dtype=float)[act_ids]
            applied = np.asarray(data.actuator_force, dtype=float)[act_ids]
            q_hinge = np.asarray(data.qpos, dtype=float)[controller.qpos_adr]
            qdot_hinge = np.asarray(data.qvel, dtype=float)[controller.dof_adr]

            utilisation_cmd = np.abs(ctrl) / controller.torque_max
            utilisation_applied = np.abs(applied) / controller.torque_max
            step_util = float(max(np.max(utilisation_cmd), np.max(utilisation_applied)))
            step_saturation = bool(control["saturated"].any())
            step_velocity_limited = bool(control["velocity_limited"].any())
            saturation_steps += int(step_saturation)
            velocity_limited_steps += int(step_velocity_limited)

            command_excess = float(
                max(0.0, np.max(np.abs(ctrl) - controller.torque_max))
            )
            applied_excess = float(
                max(0.0, np.max(np.abs(applied) - controller.torque_max))
            )
            command_applied_diff = float(np.max(np.abs(ctrl - applied)))
            max_command_excess_nm = (
                command_excess
                if max_command_excess_nm is None
                else max(max_command_excess_nm, command_excess)
            )
            max_applied_excess_nm = (
                applied_excess
                if max_applied_excess_nm is None
                else max(max_applied_excess_nm, applied_excess)
            )
            max_commanded_applied_diff_nm = (
                command_applied_diff
                if max_commanded_applied_diff_nm is None
                else max(max_commanded_applied_diff_nm, command_applied_diff)
            )
            step_cmd_util = float(np.max(utilisation_cmd))
            step_applied_util = float(np.max(utilisation_applied))
            max_command_utilisation_overall = (
                step_cmd_util
                if max_command_utilisation_overall is None
                else max(max_command_utilisation_overall, step_cmd_util)
            )
            max_applied_utilisation_overall = (
                step_applied_util
                if max_applied_utilisation_overall is None
                else max(max_applied_utilisation_overall, step_applied_util)
            )

            limit_violation = float(
                np.max(
                    np.maximum(
                        np.maximum(
                            controller.limit_lo - q_hinge, q_hinge - controller.limit_hi
                        ),
                        0.0,
                    )
                )
            )
            speed = np.abs(qdot_hinge)
            max_speed = float(np.max(speed))
            speed_excess = float(max(0.0, np.max(speed - controller.velocity_max)))
            max_hinge_speed_excess_overall = (
                speed_excess
                if max_hinge_speed_excess_overall is None
                else max(max_hinge_speed_excess_overall, speed_excess)
            )

            right_contact = bool(readings["right_foot_contact"])
            left_contact = bool(readings["left_foot_contact"])
            non_foot_contact = bool(readings["non_foot_floor_contact"])
            pelvis_pos = np.asarray(data.xpos[pelvis_id], dtype=float)
            right_foot_pos = np.asarray(data.xpos[right_foot_id], dtype=float)
            left_foot_pos = np.asarray(data.xpos[left_foot_id], dtype=float)

            if log is not None:
                log["t_s"].append(float(t))
                log["pelvis_x_m"].append(float(pelvis_pos[0]))
                log["pelvis_y_m"].append(float(pelvis_pos[1]))
                log["pelvis_z_m"].append(float(pelvis_pos[2]))
                log["pelvis_tilt_deg"].append(float(readings["pelvis_tilt_deg"]))
                log["torso_tilt_deg"].append(float(readings["torso_tilt_deg"]))
                log["max_utilisation"].append(step_util)
                log["max_commanded_torque_nm"].append(float(np.max(np.abs(ctrl))))
                log["max_applied_torque_nm"].append(float(np.max(np.abs(applied))))
                log["right_foot_x_m"].append(float(right_foot_pos[0]))
                log["right_foot_y_m"].append(float(right_foot_pos[1]))
                log["left_foot_x_m"].append(float(left_foot_pos[0]))
                log["left_foot_y_m"].append(float(left_foot_pos[1]))
                log["right_foot_contact"].append(right_contact)
                log["left_foot_contact"].append(left_contact)
                log["both_feet_contact"].append(bool(right_contact and left_contact))
                log["non_foot_floor_contact"].append(non_foot_contact)
                log["max_joint_limit_violation_rad"].append(limit_violation)
                log["max_hinge_speed_rad_s"].append(max_speed)
                log["saturation"].append(step_saturation)
                log["velocity_limited"].append(step_velocity_limited)

            if initial_xy is None:
                initial_xy = np.asarray(data.xpos[root_id], dtype=float)[:2].copy()

        if steps_completed < steps_planned and state_finite:
            simulation_ok = False
            failure_reasons.append(
                f"run stopped after {steps_completed} of {steps_planned} steps"
            )
    except Exception as exc:  # noqa: BLE001 - MuJoCo/model failure becomes an explicit failed result
        simulation_ok = False
        state_finite = False
        failure_reasons.append(f"{type(exc).__name__}: {exc}")

    wall_time_s = float(time.perf_counter() - wall_start)

    metrics = standing._compute_metrics(
        log=log or {column: [] for column in standing.LOG_COLUMNS},
        cfg=cfg,
        nominal=nominal,
        dt=dt,
        steps_planned=planned_steps,
        steps_completed=steps_completed,
        state_finite=state_finite,
        failure_reasons=failure_reasons,
        saturation_steps=saturation_steps,
        velocity_limited_steps=velocity_limited_steps,
        initial_xy=initial_xy,
        max_command_excess_nm=max_command_excess_nm,
        max_applied_excess_nm=max_applied_excess_nm,
        max_commanded_applied_diff_nm=max_commanded_applied_diff_nm,
        max_command_utilisation_overall=max_command_utilisation_overall,
        max_applied_utilisation_overall=max_applied_utilisation_overall,
        max_hinge_speed_excess_overall=max_hinge_speed_excess_overall,
    )
    criteria = standing.evaluate_criteria(metrics, cfg)
    criteria_passed = bool(criteria) and all(row["passed"] for row in criteria)
    passed = bool(
        simulation_ok and state_finite and criteria_passed and not failure_reasons
    )
    if not passed and not failure_reasons:
        failure_reasons = [
            f"criterion failed: {row['name']}" for row in criteria if not row["passed"]
        ]
        metrics["failure_reasons"] = list(failure_reasons)

    return {
        "trial_id": trial_id,
        "seed": int(seed),
        "config_hash": config_hash,
        "family": family,
        "simulation_ok": bool(simulation_ok),
        "state_finite": bool(state_finite),
        "passed": bool(passed),
        "failure_reasons": list(failure_reasons),
        "metrics": metrics,
        "criteria": criteria,
        "requested_delay_ms": float(delay_ms),
        "actual_delay_timesteps": int(delay_steps),
        "wall_time_s": wall_time_s,
        "model_path": model_path,
        "actuator_check": actuator_check,
        "actuator_spec": actuator_spec,
        "environment_check": environment_check,
        "controller": {"kp_scale": float(kp_scale), "kv_scale": float(kv_scale)},
        **({"log": log} if collect_log and log is not None else {}),
    }


def run_trial(scenario_path, seed, config_path=None, collect_log=False):
    """Run one trial for a validated scenario.

    Returns a dict with keys: trial_id, seed, config_hash, family, simulation_ok,
    state_finite, passed, failure_reasons, metrics, criteria, requested_delay_ms,
    actual_delay_timesteps, wall_time_s (plus model_path, actuator_check, controller,
    and optionally log when collect_log=True).
    """
    config_path = Path(config_path) if config_path else DEFAULT_CONFIG
    cfg = core.load_config(config_path)
    config_hash = core.config_sha256(config_path)
    scenario_path = Path(scenario_path)
    scenario = _load_json_file(scenario_path)

    checks = validate_scenarios.validate_scenario(
        scenario_path, DEFAULT_SCHEMA, config_path
    )
    failed = [check for check in checks if not check["ok"]]
    if failed:
        family = scenario.get("family", "unknown")
        return {
            "trial_id": _trial_id(scenario, seed),
            "seed": int(seed),
            "config_hash": config_hash,
            "family": family,
            "simulation_ok": False,
            "state_finite": False,
            "passed": False,
            "failure_reasons": [
                f"scenario validation: {check['name']} — {check['detail']}"
                for check in failed
            ],
            "metrics": {"state_finite": False},
            "criteria": [],
            "requested_delay_ms": 0.0,
            "actual_delay_timesteps": 0,
            "wall_time_s": 0.0,
            "model_path": MJCF_PATH,
        }

    return _run_one_trial(
        scenario,
        seed,
        cfg,
        config_hash,
        scenario_path,
        _trial_id(scenario, seed),
        collect_log=collect_log,
    )


def _repeatability(runs, tolerance):
    """Compare scalar metrics across repeated runs within tolerance (Mission 002 convention)."""
    numeric_keys = []
    seen = set()
    for run in runs:
        for key, value in run.get("metrics", {}).items():
            if key in seen:
                continue
            if isinstance(value, (bool, int, float)) and not isinstance(value, complex):
                seen.add(key)
                numeric_keys.append(key)

    differences = []
    max_diff = 0.0
    missing_any = False
    if not runs:
        missing_any = True
    for key in numeric_keys:
        values = []
        present = True
        for run in runs:
            value = run.get("metrics", {}).get(key)
            if not isinstance(value, (bool, int, float)):
                present = False
                break
            values.append(float(value))
        if not present or len(values) != len(runs) or not values:
            missing_any = True
            differences.append(
                {"metric": key, "max_diff": None, "values": values or None}
            )
            continue
        deviation = max(abs(value - values[0]) for value in values)
        if not np.isfinite(deviation) or deviation > tolerance:
            differences.append(
                {
                    "metric": key,
                    "max_diff": float(deviation) if np.isfinite(deviation) else None,
                    "values": values,
                }
            )
        if np.isfinite(deviation):
            max_diff = max(max_diff, float(deviation))
        else:
            missing_any = True

    all_runs_passed = bool(runs) and all(bool(run.get("passed")) for run in runs)
    metrics_identical = bool(runs) and not missing_any and not differences
    passed = bool(all_runs_passed and metrics_identical)
    return {
        "repeats": len(runs),
        "all_runs_passed": all_runs_passed,
        "metrics_identical": metrics_identical,
        "tolerance": float(tolerance),
        "max_metric_diff": float(max_diff) if not missing_any else None,
        "differences": differences,
        "scalar_metrics_compared": len(numeric_keys),
        "passed": passed,
    }


def run_repeated(scenario_path, seeds, config_path=None):
    """Run one trial per seed; aggregate per-family results and write evidence."""
    config_path = Path(config_path) if config_path else DEFAULT_CONFIG
    cfg = core.load_config(config_path)
    config_hash = core.config_sha256(config_path)
    scenario_path = Path(scenario_path)
    scenario = _load_json_file(scenario_path)
    family = scenario.get("family", "unknown")
    seeds = [int(s) for s in seeds]

    wall_start = time.perf_counter()
    runs = []
    nominal_log = None
    for index, seed in enumerate(seeds):
        collect = index == 0
        result = run_trial(scenario_path, seed, config_path, collect_log=collect)
        if collect and result.get("log") is not None:
            nominal_log = result["log"]
        runs.append(
            {
                "seed": result["seed"],
                "trial_id": result["trial_id"],
                "passed": result["passed"],
                "simulation_ok": result["simulation_ok"],
                "state_finite": result["state_finite"],
                "failure_reasons": result["failure_reasons"],
                "metrics": result["metrics"],
                "criteria": result["criteria"],
                "controller": result.get(
                    "controller", {"kp_scale": 1.0, "kv_scale": 1.0}
                ),
                "wall_time_s": result["wall_time_s"],
                "requested_delay_ms": result["requested_delay_ms"],
                "actual_delay_timesteps": result["actual_delay_timesteps"],
            }
        )

    repeatability = _repeatability(
        runs, standing.STANDING_CRITERIA["repeatability_tolerance"]
    )
    repeatability["repeats"] = len(seeds)
    repeatability["passed"] = bool(
        repeatability["passed"] and len(runs) == len(seeds) and len(seeds) > 0
    )
    overall_passed = repeatability["passed"]
    failure_reasons = []
    for run in runs:
        for reason in run.get("failure_reasons", []):
            failure_reasons.append(f"seed {run['seed']} ({run['trial_id']}): {reason}")
    if not repeatability.get("all_runs_passed", False):
        failure_reasons.append("repeatability: not all runs passed")
    if not repeatability.get("metrics_identical", False):
        failure_reasons.append("repeatability: scalar metrics differed across repeats")
    if not runs:
        failure_reasons.append("no simulation runs recorded")

    wall_time_s = float(time.perf_counter() - wall_start)
    dt = float(cfg["simulation_defaults"]["timestep_s"])

    try:
        import matplotlib

        matplotlib_version = matplotlib.__version__
    except Exception:  # noqa: BLE001
        matplotlib_version = "unavailable"
    try:
        import mujoco as _mujoco

        mujoco_version = _mujoco.__version__
    except Exception:  # noqa: BLE001
        mujoco_version = "unavailable"

    aggregate = {
        "family": family,
        "scenario_id": scenario.get("scenario_id"),
        "config_hash": config_hash,
        "model_path": MJCF_PATH,
        "seeds": seeds,
        "runs": runs,
        "nominal_log": nominal_log,
        "repeatability": repeatability,
        "overall_passed": overall_passed,
        "failure_reasons": failure_reasons,
        "timing": {
            "wall_time_s": wall_time_s,
            "per_run_wall_time_s": [run["wall_time_s"] for run in runs],
        },
        "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
        "environment": {
            "python": sys.version.split()[0] if hasattr(sys, "version") else "",
            "mujoco": mujoco_version,
            "numpy": np.__version__,
            "matplotlib": matplotlib_version,
        },
        "simulation": {
            "duration_s": float(standing.STANDING_CRITERIA["duration_s"]),
            "timestep_s": dt,
            "planned_steps": round(
                float(standing.STANDING_CRITERIA["duration_s"]) / dt
            ),
            "evaluation_window_s": list(standing.EVALUATION_WINDOW_S),
            "nominal_pelvis_height_m": float(core.root_height_offset(cfg)),
        },
    }
    from experiments.runner.evidence import write_evidence

    write_evidence(aggregate, family, DEFAULT_OUTPUT_DIR)
    return aggregate


def _param_combinations(param_grid):
    """Yield every combination of a parameter grid as ordered dicts."""
    keys = list(param_grid.keys())
    for values in itertools.product(*(param_grid[k] for k in keys)):
        yield dict(zip(keys, values))


def _apply_param_grid(scenario, combo, cfg):
    """Return a deep copy of ``scenario`` with ``combo`` applied to its parameter ranges.

    Task 5 applies the delay level (control/actuation delay bridge). Other grid keys
    (noise, actuator percent, terrain, payload) are recorded as combination metadata
    for Tasks 6-8 to wire into their respective bridges; they have no effect on the
    Task 5 simulation (nominal pass-through).
    """
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    variant = copy.deepcopy(scenario)
    ranges = variant.setdefault("parameter_ranges", {})
    delay_ms = None
    for key, value in combo.items():
        if key == "delay_ms":
            delay_ms = float(value)
            ranges["delay_variation"] = {
                "requested_ms": [int(value)],
                "timestep_s": dt,
                "documented_actual_timesteps": [_delay_steps_for(float(value), dt)],
                "note": (
                    f"{value} ms control/actuation delay at dt={dt} s -> "
                    f"{_delay_steps_for(float(value), dt)} timestep(s) (requested vs actual "
                    "simulated delay documented per run)"
                ),
            }
        elif key == "noise":
            ranges.setdefault("sensor_variation", {})["noise"] = {
                "distribution": "gaussian",
                "std": float(value),
                "units": "nominal multiplier (Task 7 applies sensor noise)",
            }
        elif key == "actuator_percent":
            ranges.setdefault("actuator_variation", {})["variation_percent"] = float(
                value
            )
        elif key == "terrain":
            ranges.setdefault("terrain_variation", {})["geometry"] = str(value)
        elif key == "payload_kg":
            ranges.setdefault("terrain_variation", {})["payload_kg"] = [
                float(value),
                float(value),
            ]
    if delay_ms is not None and "delay_variation" not in ranges:
        ranges["delay_variation"] = {
            "requested_ms": [int(delay_ms)],
            "timestep_s": dt,
            "documented_actual_timesteps": [_delay_steps_for(delay_ms, dt)],
            "note": f"{delay_ms} ms delay at dt={dt} s",
        }
    variant["_sweep_combo"] = combo
    return variant


def run_sweep(scenario_path, param_grid, config_path=None):
    """Iterate a parameter grid; per-combination pass/fail, evidence written per family."""
    config_path = Path(config_path) if config_path else DEFAULT_CONFIG
    cfg = core.load_config(config_path)
    config_hash = core.config_sha256(config_path)
    scenario_path = Path(scenario_path)
    scenario = _load_json_file(scenario_path)
    family = scenario.get("family", "unknown")

    checks = validate_scenarios.validate_scenario(
        scenario_path, DEFAULT_SCHEMA, config_path
    )
    if any(not check["ok"] for check in checks):
        family = scenario.get("family", "unknown")
        aggregate = {
            "family": family,
            "scenario_id": scenario.get("scenario_id"),
            "config_hash": config_hash,
            "model_path": MJCF_PATH,
            "param_grid": param_grid,
            "combinations": [],
            "overall_passed": False,
            "failure_reasons": [
                f"scenario validation: {check['name']} — {check['detail']}"
                for check in checks
                if not check["ok"]
            ],
            "timing": {"wall_time_s": 0.0},
            "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
        }
        from experiments.runner.evidence import write_evidence

        write_evidence(aggregate, family, DEFAULT_OUTPUT_DIR)
        return aggregate

    seeds = scenario.get("seeds") or [0]
    base_seed = int(seeds[0])

    wall_start = time.perf_counter()
    combination_results = []
    nominal_log = None
    for combo_index, combo in enumerate(_param_combinations(param_grid)):
        collect = combo_index == 0
        variant = _apply_param_grid(scenario, combo, cfg)
        combo_label = ", ".join(f"{k}={v}" for k, v in combo.items())
        result = _run_one_trial(
            variant,
            base_seed,
            cfg,
            config_hash,
            scenario_path,
            _trial_id(scenario, base_seed, combo_label),
            collect_log=collect,
        )
        if collect and result.get("log") is not None:
            nominal_log = result["log"]
        combination_results.append(
            {
                "combination": combo,
                "combo_label": combo_label,
                "trial_id": result["trial_id"],
                "seed": result["seed"],
                "passed": result["passed"],
                "simulation_ok": result["simulation_ok"],
                "state_finite": result["state_finite"],
                "failure_reasons": result["failure_reasons"],
                "metrics": result["metrics"],
                "criteria": result["criteria"],
                "requested_delay_ms": result["requested_delay_ms"],
                "actual_delay_timesteps": result["actual_delay_timesteps"],
                "wall_time_s": result["wall_time_s"],
            }
        )

    overall_passed = bool(combination_results) and all(
        r["passed"] for r in combination_results
    )
    failure_reasons = []
    for result in combination_results:
        if not result["passed"]:
            for reason in result.get("failure_reasons", []):
                failure_reasons.append(f"combo {result['combo_label']}: {reason}")
    wall_time_s = float(time.perf_counter() - wall_start)

    aggregate = {
        "family": family,
        "scenario_id": scenario.get("scenario_id"),
        "config_hash": config_hash,
        "model_path": MJCF_PATH,
        "param_grid": param_grid,
        "combinations": combination_results,
        "nominal_log": nominal_log,
        "overall_passed": overall_passed,
        "failure_reasons": failure_reasons,
        "timing": {
            "wall_time_s": wall_time_s,
            "per_combination_wall_time_s": [
                r["wall_time_s"] for r in combination_results
            ],
        },
        "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
        "environment": {
            "python": sys.version.split()[0] if hasattr(sys, "version") else "",
            "mujoco": mujoco.__version__,
            "numpy": np.__version__,
        },
        "simulation": {
            "duration_s": float(standing.STANDING_CRITERIA["duration_s"]),
            "timestep_s": float(cfg["simulation_defaults"]["timestep_s"]),
            "planned_steps": round(
                float(standing.STANDING_CRITERIA["duration_s"])
                / float(cfg["simulation_defaults"]["timestep_s"])
            ),
            "evaluation_window_s": list(standing.EVALUATION_WINDOW_S),
            "nominal_pelvis_height_m": float(core.root_height_offset(cfg)),
        },
    }
    from experiments.runner.evidence import write_evidence

    write_evidence(aggregate, family, DEFAULT_OUTPUT_DIR)
    return aggregate


def run_family_experiments(
    family,
    scenario_path,
    seeds,
    config_path=None,
    min_trials=100,
    min_seeds=20,
):
    """Run a per-family robustness experiment campaign.

    Runs at least ``min_trials`` trials (default 100) with at least
    ``min_seeds`` distinct seeds (default 20) for one test family. Every trial is
    recorded separately with a unique ``trial_id``, seed, config hash, family,
    pass/fail, failure reasons, requested delay (ms) and actual delay timesteps.
    Per-family acceptance rules are taken from the scenario's ``acceptance_rules``
    field and are applied exactly as declared (thresholds are fixed before
    execution and are not tuned after seeing results).

    If the scenario declares fewer seeds than ``min_seeds``, seeds are repeated
    with different trial offsets so the trial count is still reached; each trial
    keeps a unique ``trial_id``.

    Results are reported per family and per seed — there is no single overall
    success percentage that could hide weak scenarios. Evidence is written via
    :mod:`experiments.runner.evidence` under ``simulation/results/mission_004/``.

    Returns the aggregate dict with per-family pass/fail, per-seed breakdown and
    per-trial detail.
    """
    config_path = Path(config_path) if config_path else DEFAULT_CONFIG
    cfg = core.load_config(config_path)
    config_hash = core.config_sha256(config_path)
    scenario_path = Path(scenario_path)
    scenario = _load_json_file(scenario_path)
    family = scenario.get("family", family)
    seeds = [int(s) for s in seeds]

    checks = validate_scenarios.validate_scenario(
        scenario_path, DEFAULT_SCHEMA, config_path
    )
    failed = [check for check in checks if not check["ok"]]
    if failed:
        acceptance_rules = (scenario.get("acceptance_rules") or {}).get(family, {})
        scenario_config_hash = scenario.get("config_hash")
        config_drift = (
            bool(scenario_config_hash) and scenario_config_hash != config_hash
        )
        dt = float(cfg["simulation_defaults"]["timestep_s"])
        aggregate = {
            "family": family,
            "scenario_id": scenario.get("scenario_id"),
            "config_hash": config_hash,
            "model_path": MJCF_PATH,
            "seeds": seeds,
            "min_trials": min_trials,
            "min_seeds": min_seeds,
            "total_trials": 0,
            "trials": [],
            "per_seed": {},
            "family_passed": False,
            "family_failed": True,
            "failure_reasons": [
                f"scenario validation: {check['name']} — {check['detail']}"
                for check in failed
            ],
            "acceptance_rules": acceptance_rules,
            "config_drift": config_drift,
            "runs": [],
            "repeatability": {
                "repeats": 0,
                "all_runs_passed": False,
                "metrics_identical": False,
                "tolerance": float(
                    standing.STANDING_CRITERIA["repeatability_tolerance"]
                ),
                "max_metric_diff": None,
                "differences": [],
                "scalar_metrics_compared": 0,
                "passed": False,
            },
            "overall_passed": False,
            "timing": {"wall_time_s": 0.0},
            "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
            "environment": {
                "python": sys.version.split()[0] if hasattr(sys, "version") else "",
                "platform": __import__("platform").platform(),
                "mujoco": mujoco.__version__,
                "numpy": np.__version__,
            },
            "simulation": {
                "duration_s": float(standing.STANDING_CRITERIA["duration_s"]),
                "timestep_s": dt,
                "planned_steps": round(
                    float(standing.STANDING_CRITERIA["duration_s"]) / dt
                ),
                "evaluation_window_s": list(standing.EVALUATION_WINDOW_S),
                "nominal_pelvis_height_m": float(core.root_height_offset(cfg)),
            },
        }
        from experiments.runner.evidence import write_evidence

        write_evidence(aggregate, family, DEFAULT_OUTPUT_DIR)
        return aggregate

    seen = set()
    unique_seeds = []
    for seed in seeds:
        if seed not in seen:
            seen.add(seed)
            unique_seeds.append(seed)
    seeds = unique_seeds

    min_trials = max(int(min_trials), 1)
    min_seeds = max(int(min_seeds), 1)

    scenario_id = scenario.get("scenario_id") or family
    acceptance_rules = (scenario.get("acceptance_rules") or {}).get(family, {})
    blocks = _resolve_variation_blocks(scenario)
    delay_variation = blocks.get("delay_variation") or None

    # Config-drift guard: the scenario's config_hash must match the live config.
    config_drift = bool(scenario.get("config_hash")) and scenario.get("config_hash") != config_hash

    # All requested delay levels (for cycling across trials, e.g. F5).
    delay_levels = []
    if delay_variation:
        delay_levels = [float(d) for d in (delay_variation.get("requested_ms") or []) if d is not None]
    if not delay_levels:
        delay_levels = [None]

    dt = float(cfg["simulation_defaults"]["timestep_s"])
    total_trials = max(min_trials, len(seeds))

    wall_start = time.perf_counter()
    trials = []
    failure_reasons = []
    for index in range(total_trials):
        seed = seeds[index % len(seeds)]
        trial_offset = index // len(seeds)
        trial_id = _trial_id(scenario, seed, f"t{trial_offset}")
        delay_ms = delay_levels[index % len(delay_levels)] if delay_levels else None
        result = _run_one_trial(
            scenario,
            seed,
            cfg,
            config_hash,
            scenario_path,
            trial_id,
            delay_ms_override=delay_ms,
        )
        if config_drift:
            result["passed"] = False
            result["simulation_ok"] = False
            result["failure_reasons"] = list(
                result.get("failure_reasons", [])
            ) + [
                f"config drift: scenario config_hash does not match live config {config_hash}"
            ]
        metrics = result.get("metrics", {})
        acceptance_ok, rule_details = _evaluate_acceptance_rules(metrics, acceptance_rules)
        result["acceptance_rules_passed"] = bool(acceptance_ok)
        result["acceptance_rule_details"] = rule_details
        trial_passed = bool(
            result["passed"]
            and result["simulation_ok"]
            and result["state_finite"]
            and acceptance_ok
        )
        result["family_passed"] = trial_passed
        if not trial_passed:
            for reason in result.get("failure_reasons", []):
                failure_reasons.append(f"trial {trial_id} (seed {seed}): {reason}")
        trials.append(result)

    wall_time_s = float(time.perf_counter() - wall_start)

    per_seed = {}
    for trial in trials:
        per_seed.setdefault(trial["seed"], []).append(trial)
    per_seed_summary = {}
    for seed, ts in per_seed.items():
        passed = sum(1 for t in ts if t.get("family_passed"))
        per_seed_summary[str(seed)] = {
            "seed": int(seed),
            "trials": len(ts),
            "passed": int(passed),
            "failed": int(len(ts) - passed),
            "success_rate": float(passed) / float(len(ts)) if ts else 0.0,
        }

    distinct_seeds = len(per_seed)
    family_passed = bool(
        trials
        and all(t.get("family_passed") for t in trials)
        and distinct_seeds >= min_seeds
        and len(trials) >= min_trials
        and not config_drift
    )
    if not family_passed and not failure_reasons:
        if config_drift:
            failure_reasons.append("config drift: scenario config_hash mismatch")
        if distinct_seeds < min_seeds:
            failure_reasons.append(
                f"only {distinct_seeds} distinct seed(s), minimum {min_seeds} required"
            )
        if len(trials) < min_trials:
            failure_reasons.append(
                f"only {len(trials)} trial(s), minimum {min_trials} required"
            )
        if not all(t.get("family_passed") for t in trials):
            failure_reasons.append("not all trials passed")

    runs_payload = []
    for trial in trials:
        metrics = trial.get("metrics", {})
        runs_payload.append(
            {
                "seed": trial["seed"],
                "trial_id": trial["trial_id"],
                "passed": trial.get("family_passed", trial["passed"]),
                "simulation_ok": trial["simulation_ok"],
                "state_finite": trial["state_finite"],
                "failure_reasons": trial.get("failure_reasons", []),
                "metrics": metrics,
                "criteria": trial.get("criteria", []),
                "controller": trial.get("controller", {"kp_scale": 1.0, "kv_scale": 1.0}),
                "wall_time_s": trial["wall_time_s"],
                "requested_delay_ms": trial["requested_delay_ms"],
                "actual_delay_timesteps": trial["actual_delay_timesteps"],
            }
        )

    repeatability = {
        "repeats": distinct_seeds,
        "all_runs_passed": all(t.get("family_passed") for t in trials),
        "metrics_identical": False,
        "tolerance": float(standing.STANDING_CRITERIA["repeatability_tolerance"]),
        "max_metric_diff": None,
        "differences": [],
        "scalar_metrics_compared": 0,
        "passed": bool(family_passed and distinct_seeds > 0),
    }

    try:
        import matplotlib as _matplotlib

        matplotlib_version = _matplotlib.__version__
    except Exception:  # noqa: BLE001
        matplotlib_version = "unavailable"
    try:
        import mujoco as _mujoco

        mujoco_version = _mujoco.__version__
    except Exception:  # noqa: BLE001
        mujoco_version = "unavailable"

    aggregate = {
        "family": family,
        "scenario_id": scenario_id,
        "config_hash": config_hash,
        "model_path": MJCF_PATH,
        "seeds": seeds,
        "distinct_seeds": distinct_seeds,
        "min_trials": min_trials,
        "min_seeds": min_seeds,
        "total_trials": len(trials),
        "trials": trials,
        "per_seed": per_seed_summary,
        "family_passed": bool(family_passed),
        "family_failed": not bool(family_passed),
        "failure_reasons": list(failure_reasons),
        "acceptance_rules": acceptance_rules,
        "config_drift": config_drift,
        "runs": runs_payload,
        "repeatability": repeatability,
        "overall_passed": bool(family_passed),
        "timing": {
            "wall_time_s": wall_time_s,
            "per_trial_wall_time_s": [t["wall_time_s"] for t in trials],
        },
        "criteria_definitions": json.loads(json.dumps(standing.STANDING_CRITERIA)),
        "environment": {
            "python": sys.version.split()[0] if hasattr(sys, "version") else "",
            "platform": __import__("platform").platform(),
            "mujoco": mujoco_version,
            "numpy": np.__version__,
            "matplotlib": matplotlib_version,
        },
        "simulation": {
            "duration_s": float(standing.STANDING_CRITERIA["duration_s"]),
            "timestep_s": dt,
            "planned_steps": round(float(standing.STANDING_CRITERIA["duration_s"]) / dt),
            "evaluation_window_s": list(standing.EVALUATION_WINDOW_S),
            "nominal_pelvis_height_m": float(core.root_height_offset(cfg)),
        },
    }
    from experiments.runner.evidence import write_evidence

    write_evidence(aggregate, family, DEFAULT_OUTPUT_DIR)
    return aggregate


__all__ = [
    "DEFAULT_OUTPUT_DIR",
    "NON_CLAIMS",
    "run_family_experiments",
    "run_repeated",
    "run_sweep",
    "run_trial",
]
