"""Fall and contact-stability metrics for K1 M6 evaluation experiments.

Pure functions operating on logged simulation arrays: no MuJoCo dependency, so
metric computation is unit-testable without launching a simulation.

All thresholds are pre-registered: fixed before any run, never tuned after
seeing results (Mission 002/003 repo rule). SI units (DD-02): metres, radians,
seconds. Frame convention: +X forward, +Y robot-left, +Z up, ground plane at
z = 0.
"""

from __future__ import annotations

import numpy as np

# ----------------------------------------------------------- pre-registered
# Thresholds fixed before any run and never tuned after seeing results.

FALL_HEIGHT_M = 0.50  # pelvis z below this (m) => fall event
FALL_TILT_DEG = 45.0  # pelvis tilt beyond this (deg) => fall event
MAX_FALL_EVENTS = 0  # fall events allowed per trial

MAX_NON_FOOT_CONTACT_STEPS = 0  # non-foot floor contact steps allowed
CONTACT_STABILITY_BOTH_FEET_MIN = 0.90  # both-feet contact fraction floor

SLIP_M = 0.02  # per-foot slip limit (m)

MAX_TILT_DEG = 10.0  # max pelvis tilt (deg) over the window
MAX_PATH_DEVIATION_M = 0.30  # max lateral path deviation from +X (m)
MAX_JOINT_TRACKING_ERROR_RAD = 0.05  # max per-joint tracking error (rad)
JOINT_TRACKING_ERROR_RMS_RAD = 0.02  # RMS per-joint tracking error (rad)

REPEATABILITY_TOLERANCE = 1e-9  # scalar metrics must match across repeats


# ---------------------------------------------------------------- helpers


def _as_array(values, dtype=float):
    return np.asarray(list(values), dtype=dtype)


def _fall_condition(pelvis_z_m, pelvis_tilt_deg, criteria):
    z = _as_array(pelvis_z_m)
    tilt = _as_array(pelvis_tilt_deg)
    fall_height = float(criteria.get("fall_height_m", FALL_HEIGHT_M))
    fall_tilt = float(criteria.get("fall_tilt_deg", FALL_TILT_DEG))
    return (z < fall_height) | (tilt > fall_tilt), fall_height, fall_tilt


# ---------------------------------------------------------------- falls


def fall_events(pelvis_z_m, pelvis_tilt_deg, t_s=None, criteria=None):
    """Detect fall events from logged pelvis height and tilt.

    A fall event is a contiguous run of steps where pelvis z drops below
    ``fall_height_m`` or pelvis tilt exceeds ``fall_tilt_deg``. Each run is
    reported once with its start/end time, duration, extreme values and
    reason.

    Returns a list of event dicts:
        {t_start_s, t_end_s, duration_s, min_pelvis_z_m, max_pelvis_tilt_deg, reason}
    """
    criteria = criteria or {}
    condition, fall_height, fall_tilt = _fall_condition(
        pelvis_z_m, pelvis_tilt_deg, criteria
    )
    z = _as_array(pelvis_z_m)
    tilt = _as_array(pelvis_tilt_deg)
    t = _as_array(t_s, dtype=float) if t_s is not None else np.arange(z.size)

    events = []
    start_index = 0
    # Vectorised run detection over the boolean condition.
    condition = np.asarray(condition, dtype=bool)
    if condition.size:
        diff = np.diff(np.concatenate(([False], condition, [False])).astype(np.int8))
        starts = np.flatnonzero(diff == 1)
        ends = np.flatnonzero(diff == -1)  # exclusive end index
        for start_index, end_index in zip(starts, ends):
            event_t = t[start_index:end_index]
            event_z = z[start_index:end_index]
            event_tilt = tilt[start_index:end_index]
            reasons = []
            if bool(np.any(event_z < fall_height)):
                reasons.append(
                    f"pelvis_z {float(np.min(event_z)):.3f} m < {fall_height:.2f} m"
                )
            if bool(np.any(event_tilt > fall_tilt)):
                reasons.append(
                    f"pelvis_tilt {float(np.max(event_tilt)):.1f} deg > {fall_tilt:.1f} deg"
                )
            events.append(
                {
                    "t_start_s": float(event_t[0]),
                    "t_end_s": float(event_t[-1]),
                    "duration_s": float(event_t[-1] - event_t[0]),
                    "min_pelvis_z_m": float(np.min(event_z)),
                    "max_pelvis_tilt_deg": float(np.max(event_tilt)),
                    "reason": "; ".join(reasons),
                }
            )
    return events


def fall_count(pelvis_z_m, pelvis_tilt_deg, criteria=None):
    """Number of fall events (contiguous runs in the fall condition)."""
    return len(fall_events(pelvis_z_m, pelvis_tilt_deg, criteria=criteria))


# ----------------------------------------------------------- contact stability


def contact_stability(
    both_feet_contact,
    non_foot_floor_contact,
    t_s=None,
    window_mask=None,
    criteria=None,
):
    """Contact-stability metrics over an optional time window.

    Returns a dict with both-feet contact fraction, non-foot floor contact
    step count and whether the contact is stable against the pre-registered
    thresholds.
    """
    criteria = criteria or {}
    both = np.asarray(list(both_feet_contact), dtype=bool)
    non_foot = np.asarray(list(non_foot_floor_contact), dtype=bool)
    if window_mask is not None:
        window = np.asarray(list(window_mask), dtype=bool)
        both = both[window]
        non_foot = non_foot[window]
    both_feet_fraction = float(np.mean(both)) if both.size else 0.0
    non_foot_steps = int(np.sum(non_foot))
    both_feet_min = float(
        criteria.get("both_feet_contact_fraction", CONTACT_STABILITY_BOTH_FEET_MIN)
    )
    max_non_foot = int(
        criteria.get("non_foot_floor_contact_steps", MAX_NON_FOOT_CONTACT_STEPS)
    )
    is_stable = bool(
        (both_feet_fraction >= both_feet_min) and (non_foot_steps <= max_non_foot)
    )
    return {
        "both_feet_contact_fraction": both_feet_fraction,
        "non_foot_floor_contact_steps": non_foot_steps,
        "both_feet_contact_fraction_min": both_feet_min,
        "max_non_foot_contact_steps": max_non_foot,
        "contact_stable": is_stable,
    }


# ------------------------------------------------------------ path deviation


def path_deviation(pelvis_x_m, pelvis_y_m, initial_xy, criteria=None):
    """Lateral path deviation from the intended +X forward path.

    The intended path is the +X line through the initial pelvis xy; lateral
    deviation is |pelvis_y - initial_y|. Forward progression is pelvis x minus
    initial x.
    """
    criteria = criteria or {}
    x = _as_array(pelvis_x_m)
    y = _as_array(pelvis_y_m)
    x0, y0 = float(initial_xy[0]), float(initial_xy[1])
    lateral = np.abs(y - y0)
    forward = x - x0
    max_lateral = float(np.max(lateral)) if lateral.size else 0.0
    max_forward = float(np.max(forward)) if forward.size else 0.0
    max_path_dev = float(criteria.get("max_path_deviation_m", MAX_PATH_DEVIATION_M))
    return {
        "max_lateral_deviation_m": max_lateral,
        "forward_progression_m": max_forward,
        "max_path_deviation_m": max_path_dev,
        "path_within_limit": bool(max_lateral <= max_path_dev),
    }


# ------------------------------------------------------- joint tracking error


def joint_tracking_error(q_cmd, q, joint_names=None, criteria=None):
    """Per-joint position tracking error |q_cmd - q| over the logged steps.

    ``q_cmd`` and ``q`` are shaped (steps, joints) in the controller's
    ``joint_names`` order. Returns per-joint max error, overall max, RMS and a
    within-limit flag against the pre-registered threshold.
    """
    criteria = criteria or {}
    q_cmd = np.asarray(q_cmd, dtype=float)
    q = np.asarray(q, dtype=float)
    if q_cmd.shape != q.shape:
        raise ValueError(f"q_cmd shape {q_cmd.shape} does not match q shape {q.shape}")
    error = np.abs(q_cmd - q)
    if error.size:
        per_joint_max = np.max(error, axis=0)
        overall_max = float(np.max(error))
        rms = float(np.sqrt(np.mean(error**2)))
    else:
        per_joint_max = np.array([])
        overall_max = 0.0
        rms = 0.0
    names = (
        list(joint_names)
        if joint_names is not None
        else [f"joint_{i}" for i in range(q_cmd.shape[1])]
    )
    per_joint = {name: float(value) for name, value in zip(names, per_joint_max)}
    limit = float(
        criteria.get("max_joint_tracking_error_rad", MAX_JOINT_TRACKING_ERROR_RAD)
    )
    return {
        "per_joint_max_tracking_error_rad": per_joint,
        "max_joint_tracking_error_rad": overall_max,
        "joint_tracking_error_rms_rad": rms,
        "max_joint_tracking_error_rad_limit": limit,
        "tracking_within_limit": bool(overall_max <= limit),
    }


# ---------------------------------------------------------------- collisions


def collision_count(non_foot_floor_contact, obstacle_contacts=0, criteria=None):
    """Collision metric: non-foot floor contact steps plus obstacle contacts.

    Non-foot floor contact means a robot link other than the feet touched the
    floor (a collision with the environment outside the feet).
    """
    criteria = criteria or {}
    non_foot = np.asarray(list(non_foot_floor_contact), dtype=bool)
    steps = int(np.sum(non_foot))
    obstacle = int(obstacle_contacts)
    max_allowed = int(
        criteria.get("non_foot_floor_contact_steps", MAX_NON_FOOT_CONTACT_STEPS)
    )
    return {
        "non_foot_contact_steps": steps,
        "obstacle_contacts": obstacle,
        "max_non_foot_contact_steps": max_allowed,
        "collision_within_limit": bool(steps <= max_allowed),
    }


# ----------------------------------------------------- cross-run variance (backend variance)


def repeatability(runs, tolerance=None):
    """Compare numeric scalar metrics across repeated runs (backend variance).

    ``runs`` is a list of run dicts, each carrying a ``metrics`` mapping.
    Returns per-run pass flags, whether all runs passed, whether scalar metrics
    are identical within tolerance, the max metric difference and per-metric
    differences (measured, not declared equivalent).
    """
    runs = list(runs)
    tolerance = float(REPEATABILITY_TOLERANCE if tolerance is None else tolerance)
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
        "tolerance": tolerance,
        "max_metric_diff": float(max_diff) if not missing_any else None,
        "differences": differences,
        "scalar_metrics_compared": len(numeric_keys),
        "passed": passed,
    }
