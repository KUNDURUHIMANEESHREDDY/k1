"""Repeatable navigation + obstacle-avoidance experiment definitions for M6.

Runs the pilot obstacle-traversal scenario (Task 9) on an in-memory variant of
pilot_world.xml carrying a small curb obstacle (read-only source files
untouched) and computes M6 metrics: task completion, fall events, collisions
(including robot-obstacle contacts), path deviation, joint tracking error,
contact stability and simulation time. Cross-run repeatability (backend
variance) is reported per metric, measured -- never declared equivalent.

All criteria are pre-registered: thresholds fixed before any run, never tuned
after seeing results. Obstacle thresholds are single-sourced from Task 9
(locmomotion_scenarios.OBSTACLE_CRITERIA); M6 fall/path/tracking/obstacle
thresholds are declared here before any run.

Follows the control/standing.py and run_locomotion.py result structure: never
raises for simulation or MuJoCo failure; the result carries state_finite=False
and explicit failure_reasons. Each trial reports build success, visual success
and physical task success separately.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
_ENV_DIR = _REPO_ROOT / "simulation" / "mujoco" / "environments"
_CONTROL_DIR = _REPO_ROOT / "control"
_EVAL_DIR = _REPO_ROOT / "evaluation"
for _d in (_REPO_ROOT, _EVAL_DIR, _SCRIPTS_DIR, _ENV_DIR, _CONTROL_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import atlas_core
import locomotion_scenarios as scenarios
from stability import stability_metrics

from control import standing

EXPERIMENT_NAME = "obstacle_avoidance"
__version__ = "1.0"

# Pre-registered M6 obstacle-avoidance criteria. Fixed before any run; never
# tuned after seeing results. Obstacle thresholds are single-sourced from Task 9
# so they are not duplicated; M6 fall/path/tracking/obstacle thresholds are
# declared here.
OBSTACLE_AVOIDANCE_CRITERIA = {
    **scenarios.OBSTACLE_CRITERIA,
    # M6 evaluation thresholds (pre-registered, fixed before any run).
    "fall_height_m": 0.50,
    "fall_tilt_deg": 45.0,
    "max_fall_events": 0,
    "max_path_deviation_m": 0.40,
    "max_joint_tracking_error_rad": 0.05,
    "joint_tracking_error_rms_rad": 0.02,
    "max_obstacle_contacts": 0,
}

LOG_COLUMNS = scenarios.LOG_COLUMNS + ("joint_q_cmd", "joint_q", "obstacle_contacts")


# -------------------------------------------------------------- small helpers


def _finite_float(value):
    value = float(value)
    return value if np.isfinite(value) else None


def _load_model(scenario):
    if scenario.world_xml is not None:
        return mujoco.MjModel.from_xml_string(scenario.world_xml)
    return mujoco.MjModel.from_xml_path(str(scenarios.PILOT_WORLD))


def _visual_success(model) -> tuple[bool, str]:
    """Visual success: every robot body carries at least one visual geom.

    DD-06 is primitive-only geometry (no meshes/textures), so a missing visual
    geom is the only visual failure mode in this headless evaluation.
    """
    missing = []
    for body_id in range(model.nbody):
        start = int(model.body_geomadr[body_id])
        count = int(model.body_geomnum[body_id])
        visual = False
        for offset in range(start, start + count):
            if (
                int(model.geom_contype[offset]) == 0
                and int(model.geom_conaffinity[offset]) == 0
            ):
                visual = True
                break
        if count and not visual and body_id != 0:
            missing.append(
                mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, body_id)
                or f"body_{body_id}"
            )
    if missing:
        return False, f"bodies without visual geom: {', '.join(missing)}"
    return True, ""


# ---------------------------------------------------------------------- trial


def run_obstacle_avoidance_trial(
    scenario=None, cfg=None, trial_index=1, collect_log=True
):
    """Run one obstacle-avoidance trial and return build/visual/physical results."""
    started = time.perf_counter()
    cfg = cfg if cfg is not None else atlas_core.load_config()
    if scenario is None:
        scenario = scenarios.obstacle_scenario(cfg=cfg)
    # Evaluate against the pre-registered M6 criteria (a superset of the Task 9
    # obstacle criteria, so every Task 9 threshold is still honoured).
    criteria = OBSTACLE_AVOIDANCE_CRITERIA
    duration = float(criteria["duration_s"])
    planned_steps = round(duration / float(cfg["simulation_defaults"]["timestep_s"]))
    nominal = _finite_float(atlas_core.root_height_offset(cfg))

    log = {column: [] for column in LOG_COLUMNS}
    failure_reasons = []
    state_finite = True
    simulation_ok = True
    steps_completed = 0
    steps_planned = planned_steps
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    initial_xy = None
    visual_ok = False
    controller = None
    obstacle_geom_id = -1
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

        controller = scenarios.LocomotionController(cfg, model)
        scene = standing._resolve_scene(model)
        pelvis_body = scene["body_pelvis"]
        torso_body = scene["body_torso_link"]
        foot_right_body = scene["body_right_foot_link"]
        foot_left_body = scene["body_left_foot_link"]

        obstacle_geom_id = mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_GEOM, scenarios.OBSTACLE["name"]
        )

        if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
            raise FloatingPointError("initial state is non-finite at reset")
        controller.reset(data.qpos)
        initial_target = np.clip(
            scenario.target_fn(0.0, controller, data),
            controller.limit_lo,
            controller.limit_hi,
        )
        controller.q_cmd = initial_target
        initial_xy = np.asarray(data.xpos[pelvis_body], dtype=float)[:2].copy()

        visual_ok, visual_reason = _visual_success(model)
        if not visual_ok:
            simulation_ok = False
            failure_reasons.append(visual_reason)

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

            step_util = float(
                max(
                    np.max(np.abs(ctrl) / controller.torque_max),
                    np.max(np.abs(applied) / controller.torque_max),
                )
            )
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
            step_cmd_util = float(np.max(np.abs(ctrl) / controller.torque_max))
            step_applied_util = float(np.max(np.abs(applied) / controller.torque_max))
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
            speed_excess = float(
                max(0.0, np.max(np.abs(qdot_hinge) - controller.velocity_max))
            )
            max_hinge_speed_excess_overall = (
                speed_excess
                if max_hinge_speed_excess_overall is None
                else max(max_hinge_speed_excess_overall, speed_excess)
            )
            step_saturation = bool(control["saturated"].any())
            step_velocity_limited = bool(control["velocity_limited"].any())

            right_contact, left_contact, non_foot_contact = standing._contact_flags(
                data, scene
            )
            obstacle_contact_count = 0
            if obstacle_geom_id >= 0:
                for index in range(int(data.ncon)):
                    contact = data.contact[index]
                    if (
                        int(contact.geom1) == obstacle_geom_id
                        or int(contact.geom2) == obstacle_geom_id
                    ):
                        obstacle_contact_count += 1
            pelvis_pos = np.asarray(data.xpos[pelvis_body], dtype=float)
            right_foot_pos = np.asarray(data.xpos[foot_right_body], dtype=float)
            left_foot_pos = np.asarray(data.xpos[foot_left_body], dtype=float)
            forward_now = float(pelvis_pos[0]) - float(initial_xy[0])

            log["t_s"].append(float(t))
            log["pelvis_x_m"].append(float(pelvis_pos[0]))
            log["pelvis_y_m"].append(float(pelvis_pos[1]))
            log["pelvis_z_m"].append(float(pelvis_pos[2]))
            log["pelvis_tilt_deg"].append(standing._tilt_deg(data, pelvis_body))
            log["torso_tilt_deg"].append(standing._tilt_deg(data, torso_body))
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
            log["max_joint_limit_violation_rad"].append(
                float(
                    np.max(
                        np.maximum(
                            np.maximum(
                                controller.limit_lo - q_hinge,
                                q_hinge - controller.limit_hi,
                            ),
                            0.0,
                        )
                    )
                )
            )
            log["max_hinge_speed_rad_s"].append(float(np.max(np.abs(qdot_hinge))))
            log["saturation"].append(step_saturation)
            log["velocity_limited"].append(step_velocity_limited)
            log["obstacle_contacts"].append(int(obstacle_contact_count))
            log["joint_q_cmd"].append(
                np.asarray(controller.q_cmd, dtype=float).tolist()
            )
            log["joint_q"].append(np.asarray(q_hinge, dtype=float).tolist())

        if steps_completed < steps_planned and state_finite:
            simulation_ok = False
            failure_reasons.append(
                f"run stopped after {steps_completed} of {steps_planned} steps"
            )
    except Exception as exc:  # noqa: BLE001
        simulation_ok = False
        state_finite = False
        failure_reasons.append(f"{type(exc).__name__}: {exc}")

    metrics = _compute_obstacle_avoidance_metrics(
        log=log,
        criteria=criteria,
        nominal=nominal,
        dt=dt,
        steps_planned=steps_planned,
        steps_completed=steps_completed,
        state_finite=state_finite,
        failure_reasons=list(failure_reasons),
        initial_xy=initial_xy,
        joint_q_cmd=log["joint_q_cmd"],
        joint_q=log["joint_q"],
        joint_names=controller.joint_names if controller is not None else [],
        obstacle_geom_id=obstacle_geom_id,
        visual_ok=visual_ok,
        max_command_excess_nm=max_command_excess_nm,
        max_applied_excess_nm=max_applied_excess_nm,
        max_commanded_applied_diff_nm=max_commanded_applied_diff_nm,
        max_command_utilisation_overall=max_command_utilisation_overall,
        max_applied_utilisation_overall=max_applied_utilisation_overall,
        max_hinge_speed_excess_overall=max_hinge_speed_excess_overall,
    )

    criteria_rows = _evaluate_obstacle_avoidance_criteria(metrics, criteria, cfg)
    criteria_passed = bool(criteria_rows) and all(
        row["passed"] for row in criteria_rows
    )
    build_ok = bool(simulation_ok and state_finite)
    visual_ok_flag = bool(metrics.get("visual_success", False))
    physical_task_success = bool(
        build_ok and visual_ok_flag and criteria_passed and not failure_reasons
    )
    passed = bool(build_ok and visual_ok_flag and physical_task_success)
    if not passed and not failure_reasons:
        failure_reasons = [
            f"criterion failed: {row['name']}"
            for row in criteria_rows
            if not row["passed"]
        ]
        metrics["failure_reasons"] = list(failure_reasons)

    return {
        "trial": int(trial_index),
        "passed": passed,
        "build_success": build_ok,
        "visual_success": visual_ok_flag,
        "physical_task_success": physical_task_success,
        "simulation_ok": bool(simulation_ok),
        "state_finite": bool(state_finite),
        "failure_reasons": list(failure_reasons),
        "metrics": metrics,
        "criteria": criteria_rows,
        "scenario": {
            "name": scenario.name,
            "kind": scenario.kind,
            "duration_s": float(scenario.duration_s),
            "obstacle": scenarios.OBSTACLE,
        },
        "wall_time_s": float(time.perf_counter() - started),
    }


# ---------------------------------------------------------------- metrics


def _compute_obstacle_avoidance_metrics(
    log,
    criteria,
    nominal,
    dt,
    steps_planned,
    steps_completed,
    state_finite,
    failure_reasons,
    initial_xy,
    joint_q_cmd,
    joint_q,
    joint_names,
    obstacle_geom_id,
    visual_ok,
    max_command_excess_nm=None,
    max_applied_excess_nm=None,
    max_commanded_applied_diff_nm=None,
    max_command_utilisation_overall=None,
    max_applied_utilisation_overall=None,
    max_hinge_speed_excess_overall=None,
):
    """Compute M6 obstacle-avoidance metrics from the recorded per-step log."""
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
    obstacle_contacts = np.asarray(log["obstacle_contacts"], dtype=float)

    window_lo, window_hi = criteria.get(
        "window_s", scenarios.OBSTACLE_CRITERIA["window_s"]
    )
    window = scenarios._mask_between(t, window_lo, window_hi)
    has_window = bool(window.any())
    has_samples = bool(t.size)

    metrics = {
        "state_finite": bool(state_finite),
        "steps_planned": int(steps_planned),
        "steps_completed": int(steps_completed),
        "duration_s": float(criteria.get("duration_s", 10.0)),
        "timestep_s": float(dt),
        "nominal_pelvis_height_m": nominal,
        "window_sample_count": int(window.sum()),
        "visual_success": bool(visual_ok),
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
            }
        )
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
            "right_foot_slip_m",
            "left_foot_slip_m",
        ):
            metrics[key] = None

    # Fall events (M6 metric).
    fall_criteria = {
        "fall_height_m": criteria.get("fall_height_m", stability_metrics.FALL_HEIGHT_M),
        "fall_tilt_deg": criteria.get("fall_tilt_deg", stability_metrics.FALL_TILT_DEG),
    }
    events = stability_metrics.fall_events(
        pelvis_z, pelvis_tilt, t_s=t, criteria=fall_criteria
    )
    metrics["fall_events"] = events
    metrics["fall_event_count"] = len(events)

    # Contact stability (M6 metric).
    metrics.update(
        stability_metrics.contact_stability(
            both_feet,
            non_foot,
            window_mask=window,
            criteria=criteria,
        )
    )

    # Path deviation (M6 metric).
    origin_xy = initial_xy if initial_xy is not None else (0.0, 0.0)
    metrics.update(
        stability_metrics.path_deviation(
            pelvis_x, pelvis_y, origin_xy, criteria=criteria
        )
    )

    # Joint tracking error (M6 metric), from logged q_cmd vs q. Computed over
    # the evaluation window (same window as the other steady-state metrics) so
    # the single step-0 initialization transient does not dominate the metric.
    tracking_limit = float(
        criteria.get(
            "max_joint_tracking_error_rad",
            stability_metrics.MAX_JOINT_TRACKING_ERROR_RAD,
        )
    )
    if joint_q_cmd and joint_q:
        q_cmd_arr = np.asarray(joint_q_cmd, dtype=float)
        q_arr = np.asarray(joint_q, dtype=float)
        if has_window and q_cmd_arr.shape[0] == t.size:
            q_cmd_arr = q_cmd_arr[window]
            q_arr = q_arr[window]
        metrics.update(
            stability_metrics.joint_tracking_error(
                q_cmd_arr,
                q_arr,
                joint_names=list(joint_names),
                criteria=criteria,
            )
        )
    else:
        metrics.update(
            {
                "per_joint_max_tracking_error_rad": {},
                "max_joint_tracking_error_rad": None,
                "joint_tracking_error_rms_rad": None,
                "max_joint_tracking_error_rad_limit": tracking_limit,
                "tracking_within_limit": None,
            }
        )

    # Collisions (M6 metric): non-foot floor contacts + obstacle contacts.
    obstacle_contact_steps = int(np.sum(obstacle_contacts > 0))
    obstacle_contact_points = int(np.sum(obstacle_contacts))
    metrics.update(stability_metrics.collision_count(non_foot, criteria=criteria))
    metrics["obstacle_contact_steps"] = obstacle_contact_steps
    metrics["obstacle_contact_points"] = obstacle_contact_points
    metrics["obstacle_geom_id"] = int(obstacle_geom_id)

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

    metrics["max_joint_limit_violation_rad"] = (
        _finite_float(np.max(limit_violation)) if has_samples else None
    )
    return metrics


# ------------------------------------------------------------ criteria eval


def _evaluate_obstacle_avoidance_criteria(metrics, criteria, cfg):
    """Evaluate pre-registered obstacle-avoidance criteria against measured metrics.

    Returns rows {name, measured, threshold, passed}. Missing or non-finite
    measurements fail rather than pass silently.
    """
    nominal = _finite_float(atlas_core.root_height_offset(cfg))
    rows = []

    def add(name, measured, threshold, passed):
        rows.append(
            {
                "name": name,
                "measured": measured,
                "threshold": threshold,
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

    def at_most(key, threshold, requirement, condition=True):
        if not condition:
            return
        value = measured_value(key)
        add(key, value, requirement, value is not None and value <= threshold)

    def at_least(key, threshold, requirement, condition=True):
        if not condition:
            return
        value = measured_value(key)
        add(key, value, requirement, value is not None and value >= threshold)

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

    pzmax_thr = criteria.get("pelvis_z_max_deviation_m")
    at_most(
        "pelvis_z_max_deviation_m",
        pzmax_thr,
        f"<= {float(pzmax_thr):.3f} m" if pzmax_thr is not None else "n/a",
        condition=pzmax_thr is not None,
    )

    pzmin_thr = criteria.get("pelvis_z_min_m")
    pzmin = measured_value("pelvis_z_min_m")
    add(
        "pelvis_z_min_m",
        pzmin,
        f">= {float(pzmin_thr):.3f} m" if pzmin_thr is not None else "n/a",
        pzmin is not None and pzmin_thr is not None and pzmin >= float(pzmin_thr),
    )

    tilt_limit = criteria.get("max_tilt_deg")
    if tilt_limit is not None:
        at_most("pelvis_max_tilt_deg", tilt_limit, f"<= {float(tilt_limit):.1f} deg")
        at_most("torso_max_tilt_deg", tilt_limit, f"<= {float(tilt_limit):.1f} deg")

    jlv_thr = criteria.get("joint_limit_violation_rad")
    at_most(
        "max_joint_limit_violation_rad",
        jlv_thr,
        f"<= {float(jlv_thr):.3f} rad" if jlv_thr is not None else "n/a",
        condition=jlv_thr is not None,
    )

    bfc_thr = criteria.get("both_feet_contact_fraction")
    at_least(
        "both_feet_contact_fraction",
        bfc_thr,
        f">= {float(bfc_thr):.2f} of window steps" if bfc_thr is not None else "n/a",
        condition=bfc_thr is not None,
    )

    nf_steps = measured_value("non_foot_floor_contact_steps_window")
    add(
        "non_foot_floor_contact_steps_window",
        int(nf_steps) if nf_steps is not None else None,
        f"<= {int(criteria['non_foot_floor_contact_steps'])}",
        nf_steps is not None
        and int(nf_steps) <= int(criteria["non_foot_floor_contact_steps"]),
    )

    slip_limit = criteria.get("foot_slip_m")
    if slip_limit is not None:
        at_most("right_foot_slip_m", slip_limit, f"<= {slip_limit:.3f} m")
        at_most("left_foot_slip_m", slip_limit, f"<= {slip_limit:.3f} m")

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

    util_thr = criteria.get("max_utilisation")
    at_most(
        "max_utilisation_window",
        util_thr,
        f"<= {float(util_thr):.2f} of torque_max_nm" if util_thr is not None else "n/a",
        condition=util_thr is not None,
    )

    speed_limit = criteria.get("max_hinge_speed_rad_s")
    if speed_limit is not None:
        at_most(
            "max_hinge_speed_window_rad_s",
            speed_limit,
            f"<= {float(speed_limit):.2f} rad/s over window",
        )

    # --- M6 criteria ---
    add(
        "fall_event_count",
        metrics.get("fall_event_count"),
        f"<= {int(criteria.get('max_fall_events', 0))}",
        metrics.get("fall_event_count") is not None
        and int(metrics["fall_event_count"]) <= int(criteria.get("max_fall_events", 0)),
    )

    path_dev_thr = criteria.get("max_path_deviation_m")
    at_most(
        "max_lateral_deviation_m",
        path_dev_thr,
        f"<= {float(path_dev_thr):.3f} m lateral"
        if path_dev_thr is not None
        else "n/a",
        condition=path_dev_thr is not None,
    )

    track_thr = criteria.get("max_joint_tracking_error_rad")
    track_val = measured_value("max_joint_tracking_error_rad")
    add(
        "max_joint_tracking_error_rad",
        track_val,
        f"<= {float(track_thr):.3f} rad" if track_thr is not None else "n/a",
        track_val is not None
        and track_thr is not None
        and track_val <= float(track_thr),
    )

    obstacle_max = int(criteria.get("max_obstacle_contacts", 0))
    add(
        "obstacle_contact_steps",
        metrics.get("obstacle_contact_steps"),
        f"<= {obstacle_max}",
        metrics.get("obstacle_contact_steps") is not None
        and int(metrics["obstacle_contact_steps"]) <= obstacle_max,
    )

    contact_stable = bool(metrics.get("contact_stable", False))
    add(
        "contact_stable",
        contact_stable,
        "both-feet fraction >= threshold and no non-foot contacts",
        contact_stable,
    )
    return rows


# ------------------------------------------------------------ repeated runs


def run_obstacle_avoidance_experiments(cfg=None, repeats=None):
    """Run obstacle-avoidance trials repeatedly and return the aggregated result."""
    cfg = cfg if cfg is not None else atlas_core.load_config()
    repeats = int(
        scenarios.OBSTACLE_CRITERIA["repeats"] if repeats is None else repeats
    )
    started = time.perf_counter()
    tolerance = float(
        OBSTACLE_AVOIDANCE_CRITERIA.get(
            "repeatability_tolerance", stability_metrics.REPEATABILITY_TOLERANCE
        )
    )
    trials = []
    for index in range(repeats):
        trials.append(run_obstacle_avoidance_trial(cfg=cfg, trial_index=index + 1))

    repeatability = stability_metrics.repeatability(trials, tolerance=tolerance)
    build_success = all(t["build_success"] for t in trials)
    visual_success = all(t["visual_success"] for t in trials)
    physical_task_success = all(t["physical_task_success"] for t in trials)
    passed = bool(build_success and visual_success and physical_task_success)

    metrics_summary = _aggregate_metrics(trials)
    failure_reasons = []
    for trial in trials:
        for reason in trial.get("failure_reasons", []):
            failure_reasons.append(f"trial {trial['trial']}: {reason}")
    if not repeatability.get("all_runs_passed", False):
        failure_reasons.append("repeatability: not all trials passed")
    if not repeatability.get("metrics_identical", False):
        failure_reasons.append("repeatability: scalar metrics differed across repeats")

    return {
        "experiment": EXPERIMENT_NAME,
        "criteria_definitions": dict(OBSTACLE_AVOIDANCE_CRITERIA),
        "repeats": repeats,
        "passed": passed,
        "build_success": build_success,
        "visual_success": visual_success,
        "physical_task_success": physical_task_success,
        "success_rate": (
            float(sum(1 for t in trials if t["physical_task_success"]) / len(trials))
            if trials
            else 0.0
        ),
        "failure_reasons": failure_reasons,
        "trials": trials,
        "repeatability": repeatability,
        "metrics_summary": metrics_summary,
        "wall_time_s": float(time.perf_counter() - started),
    }


# -------------------------------------------------------------- aggregation


def _aggregate_metrics(trials):
    """Aggregate key scalar metrics across trials (mean/max/min/count)."""
    keys = (
        "pelvis_z_mean_m",
        "pelvis_max_tilt_deg",
        "fall_event_count",
        "non_foot_floor_contact_steps_window",
        "max_lateral_deviation_m",
        "max_joint_tracking_error_rad",
        "obstacle_contact_steps",
        "both_feet_contact_fraction",
        "wall_time_s",
    )
    summary = {}
    for key in keys:
        values = [
            float(t["metrics"].get(key))
            for t in trials
            if t["metrics"].get(key) is not None
            and isinstance(t["metrics"].get(key), (int, float, np.integer, np.floating))
            and not isinstance(t["metrics"].get(key), bool)
        ]
        if values:
            summary[key] = {
                "mean": float(np.mean(values)),
                "max": float(np.max(values)),
                "min": float(np.min(values)),
                "count": len(values),
            }
        else:
            summary[key] = None
    return summary


__all__ = [
    "EXPERIMENT_NAME",
    "LOG_COLUMNS",
    "OBSTACLE_AVOIDANCE_CRITERIA",
    "run_obstacle_avoidance_experiments",
    "run_obstacle_avoidance_trial",
]
