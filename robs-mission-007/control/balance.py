"""Mission 003 balance harness: frozen constants, disturbance injector and scoring.

Harness only. It characterises the existing Mission 002 joint-PD standing controller
(control.standing.StandingController) over the frozen disturbance matrix. It adds no
recovery controller, COM feedback, disturbance detector or stepping controller.

Frozen design-gate constants live here and derive quantities from the canonical config
and generated model wherever possible. Simulated results only: not physical validation.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core  # noqa: E402
from control import standing  # noqa: E402

MJCF_REL = standing.MJCF_REL

# ------------------------------------------------------------------ frozen constants
# Fixed before any Mission 003 run; never tuned after seeing results.
IMPULSE_LEVELS = (5.0, 10.0, 15.0)
AZIMUTH_DEGREES = (0.0, 60.0, 120.0, 180.0, 240.0, 300.0)
TRIALS_PER_DIRECTION = 10

DISTURBANCE_ONSET_S = 5.0
DISTURBANCE_DURATION_S = 0.05
TRIAL_DURATION_S = 10.0

GATE_A_DURATION_S = 30.0
GATE_A_RUNS = 5

RECOVERY_WINDOW_S = 0.5
FINAL_WINDOW_S = 0.5
RECOVERY_TIME_LIMIT_S = 2.0
PELVIS_HEIGHT_TOLERANCE_M = 0.020
ORIENTATION_TOLERANCE_DEG = 2.0
HORIZONTAL_DISPLACEMENT_TOLERANCE_M = 0.030

JOINT_LIMIT_TOLERANCE_RAD = 1e-3
TORQUE_LIMIT_TOLERANCE_NM = 1e-6
PEAK_UTILISATION_LIMIT = 0.95

GATE_A_PELVIS_HEIGHT_MAX_ERROR_M = 0.010
GATE_A_HORIZONTAL_DRIFT_M = 0.010
GATE_A_MAX_ROLL_DEG = 1.0
GATE_A_MAX_PITCH_DEG = 1.0
GATE_A_CONTACT_LOSS_STEPS = 0
GATE_A_NONFINITE_STATES = 0

# Required fixed-foot recovery rate per impulse level; None means challenge/report-only.
LEVEL_ACCEPTANCE = {5.0: 1.0, 10.0: 0.8, 15.0: None}

# MuJoCo xfrc_applied semantics: the 3-vector is a world-frame force applied at the
# body inertial frame origin (the body centre of mass) and the 3-vector is a
# world-frame torque about that point. Setting the torque to zero therefore applies
# the disturbance force at the pelvis COM with zero applied moment.
DISTURBANCE_APPLICATION_BODY = "pelvis"
DISTURBANCE_APPLICATION_POINT = (
    "pelvis body centre of mass (MuJoCo body inertial frame origin, data.xipos)"
)
DISTURBANCE_APPLIED_MOMENT_NM = (0.0, 0.0, 0.0)

STEP_LOG_COLUMNS = (
    "t_s",
    "pelvis_x_m",
    "pelvis_y_m",
    "pelvis_z_m",
    "pelvis_height_error_m",
    "horizontal_displacement_m",
    "base_roll_deg",
    "base_pitch_deg",
    "base_tilt_deg",
    "com_x_m",
    "com_y_m",
    "com_z_m",
    "com_horizontal_displacement_m",
    "com_height_deviation_m",
    "joint_limit_violation_rad",
    "max_utilisation",
    "saturation",
    "velocity_limited",
    "joint_limit_violating",
    "torque_limit_violating",
    "right_foot_contact",
    "left_foot_contact",
    "both_feet_contact",
    "non_foot_floor_contact",
    "disturbance_force_x_n",
    "disturbance_force_y_n",
)

TRIAL_CSV_COLUMNS = (
    "trial_id",
    "impulse_ns",
    "azimuth_deg",
    "repeat",
    "seed",
    "onset_s",
    "duration_s",
    "trial_duration_s",
    "passed",
    "outcome",
    "classification",
    "stepping_required",
    "recovered",
    "recovery_time_s",
    "recovery_window_start_s",
    "recovery_window_end_s",
    "recovery_window_sample_count",
    "final_window_passed",
    "final_pelvis_height_error_m",
    "final_base_orientation_deg",
    "final_horizontal_displacement_m",
    "final_com_horizontal_displacement_m",
    "peak_pelvis_height_error_m",
    "peak_base_orientation_deg",
    "peak_base_roll_deg",
    "peak_base_pitch_deg",
    "peak_base_tilt_deg",
    "peak_horizontal_displacement_m",
    "peak_utilisation",
    "peak_joint_limit_violation_rad",
    "peak_applied_torque_excess_nm",
    "peak_com_horizontal_displacement_m",
    "peak_com_height_deviation_m",
    "contact_loss_steps",
    "foot_contact_loss_steps",
    "non_foot_floor_contact_steps",
    "first_contact_loss_time_s",
    "joint_limit_violation_steps",
    "torque_limit_violation_steps",
    "saturation_steps",
    "non_finite_states",
    "steps_completed",
    "steps_planned",
    "near_limit_count",
    "near_limit_joints",
    "disturbance_force_x_n",
    "disturbance_force_y_n",
    "disturbance_impulse_x_ns",
    "disturbance_impulse_y_ns",
    "disturbance_impulse_magnitude_ns",
    "failure_reasons",
)


# ------------------------------------------------------------------ recovery controller

class RecoveryController:
    """Classical fixed-foot recovery layer around the Mission 002 joint-PD standing controller.

    Adds centre-of-mass (COM) horizontal position/velocity feedback to the ankle joints
    (ankle strategy) on top of the base PD standing torque. A deadband keeps nominal
    standing (Gate A) untouched: below the deadband no recovery torque is applied, so Gate A
    results are identical to the base controller.

    Fixed-foot only: contact loss is classified as ``stepping_required`` by the harness;
    this controller never steps. All masses and the nominal COM are resolved from the config
    and generated model (never duplicated); the only tunable knobs are the frozen COM-feedback
    gains and the deadband.
    """

    # Frozen COM-feedback gains, fixed before any run and not tuned after seeing results.
    KP_COM = 6.0  # 1/s^2
    COM_DEADBAND_M = 0.005  # below this COM error (m), no recovery torque is applied

    def __init__(self, cfg, model, kp_scale=1.0, kv_scale=1.0, recovery_scale=1.0):
        self.cfg = cfg
        self.model = model
        self.recovery_scale = float(recovery_scale)
        self.base = standing.StandingController(
            cfg, model, kp_scale=kp_scale, kv_scale=kv_scale
        )

        self.joint_names = list(self.base.joint_names)
        self.joint_ids = self.base.joint_ids.copy()
        self.qpos_adr = self.base.qpos_adr.copy()
        self.dof_adr = self.base.dof_adr.copy()
        self.act_ids = self.base.act_ids.copy()
        self.kp = self.base.kp.copy()
        self.kv = self.base.kv.copy()
        self.torque_max = self.base.torque_max.copy()
        self.velocity_max = self.base.velocity_max.copy()
        self.limit_lo = self.base.limit_lo.copy()
        self.limit_hi = self.base.limit_hi.copy()
        self.target_rad = self.base.target_rad.copy()
        self.q_cmd = self.base.q_cmd.copy()

        name_to_index = {name: i for i, name in enumerate(self.joint_names)}
        required = (
            "right_ankle_pitch",
            "right_ankle_roll",
            "left_ankle_pitch",
            "left_ankle_roll",
        )
        for name in required:
            if name not in name_to_index:
                raise ValueError(f"RecoveryController needs joint {name!r} in config")
        self.idx = {name: name_to_index[name] for name in required}

        # Whole-body mass and nominal COM from the generated model at the zero pose,
        # never duplicated from the config. model_metrics expresses COM in the root-link
        # frame, while data.subtree_com is world-frame; use the world-frame value so the
        # COM error measured during simulation is consistent with the nominal.
        self.total_mass = float(sum(link["mass_kg"] for link in cfg["links"]))
        import mujoco as _mujoco

        _tmp_data = _mujoco.MjData(model)
        _mujoco.mj_forward(model, _tmp_data)
        _zero_com = np.asarray(_tmp_data.subtree_com[0], dtype=float)
        self.nominal_com_xy = _zero_com[:2].copy()
        self.com_height = float(_zero_com[2])

        self.kd_com = 2.0 * float(np.sqrt(self.KP_COM))
        self._prev_com_xy = None  # COM velocity by finite difference, initialised on first compute

    def reset(self, qpos=None):
        self.base.reset(qpos)
        self._prev_com_xy = None

    def _recovery_torque(self, data, dt):
        """COM horizontal PD feedback mapped to ankle torques (ankle strategy).

        Sign convention (DD-02: +X forward, +Y robot-left, +Z up; DD-05 mirrored axes):
        a COM error toward +Y (robot-left) produces a negative left-ankle-roll torque and a
        positive right-ankle-roll torque, shifting both centres of pressure toward robot-right
        (-Y) and accelerating the COM back toward nominal. The same-sign pitch torque on both
        ankles accelerates the COM along +X for positive commanded acceleration.
        """
        # dt is the step size; used to convert the COM finite difference to velocity
        com = np.asarray(data.subtree_com[0], dtype=float)
        com_xy = com[:2]
        if self._prev_com_xy is None:
            com_vel_h = np.zeros(2, dtype=float)
            self._prev_com_xy = com_xy.copy()
        else:
            com_vel_h = (com_xy - self._prev_com_xy) / float(dt)
            self._prev_com_xy = com_xy.copy()
        com_err = com_xy - self.nominal_com_xy
        if float(np.linalg.norm(com_err)) < self.COM_DEADBAND_M:
            return np.zeros(len(self.joint_names), dtype=float)
        com_acc_des = -self.KP_COM * com_err - self.kd_com * com_vel_h
        gain = self.recovery_scale * self.total_mass * self.com_height / 2.0
        tau = np.zeros(len(self.joint_names), dtype=float)
        tau[self.idx["right_ankle_pitch"]] = gain * com_acc_des[0]
        tau[self.idx["left_ankle_pitch"]] = gain * com_acc_des[0]
        tau[self.idx["left_ankle_roll"]] = gain * com_acc_des[1]
        tau[self.idx["right_ankle_roll"]] = -gain * com_acc_des[1]
        return tau

    def compute(self, data, dt):
        """Compute one control step: base PD torque plus COM-feedback ankle torque.

        Returns the same info dict shape as :meth:`StandingController.compute`. Recovery torque
        is added to the base command before the final torque clip, so combined torque always
        stays within configured limits. The base controller's velocity-limit guard still
        applies to the base command.
        """
        dt = float(dt)
        base_info = self.base.compute(data, dt)
        recovery = self._recovery_torque(data, dt)
        if not np.any(recovery != 0.0):
            return base_info

        current = np.asarray(data.ctrl, dtype=float)[self.act_ids].copy()
        tau_unclipped = current + recovery
        tau = np.clip(tau_unclipped, -self.torque_max, self.torque_max)
        saturated = np.abs(tau_unclipped) > self.torque_max
        data.ctrl[self.act_ids] = tau
        return {
            "tau": tau,
            "tau_unclipped": tau_unclipped,
            "saturated": saturated,
            "velocity_limited": base_info["velocity_limited"],
        }


def _derive_seed(identifier):
    digest = hashlib.sha256(str(identifier).encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def _finite_or_none(value):
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if np.isfinite(number) else None


def zyx_roll_pitch_deg(rotation):
    """Return (roll_deg, pitch_deg, combined tilt from +Z deg) for a ZYX orientation.

    ZYX decomposition: R = Rz(yaw) @ Ry(pitch) @ Rx(roll), so roll and pitch are
    recovered from the third row of the pelvis world rotation matrix.
    """
    matrix = np.asarray(rotation, dtype=float).reshape(3, 3)
    return _orientation_from_third_row(matrix[2, 0], matrix[2, 1], matrix[2, 2])


def _orientation_from_third_row(r20, r21, r22):
    roll = float(np.degrees(np.arctan2(r21, r22)))
    pitch = float(np.degrees(np.arcsin(np.clip(-r20, -1.0, 1.0))))
    tilt = float(np.degrees(np.arccos(np.clip(r22, -1.0, 1.0))))
    return roll, pitch, tilt


def disturbance_force(impulse_ns, azimuth_deg, duration_s=DISTURBANCE_DURATION_S):
    """Horizontal world-frame force (N) for an impulse over duration_s.

    Azimuth is measured counterclockwise from +X (forward) in the world XY plane;
    +Y is robot-left (DD-02). Vertical force component is zero.
    """
    impulse_ns = float(impulse_ns)
    duration_s = float(duration_s)
    if duration_s <= 0.0:
        raise ValueError("disturbance duration must be positive")
    magnitude = impulse_ns / duration_s
    angle = np.radians(float(azimuth_deg))
    return np.array(
        [magnitude * float(np.cos(angle)), magnitude * float(np.sin(angle)), 0.0],
        dtype=float,
    )


def build_trial_specs(
    levels=IMPULSE_LEVELS,
    azimuths_deg=AZIMUTH_DEGREES,
    trials_per_direction=TRIALS_PER_DIRECTION,
    *,
    onset_s=DISTURBANCE_ONSET_S,
    duration_s=DISTURBANCE_DURATION_S,
    trial_duration_s=TRIAL_DURATION_S,
):
    """Deterministic disturbance trial specifications with fixed IDs and seeds."""
    levels = tuple(float(level) for level in levels)
    azimuths = tuple(float(azimuth) for azimuth in azimuths_deg)
    repeats = int(trials_per_direction)
    if not levels or not azimuths or repeats < 1:
        raise ValueError("levels, azimuths and trials_per_direction must be non-empty")
    if float(duration_s) <= 0.0 or float(trial_duration_s) <= 0.0:
        raise ValueError("durations must be positive")
    if float(onset_s) < 0.0 or float(onset_s) + float(duration_s) > float(
        trial_duration_s
    ) + 1e-9:
        raise ValueError("disturbance must lie inside the trial duration")
    specs = []
    for level in levels:
        level_label = f"{level:g}"
        for azimuth in azimuths:
            azimuth_label = f"{int(round(azimuth)):03d}"
            for repeat in range(1, repeats + 1):
                trial_id = f"L{level_label}_D{azimuth_label}_R{repeat:02d}"
                force = disturbance_force(level, azimuth, duration_s)
                specs.append(
                    {
                        "trial_id": trial_id,
                        "gate": "B/C",
                        "impulse_ns": float(level),
                        "azimuth_deg": float(azimuth),
                        "repeat": int(repeat),
                        "seed": _derive_seed(trial_id),
                        "onset_s": float(onset_s),
                        "duration_s": float(duration_s),
                        "trial_duration_s": float(trial_duration_s),
                        "force_n": [float(value) for value in force],
                    }
                )
    return specs


def build_gate_a_specs(runs=GATE_A_RUNS, trial_duration_s=GATE_A_DURATION_S):
    """Deterministic Gate A (undisturbed long standing) run specifications."""
    runs = int(runs)
    if runs < 1 or float(trial_duration_s) <= 0.0:
        raise ValueError("Gate A runs and duration must be positive")
    specs = []
    for index in range(1, runs + 1):
        trial_id = f"GATE_A_R{index:02d}"
        specs.append(
            {
                "trial_id": trial_id,
                "gate": "A",
                "run": int(index),
                "repeat": int(index),
                "seed": _derive_seed(trial_id),
                "impulse_ns": 0.0,
                "azimuth_deg": None,
                "onset_s": None,
                "duration_s": None,
                "trial_duration_s": float(trial_duration_s),
                "force_n": [0.0, 0.0, 0.0],
            }
        )
    return specs


def set_disturbance_wrench(data, body_id, force_world):
    """Write a world-frame force at body COM with zero applied torque into xfrc_applied."""
    force = np.asarray(force_world, dtype=float)
    if force.shape != (3,):
        raise ValueError("force_world must have three components")
    data.xfrc_applied[int(body_id), 0:3] = force
    data.xfrc_applied[int(body_id), 3:6] = 0.0


def measure_start_near_limits(
    cfg, joint_positions=None, tolerance=JOINT_LIMIT_TOLERANCE_RAD
):
    """Measure per-joint start angle, limits and distance to the nearest limit."""
    tolerance = float(tolerance)
    joints = cfg["joints"]
    if joint_positions is None:
        positions = np.zeros(len(joints), dtype=float)
    else:
        positions = np.asarray(joint_positions, dtype=float).copy()
        if positions.shape != (len(joints),):
            raise ValueError(
                f"joint_positions must have shape ({len(joints)},), "
                f"got {positions.shape}"
            )
    rows = []
    near_names = []
    for index, joint in enumerate(joints):
        lo, hi = [float(value) for value in joint["limit_rad"]]
        start = float(positions[index])
        lower_margin = start - lo
        upper_margin = hi - start
        if lower_margin <= upper_margin:
            margin = lower_margin
            nearest = "lower"
        else:
            margin = upper_margin
            nearest = "upper"
        near_limit = bool(margin <= tolerance)
        if near_limit:
            near_names.append(joint["name"])
        rows.append(
            {
                "name": joint["name"],
                "start_rad": start,
                "limit_lo_rad": lo,
                "limit_hi_rad": hi,
                "lower_margin_rad": float(lower_margin),
                "upper_margin_rad": float(upper_margin),
                "margin_rad": float(margin),
                "nearest_limit": nearest,
                "near_limit": near_limit,
            }
        )
    return {
        "tolerance_rad": tolerance,
        "joint_count": len(rows),
        "near_limit_count": len(near_names),
        "near_limit_joints": near_names,
        "joints": rows,
    }


def classify_fixed_foot(
    t_s, both_feet_contact, non_foot_contact, onset_s=DISTURBANCE_ONSET_S
):
    """Classify foot contact from onset through trial end as fixed_foot or stepping_required."""
    t = np.asarray(t_s, dtype=float)
    both = np.asarray(both_feet_contact, dtype=bool)
    non_foot = np.asarray(non_foot_contact, dtype=bool)
    if not (t.shape == both.shape == non_foot.shape):
        raise ValueError("contact arrays must have the same shape as t_s")
    mask = t >= float(onset_s) - 1e-9
    considered = int(np.sum(mask))
    foot_loss = mask & (~both)
    non_foot_loss = mask & non_foot
    any_loss = foot_loss | non_foot_loss
    loss_steps = int(np.sum(any_loss))
    if considered == 0:
        classification = "indeterminate"
        stepping_required = False
        first_time = None
        fraction = None
    else:
        stepping_required = bool(loss_steps > 0)
        classification = "stepping_required" if stepping_required else "fixed_foot"
        first_time = float(t[any_loss][0]) if loss_steps else None
        fraction = float(loss_steps) / float(considered)
    return {
        "onset_s": float(onset_s),
        "steps_considered": considered,
        "contact_loss_steps": loss_steps,
        "foot_contact_loss_steps": int(np.sum(foot_loss)),
        "non_foot_floor_contact_steps": int(np.sum(non_foot_loss)),
        "first_contact_loss_time_s": first_time,
        "contact_loss_fraction": fraction,
        "stepping_required": stepping_required,
        "classification": classification,
    }


def evaluate_recovery(
    log,
    nominal_height_m,
    impulse_end_s,
    *,
    trial_duration_s=None,
    window_s=RECOVERY_WINDOW_S,
    final_window_s=FINAL_WINDOW_S,
    height_tolerance_m=PELVIS_HEIGHT_TOLERANCE_M,
    orientation_tolerance_deg=ORIENTATION_TOLERANCE_DEG,
    displacement_tolerance_m=HORIZONTAL_DISPLACEMENT_TOLERANCE_M,
    recovery_time_limit_s=RECOVERY_TIME_LIMIT_S,
    trial_limits_hold=True,
):
    """Find the earliest contiguous stable window after the impulse and score recovery.

    State conditions: pelvis height within +/- height_tolerance_m of nominal, base
    orientation within orientation_tolerance_deg, horizontal pelvis displacement within
    displacement_tolerance_m, evaluated at every sample of a contiguous window_s window
    fully inside the trial and starting no earlier than impulse_end_s.
    """
    t = np.asarray(log.get("t_s", []), dtype=float)
    z = np.asarray(log.get("pelvis_z_m", []), dtype=float)
    tilt = np.asarray(log.get("base_tilt_deg", []), dtype=float)
    disp = np.asarray(log.get("horizontal_displacement_m", []), dtype=float)
    com_disp_raw = log.get("com_horizontal_displacement_m")
    com_disp = (
        np.asarray(com_disp_raw, dtype=float) if com_disp_raw is not None else None
    )
    nominal = float(nominal_height_m)

    result = {
        "impulse_end_s": float(impulse_end_s),
        "recovery_time_limit_s": float(recovery_time_limit_s),
        "window_s": float(window_s),
        "trial_limits_hold": bool(trial_limits_hold),
        "window_found": False,
        "recovery_time_s": None,
        "within_time_limit": False,
        "recovered": False,
        "window_start_s": None,
        "window_end_s": None,
        "window_sample_count": 0,
        "window_max_height_error_m": None,
        "window_max_orientation_deg": None,
        "window_max_displacement_m": None,
        "final_window": {
            "window_start_s": None,
            "window_end_s": None,
            "sample_count": 0,
            "max_height_error_m": None,
            "max_orientation_deg": None,
            "max_displacement_m": None,
            "max_com_horizontal_displacement_m": None,
            "passed": False,
        },
        "failure_reasons": [],
    }

    if t.size == 0:
        result["failure_reasons"].append("no simulation samples recorded")
        result["final_window"]["failure_reason"] = "no simulation samples recorded"
        return result

    duration = float(trial_duration_s) if trial_duration_s is not None else float(t[-1])
    finite_state = (
        np.isfinite(z) & np.isfinite(tilt) & np.isfinite(disp) & np.isfinite(t)
    )
    if com_disp is not None and com_disp.shape == t.shape:
        finite_state = finite_state & np.isfinite(com_disp)
    height_error = np.abs(z - nominal)
    state_ok = (
        finite_state
        & (height_error <= float(height_tolerance_m))
        & (tilt <= float(orientation_tolerance_deg))
        & (disp <= float(displacement_tolerance_m))
    )

    # Final window: last final_window_s of the trial.
    final_mask = (t >= duration - float(final_window_s) - 1e-9) & (
        t <= duration + 1e-9
    )
    final = result["final_window"]
    final["window_start_s"] = float(duration - float(final_window_s))
    final["window_end_s"] = float(duration)
    if not np.any(final_mask):
        result["failure_reasons"].append("final 0.5 s window unavailable")
        final["failure_reason"] = "final window unavailable"
    else:
        final["sample_count"] = int(np.sum(final_mask))
        final_height = _finite_or_none(np.max(height_error[final_mask]))
        final_orientation = _finite_or_none(np.max(tilt[final_mask]))
        final_disp = _finite_or_none(np.max(disp[final_mask]))
        final_com = None
        if com_disp is not None and com_disp.shape == t.shape:
            final_com = _finite_or_none(np.max(com_disp[final_mask]))
        final["max_height_error_m"] = final_height
        final["max_orientation_deg"] = final_orientation
        final["max_displacement_m"] = final_disp
        final["max_com_horizontal_displacement_m"] = final_com
        height_ok = (
            final_height is not None and final_height <= float(height_tolerance_m)
        )
        orientation_ok = final_orientation is not None and final_orientation <= float(
            orientation_tolerance_deg
        )
        displacement_ok = final_disp is not None and final_disp <= float(
            displacement_tolerance_m
        )
        final["passed"] = bool(height_ok and orientation_ok and displacement_ok)
        if not final["passed"]:
            if not height_ok:
                result["failure_reasons"].append(
                    "final-window pelvis height error "
                    f"{final_height} m exceeds +/-{height_tolerance_m} m"
                )
            if not orientation_ok:
                result["failure_reasons"].append(
                    "final-window base orientation "
                    f"{final_orientation} deg exceeds {orientation_tolerance_deg} deg"
                )
            if not displacement_ok:
                result["failure_reasons"].append(
                    "final-window horizontal displacement "
                    f"{final_disp} m exceeds {displacement_tolerance_m} m"
                )

    # Earliest contiguous recovery window starting at/after impulse end.
    start_indices = np.flatnonzero(t >= float(impulse_end_s) - 1e-9)
    found = None
    for index in start_indices:
        index = int(index)
        start_time = float(t[index])
        if start_time + float(window_s) > duration + 1e-9:
            break
        end_index = int(
            np.searchsorted(t, start_time + float(window_s) + 1e-9, side="right") - 1
        )
        if end_index <= index:
            continue
        if float(t[end_index] - t[index]) < float(window_s) - 1e-9:
            continue
        if not bool(np.all(state_ok[index : end_index + 1])):
            continue
        found = (index, end_index)
        break

    if found is None:
        result["failure_reasons"].append(
            "no contiguous "
            f"{window_s} s recovery window within state limits after impulse end"
        )
    else:
        index, end_index = found
        window_start = float(t[index])
        window_end = float(t[end_index])
        recovery_time = window_start - float(impulse_end_s)
        if abs(recovery_time) < 1e-12:
            recovery_time = 0.0
        result.update(
            {
                "window_found": True,
                "recovery_time_s": float(recovery_time),
                "within_time_limit": bool(
                    recovery_time <= float(recovery_time_limit_s) + 1e-9
                ),
                "window_start_s": window_start,
                "window_end_s": window_end,
                "window_sample_count": int(end_index - index + 1),
                "window_max_height_error_m": _finite_or_none(
                    np.max(height_error[index : end_index + 1])
                ),
                "window_max_orientation_deg": _finite_or_none(
                    np.max(tilt[index : end_index + 1])
                ),
                "window_max_displacement_m": _finite_or_none(
                    np.max(disp[index : end_index + 1])
                ),
            }
        )
        if not result["within_time_limit"]:
            result["failure_reasons"].append(
                f"recovery time {recovery_time:.6g} s exceeds "
                f"{recovery_time_limit_s} s"
            )

    if not trial_limits_hold:
        result["failure_reasons"].append("trial-wide recovery conditions not satisfied")
    result["recovered"] = bool(
        result["window_found"]
        and result["within_time_limit"]
        and bool(trial_limits_hold)
        and final["passed"]
    )
    return result


def evaluate_gate_a(metrics):
    """Evaluate Gate A (30 s undisturbed standing) criteria against measured metrics."""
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

    def number(key):
        value = metrics.get(key) if isinstance(metrics, dict) else None
        if value is None or isinstance(value, bool):
            return None
        value = _finite_or_none(value)
        return value

    def at_most(key, limit, threshold_text):
        value = number(key)
        add(key, value, threshold_text, value is not None and value <= limit)

    def equals_zero(key, threshold_text):
        value = number(key)
        add(
            key,
            int(round(value)) if value is not None else None,
            threshold_text,
            value is not None and abs(value) <= 1e-12,
        )

    at_most(
        "peak_pelvis_height_error_m",
        GATE_A_PELVIS_HEIGHT_MAX_ERROR_M,
        f"<= {GATE_A_PELVIS_HEIGHT_MAX_ERROR_M:.3f} m from nominal pelvis height",
    )
    at_most(
        "peak_horizontal_displacement_m",
        GATE_A_HORIZONTAL_DRIFT_M,
        f"<= {GATE_A_HORIZONTAL_DRIFT_M:.3f} m from initial pelvis XY",
    )
    at_most(
        "peak_base_roll_deg",
        GATE_A_MAX_ROLL_DEG,
        f"<= {GATE_A_MAX_ROLL_DEG:.1f} deg (ZYX roll)",
    )
    at_most(
        "peak_base_pitch_deg",
        GATE_A_MAX_PITCH_DEG,
        f"<= {GATE_A_MAX_PITCH_DEG:.1f} deg (ZYX pitch)",
    )
    equals_zero(
        "joint_limit_violation_steps",
        f"== 0 steps beyond {JOINT_LIMIT_TOLERANCE_RAD:.0e} rad limit tolerance",
    )
    equals_zero("non_finite_states", f"== {GATE_A_NONFINITE_STATES} non-finite states")
    equals_zero(
        "contact_loss_steps",
        f"== {GATE_A_CONTACT_LOSS_STEPS} foot or non-foot floor contact-loss steps",
    )
    planned = number("steps_planned")
    completed = number("steps_completed")
    add(
        "steps_completed",
        int(round(completed)) if completed is not None else None,
        f"== {int(round(planned)) if planned is not None else None} planned steps",
        planned is not None
        and completed is not None
        and int(round(completed)) == int(round(planned))
        and planned > 0,
    )
    return {"criteria": rows, "passed": bool(rows) and all(row["passed"] for row in rows)}


def evaluate_level(impulse_ns, trials):
    """Evaluate fixed-foot recovery acceptance for one impulse level."""
    level = float(impulse_ns)
    if level not in LEVEL_ACCEPTANCE:
        raise ValueError(f"impulse level {level} is not a frozen Mission 003 level")
    trials = list(trials)
    count = len(trials)
    recovered = sum(1 for trial in trials if bool(trial.get("passed")))
    rate = float(recovered) / float(count) if count else None
    required = LEVEL_ACCEPTANCE[level]
    report_only = required is None
    if report_only:
        passed = None
    else:
        passed = bool(count > 0 and rate is not None and rate >= float(required) - 1e-12)
    return {
        "impulse_ns": level,
        "trial_count": count,
        "recovered_count": recovered,
        "fixed_foot_recovery_rate": rate,
        "required_rate": required,
        "report_only": report_only,
        "passed": passed,
    }


def _normalized_force_n(spec):
    """Resolve the world-frame disturbance force from spec fields (single source)."""
    impulse = float(spec.get("impulse_ns", 0.0) or 0.0)
    if impulse <= 0.0:
        return np.zeros(3, dtype=float), False
    azimuth = spec.get("azimuth_deg")
    onset = spec.get("onset_s")
    duration = spec.get("duration_s")
    if azimuth is None or onset is None or duration is None:
        raise ValueError(
            "disturbance spec with positive impulse needs azimuth_deg, onset_s, duration_s"
        )
    spec_force = spec.get("force_n")
    force = disturbance_force(impulse, azimuth, duration)
    if spec_force is not None:
        stored = np.asarray(spec_force, dtype=float)
        if stored.shape != (3,) or not np.allclose(stored, force, atol=1e-12, rtol=0):
            raise ValueError("spec force_n does not match impulse/azimuth/duration")
    return force, True


def run_disturbance_trial(
    spec,
    cfg=None,
    model=None,
    collect_log=False,
    kp_scale=1.0,
    kv_scale=1.0,
    controller=None,
):
    """Run one deterministic trial with a config-driven standing controller.

    A spec with positive impulse injects the frozen disturbance; a zero-impulse spec
    (Gate A) runs undisturbed. When ``controller`` is ``None`` the existing Mission 002
    joint-PD standing controller is used (baseline behaviour). Otherwise the provided
    controller (for example :class:`RecoveryController`) drives the trial. Simulation
    exceptions and non-finite states become explicit failed results rather than raising.
    """
    import time

    started = time.perf_counter()
    cfg = cfg if cfg is not None else core.load_config()
    spec = dict(spec)
    nominal = _finite_or_none(core.root_height_offset(cfg))
    dt = float(cfg["simulation_defaults"]["timestep_s"])
    trial_duration = float(spec["trial_duration_s"])
    planned_steps = round(trial_duration / dt)
    impulse_ns = float(spec.get("impulse_ns", 0.0) or 0.0)
    azimuth_deg = spec.get("azimuth_deg")
    azimuth_deg = float(azimuth_deg) if azimuth_deg is not None else None
    onset_s = spec.get("onset_s")
    onset_s = float(onset_s) if onset_s is not None else None
    duration_s = spec.get("duration_s")
    duration_s = float(duration_s) if duration_s is not None else None
    force, with_disturbance = _normalized_force_n(spec)

    if with_disturbance:
        active_steps_planned = int(round(duration_s / dt))
        onset_step = int(round(onset_s / dt))
        impulse_end_s = onset_s + duration_s
        contact_onset_s = onset_s
    else:
        active_steps_planned = 0
        onset_step = -1
        impulse_end_s = 0.0
        contact_onset_s = 0.0
    active_steps_applied = 0
    applied_impulse = np.zeros(3, dtype=float)

    failure_reasons = []
    state_finite = True
    numerical_failure = False
    non_finite_states = 0
    steps_completed = 0
    steps_planned = planned_steps

    time_series = []
    pelvis_z_series = []
    tilt_series = []
    horiz_series = []
    com_horiz_series = []
    full_log = {column: [] for column in STEP_LOG_COLUMNS} if collect_log else None

    saturation_steps = 0
    joint_limit_violation_steps = 0
    torque_limit_violation_steps = 0
    both_contact_series = []
    non_foot_series = []

    peak_height_error = None
    peak_roll = None
    peak_pitch = None
    peak_tilt = None
    peak_horiz = None
    peak_com_horiz = None
    peak_com_zdev = None
    peak_util = None
    peak_violation = None
    peak_applied_excess = None

    start_positions = np.zeros(len(cfg["joints"]), dtype=float)
    initial_xy = None
    initial_com = None
    recovery_scale = 0.0

    try:
        import mujoco

        if model is None:
            model = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / MJCF_REL))
        dt = float(model.opt.timestep)
        planned_steps = round(trial_duration / dt)
        steps_planned = planned_steps
        data = mujoco.MjData(model)
        mujoco.mj_resetData(model, data)
        data.xfrc_applied[:] = 0.0
        mujoco.mj_forward(model, data)
        if controller is None:
            controller = standing.StandingController(
                cfg, model, kp_scale=kp_scale, kv_scale=kv_scale
            )
        recovery_scale = float(getattr(controller, "recovery_scale", 0.0))
        scene = standing._resolve_scene(model)
        pelvis_body = int(scene["body_" + cfg["frames"]["root_link"]])
        if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
            raise FloatingPointError("initial state is non-finite at reset")
        controller.reset(data.qpos)
        start_positions = np.asarray(data.qpos, dtype=float)[
            controller.qpos_adr
        ].copy()
        initial_xy = np.asarray(data.xpos[pelvis_body], dtype=float)[:2].copy()
        initial_com = np.asarray(data.subtree_com[0], dtype=float)[:3].copy()

        qpos_adr = controller.qpos_adr
        act_ids = controller.act_ids
        torque_max = controller.torque_max
        limit_lo = controller.limit_lo
        limit_hi = controller.limit_hi
        nominal_value = float(nominal)
        dt_float = float(dt)
        active_end_step = onset_step + active_steps_planned

        for step_index in range(planned_steps):
            active = bool(
                with_disturbance and onset_step <= step_index < active_end_step
            )
            if with_disturbance:
                if step_index == onset_step:
                    set_disturbance_wrench(data, pelvis_body, force)
                elif step_index == active_end_step:
                    set_disturbance_wrench(data, pelvis_body, np.zeros(3))

            control = controller.compute(data, dt_float)
            mujoco.mj_step(model, data)
            steps_completed = step_index + 1
            t = float(data.time)
            if active:
                active_steps_applied += 1
                applied_impulse = applied_impulse + force * dt_float

            finite_now = (
                bool(np.all(np.isfinite(data.qpos)))
                and bool(np.all(np.isfinite(data.qvel)))
                and bool(np.all(np.isfinite(data.ctrl)))
                and bool(np.all(np.isfinite(data.actuator_force)))
            )
            if not finite_now:
                state_finite = False
                numerical_failure = True
                non_finite_states += 1
                failure_reasons.append(
                    f"non-finite simulation state at t={t:.3f} s (step {steps_completed})"
                )
                break

            pelvis_pos = data.xpos[pelvis_body]
            px = float(pelvis_pos[0])
            py = float(pelvis_pos[1])
            pz = float(pelvis_pos[2])
            height_error = abs(pz - nominal_value)
            horiz = float(np.hypot(px - initial_xy[0], py - initial_xy[1]))

            roll_deg, pitch_deg, tilt_deg = zyx_roll_pitch_deg(
                data.xmat[pelvis_body]
            )

            com = data.subtree_com[0]
            cx = float(com[0])
            cy = float(com[1])
            cz = float(com[2])
            com_horiz = float(
                np.hypot(cx - initial_com[0], cy - initial_com[1])
            )
            com_zdev = abs(cz - float(initial_com[2]))

            q_hinge = data.qpos[qpos_adr]
            raw_violation = float(
                max(
                    0.0,
                    float(np.max(np.maximum(limit_lo - q_hinge, q_hinge - limit_hi))),
                )
            )
            joint_violating = bool(raw_violation > JOINT_LIMIT_TOLERANCE_RAD)

            ctrl = data.ctrl[act_ids]
            applied = data.actuator_force[act_ids]
            utilisation = float(
                max(
                    float(np.max(np.abs(ctrl) / torque_max)),
                    float(np.max(np.abs(applied) / torque_max)),
                )
            )
            applied_excess = float(
                max(0.0, float(np.max(np.abs(applied) - torque_max)))
            )
            torque_violating = bool(applied_excess > TORQUE_LIMIT_TOLERANCE_NM)
            saturated = bool(np.any(control["saturated"]))
            velocity_limited = bool(np.any(control["velocity_limited"]))

            right_contact, left_contact, non_foot_contact = standing._contact_flags(
                data, scene
            )
            both_contact = bool(right_contact and left_contact)
            both_contact_series.append(both_contact)
            non_foot_series.append(bool(non_foot_contact))

            saturation_steps += int(saturated)
            joint_limit_violation_steps += int(joint_violating)
            torque_limit_violation_steps += int(torque_violating)

            peak_height_error = (
                height_error
                if peak_height_error is None
                else max(peak_height_error, height_error)
            )
            peak_roll = (
                abs(roll_deg) if peak_roll is None else max(peak_roll, abs(roll_deg))
            )
            peak_pitch = (
                abs(pitch_deg)
                if peak_pitch is None
                else max(peak_pitch, abs(pitch_deg))
            )
            peak_tilt = (
                tilt_deg if peak_tilt is None else max(peak_tilt, tilt_deg)
            )
            peak_horiz = horiz if peak_horiz is None else max(peak_horiz, horiz)
            peak_com_horiz = (
                com_horiz
                if peak_com_horiz is None
                else max(peak_com_horiz, com_horiz)
            )
            peak_com_zdev = (
                com_zdev if peak_com_zdev is None else max(peak_com_zdev, com_zdev)
            )
            peak_util = (
                utilisation if peak_util is None else max(peak_util, utilisation)
            )
            peak_violation = (
                raw_violation
                if peak_violation is None
                else max(peak_violation, raw_violation)
            )
            peak_applied_excess = (
                applied_excess
                if peak_applied_excess is None
                else max(peak_applied_excess, applied_excess)
            )

            time_series.append(t)
            pelvis_z_series.append(pz)
            tilt_series.append(tilt_deg)
            horiz_series.append(horiz)
            com_horiz_series.append(com_horiz)

            if full_log is not None:
                full_log["t_s"].append(t)
                full_log["pelvis_x_m"].append(px)
                full_log["pelvis_y_m"].append(py)
                full_log["pelvis_z_m"].append(pz)
                full_log["pelvis_height_error_m"].append(height_error)
                full_log["horizontal_displacement_m"].append(horiz)
                full_log["base_roll_deg"].append(roll_deg)
                full_log["base_pitch_deg"].append(pitch_deg)
                full_log["base_tilt_deg"].append(tilt_deg)
                full_log["com_x_m"].append(cx)
                full_log["com_y_m"].append(cy)
                full_log["com_z_m"].append(cz)
                full_log["com_horizontal_displacement_m"].append(com_horiz)
                full_log["com_height_deviation_m"].append(com_zdev)
                full_log["joint_limit_violation_rad"].append(raw_violation)
                full_log["max_utilisation"].append(utilisation)
                full_log["saturation"].append(saturated)
                full_log["velocity_limited"].append(velocity_limited)
                full_log["joint_limit_violating"].append(joint_violating)
                full_log["torque_limit_violating"].append(torque_violating)
                full_log["right_foot_contact"].append(bool(right_contact))
                full_log["left_foot_contact"].append(bool(left_contact))
                full_log["both_feet_contact"].append(both_contact)
                full_log["non_foot_floor_contact"].append(bool(non_foot_contact))
                full_log["disturbance_force_x_n"].append(
                    float(force[0]) if active else 0.0
                )
                full_log["disturbance_force_y_n"].append(
                    float(force[1]) if active else 0.0
                )

        if steps_completed < planned_steps and state_finite:
            numerical_failure = True
            failure_reasons.append(
                f"run stopped after {steps_completed} of {planned_steps} steps"
            )
    except Exception as exc:  # noqa: BLE001 - model/stepping failure becomes a failed result
        numerical_failure = True
        state_finite = False
        failure_reasons.append(f"{type(exc).__name__}: {exc}")

    t_array = np.asarray(time_series, dtype=float)
    z_array = np.asarray(pelvis_z_series, dtype=float)
    tilt_array = np.asarray(tilt_series, dtype=float)
    horiz_array = np.asarray(horiz_series, dtype=float)
    com_horiz_array = np.asarray(com_horiz_series, dtype=float)

    contact = classify_fixed_foot(
        t_array,
        both_contact_series,
        non_foot_series,
        onset_s=float(contact_onset_s),
    )
    stepping_required = bool(contact["stepping_required"])
    contact_loss_steps = int(contact["contact_loss_steps"])
    non_foot_steps = int(contact["non_foot_floor_contact_steps"])
    total_steps = int(t_array.size)

    recovery_log = {
        "t_s": t_array,
        "pelvis_z_m": z_array,
        "base_tilt_deg": tilt_array,
        "horizontal_displacement_m": horiz_array,
        "com_horizontal_displacement_m": com_horiz_array,
    }

    metrics = {
        "steps_planned": int(steps_planned),
        "steps_completed": int(steps_completed),
        "state_finite": bool(state_finite),
        "numerical_failure": bool(numerical_failure),
        "non_finite_states": int(non_finite_states),
        "peak_pelvis_height_error_m": _finite_or_none(peak_height_error),
        "peak_base_orientation_deg": _finite_or_none(peak_tilt),
        "peak_base_roll_deg": _finite_or_none(peak_roll),
        "peak_base_pitch_deg": _finite_or_none(peak_pitch),
        "peak_base_tilt_deg": _finite_or_none(peak_tilt),
        "peak_horizontal_displacement_m": _finite_or_none(peak_horiz),
        "peak_utilisation": _finite_or_none(peak_util),
        "peak_joint_limit_violation_rad": _finite_or_none(peak_violation),
        "peak_applied_torque_excess_nm": _finite_or_none(peak_applied_excess),
        "peak_com_horizontal_displacement_m": _finite_or_none(peak_com_horiz),
        "peak_com_height_deviation_m": _finite_or_none(peak_com_zdev),
        "joint_limit_violation_steps": int(joint_limit_violation_steps),
        "torque_limit_violation_steps": int(torque_limit_violation_steps),
        "saturation_steps": int(saturation_steps),
        "contact_loss_steps": int(contact["contact_loss_steps"]),
        "foot_contact_loss_steps": int(contact["foot_contact_loss_steps"]),
        "non_foot_floor_contact_steps": int(contact["non_foot_floor_contact_steps"]),
        "first_contact_loss_time_s": contact["first_contact_loss_time_s"],
        "contact_loss_fraction": contact["contact_loss_fraction"],
        "contact_steps_considered": int(contact["steps_considered"]),
        "stepping_required": bool(contact["stepping_required"]),
        "classification": contact["classification"],
        "sample_count": total_steps,
    }

    near_limit = measure_start_near_limits(cfg, start_positions)
    metrics["near_limit_count"] = int(near_limit["near_limit_count"])
    metrics["near_limit_joints"] = list(near_limit["near_limit_joints"])

    disturbance_block = {
        "body": DISTURBANCE_APPLICATION_BODY,
        "application_point": DISTURBANCE_APPLICATION_POINT,
        "applied_moment_nm": list(DISTURBANCE_APPLIED_MOMENT_NM),
        "force_world_n": [float(value) for value in force],
        "onset_s": onset_s,
        "duration_s": duration_s,
        "impulse_end_s": impulse_end_s if with_disturbance else None,
        "onset_step": int(onset_step) if with_disturbance else None,
        "active_steps_planned": int(active_steps_planned),
        "active_steps_applied": int(active_steps_applied),
        "integrated_impulse_world_ns": [float(value) for value in applied_impulse],
        "integrated_impulse_magnitude_ns": float(np.linalg.norm(applied_impulse)),
    }

    gate_a = None
    recovery = None
    passed = False
    recovered = None
    outcome = "fail"

    if with_disturbance:
        trial_limits_hold = bool(
            (not numerical_failure)
            and state_finite
            and steps_completed == steps_planned
            and joint_limit_violation_steps == 0
            and torque_limit_violation_steps == 0
            and peak_util is not None
            and peak_util <= PEAK_UTILISATION_LIMIT
            and saturation_steps == 0
            and contact["contact_loss_steps"] == 0
        )
        recovery = evaluate_recovery(
            recovery_log,
            nominal,
            impulse_end_s,
            trial_duration_s=trial_duration,
            trial_limits_hold=trial_limits_hold,
        )
        metrics.update(
            {
                "recovery_time_s": recovery["recovery_time_s"],
                "recovery_window_start_s": recovery["window_start_s"],
                "recovery_window_end_s": recovery["window_end_s"],
                "recovery_window_sample_count": recovery["window_sample_count"],
                "recovery_window_found": recovery["window_found"],
                "recovery_within_time_limit": recovery["within_time_limit"],
                "final_window_passed": recovery["final_window"]["passed"],
                "final_pelvis_height_error_m": recovery["final_window"][
                    "max_height_error_m"
                ],
                "final_base_orientation_deg": recovery["final_window"][
                    "max_orientation_deg"
                ],
                "final_horizontal_displacement_m": recovery["final_window"][
                    "max_displacement_m"
                ],
                "final_com_horizontal_displacement_m": recovery["final_window"][
                    "max_com_horizontal_displacement_m"
                ],
            }
        )
        if joint_limit_violation_steps > 0:
            failure_reasons.append(
                f"joint-limit violation beyond {JOINT_LIMIT_TOLERANCE_RAD} rad on "
                f"{joint_limit_violation_steps} steps "
                f"(peak {peak_violation:.6g} rad)"
            )
        if torque_limit_violation_steps > 0:
            failure_reasons.append(
                f"torque-limit violation beyond {TORQUE_LIMIT_TOLERANCE_NM:.0e} N m on "
                f"{torque_limit_violation_steps} steps "
                f"(peak applied excess {peak_applied_excess:.6g} N m)"
            )
        if peak_util is not None and peak_util > PEAK_UTILISATION_LIMIT:
            failure_reasons.append(
                f"peak torque utilisation {peak_util:.6g} exceeds "
                f"{PEAK_UTILISATION_LIMIT}"
            )
        if saturation_steps > 0:
            failure_reasons.append(
                f"persistent saturation: {saturation_steps} steps with unclipped "
                "torque command beyond torque_max_nm"
            )
        if stepping_required:
            first_loss = contact["first_contact_loss_time_s"]
            detail = (
                f"first at t={first_loss:.3f} s"
                if first_loss is not None
                else "first time unavailable"
            )
            failure_reasons.append(
                f"stepping_required: required foot/non-foot contact loss on "
                f"{contact_loss_steps} steps from impulse onset ({detail})"
            )
            if non_foot_steps > 0:
                failure_reasons.append(
                    f"non-foot floor contact on {non_foot_steps} steps from impulse onset"
                )
        failure_reasons.extend(recovery["failure_reasons"])
        passed = bool(trial_limits_hold and recovery["recovered"])
        recovered = passed
        if passed:
            failure_reasons = []
        elif not failure_reasons:
            failure_reasons.append(
                "fixed-foot recovery criteria not satisfied"
            )
        if numerical_failure or not state_finite:
            outcome = "numerical_failure"
        elif stepping_required:
            outcome = "stepping_required"
        elif passed:
            outcome = "recovered"
        else:
            outcome = "recovery_failed"
        metrics["recovered"] = bool(recovered)
    else:
        gate_a = evaluate_gate_a(metrics)
        passed = bool(gate_a["passed"])
        for row in gate_a["criteria"]:
            if not row["passed"]:
                failure_reasons.append(
                    f"Gate A criterion failed: {row['name']} "
                    f"measured={row['measured']} threshold={row['threshold']}"
                )
        if passed:
            failure_reasons = []
        outcome = "pass" if passed else "fail"
        metrics["recovered"] = None

    result_spec = {
        "trial_id": str(spec.get("trial_id", "unknown")),
        "gate": spec.get("gate"),
        "impulse_ns": float(impulse_ns),
        "azimuth_deg": azimuth_deg,
        "repeat": spec.get("repeat"),
        "seed": spec.get("seed"),
        "onset_s": onset_s,
        "duration_s": duration_s,
        "trial_duration_s": trial_duration,
    }
    log = None
    if collect_log:
        log = full_log if full_log is not None else {c: [] for c in STEP_LOG_COLUMNS}

    return {
        "spec": result_spec,
        "passed": bool(passed),
        "outcome": outcome,
        "classification": contact["classification"],
        "stepping_required": bool(contact["stepping_required"]),
        "recovered": recovered,
        "failure_reasons": list(failure_reasons),
        "metrics": metrics,
        "contact": contact,
        "near_limit_start": near_limit,
        "disturbance": disturbance_block,
        "recovery": recovery,
        "gate_a": gate_a,
        "controller": {
            "kp_scale": float(kp_scale),
            "kv_scale": float(kv_scale),
            "recovery_scale": recovery_scale,
            "recovery_controller": isinstance(controller, RecoveryController),
        },
        "state_finite": bool(state_finite),
        "numerical_failure": bool(numerical_failure),
        "steps_planned": int(steps_planned),
        "steps_completed": int(steps_completed),
        "log": log,
        "wall_time_s": float(time.perf_counter() - started),
    }


def frozen_criteria_definitions():
    """Frozen harness constants and definitions embedded in Mission 003 evidence."""
    return {
        "harness": {
            "impulse_levels_ns": [float(v) for v in IMPULSE_LEVELS],
            "azimuth_degrees_ccw_from_plus_x": [float(v) for v in AZIMUTH_DEGREES],
            "trials_per_direction": int(TRIALS_PER_DIRECTION),
            "disturbance_onset_s": float(DISTURBANCE_ONSET_S),
            "disturbance_duration_s": float(DISTURBANCE_DURATION_S),
            "trial_duration_s": float(TRIAL_DURATION_S),
            "gate_a_duration_s": float(GATE_A_DURATION_S),
            "gate_a_runs": int(GATE_A_RUNS),
            "joint_limit_tolerance_rad": float(JOINT_LIMIT_TOLERANCE_RAD),
            "torque_limit_tolerance_nm": float(TORQUE_LIMIT_TOLERANCE_NM),
            "recovery_window_s": float(RECOVERY_WINDOW_S),
            "final_window_s": float(FINAL_WINDOW_S),
            "recovery_time_limit_s": float(RECOVERY_TIME_LIMIT_S),
            "pelvis_height_tolerance_m": float(PELVIS_HEIGHT_TOLERANCE_M),
            "base_orientation_tolerance_deg": float(ORIENTATION_TOLERANCE_DEG),
            "horizontal_displacement_tolerance_m": float(
                HORIZONTAL_DISPLACEMENT_TOLERANCE_M
            ),
            "peak_utilisation_limit": float(PEAK_UTILISATION_LIMIT),
        },
        "gate_a": {
            "max_pelvis_height_error_m": float(
                GATE_A_PELVIS_HEIGHT_MAX_ERROR_M
            ),
            "max_horizontal_displacement_m": float(GATE_A_HORIZONTAL_DRIFT_M),
            "max_base_roll_deg": float(GATE_A_MAX_ROLL_DEG),
            "max_base_pitch_deg": float(GATE_A_MAX_PITCH_DEG),
            "joint_limit_violations_beyond_tolerance": 0,
            "non_finite_states": int(GATE_A_NONFINITE_STATES),
            "contact_loss_steps": int(GATE_A_CONTACT_LOSS_STEPS),
        },
        "level_acceptance_rates": {
            f"{float(level):g}": (
                None if rate is None else float(rate)
            )
            for level, rate in LEVEL_ACCEPTANCE.items()
        },
        "definitions": {
            "disturbance_application": (
                "World-frame horizontal force applied at the pelvis body centre of "
                "mass (MuJoCo body inertial frame origin) for the disturbance "
                "duration, zero applied moment, via data.xfrc_applied[body, 0:3] with "
                "data.xfrc_applied[body, 3:6] = 0."
            ),
            "azimuth": (
                "Degrees counterclockwise from +X (forward) in the world XY plane; "
                "+Y is robot-left (DD-02). Force magnitude = impulse / duration."
            ),
            "base_orientation_deg": (
                "Combined tilt of pelvis +Z from world +Z (arccos of pelvis rotation "
                "[2,2]); ZYX roll and pitch are recorded separately."
            ),
            "stepping_required": (
                "Any step from impulse onset through trial end without both feet in "
                "floor contact, or with any non-foot floor contact."
            ),
            "recovery_time_s": (
                "Start of the earliest contiguous 0.5 s window after impulse end "
                "(t = 5.05 s) in which pelvis height, base orientation and horizontal "
                "displacement remain inside the frozen tolerances and trial-wide "
                "limits hold."
            ),
        },
    }


def baseline_evidence_issues(payload, cfg=None):
    """Return issues that make Mission 003 baseline evidence stale or incomplete."""
    issues = []
    if not isinstance(payload, dict):
        return ["evidence payload is not a JSON object"]
    expected_sha = core.config_sha256()
    if payload.get("config_sha256") != expected_sha:
        issues.append(
            "config_sha256 differs from current requirements/atlas01_config.json"
        )
    expected_definitions = frozen_criteria_definitions()
    if payload.get("criteria_definitions") != expected_definitions:
        issues.append("criteria_definitions do not match frozen balance constants")
    non_claims = str(payload.get("non_claims", "")).lower()
    if "not physical validation" not in non_claims:
        issues.append("non_claims must state that this is not physical validation")
    if payload.get("generated_by") != "scripts/run_mission003_baseline.py":
        issues.append("generated_by does not identify the Mission 003 baseline runner")

    gate_a = payload.get("gate_a")
    if not isinstance(gate_a, dict):
        issues.append("gate_a block missing")
    else:
        runs = gate_a.get("runs")
        if not isinstance(runs, list) or len(runs) != GATE_A_RUNS:
            issues.append(f"gate_a must contain {GATE_A_RUNS} runs")
        else:
            for run in runs:
                if not isinstance(run.get("criteria"), list) or not run["criteria"]:
                    issues.append(
                        f"gate_a run {run.get('run')} missing criteria table"
                    )
                    break

    gate_bc = payload.get("gate_bc")
    expected_specs = build_trial_specs()
    expected_by_id = {spec["trial_id"]: spec for spec in expected_specs}
    if not isinstance(gate_bc, dict):
        issues.append("gate_bc block missing")
    else:
        trials = gate_bc.get("trials")
        if not isinstance(trials, list):
            issues.append("gate_bc trials missing")
        else:
            if len(trials) != len(expected_specs):
                issues.append(
                    f"gate_bc has {len(trials)} trials, expected {len(expected_specs)}"
                )
            seen = set()
            for row in trials:
                if not isinstance(row, dict):
                    issues.append("gate_bc trial row is not an object")
                    break
                trial_id = row.get("trial_id")
                if trial_id in seen:
                    issues.append(f"duplicate trial_id {trial_id!r}")
                    break
                seen.add(trial_id)
                spec = expected_by_id.get(trial_id)
                if spec is None:
                    issues.append(f"unexpected trial_id {trial_id!r}")
                    break
                if row.get("seed") != spec["seed"]:
                    issues.append(f"trial {trial_id} seed does not match frozen spec")
                    break
                if row.get("impulse_ns") != spec["impulse_ns"] or row.get(
                    "azimuth_deg"
                ) != spec["azimuth_deg"]:
                    issues.append(
                        f"trial {trial_id} level/azimuth does not match frozen spec"
                    )
                    break
            if len(seen) != len(expected_specs):
                issues.append("gate_bc trial set is incomplete")
    near_limit = payload.get("near_limit_start")
    if not isinstance(near_limit, dict) or not near_limit.get("joints"):
        issues.append("near_limit_start measurement missing")
    if not payload.get("evidence_files"):
        issues.append("evidence_files list missing")
    return issues
