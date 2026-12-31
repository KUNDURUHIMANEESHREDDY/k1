"""Run K1 locomotion scenarios on the pilot world and log metrics (Task 9 / M3).

Runs the standing-hold, basic-walking and obstacle-traversal scenarios defined
in locomotion_scenarios.py on the read-only pilot_world.xml. Logs pelvis
height, tilt, contact, slip and utilisation per step, then evaluates
pre-registered criteria (fixed before any run, never tuned after results).

Follows the control/standing.py result structure: never raises for simulation
or MuJoCo failure; the result carries state_finite=False and explicit
failure_reasons, with every criterion evaluated as failed.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
_ENV_DIR = _REPO_ROOT / "simulation" / "mujoco" / "environments"
for _d in (_REPO_ROOT, _SCRIPTS_DIR, _ENV_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import atlas_core
import locomotion_scenarios as scenarios

EVALUATION_WINDOW_S = scenarios.STANDING_CRITERIA["window_s"]


def _finite_float(value):
    value = float(value)
    return value if np.isfinite(value) else None


def _load_model(scenario):
    if scenario.world_xml is not None:
        return mujoco.MjModel.from_xml_string(scenario.world_xml)
    return mujoco.MjModel.from_xml_path(str(scenarios.PILOT_WORLD))


def _initial_pelvis_xy(data, scene, cfg):
    root_body = scene["body_" + cfg["frames"]["root_link"]]
    return np.asarray(data.xpos[root_body], dtype=float)[:2].copy()


def _compute_metrics(
    log,
    criteria,
    nominal,
    dt,
    steps_planned,
    steps_completed,
    state_finite,
    failure_reasons,
    saturation_steps,
    velocity_limited_steps,
    initial_xy,
    max_command_excess_nm,
    max_applied_excess_nm,
    max_commanded_applied_diff_nm,
    max_command_utilisation_overall,
    max_applied_utilisation_overall,
    max_hinge_speed_excess_overall,
):
    """Compute locomotion metrics from the recorded per-step log."""
    t = np.asarray(log["t_s"], dtype=float)
    pelvis_x = np.asarray(log["pelvis_x_m"], dtype=float)
    pelvis_y = np.asarray(log["pelvis_y_m"], dtype=float)
    pelvis_z = np.asarray(log["pelvis_z_m"], dtype=float)
    pelvis_tilt = np.asarray(log["pelvis_tilt_deg"], dtype=float)
    torso_tilt = np.asarray(log["torso_tilt_deg"], dtype=float)
    forward = np.asarray(log["forward_progression_m"], dtype=float)
    utilisation = np.asarray(log["max_utilisation"], dtype=float)
    hinge_speed = np.asarray(log["max_hinge_speed_rad_s"], dtype=float)
    limit_violation = np.asarray(log["max_joint_limit_violation_rad"], dtype=float)
    both_feet = np.asarray(log["both_feet_contact"], dtype=bool)
    non_foot = np.asarray(log["non_foot_floor_contact"], dtype=bool)
    right_foot_x = np.asarray(log["right_foot_x_m"], dtype=float)
    right_foot_y = np.asarray(log["right_foot_y_m"], dtype=float)
    left_foot_x = np.asarray(log["left_foot_x_m"], dtype=float)
    left_foot_y = np.asarray(log["left_foot_y_m"], dtype=float)

    window_lo, window_hi = criteria.get("window_s", EVALUATION_WINDOW_S)
    window = scenarios._mask_between(t, window_lo, window_hi)
    ref_lo, ref_hi = criteria.get(
        "pelvis_vertical_drift_reference_window_s", (2.0, 3.0)
    )
    reference = scenarios._mask_between(t, ref_lo, ref_hi)
    last_lo = float(criteria.get("duration_s", 10.0)) - float(
        criteria.get("pelvis_vertical_drift_last_window_s", 1.0)
    )
    last = scenarios._mask_between(t, last_lo, float(criteria.get("duration_s", 10.0)))
    duration = float(criteria.get("duration_s", 10.0))
    has_window = bool(window.any())
    has_samples = bool(t.size)

    metrics = {
        "state_finite": bool(state_finite),
        "steps_planned": int(steps_planned),
        "steps_completed": int(steps_completed),
        "duration_s": float(duration),
        "timestep_s": float(dt),
        "nominal_pelvis_height_m": nominal,
        "window_sample_count": int(window.sum()),
        "saturation_steps": int(saturation_steps),
        "velocity_limited_steps": int(velocity_limited_steps),
        "failure_reasons": list(failure_reasons),
    }

    if has_window:
        z_mean = float(np.mean(pelvis_z[window]))
        metrics.update(
            {
                "pelvis_z_mean_m": _finite_float(z_mean),
                "pelvis_z_mean_deviation_m": (
                    _finite_float(abs(z_mean - nominal))
                    if nominal is not None
                    else None
                ),
                "pelvis_z_max_deviation_m": (
                    _finite_float(np.max(np.abs(pelvis_z[window] - nominal)))
                    if nominal is not None
                    else None
                ),
                "pelvis_z_min_m": _finite_float(np.min(pelvis_z[window])),
                "pelvis_max_tilt_deg": _finite_float(np.max(pelvis_tilt[window])),
                "torso_max_tilt_deg": _finite_float(np.max(torso_tilt[window])),
                "both_feet_contact_fraction": _finite_float(np.mean(both_feet[window])),
                "non_foot_floor_contact_steps_window": int(np.sum(non_foot[window])),
                "max_utilisation_window": _finite_float(np.max(utilisation[window])),
                "max_hinge_speed_window_rad_s": _finite_float(
                    np.max(hinge_speed[window])
                ),
                "forward_progression_m": _finite_float(
                    float(forward[-1]) - float(forward[0]) if forward.size else 0.0
                ),
                "max_forward_x_m": _finite_float(np.max(pelvis_x))
                if pelvis_x.size
                else None,
            }
        )
        if reference.any() and last.any():
            drift = abs(
                float(np.mean(pelvis_z[last])) - float(np.mean(pelvis_z[reference]))
            )
            metrics["pelvis_vertical_drift_m"] = _finite_float(drift)
        else:
            metrics["pelvis_vertical_drift_m"] = None
        if initial_xy is not None and has_samples:
            horizontal = np.hypot(
                pelvis_x - float(initial_xy[0]), pelvis_y - float(initial_xy[1])
            )
            metrics["pelvis_horizontal_drift_m"] = _finite_float(np.max(horizontal))
        else:
            metrics["pelvis_horizontal_drift_m"] = None
        reference_index = int(np.flatnonzero(window)[0])
        right_slip = np.hypot(
            right_foot_x[window] - right_foot_x[reference_index],
            right_foot_y[window] - right_foot_y[reference_index],
        )
        left_slip = np.hypot(
            left_foot_x[window] - left_foot_x[reference_index],
            left_foot_y[window] - left_foot_y[reference_index],
        )
        metrics["right_foot_slip_m"] = _finite_float(np.max(right_slip))
        metrics["left_foot_slip_m"] = _finite_float(np.max(left_slip))
    else:
        for key in (
            "pelvis_z_mean_m",
            "pelvis_z_mean_deviation_m",
            "pelvis_z_max_deviation_m",
            "pelvis_z_min_m",
            "pelvis_max_tilt_deg",
            "torso_max_tilt_deg",
            "both_feet_contact_fraction",
            "non_foot_floor_contact_steps_window",
            "max_utilisation_window",
            "max_hinge_speed_window_rad_s",
            "forward_progression_m",
            "max_forward_x_m",
            "pelvis_vertical_drift_m",
            "pelvis_horizontal_drift_m",
            "right_foot_slip_m",
            "left_foot_slip_m",
        ):
            metrics[key] = None

    metrics["max_joint_limit_violation_rad"] = (
        _finite_float(np.max(limit_violation)) if has_samples else None
    )

    metrics.update(
        {
            "max_command_excess_nm": _finite_float(max_command_excess_nm)
            if max_command_excess_nm is not None
            else None,
            "max_applied_excess_nm": _finite_float(max_applied_excess_nm)
            if max_applied_excess_nm is not None
            else None,
            "max_commanded_applied_torque_diff_nm": _finite_float(
                max_commanded_applied_diff_nm
            )
            if max_commanded_applied_diff_nm is not None
            else None,
            "max_command_utilisation_overall": _finite_float(
                max_command_utilisation_overall
            )
            if max_command_utilisation_overall is not None
            else None,
            "max_applied_utilisation_overall": _finite_float(
                max_applied_utilisation_overall
            )
            if max_applied_utilisation_overall is not None
            else None,
            "max_hinge_speed_excess_over_velocity_max_rad_s": (
                _finite_float(max_hinge_speed_excess_overall)
                if max_hinge_speed_excess_overall is not None
                else None
            ),
        }
    )
    return metrics


def evaluate_criteria(metrics, criteria, cfg):
    """Evaluate criteria against measured metrics.

    Returns rows {name, measured, threshold, passed}. Missing or non-finite
    measurements fail rather than pass silently. Only criteria keys present in
    `criteria` are checked.
    """
    nominal = _finite_float(atlas_core.root_height_offset(cfg))
    rows = []

    def add(name, measured, requirement, passed):
        rows.append(
            {
                "name": name,
                "measured": measured,
                "threshold": requirement,
                "passed": bool(passed),
            }
        )

    def measured_value(key):
        value = metrics.get(key)
        if value is None:
            return None
        if isinstance(value, bool):
            return bool(value)
        try:
            number = float(value)
        except (TypeError, ValueError):
            return None
        return number if np.isfinite(number) else None

    def at_most(key, threshold, requirement, tolerance=0.0, condition=True):
        if not condition:
            return
        value = measured_value(key)
        add(
            key,
            value,
            requirement,
            value is not None and value <= threshold + tolerance,
        )

    def at_least(key, threshold, requirement, condition=True):
        if not condition:
            return
        value = measured_value(key)
        add(key, value, requirement, value is not None and value >= threshold)

    def exact(key, threshold, requirement, condition=True):
        if not condition:
            return
        value = measured_value(key)
        add(
            key,
            int(value)
            if isinstance(value, (int, float)) and value is not None
            else None,
            requirement,
            value is not None and int(value) <= int(threshold),
        )

    state_finite = bool(metrics.get("state_finite", False))
    add(
        "finite_simulation_state",
        state_finite,
        "state finite at every step",
        state_finite,
    )

    steps_planned = metrics.get("steps_planned")
    steps_completed = metrics.get("steps_completed")
    add(
        "steps_completed",
        steps_completed if steps_completed is not None else None,
        f"== {steps_planned}",
        steps_completed is not None
        and steps_planned is not None
        and int(steps_completed) == int(steps_planned),
    )

    tol = criteria.get("pelvis_z_mean_tolerance_m")
    if tol is not None:
        mean_z = measured_value("pelvis_z_mean_m")
        add(
            "pelvis_z_mean_m",
            mean_z,
            f"within {nominal:.3f} +/- {float(tol):.3f} m"
            if nominal is not None
            else "nominal unavailable",
            mean_z is not None
            and nominal is not None
            and abs(mean_z - nominal) <= float(tol),
        )
    pzmd = criteria.get("pelvis_z_max_deviation_m")
    at_most(
        "pelvis_z_max_deviation_m",
        pzmd,
        f"<= {float(pzmd):.3f} m" if pzmd is not None else "n/a",
        condition=pzmd is not None,
    )
    pzmin = criteria.get("pelvis_z_min_m")
    at_least(
        "pelvis_z_min_m",
        pzmin,
        f">= {float(pzmin):.3f} m" if pzmin is not None else "n/a",
        condition=pzmin is not None,
    )
    at_most(
        "pelvis_vertical_drift_m",
        criteria.get("pelvis_vertical_drift_m"),
        f"<= {float(criteria.get('pelvis_vertical_drift_m', 0)):.3f} m",
        condition=criteria.get("pelvis_vertical_drift_m") is not None,
    )
    at_most(
        "pelvis_horizontal_drift_m",
        criteria.get("pelvis_horizontal_drift_m"),
        f"<= {float(criteria.get('pelvis_horizontal_drift_m', 0)):.3f} m",
        condition=criteria.get("pelvis_horizontal_drift_m") is not None,
    )
    tilt_limit = criteria.get("max_tilt_deg")
    if tilt_limit is not None:
        at_most("pelvis_max_tilt_deg", tilt_limit, f"<= {float(tilt_limit):.1f} deg")
        at_most("torso_max_tilt_deg", tilt_limit, f"<= {float(tilt_limit):.1f} deg")
    at_most(
        "max_joint_limit_violation_rad",
        criteria.get("joint_limit_violation_rad"),
        f"<= {float(criteria.get('joint_limit_violation_rad', 0)):.3f} rad outside limit_rad",
        condition=criteria.get("joint_limit_violation_rad") is not None,
    )
    at_least(
        "both_feet_contact_fraction",
        criteria.get("both_feet_contact_fraction"),
        f">= {float(criteria.get('both_feet_contact_fraction', 0)):.2f} of window steps",
        condition=criteria.get("both_feet_contact_fraction") is not None,
    )
    non_foot_steps = measured_value("non_foot_floor_contact_steps_window")
    if criteria.get("non_foot_floor_contact_steps") is not None:
        add(
            "non_foot_floor_contact_steps_window",
            int(non_foot_steps) if non_foot_steps is not None else None,
            f"== {int(criteria['non_foot_floor_contact_steps'])}",
            non_foot_steps is not None
            and int(non_foot_steps) <= int(criteria["non_foot_floor_contact_steps"]),
        )
    slip_limit = criteria.get("foot_slip_m")
    if slip_limit is not None:
        at_most(
            "right_foot_slip_m", slip_limit, f"<= {slip_limit:.3f} m from t=2.0 s xy"
        )
        at_most(
            "left_foot_slip_m", slip_limit, f"<= {slip_limit:.3f} m from t=2.0 s xy"
        )
    forward_threshold = criteria.get("forward_progression_m")
    if forward_threshold is not None:
        at_least(
            "forward_progression_m",
            forward_threshold,
            f">= {float(forward_threshold):.2f} m net pelvis x",
        )
    torque_tol = criteria.get("torque_limit_tolerance_nm", 1e-6)
    command_excess = measured_value("max_command_excess_nm")
    add(
        "max_command_excess_nm",
        command_excess,
        f"<= {float(torque_tol):.0e} N m beyond torque_max_nm",
        command_excess is not None and command_excess <= float(torque_tol),
    )
    applied_excess = measured_value("max_applied_excess_nm")
    add(
        "max_applied_excess_nm",
        applied_excess,
        f"<= {float(torque_tol):.0e} N m beyond torque_max_nm",
        applied_excess is not None and applied_excess <= float(torque_tol),
    )
    at_most(
        "max_utilisation_window",
        criteria.get("max_utilisation"),
        f"<= {float(criteria.get('max_utilisation', 0)):.2f} of torque_max_nm",
        condition=criteria.get("max_utilisation") is not None,
    )
    speed_limit = criteria.get("max_hinge_speed_rad_s")
    if speed_limit is not None:
        at_most(
            "max_hinge_speed_window_rad_s",
            speed_limit,
            f"<= {float(speed_limit):.2f} rad/s over window",
        )
    speed_excess = measured_value("max_hinge_speed_excess_over_velocity_max_rad_s")
    speed_tol = criteria.get("hinge_speed_limit_tolerance_rad_s", 1e-9)
    add(
        "max_hinge_speed_excess_over_velocity_max_rad_s",
        speed_excess,
        f"<= {float(speed_tol):.0e} rad/s beyond velocity_max_rad_s",
        speed_excess is not None and speed_excess <= float(speed_tol),
    )
    return rows


def _repeatability(runs, tolerance):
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


def run_scenario(scenario=None, cfg=None, kp_scale=1.0, kv_scale=1.0, collect_log=True):
    """Run one locomotion scenario and return metrics, criteria and optional log."""
    started = time.perf_counter()
    cfg = cfg if cfg is not None else atlas_core.load_config()
    if scenario is None:
        scenario = scenarios.standing_scenario(cfg=cfg)
    criteria = scenario.criteria
    duration = float(criteria["duration_s"])
    dt_sim = float(cfg["simulation_defaults"]["timestep_s"])
    planned_steps = round(duration / dt_sim)
    nominal = _finite_float(atlas_core.root_height_offset(cfg))

    log = {column: [] for column in scenarios.LOG_COLUMNS}
    failure_reasons = []
    state_finite = True
    simulation_ok = True
    steps_completed = 0
    steps_planned = planned_steps
    saturation_steps = 0
    velocity_limited_steps = 0
    initial_xy = None
    max_command_excess_nm = None
    max_applied_excess_nm = None
    max_commanded_applied_diff_nm = None
    max_command_utilisation_overall = None
    max_applied_utilisation_overall = None
    max_hinge_speed_excess_overall = None

    try:
        model = _load_model(scenario)
        dt = float(model.opt.timestep)
        steps_planned = round(duration / dt)
        data = mujoco.MjData(model)
        mujoco.mj_resetData(model, data)
        mujoco.mj_forward(model, data)

        controller = scenarios.LocomotionController(
            cfg, model, kp_scale=kp_scale, kv_scale=kv_scale
        )
        scene = scenarios._resolve_scene(model)
        pelvis_body = scene["body_pelvis"]
        torso_body = scene["body_torso_link"]
        foot_right_body = scene["body_right_foot_link"]
        foot_left_body = scene["body_left_foot_link"]

        if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
            raise FloatingPointError("initial state is non-finite at reset")
        controller.reset(data.qpos)
        # Initialise the rate-limited target to the scenario's t=0 target so the
        # first control step does not jump from the zero pose (which would drive
        # the velocity term to velocity_max and saturate torque). Mission 002
        # standing avoids this because its target starts at the zero pose.
        initial_target = np.clip(
            scenario.target_fn(0.0, controller, data),
            controller.limit_lo,
            controller.limit_hi,
        )
        controller.q_cmd = initial_target
        initial_xy = _initial_pelvis_xy(data, scene, cfg)

        for step_index in range(steps_planned):
            target_rad = scenario.target_fn(float(step_index * dt), controller, data)
            control = controller.compute(data, dt, target_rad)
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

            ctrl = np.asarray(data.ctrl, dtype=float)[controller.act_ids]
            applied = np.asarray(data.actuator_force, dtype=float)[controller.act_ids]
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

            right_contact, left_contact, non_foot_contact = scenarios._contact_flags(
                data, scene
            )
            pelvis_pos = np.asarray(data.xpos[pelvis_body], dtype=float)
            right_foot_pos = np.asarray(data.xpos[foot_right_body], dtype=float)
            left_foot_pos = np.asarray(data.xpos[foot_left_body], dtype=float)
            forward_now = float(pelvis_pos[0]) - float(initial_xy[0])

            log["t_s"].append(float(t))
            log["pelvis_x_m"].append(float(pelvis_pos[0]))
            log["pelvis_y_m"].append(float(pelvis_pos[1]))
            log["pelvis_z_m"].append(float(pelvis_pos[2]))
            log["pelvis_tilt_deg"].append(scenarios._tilt_deg(data, pelvis_body))
            log["torso_tilt_deg"].append(scenarios._tilt_deg(data, torso_body))
            log["forward_progression_m"].append(forward_now)
            log["max_utilisation"].append(step_util)
            log["max_commanded_torque_nm"].append(float(np.max(np.abs(ctrl))))
            log["max_applied_torque_nm"].append(float(np.max(np.abs(applied))))
            log["right_foot_x_m"].append(float(right_foot_pos[0]))
            log["right_foot_y_m"].append(float(right_foot_pos[1]))
            log["left_foot_x_m"].append(float(left_foot_pos[0]))
            log["left_foot_y_m"].append(float(left_foot_pos[1]))
            log["right_foot_contact"].append(bool(right_contact))
            log["left_foot_contact"].append(bool(left_contact))
            log["both_feet_contact"].append(bool(right_contact and left_contact))
            log["non_foot_floor_contact"].append(bool(non_foot_contact))
            log["max_joint_limit_violation_rad"].append(limit_violation)
            log["max_hinge_speed_rad_s"].append(max_speed)
            log["saturation"].append(step_saturation)
            log["velocity_limited"].append(step_velocity_limited)

        if steps_completed < steps_planned and state_finite:
            simulation_ok = False
            failure_reasons.append(
                f"run stopped after {steps_completed} of {steps_planned} steps"
            )
    except Exception as exc:  # noqa: BLE001
        simulation_ok = False
        state_finite = False
        failure_reasons.append(f"{type(exc).__name__}: {exc}")

    metrics = _compute_metrics(
        log=log,
        criteria=criteria,
        nominal=nominal,
        dt=dt,
        steps_planned=steps_planned,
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

    criteria_rows = evaluate_criteria(metrics, criteria, cfg)
    criteria_passed = bool(criteria_rows) and all(
        row["passed"] for row in criteria_rows
    )
    passed = bool(
        simulation_ok and state_finite and criteria_passed and not failure_reasons
    )
    if not passed and not failure_reasons:
        failure_reasons = [
            f"criterion failed: {row['name']}"
            for row in criteria_rows
            if not row["passed"]
        ]
        metrics["failure_reasons"] = list(failure_reasons)

    return {
        "simulation_ok": bool(simulation_ok and state_finite),
        "state_finite": bool(state_finite),
        "passed": passed,
        "failure_reasons": list(failure_reasons),
        "metrics": metrics,
        "criteria": criteria_rows,
        "controller": {"kp_scale": float(kp_scale), "kv_scale": float(kv_scale)},
        "scenario": {
            "name": scenario.name,
            "kind": scenario.kind,
            "duration_s": scenario.duration_s,
        },
        "log": log if collect_log else None,
        "wall_time_s": float(time.perf_counter() - started),
    }


def run_repeated(scenario=None, cfg=None, repeats=2):
    """Run fresh scenarios and check per-run pass plus metric repeatability."""
    cfg = cfg if cfg is not None else atlas_core.load_config()
    repeats = int(repeats)
    started = time.perf_counter()
    runs = []
    nominal_log = None
    for index in range(repeats):
        result = run_scenario(scenario=scenario, cfg=cfg, collect_log=(index == 0))
        if index == 0:
            nominal_log = result.get("log")
        runs.append(
            {
                "run": index + 1,
                "passed": result["passed"],
                "simulation_ok": result["simulation_ok"],
                "state_finite": result["state_finite"],
                "failure_reasons": result["failure_reasons"],
                "metrics": result["metrics"],
                "criteria": result["criteria"],
                "controller": result["controller"],
                "wall_time_s": result["wall_time_s"],
            }
        )
    tolerance = float(scenario.criteria["repeatability_tolerance"])
    repeatability = _repeatability(runs, tolerance)
    repeatability["repeats"] = repeats
    repeatability["passed"] = bool(
        repeatability["passed"] and len(runs) == repeats and repeats > 0
    )
    return {
        "repeats": repeats,
        "runs": runs,
        "nominal_log": nominal_log,
        "repeatability": repeatability,
        "passed": bool(repeatability["passed"]),
        "wall_time_s": float(time.perf_counter() - started),
    }


__all__ = [
    "EVALUATION_WINDOW_S",
    "evaluate_criteria",
    "run_repeated",
    "run_scenario",
]
