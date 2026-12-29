"""ATLAS-01 simulated standing controller and predefined acceptance criteria (Mission 002).

Simulated nominal standing hold only. Not physical validation, and no balance-recovery,
disturbance-rejection or walking claim.

All gains, torque limits, velocity limits and joint ranges are read from
requirements/atlas01_config.json (and the generated MJCF named objects), never duplicated here.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

MJCF_REL = Path("simulation") / "mujoco" / "atlas01.xml"

EVALUATION_WINDOW_S = (2.0, 10.0)

# Predefined thresholds, fixed before any run and not tuned after seeing results.
STANDING_CRITERIA = {
    "duration_s": 10.0,
    "window_s": EVALUATION_WINDOW_S,
    "pelvis_z_mean_tolerance_m": 0.020,
    "pelvis_z_max_deviation_m": 0.050,
    "pelvis_vertical_drift_m": 0.010,
    "pelvis_vertical_drift_reference_window_s": (2.0, 3.0),
    "pelvis_vertical_drift_last_window_s": 1.0,
    "pelvis_horizontal_drift_m": 0.050,
    "max_tilt_deg": 5.0,
    "joint_limit_violation_rad": 0.001,
    "both_feet_contact_fraction": 0.95,
    "non_foot_floor_contact_steps": 0,
    "foot_slip_m": 0.020,
    "torque_limit_tolerance_nm": 1e-6,
    "max_utilisation": 0.80,
    "max_hinge_speed_rad_s": 0.10,
    "hinge_speed_limit_tolerance_rad_s": 1e-9,
    "repeatability_tolerance": 1e-9,
    "repeats": 5,
}

TILT_BODY_NAMES = ("pelvis", "torso_link")
FOOT_BODY_NAMES = ("right_foot_link", "left_foot_link")

LOG_COLUMNS = (
    "t_s",
    "pelvis_x_m",
    "pelvis_y_m",
    "pelvis_z_m",
    "pelvis_tilt_deg",
    "torso_tilt_deg",
    "max_utilisation",
    "max_commanded_torque_nm",
    "max_applied_torque_nm",
    "right_foot_x_m",
    "right_foot_y_m",
    "left_foot_x_m",
    "left_foot_y_m",
    "right_foot_contact",
    "left_foot_contact",
    "both_feet_contact",
    "non_foot_floor_contact",
    "max_joint_limit_violation_rad",
    "max_hinge_speed_rad_s",
    "saturation",
    "velocity_limited",
)


def _finite_float(value):
    value = float(value)
    return value if np.isfinite(value) else None


class StandingController:
    """Joint-space PD standing controller with config-sourced gains and limits.

    Every joint and actuator is resolved by name. The standing target is the zero
    configuration clamped to each joint's configured range, rate-limited by the configured
    joint velocity limit. Torque is clipped to the configured torque limit and the component
    that would increase an already at-limit joint speed is zeroed.
    """

    def __init__(self, cfg, model, kp_scale=1.0, kv_scale=1.0):
        import mujoco

        self.cfg = cfg
        self.model = model
        self.kp_scale = float(kp_scale)
        self.kv_scale = float(kv_scale)
        gains = cfg["actuation"]["joints"]
        joints = cfg["joints"]
        count = len(joints)
        self.joint_names = [joint["name"] for joint in joints]
        self.joint_ids = np.zeros(count, dtype=int)
        self.qpos_adr = np.zeros(count, dtype=int)
        self.dof_adr = np.zeros(count, dtype=int)
        self.act_ids = np.zeros(count, dtype=int)
        self.kp = np.zeros(count, dtype=float)
        self.kv = np.zeros(count, dtype=float)
        self.torque_max = np.zeros(count, dtype=float)
        self.velocity_max = np.zeros(count, dtype=float)
        self.limit_lo = np.zeros(count, dtype=float)
        self.limit_hi = np.zeros(count, dtype=float)

        for index, joint in enumerate(joints):
            name = joint["name"]
            if name not in gains:
                raise ValueError(f"config actuation.joints is missing joint {name!r}")
            entry = gains[name]
            joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
            if joint_id < 0:
                raise ValueError(f"joint {name!r} not found in the generated model")
            if int(model.jnt_type[joint_id]) != int(mujoco.mjtJoint.mjJNT_HINGE):
                raise ValueError(f"joint {name!r} is not a MuJoCo hinge")
            actuator_name = f"{name}_actuator"
            actuator_id = mujoco.mj_name2id(
                model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name
            )
            if actuator_id < 0:
                raise ValueError(
                    f"actuator {actuator_name!r} not found in the generated model"
                )
            if (
                int(model.actuator_trntype[actuator_id])
                != int(mujoco.mjtTrn.mjTRN_JOINT)
                or int(model.actuator_trnid[actuator_id, 0]) != joint_id
            ):
                raise ValueError(
                    f"actuator {actuator_name!r} does not drive joint {name!r}"
                )
            lo, hi = [float(v) for v in joint["limit_rad"]]
            self.joint_ids[index] = joint_id
            self.qpos_adr[index] = int(model.jnt_qposadr[joint_id])
            self.dof_adr[index] = int(model.jnt_dofadr[joint_id])
            self.act_ids[index] = actuator_id
            self.kp[index] = float(entry["kp_nm_per_rad"]) * self.kp_scale
            self.kv[index] = float(entry["kv_nms_per_rad"]) * self.kv_scale
            self.torque_max[index] = float(joint["torque_max_nm"])
            self.velocity_max[index] = float(joint["velocity_max_rad_s"])
            self.limit_lo[index] = lo
            self.limit_hi[index] = hi

        self.target_rad = np.clip(0.0, self.limit_lo, self.limit_hi)
        self.q_cmd = self.target_rad.copy()

    def reset(self, qpos=None):
        """Reset the rate-limited target trajectory from the current (clamped) joint positions."""
        self.q_cmd = self.target_rad.copy()
        if qpos is not None:
            self.q_cmd = np.clip(
                np.asarray(qpos, dtype=float)[self.qpos_adr],
                self.limit_lo,
                self.limit_hi,
            )

    def compute(self, data, dt):
        """Compute one control step, write data.ctrl, and return per-step control info."""
        dt = float(dt)
        q = np.asarray(data.qpos, dtype=float)[self.qpos_adr]
        qdot = np.asarray(data.qvel, dtype=float)[self.dof_adr]

        # Rate-limit the target by the configured joint velocity limit.
        step = np.clip(
            self.target_rad - self.q_cmd,
            -self.velocity_max * dt,
            self.velocity_max * dt,
        )
        self.q_cmd = self.q_cmd + step
        qdot_des = step / dt

        tau = self.kp * (self.q_cmd - q) + self.kv * (qdot_des - qdot)

        # Zero any torque component that would push an at-limit joint faster.
        at_speed_limit = np.abs(qdot) >= self.velocity_max
        velocity_limited = at_speed_limit & ((tau * qdot) > 0.0)
        tau = np.where(velocity_limited, 0.0, tau)

        tau_unclipped = tau.copy()
        tau = np.clip(tau_unclipped, -self.torque_max, self.torque_max)
        saturated = np.abs(tau_unclipped) > self.torque_max

        data.ctrl[self.act_ids] = tau
        return {
            "tau": tau,
            "tau_unclipped": tau_unclipped,
            "saturated": saturated,
            "velocity_limited": velocity_limited,
        }


def _resolve_scene(model):
    """Resolve body, geom ids by name and validate the required named objects exist."""
    import mujoco

    scene = {}
    for name in TILT_BODY_NAMES:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
        if body_id < 0:
            raise ValueError(f"body {name!r} not found in the generated model")
        scene[f"body_{name}"] = int(body_id)
    for name in FOOT_BODY_NAMES:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
        if body_id < 0:
            raise ValueError(f"body {name!r} not found in the generated model")
        scene[f"body_{name}"] = int(body_id)
        start = int(model.body_geomadr[body_id])
        count = int(model.body_geomnum[body_id])
        collision = {
            gid
            for gid in range(start, start + count)
            if int(model.geom_contype[gid]) != 0
            or int(model.geom_conaffinity[gid]) != 0
        }
        if not collision:
            raise ValueError(f"foot body {name!r} has no collision geom")
        scene[f"geoms_{name}"] = collision
    floor_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor")
    if floor_id < 0:
        raise ValueError("floor geom 'floor' not found in the generated model")
    scene["floor_geom"] = int(floor_id)
    return scene


def _tilt_deg(data, body_id):
    rotation = np.asarray(data.xmat[body_id], dtype=float).reshape(3, 3)
    cos_angle = float(np.clip(rotation[2, 2], -1.0, 1.0))
    return float(np.degrees(np.arccos(cos_angle)))


def _contact_flags(data, scene):
    """Return (right_foot, left_foot, non_foot) floor contact flags for the current step."""
    right_geoms = scene["geoms_right_foot_link"]
    left_geoms = scene["geoms_left_foot_link"]
    floor = scene["floor_geom"]
    right = left = non_foot = False
    for index in range(int(data.ncon)):
        contact = data.contact[index]
        g1, g2 = int(contact.geom1), int(contact.geom2)
        if g1 == floor:
            other = g2
        elif g2 == floor:
            other = g1
        else:
            continue
        if other in right_geoms:
            right = True
        elif other in left_geoms:
            left = True
        else:
            non_foot = True
    return right, left, non_foot


def _mask_between(t, low, high, tolerance=1e-9):
    return (t >= float(low) - tolerance) & (t <= float(high) + tolerance)


def _compute_metrics(
    log,
    cfg,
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
    """Compute standing metrics from the recorded per-step log."""
    criteria = STANDING_CRITERIA
    window_lo, window_hi = EVALUATION_WINDOW_S
    duration = float(criteria["duration_s"])

    t = np.asarray(log["t_s"], dtype=float)
    pelvis_x = np.asarray(log["pelvis_x_m"], dtype=float)
    pelvis_y = np.asarray(log["pelvis_y_m"], dtype=float)
    pelvis_z = np.asarray(log["pelvis_z_m"], dtype=float)
    pelvis_tilt = np.asarray(log["pelvis_tilt_deg"], dtype=float)
    torso_tilt = np.asarray(log["torso_tilt_deg"], dtype=float)
    utilisation = np.asarray(log["max_utilisation"], dtype=float)
    hinge_speed = np.asarray(log["max_hinge_speed_rad_s"], dtype=float)
    limit_violation = np.asarray(log["max_joint_limit_violation_rad"], dtype=float)
    both_feet = np.asarray(log["both_feet_contact"], dtype=bool)
    non_foot = np.asarray(log["non_foot_floor_contact"], dtype=bool)
    right_foot_x = np.asarray(log["right_foot_x_m"], dtype=float)
    right_foot_y = np.asarray(log["right_foot_y_m"], dtype=float)
    left_foot_x = np.asarray(log["left_foot_x_m"], dtype=float)
    left_foot_y = np.asarray(log["left_foot_y_m"], dtype=float)

    window = _mask_between(t, window_lo, window_hi)
    ref_lo, ref_hi = criteria["pelvis_vertical_drift_reference_window_s"]
    reference = _mask_between(t, ref_lo, ref_hi)
    last_lo = duration - float(criteria["pelvis_vertical_drift_last_window_s"])
    last = _mask_between(t, last_lo, duration)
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
                "pelvis_z_mean_deviation_m": _finite_float(abs(z_mean - nominal))
                if nominal is not None
                else None,
                "pelvis_z_max_deviation_m": _finite_float(
                    np.max(np.abs(pelvis_z[window] - nominal))
                )
                if nominal is not None
                else None,
                "pelvis_max_tilt_deg": _finite_float(np.max(pelvis_tilt[window])),
                "torso_max_tilt_deg": _finite_float(np.max(torso_tilt[window])),
                "both_feet_contact_fraction": _finite_float(np.mean(both_feet[window])),
                "non_foot_floor_contact_steps_window": int(np.sum(non_foot[window])),
                "max_utilisation_window": _finite_float(np.max(utilisation[window])),
                "max_hinge_speed_window_rad_s": _finite_float(
                    np.max(hinge_speed[window])
                ),
            }
        )
    else:
        metrics.update(
            {
                "pelvis_z_mean_m": None,
                "pelvis_z_mean_deviation_m": None,
                "pelvis_z_max_deviation_m": None,
                "pelvis_max_tilt_deg": None,
                "torso_max_tilt_deg": None,
                "both_feet_contact_fraction": None,
                "non_foot_floor_contact_steps_window": None,
                "max_utilisation_window": None,
                "max_hinge_speed_window_rad_s": None,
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

    metrics["max_joint_limit_violation_rad"] = (
        _finite_float(np.max(limit_violation)) if has_samples else None
    )

    if has_window:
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
        metrics["right_foot_slip_m"] = None
        metrics["left_foot_slip_m"] = None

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


def evaluate_criteria(metrics, cfg):
    """Evaluate the predefined standing criteria against measured metrics.

    Returns a list of rows with name, measured, requirement and passed. Missing or
    non-finite measurements fail rather than pass silently.
    """
    criteria = STANDING_CRITERIA
    nominal = _finite_float(core.root_height_offset(cfg))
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

    def at_most(key, threshold, requirement, tolerance=0.0):
        value = measured_value(key)
        add(
            key,
            value,
            requirement,
            value is not None and value <= threshold + tolerance,
        )

    def at_least(key, threshold, requirement):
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

    tol = float(criteria["pelvis_z_mean_tolerance_m"])
    mean_z = measured_value("pelvis_z_mean_m")
    add(
        "pelvis_z_mean_m",
        mean_z,
        f"within {nominal:.3f} +/- {tol:.3f} m"
        if nominal is not None
        else "nominal unavailable",
        mean_z is not None and nominal is not None and abs(mean_z - nominal) <= tol,
    )
    at_most(
        "pelvis_z_max_deviation_m",
        float(criteria["pelvis_z_max_deviation_m"]),
        f"<= {float(criteria['pelvis_z_max_deviation_m']):.3f} m",
    )
    at_most(
        "pelvis_vertical_drift_m",
        float(criteria["pelvis_vertical_drift_m"]),
        f"<= {float(criteria['pelvis_vertical_drift_m']):.3f} m",
    )
    at_most(
        "pelvis_horizontal_drift_m",
        float(criteria["pelvis_horizontal_drift_m"]),
        f"<= {float(criteria['pelvis_horizontal_drift_m']):.3f} m",
    )
    tilt_limit = float(criteria["max_tilt_deg"])
    at_most("pelvis_max_tilt_deg", tilt_limit, f"<= {tilt_limit:.1f} deg")
    at_most("torso_max_tilt_deg", tilt_limit, f"<= {tilt_limit:.1f} deg")
    at_most(
        "max_joint_limit_violation_rad",
        float(criteria["joint_limit_violation_rad"]),
        f"<= {float(criteria['joint_limit_violation_rad']):.3f} rad outside limit_rad",
    )
    at_least(
        "both_feet_contact_fraction",
        float(criteria["both_feet_contact_fraction"]),
        f">= {float(criteria['both_feet_contact_fraction']):.2f} of window steps",
    )
    non_foot_steps = measured_value("non_foot_floor_contact_steps_window")
    add(
        "non_foot_floor_contact_steps_window",
        int(non_foot_steps) if non_foot_steps is not None else None,
        f"== {int(criteria['non_foot_floor_contact_steps'])}",
        non_foot_steps is not None
        and int(non_foot_steps) <= int(criteria["non_foot_floor_contact_steps"]),
    )
    slip_limit = float(criteria["foot_slip_m"])
    at_most("right_foot_slip_m", slip_limit, f"<= {slip_limit:.3f} m from t=2.0 s xy")
    at_most("left_foot_slip_m", slip_limit, f"<= {slip_limit:.3f} m from t=2.0 s xy")
    torque_tol = float(criteria["torque_limit_tolerance_nm"])
    command_excess = measured_value("max_command_excess_nm")
    add(
        "max_command_excess_nm",
        command_excess,
        f"<= {torque_tol:.0e} N m beyond torque_max_nm",
        command_excess is not None and command_excess <= torque_tol,
    )
    applied_excess = measured_value("max_applied_excess_nm")
    add(
        "max_applied_excess_nm",
        applied_excess,
        f"<= {torque_tol:.0e} N m beyond torque_max_nm",
        applied_excess is not None and applied_excess <= torque_tol,
    )
    at_most(
        "max_utilisation_window",
        float(criteria["max_utilisation"]),
        f"<= {float(criteria['max_utilisation']):.2f} of torque_max_nm",
    )
    speed_limit = float(criteria["max_hinge_speed_rad_s"])
    at_most(
        "max_hinge_speed_window_rad_s",
        speed_limit,
        f"<= {speed_limit:.2f} rad/s over window",
    )
    speed_excess = measured_value("max_hinge_speed_excess_over_velocity_max_rad_s")
    speed_tol = float(criteria["hinge_speed_limit_tolerance_rad_s"])
    add(
        "max_hinge_speed_excess_over_velocity_max_rad_s",
        speed_excess,
        f"<= {speed_tol:.0e} rad/s beyond velocity_max_rad_s",
        speed_excess is not None and speed_excess <= speed_tol,
    )
    return rows


def run_standing(cfg=None, kp_scale=1.0, kv_scale=1.0, collect_log=True):
    """Run one simulated standing hold and return metrics, criteria and optional log.

    Never raises for non-finite simulation state or MuJoCo failure: the result carries
    state_finite=False and explicit failure_reasons, with criteria evaluated as failed.
    """
    started = time.perf_counter()
    cfg = cfg if cfg is not None else core.load_config()
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    duration = float(STANDING_CRITERIA["duration_s"])
    planned_steps = round(duration / dt)
    nominal = _finite_float(core.root_height_offset(cfg))

    log = {column: [] for column in LOG_COLUMNS}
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
        import mujoco

        model = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / MJCF_REL))
        dt = float(model.opt.timestep)
        steps_planned = round(duration / dt)
        data = mujoco.MjData(model)
        mujoco.mj_resetData(model, data)
        mujoco.mj_forward(model, data)

        controller = StandingController(
            cfg, model, kp_scale=kp_scale, kv_scale=kv_scale
        )
        scene = _resolve_scene(model)
        root_body = scene["body_" + cfg["frames"]["root_link"]]
        pelvis_body = scene["body_pelvis"]
        torso_body = scene["body_torso_link"]
        foot_right_body = scene["body_right_foot_link"]
        foot_left_body = scene["body_left_foot_link"]

        if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
            raise FloatingPointError("initial state is non-finite at reset")
        controller.reset(data.qpos)
        initial_xy = np.asarray(data.xpos[root_body], dtype=float)[:2].copy()

        for step_index in range(steps_planned):
            control = controller.compute(data, dt)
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

            right_contact, left_contact, non_foot_contact = _contact_flags(data, scene)
            pelvis_pos = np.asarray(data.xpos[pelvis_body], dtype=float)
            right_foot_pos = np.asarray(data.xpos[foot_right_body], dtype=float)
            left_foot_pos = np.asarray(data.xpos[foot_left_body], dtype=float)

            log["t_s"].append(float(t))
            log["pelvis_x_m"].append(float(pelvis_pos[0]))
            log["pelvis_y_m"].append(float(pelvis_pos[1]))
            log["pelvis_z_m"].append(float(pelvis_pos[2]))
            log["pelvis_tilt_deg"].append(_tilt_deg(data, pelvis_body))
            log["torso_tilt_deg"].append(_tilt_deg(data, torso_body))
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
    except Exception as exc:  # noqa: BLE001 - MuJoCo or model failure becomes an explicit failed result
        simulation_ok = False
        state_finite = False
        failure_reasons.append(f"{type(exc).__name__}: {exc}")

    metrics = _compute_metrics(
        log=log,
        cfg=cfg,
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

    criteria = evaluate_criteria(metrics, cfg)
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
        "simulation_ok": bool(simulation_ok and state_finite),
        "state_finite": bool(state_finite),
        "passed": passed,
        "failure_reasons": list(failure_reasons),
        "metrics": metrics,
        "criteria": criteria,
        "controller": {"kp_scale": float(kp_scale), "kv_scale": float(kv_scale)},
        "log": log if collect_log else None,
        "wall_time_s": float(time.perf_counter() - started),
    }


def _repeatability(runs, tolerance):
    """Compare numeric scalar metrics across repeated runs within the tolerance."""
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


def run_repeated(cfg=None, repeats=5):
    """Run fresh simulated standing holds and check per-run pass and metric repeatability."""
    cfg = cfg if cfg is not None else core.load_config()
    repeats = int(repeats)
    started = time.perf_counter()
    runs = []
    nominal_log = None
    for index in range(repeats):
        result = run_standing(cfg=cfg, collect_log=(index == 0))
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
    repeatability = _repeatability(runs, STANDING_CRITERIA["repeatability_tolerance"])
    repeatability["repeats"] = int(repeats)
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
