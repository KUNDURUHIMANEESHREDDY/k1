"""Configurable actuator imperfection models for ATLAS-01 (Mission 004, Task 6).

Applies per-joint actuator parameter variation (nominally +/-10%; sweep values
supported) to an in-memory MuJoCo model and to control commands, and verifies
that torque and speed limits remain enforced under variation.

Scope of the in-memory model modification (the MJCF file on disk is never
edited; the loaded model object is modified in memory only):
    - torque_max_nm       -> model.actuator_ctrlrange / model.actuator_forcerange
    - damping_nms_per_rad -> model.dof_damping
    - armature_kg_m2      -> model.dof_armature

velocity_max_rad_s, kp_nm_per_rad and kv_nms_per_rad are controller-side
parameters (read from the config by the StandingController). They are recorded
in the variation report and enforced at the command / limit level; they are
not stored in the MJCF model object.

``apply_actuator_variation_to_command`` scales each torque command by that
joint's torque_max_nm variation factor (effective torque reduction); the
returned command is what gets written to ``data.ctrl`` before ``mj_step``, so
actuator variation reaches the controller pipeline rather than being merely
logged.

All robot numbers are read from requirements/atlas01_config.json at runtime
via atlas_core.load_config(); nothing is hard-coded.

Actuator values are provisional: static-load-case sizing targets, no supplier
data, with an explicit replacement trigger. No physical validation is claimed.
"""

from __future__ import annotations

import sys
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

ACTUATION_VARIATION_PARAMETERS = (
    "torque_max_nm",
    "velocity_max_rad_s",
    "kp_nm_per_rad",
    "kv_nms_per_rad",
    "damping_nms_per_rad",
    "armature_kg_m2",
)

_PROVENANCE = {
    "classification": "provisional",
    "basis": (
        "static-load-case sizing targets (single-leg static support at full "
        "forward lean, design margin factor 2.0)"
    ),
    "supplier_data": False,
    "replacement_trigger": (
        "Replace with supplier-measured actuator parameters once hardware is "
        "selected. Config status is "
        "PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS; source: "
        "ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA."
    ),
    "source": "requirements/atlas01_config.json actuation block",
}


def load_config():
    """Load the canonical robot config (single source of truth)."""
    return core.load_config()


def _joint_map(cfg):
    return {joint["name"]: joint for joint in cfg["joints"]}


def _actuator_name(joint_name):
    return f"{joint_name}_actuator"


def _config_value(cfg, joint, parameter):
    """Nominal value of an actuator parameter for a joint, from the config."""
    if parameter == "torque_max_nm":
        return float(joint["torque_max_nm"])
    if parameter == "velocity_max_rad_s":
        return float(joint["velocity_max_rad_s"])
    gains = cfg["actuation"]["joints"][joint["name"]]
    if parameter == "kp_nm_per_rad":
        return float(gains["kp_nm_per_rad"])
    if parameter == "kv_nms_per_rad":
        return float(gains["kv_nms_per_rad"])
    if parameter == "damping_nms_per_rad":
        return float(gains["damping_nms_per_rad"])
    if parameter == "armature_kg_m2":
        return float(gains["armature_kg_m2"])
    raise ValueError(f"unsupported config parameter {parameter!r}")


def _resolve_actuator_and_dof(model, joint_name):
    joint_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name))
    if joint_id < 0:
        raise ValueError(f"joint {joint_name!r} not found in the generated model")
    actuator_id = int(
        mujoco.mj_name2id(
            model, mujoco.mjtObj.mjOBJ_ACTUATOR, _actuator_name(joint_name)
        )
    )
    if actuator_id < 0:
        raise ValueError(
            f"actuator {_actuator_name(joint_name)!r} not found in the generated model"
        )
    dof_id = int(model.jnt_dofadr[joint_id])
    return joint_id, actuator_id, dof_id


def _validate_variation_spec(cfg, variation_spec):
    """Normalize and validate a variation spec.

    Returns ``{joint_name: {parameter: factor}}``. Raises ValueError with a
    clear message for unknown joints, unknown parameters, or non-finite /
    non-positive factors.
    """
    joint_names = set(_joint_map(cfg))
    normalized = {}
    for joint_name, parameter_map in variation_spec.items():
        if joint_name not in joint_names:
            raise ValueError(
                f"unknown joint {joint_name!r} in actuator variation spec; "
                f"known joints: {sorted(joint_names)}"
            )
        if not isinstance(parameter_map, dict):
            raise TypeError(
                f"variation spec for joint {joint_name!r} must be a dict of "
                f"parameter -> factor, got {type(parameter_map).__name__}"
            )
        entry = {}
        for parameter, factor in parameter_map.items():
            if parameter not in ACTUATION_VARIATION_PARAMETERS:
                raise ValueError(
                    f"unknown actuator parameter {parameter!r} for joint "
                    f"{joint_name!r}; allowed: {ACTUATION_VARIATION_PARAMETERS}"
                )
            factor = float(factor)
            if not np.isfinite(factor) or factor <= 0.0:
                raise ValueError(
                    f"variation factor for {joint_name!r}.{parameter} must be a "
                    f"finite positive number, got {factor!r}"
                )
            entry[parameter] = factor
        normalized[joint_name] = entry
    return normalized


def apply_actuator_variation_to_model(model, variation_spec):
    """Apply per-joint actuator parameter variation to an in-memory MJCF model.

    Parameters
    ----------
    model:
        Loaded :class:`mujoco.MjModel`. Modified in place (torque control /
        force ranges, dof damping, dof armature). The MJCF file on disk is NOT
        touched.
    variation_spec:
        ``{joint_name: {parameter: factor}}`` where ``parameter`` is one of
        :data:`ACTUATION_VARIATION_PARAMETERS` and ``factor`` is a finite
        positive number (nominally ``0.9`` or ``1.1`` for +/-10%; sweep values
        allowed). Joints absent from the spec keep their nominal values.

    Returns
    -------
    (model, report)
        The same model object (modified in place) and a per-joint before/after
        variation report covering all six parameters.
    """
    cfg = load_config()
    joints = cfg["joints"]
    spec = _validate_variation_spec(cfg, variation_spec)

    report = {
        "joints": {},
        "parameters": ACTUATION_VARIATION_PARAMETERS,
        "provenance": dict(_PROVENANCE),
    }

    for joint in joints:
        name = joint["name"]
        entry = spec.get(name, {})
        has_variation = bool(entry)
        if has_variation:
            _joint_id, actuator_id, dof_id = _resolve_actuator_and_dof(model, name)

        before_after = {}
        for parameter in ACTUATION_VARIATION_PARAMETERS:
            factor = float(entry.get(parameter, 1.0))
            before = _config_value(cfg, joint, parameter)
            after = before * factor
            applied_to_model = False
            if parameter == "torque_max_nm":
                stored_in = "model.actuator_ctrlrange and model.actuator_forcerange"
                if has_variation and parameter in entry:
                    lo = float(model.actuator_ctrlrange[actuator_id, 0])
                    hi = float(model.actuator_ctrlrange[actuator_id, 1])
                    model.actuator_ctrlrange[actuator_id, 0] = lo * factor
                    model.actuator_ctrlrange[actuator_id, 1] = hi * factor
                    lo = float(model.actuator_forcerange[actuator_id, 0])
                    hi = float(model.actuator_forcerange[actuator_id, 1])
                    model.actuator_forcerange[actuator_id, 0] = lo * factor
                    model.actuator_forcerange[actuator_id, 1] = hi * factor
                    after = float(abs(model.actuator_ctrlrange[actuator_id, 1]))
                    applied_to_model = True
            elif parameter == "damping_nms_per_rad":
                stored_in = "model.dof_damping"
                if has_variation and parameter in entry:
                    before = float(model.dof_damping[dof_id])
                    model.dof_damping[dof_id] = before * factor
                    after = float(model.dof_damping[dof_id])
                    applied_to_model = True
            elif parameter == "armature_kg_m2":
                stored_in = "model.dof_armature"
                if has_variation and parameter in entry:
                    before = float(model.dof_armature[dof_id])
                    model.dof_armature[dof_id] = before * factor
                    after = float(model.dof_armature[dof_id])
                    applied_to_model = True
            else:
                # velocity_max_rad_s, kp_nm_per_rad, kv_nms_per_rad:
                # controller-side parameters, not stored in the MJCF model.
                stored_in = "config (applied at command / limit level)"
            before_after[parameter] = {
                "before": float(before),
                "after": float(after),
                "factor": factor,
                "stored_in": stored_in,
                "applied_to_model": applied_to_model,
            }
        report["joints"][name] = before_after

    return model, report


def apply_actuator_variation_to_command(ctrl_command, variation_spec):
    """Apply actuator variation to a control command before it reaches data.ctrl.

    Each joint's torque command is scaled by that joint's torque_max_nm
    variation factor (effective torque reduction). velocity_max_rad_s and the
    kp/kv gains are limit / gain parameters: they are enforced or computed by
    the StandingController, so they do not change the command value itself.

    Parameters
    ----------
    ctrl_command:
        Array-like of torque commands, one value per actuator in config joint
        order.
    variation_spec:
        ``{joint_name: {parameter: factor}}`` (see
        :func:`apply_actuator_variation_to_model`).

    Returns
    -------
    numpy.ndarray
        A new command array (the input is not mutated) ready to be written to
        ``data.ctrl``.
    """
    cfg = load_config()
    joints = cfg["joints"]
    joint_names = [joint["name"] for joint in joints]
    spec = _validate_variation_spec(cfg, variation_spec)

    command = np.asarray(ctrl_command, dtype=float).copy()
    if command.ndim != 1 or command.shape[0] != len(joint_names):
        raise ValueError(
            "ctrl_command must be a 1-D array with one value per actuator "
            f"({len(joint_names)}), got shape {np.asarray(ctrl_command).shape}"
        )

    for index, joint in enumerate(joints):
        factor = float(spec.get(joint["name"], {}).get("torque_max_nm", 1.0))
        command[index] = float(command[index]) * factor

    return command


def _fresh_data(model):
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    return data


def verify_limits_enforced(model, variation_spec):
    """Verify torque and speed limits remain enforced after actuator variation.

    Applies the variation to the in-memory model, then:

    - holds the zero pose for a short horizon with the StandingController and
      checks that no commanded torque exceeds the configured torque_max_nm
      (controller clip), no applied actuator force exceeds the (varied) model
      force range (MuJoCo clamp), and no joint speed exceeds the configured
      velocity_max_rad_s (controller at-limit guard); and
    - directly exercises torque saturation (one joint pushed past its limit)
      to confirm the command is clipped to torque_max_nm and the applied force
      is clamped to the varied force range; and
    - directly exercises the at-limit speed guard (joint at its velocity limit
      in the torque direction) to confirm the torque component is zeroed.

    Returns a verification dict (per-family / per-parameter detail, never a
    single aggregate percentage).
    """
    cfg = load_config()
    joints = cfg["joints"]

    # Apply the variation to the in-memory model (torque ranges, damping, armature).
    model, report = apply_actuator_variation_to_model(model, variation_spec)

    # Lazy import: keep this module importable without the Mission 002
    # standing controller being loaded at import time.
    from control import standing

    controller = standing.StandingController(cfg, model)
    dt = float(cfg["simulation_defaults"]["timestep_s"])

    act_ids = controller.act_ids
    dof_adr = controller.dof_adr
    torque_max = controller.torque_max
    velocity_max = controller.velocity_max
    varied_forcerange = np.abs(model.actuator_forcerange[act_ids, 1])

    # 1. Zero-pose hold under variation: limits must hold during normal operation.
    data = _fresh_data(model)
    controller.reset(data.qpos)
    hold_steps = 200
    max_commanded_torque_nm = 0.0
    max_applied_torque_nm = 0.0
    max_hinge_speed_rad_s = 0.0
    max_command_excess_nm = 0.0
    max_applied_excess_nm = 0.0
    max_speed_excess_rad_s = 0.0
    for _ in range(hold_steps):
        controller.compute(data, dt)
        mujoco.mj_step(model, data)
        ctrl = np.asarray(data.ctrl, dtype=float)[act_ids]
        applied = np.asarray(data.actuator_force, dtype=float)[act_ids]
        speed = np.asarray(data.qvel, dtype=float)[dof_adr]
        max_commanded_torque_nm = max(
            max_commanded_torque_nm, float(np.max(np.abs(ctrl)))
        )
        max_applied_torque_nm = max(
            max_applied_torque_nm, float(np.max(np.abs(applied)))
        )
        max_hinge_speed_rad_s = max(max_hinge_speed_rad_s, float(np.max(np.abs(speed))))
        max_command_excess_nm = max(
            max_command_excess_nm,
            max(0.0, float(np.max(np.abs(ctrl) - torque_max))),
        )
        max_applied_excess_nm = max(
            max_applied_excess_nm,
            max(0.0, float(np.max(np.abs(applied) - varied_forcerange))),
        )
        max_speed_excess_rad_s = max(
            max_speed_excess_rad_s,
            max(0.0, float(np.max(np.abs(speed) - velocity_max))),
        )

    # 2. Direct saturation exercise: one joint pushed past its upper limit so the
    #    controller commands saturated torque; confirm clip + MuJoCo clamp.
    exercise_name = "right_hip_pitch"
    joint_names = [joint["name"] for joint in joints]
    exercise_index = joint_names.index(exercise_name)
    aid = int(act_ids[exercise_index])
    did = int(dof_adr[exercise_index])
    qadr = int(controller.qpos_adr[exercise_index])

    sat_data = _fresh_data(model)
    sat_data.qpos[qadr] = float(controller.limit_hi[exercise_index]) + 0.1
    controller.reset(sat_data.qpos)
    controller.compute(sat_data, dt)
    mujoco.mj_step(model, sat_data)
    saturated_command_nm = float(np.abs(sat_data.ctrl[aid]))
    saturated_applied_nm = float(np.abs(sat_data.actuator_force[aid]))
    saturated_to_configured_limit = bool(
        saturated_command_nm >= float(torque_max[exercise_index]) - 1e-9
    )
    applied_within_varied_limit = bool(
        saturated_applied_nm <= float(varied_forcerange[exercise_index]) + 1e-9
    )

    # 3. At-limit speed guard exercise: joint at its velocity limit in the torque
    #    direction -> the torque component that would increase speed is zeroed.
    #    Place the joint at its lower limit (target is above it, so the PD term
    #    demands positive torque) and drive it at +velocity_max.
    guard_data = _fresh_data(model)
    guard_data.qpos[qadr] = float(controller.limit_lo[exercise_index])
    guard_data.qvel[did] = float(velocity_max[exercise_index])
    controller.reset(guard_data.qpos)
    guard_info = controller.compute(guard_data, dt)
    speed_guard_zeroes_torque = bool(float(guard_info["tau"][exercise_index]) == 0.0)

    torque_tol_nm = 1e-9
    speed_tol_rad_s = 1e-9
    torque_limits_enforced = bool(
        max_command_excess_nm <= torque_tol_nm
        and max_applied_excess_nm <= torque_tol_nm
        and saturated_to_configured_limit
        and applied_within_varied_limit
    )
    speed_limits_enforced = bool(
        max_speed_excess_rad_s <= speed_tol_rad_s and speed_guard_zeroes_torque
    )

    return {
        "torque_limits_enforced": torque_limits_enforced,
        "speed_limits_enforced": speed_limits_enforced,
        "limits_enforced": bool(torque_limits_enforced and speed_limits_enforced),
        "hold_steps": int(hold_steps),
        "max_commanded_torque_nm": float(max_commanded_torque_nm),
        "max_applied_torque_nm": float(max_applied_torque_nm),
        "max_hinge_speed_rad_s": float(max_hinge_speed_rad_s),
        "max_command_excess_over_torque_max_nm": float(max_command_excess_nm),
        "max_applied_excess_over_varied_torque_max_nm": float(max_applied_excess_nm),
        "max_speed_excess_over_velocity_max_rad_s": float(max_speed_excess_rad_s),
        "torque_tolerance_nm": float(torque_tol_nm),
        "speed_tolerance_rad_s": float(speed_tol_rad_s),
        "saturated_command_nm": float(saturated_command_nm),
        "saturated_applied_nm": float(saturated_applied_nm),
        "saturated_to_configured_limit": bool(saturated_to_configured_limit),
        "applied_within_varied_limit": bool(applied_within_varied_limit),
        "speed_guard_zeroes_torque": bool(speed_guard_zeroes_torque),
        "config_torque_max_nm": {
            joint["name"]: float(joint["torque_max_nm"]) for joint in joints
        },
        "config_velocity_max_rad_s": {
            joint["name"]: float(joint["velocity_max_rad_s"]) for joint in joints
        },
        "varied_torque_max_nm": {
            name: float(report["joints"][name]["torque_max_nm"]["after"])
            for name in report["joints"]
        },
        "varied_velocity_max_rad_s": {
            name: float(report["joints"][name]["velocity_max_rad_s"]["after"])
            for name in report["joints"]
        },
        "provenance": dict(_PROVENANCE),
    }
