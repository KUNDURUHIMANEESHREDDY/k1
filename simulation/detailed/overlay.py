"""In-memory detailed-actuator overlay of the canonical K1 MuJoCo model (Phase B, Task B2).

Applies the B1-proposed CubeMars candidates
(``docs/K1/component_selection_proposal.md`` section 3-4) to any loaded
:class:`mujoco.MjModel` -- the canonical model or the residential-composed
model -- in memory only. The MJCF/config on disk are never edited;
``requirements/atlas01_config.json`` remains the only hand-written robot
definition and the generated MJCF is read-only (DD-01).

Frozen candidate mapping (B1 section 3, do not substitute):

- ``neck_yaw``, ``neck_pitch``, ``right_wrist_roll``, ``left_wrist_roll``
  -> CubeMars AK80-9 V3.0 KV100: rated (continuous) 9 Nm, peak 22 Nm, 490 g.
- the remaining 21 joints -> CubeMars AK10-9 V3.0 KV60: rated 18 Nm,
  peak 53 Nm, 940 g.

User ruling R1 (2026-12-30, B1 section 0/3): continuous torque >= config
``torque_max_nm`` is the requirement. Shortfalls are reported by
:func:`torque_shortfall_report`, never redefined away.

Overlay replacement semantics (per acted joint, resolved by name):

- ``actuator_forcerange`` and ``actuator_ctrlrange`` -> +/- candidate peak
  torque (times ``scale``). The model therefore saturates at the candidate
  peak, not at the config ``torque_max_nm``.
- ``dof_armature`` -> datasheet rotor inertia referred to the output side
  (``motor_side_kg_m2 * gear_ratio**2``). AK10-9: 1002 gcm^2 motor-side,
  9:1 (B1 section 4.1) -> 0.0081162 kg m^2. The AK80-9 rotor inertia is
  absent from B1 (section 8 gap), so the overlay armature is set to 0.0
  for those four joints and the gap is documented -- never invented.
- ``dof_damping`` -> 0.0 for every acted joint. B1 publishes no CubeMars
  damping value; ``simulation/actuators/actuator_models.py`` can only
  scale the canonical config damping by a positive factor (its validator
  rejects a 0.0 factor), so it cannot express an absent candidate
  damping. Setting 0.0 is the documented absent-value treatment.
- Backlash is modelled as 0.0: there is no backlash mechanism in
  ``actuator_models.py`` or on a MuJoCo hinge here. B1 section 4.1 lists
  AK10-9 backlash 0.33 deg; that value is recorded as an unmodelled gap,
  not silently applied.

Controller adaptation: ``control/standing.py`` is read-only and its
``run_standing`` loads the canonical model itself, so this module adapts
around it rather than editing it. :func:`detailed_controller` builds the
existing :class:`control.standing.StandingController` on the supplied
model and replaces its per-joint torque clip with the candidate peaks
(scaled). Gains, velocity limits and joint limits stay config-sourced.
Standing metrics/criteria are the existing standing ones
(:func:`control.standing._compute_metrics` /
:func:`control.standing.evaluate_criteria`, the same 18 rows); only the
torque denominator changes (candidate peak instead of config
``torque_max_nm``), so saturation against the candidate is visible
instead of hidden behind config gains.

Self-collision stays filtered exactly as in the canonical model
(robot-robot contype/conaffinity untouched). The zero-pose robot-robot
penetrations (R-08) are unresolved and are not claimed resolved by
enabling robot-robot contacts in dynamics.

Simulation only. No physical validation, locomotion, grasping, or
balance-recovery claim beyond the frozen impulse check below.
"""

from __future__ import annotations

import sys
from pathlib import Path

import mujoco
import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
for _path in (_REPO_ROOT, _REPO_ROOT / "scripts"):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import atlas_core as core

from control import standing

MJCF_REL = Path("simulation") / "mujoco" / "atlas01.xml"

# ---------------------------------------------------------------------------
# Frozen B1 candidates (docs/K1/component_selection_proposal.md section 3-4).
# ---------------------------------------------------------------------------

AK80_9_JOINTS = frozenset(
    ("neck_yaw", "neck_pitch", "right_wrist_roll", "left_wrist_roll")
)

# 1 g cm^2 = 1e-3 kg * (1e-2 m)^2 = 1e-7 kg m^2.
_GCM2_TO_KGM2 = 1e-7

_CANDIDATES = {
    "AK80-9": {
        "model": "CubeMars AK80-9 V3.0 KV100",
        "rated_continuous_nm": 9.0,
        "peak_nm": 22.0,
        "mass_g": 490.0,
        "gear_ratio": 9.0,
        # B1 section 4.1/8: AK80-9 rotor inertia is a gap. None -> 0.0.
        "rotor_inertia_motor_side_kg_m2": None,
    },
    "AK10-9": {
        "model": "CubeMars AK10-9 V3.0 KV60",
        "rated_continuous_nm": 18.0,
        "peak_nm": 53.0,
        "mass_g": 940.0,
        "gear_ratio": 9.0,
        # B1 section 4.1: 1002 gcm^2 motor-side.
        "rotor_inertia_motor_side_kg_m2": 1002.0 * _GCM2_TO_KGM2,
    },
}

# Backlash is modelled as 0.0 (no reviewed mechanism exposes it). AK10-9
# datasheet backlash 0.33 deg (B1 section 4.1) is an unmodelled gap.
MODELLED_BACKLASH_RAD = 0.0
AK10_9_BACKLASH_DEG_UNMODELLED_GAP = 0.33
MODELLED_CANDIDATE_DAMPING_NMS_PER_RAD = 0.0

# ---------------------------------------------------------------------------
# Frozen impulse-recovery thresholds (pre-registered at B2 creation, before
# any run; never adjusted after seeing results).
# PASS iff every check holds: pelvis_z in range at the end, max tilt in the
# final 2 s <= 5 deg, both-feet contact >= 95% of final-2 s steps, and
# non-foot floor contact == 0 steps in the final 2 s.
# ---------------------------------------------------------------------------

IMPULSE_N_S = 15.0
IMPULSE_DIRECTION_WORLD = (1.0, 0.0, 0.0)  # +X at pelvis COM height
IMPULSE_ONSET_S = 2.0
IMPULSE_DURATION_S = 0.05
IMPULSE_TRIAL_DURATION_S = 12.0
IMPULSE_FINAL_WINDOW_S = 2.0
IMPULSE_PELVIS_Z_RANGE_M = (0.880, 0.920)
IMPULSE_MAX_TILT_FINAL_DEG = 5.0
IMPULSE_BOTH_FEET_FRACTION_FINAL = 0.95
IMPULSE_NON_FOOT_STEPS_FINAL = 0


_MAX_SCALE = 10.0
_MAX_DURATION_S = 120.0


def _valid_scale(scale):
    scale = float(scale)
    if not np.isfinite(scale) or scale <= 0.0 or scale > _MAX_SCALE:
        raise ValueError(
            f"actuator scale must be finite, positive, and at most "
            f"{_MAX_SCALE!r}, got {scale!r}"
        )
    return scale


def _checked_peak(peak, joint_name=None):
    peak = float(peak)
    if not (np.isfinite(peak) and peak > 0.0):
        raise ValueError(
            f"candidate peak torque must be finite and positive, "
            f"got {peak!r} for joint {joint_name!r}"
        )
    return peak


def _valid_duration_s(duration_s):
    try:
        duration = float(duration_s)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(
            f"duration_s must be finite and in (0, {_MAX_DURATION_S!r}], "
            f"got {duration_s!r}"
        ) from exc
    if not np.isfinite(duration) or not 0.0 < duration <= _MAX_DURATION_S:
        raise ValueError(
            f"duration_s must be finite and in (0, {_MAX_DURATION_S!r}], "
            f"got {duration!r}"
        )
    return duration


def _check_cfg(cfg):
    names = [joint["name"] for joint in cfg["joints"]]
    if len(names) != 25:
        raise ValueError(f"expected 25 config joints, found {len(names)}")
    if any(not isinstance(name, str) for name in names):
        raise ValueError(f"config joint names must all be str, got {names!r}")
    if len(set(names)) != 25:
        dupes = sorted({name for name in names if names.count(name) > 1})
        raise ValueError(f"config joint names must be unique, duplicates: {dupes}")
    missing = sorted(AK80_9_JOINTS - set(names))
    if missing:
        raise ValueError(f"config is missing frozen AK80-9 joints: {missing}")
    for joint in cfg["joints"]:
        try:
            torque_max_nm = float(joint["torque_max_nm"])
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ValueError(
                f"config joint {joint.get('name')!r} has a non-numeric "
                f"torque_max_nm: {joint.get('torque_max_nm')!r}"
            ) from exc
        if not np.isfinite(torque_max_nm):
            raise ValueError(
                f"config joint {joint['name']!r} torque_max_nm must be "
                f"finite, got {torque_max_nm!r}"
            )
    return names


def candidate_for_joint(joint_name):
    """Return a copy of the frozen B1 candidate record for one joint."""
    key = "AK80-9" if joint_name in AK80_9_JOINTS else "AK10-9"
    record = dict(_CANDIDATES[key])
    record["candidate_key"] = key
    rotor = record["rotor_inertia_motor_side_kg_m2"]
    if rotor is None:
        record["output_referred_armature_kg_m2"] = 0.0
        record["armature_source"] = "absent in B1; set 0.0 (documented gap)"
    else:
        record["output_referred_armature_kg_m2"] = rotor * record["gear_ratio"] ** 2
        record["armature_source"] = "B1 section 4.1 datasheet rotor inertia x gear^2"
    record["damping_nms_per_rad"] = MODELLED_CANDIDATE_DAMPING_NMS_PER_RAD
    return record


def candidate_peaks(cfg, scale=1.0):
    """Candidate peak torques (Nm) in ``cfg['joints']`` order, times ``scale``."""
    scale = _valid_scale(scale)
    names = _check_cfg(cfg)
    return np.array(
        [
            _checked_peak(candidate_for_joint(name)["peak_nm"] * scale, name)
            for name in names
        ],
        dtype=float,
    )


def torque_shortfall_report(cfg, scale=1.0):
    """Per-joint candidate continuous/peak torque vs config ``torque_max_nm``.

    R1 reading (B1 section 0): rated/continuous >= ``torque_max_nm`` is the
    requirement; peak >= ``torque_max_nm`` is necessary but not sufficient.
    Shortfalls are returned as positive Nm amounts, never hidden.
    """
    scale = _valid_scale(scale)
    _check_cfg(cfg)
    rows = []
    for joint in cfg["joints"]:
        name = joint["name"]
        candidate = candidate_for_joint(name)
        required = float(joint["torque_max_nm"])
        if not np.isfinite(required):
            raise ValueError(
                f"config joint {name!r} torque_max_nm must be finite, got {required!r}"
            )
        continuous = candidate["rated_continuous_nm"] * scale
        peak = _checked_peak(candidate["peak_nm"] * scale, name)
        rows.append(
            {
                "joint": name,
                "candidate": candidate["model"],
                "candidate_continuous_nm": float(continuous),
                "candidate_peak_nm": float(peak),
                "config_torque_max_nm": required,
                "continuous_shortfall_nm": float(max(0.0, required - continuous)),
                "peak_shortfall_nm": float(max(0.0, required - peak)),
                "continuous_meets_config": bool(continuous >= required),
                "peak_meets_config": bool(peak >= required),
            }
        )
    return rows


def _resolve(model, joint_name):
    joint_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name))
    if joint_id < 0:
        raise ValueError(f"joint {joint_name!r} not found in the supplied model")
    if int(model.jnt_type[joint_id]) != int(mujoco.mjtJoint.mjJNT_HINGE):
        raise ValueError(f"joint {joint_name!r} is not a MuJoCo hinge")
    actuator_name = f"{joint_name}_actuator"
    actuator_id = int(
        mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_ACTUATOR, actuator_name)
    )
    if actuator_id < 0:
        raise ValueError(f"actuator {actuator_name!r} not found in the supplied model")
    if (
        int(model.actuator_trntype[actuator_id]) != int(mujoco.mjtTrn.mjTRN_JOINT)
        or int(model.actuator_trnid[actuator_id, 0]) != joint_id
    ):
        raise ValueError(
            f"actuator {actuator_name!r} does not drive joint {joint_name!r}"
        )
    dof_id = int(model.jnt_dofadr[joint_id])
    if not 0 <= dof_id < int(model.nv):
        raise ValueError(
            f"joint {joint_name!r} dof_id {dof_id} is outside [0, {int(model.nv)})"
        )
    return joint_id, actuator_id, dof_id


def apply_detailed_actuators(model, cfg, scale=1.0):
    """Replace actuator parameters on a loaded model, in memory only.

    Applies the frozen B1 candidate mapping by joint/actuator name:
    forcerange and ctrlrange to +/- candidate peak (times ``scale``),
    ``dof_armature`` to the output-referred datasheet rotor inertia
    (0.0 where B1 publishes none), and ``dof_damping`` to 0.0 (no
    candidate damping in B1). Collision filtering is untouched, so
    robot-robot self-collision remains filtered (R-08 unresolved).

    The MJCF/config files on disk are never modified. Returns ``model``.
    """
    scale = _valid_scale(scale)
    if cfg is None:
        cfg = core.load_config()
    _check_cfg(cfg)
    # Pass 1: resolve and validate every joint before writing anything, so a
    # late failure cannot leave the caller's model half-mutated (atomicity).
    resolved = []
    for joint in cfg["joints"]:
        name = joint["name"]
        joint_id, actuator_id, dof_id = _resolve(model, name)
        candidate = candidate_for_joint(name)
        peak = _checked_peak(candidate["peak_nm"] * scale, name)
        armature = float(candidate["output_referred_armature_kg_m2"])
        if not (np.isfinite(armature) and armature >= 0.0):
            raise ValueError(
                f"candidate armature must be finite and non-negative, "
                f"got {armature!r} for joint {name!r}"
            )
        damping = float(MODELLED_CANDIDATE_DAMPING_NMS_PER_RAD)
        if not (np.isfinite(damping) and damping >= 0.0):
            raise ValueError(
                f"candidate damping must be finite and non-negative, "
                f"got {damping!r} for joint {name!r}"
            )
        if not 0 <= joint_id < int(model.njnt):
            raise ValueError(f"joint {name!r} joint_id {joint_id} is out of range")
        if not 0 <= actuator_id < int(model.nu):
            raise ValueError(
                f"actuator for joint {name!r} actuator_id {actuator_id} is out of range"
            )
        if not 0 <= dof_id < int(model.nv):
            raise ValueError(
                f"joint {name!r} dof_id {dof_id} is outside [0, {int(model.nv)})"
            )
        resolved.append((actuator_id, dof_id, peak, armature, damping))
    if len(resolved) != 25:  # pragma: no cover - guarded by _check_cfg
        raise ValueError("overlay requires exactly 25 joints")
    # Pass 2: all 25 entries validated above; writes cannot fail validation.
    for actuator_id, dof_id, peak, armature, damping in resolved:
        model.actuator_forcerange[actuator_id, 0] = -peak
        model.actuator_forcerange[actuator_id, 1] = peak
        model.actuator_ctrlrange[actuator_id, 0] = -peak
        model.actuator_ctrlrange[actuator_id, 1] = peak
        model.dof_armature[dof_id] = armature
        model.dof_damping[dof_id] = damping
    return model


def load_detailed_model(cfg=None, scale=1.0):
    """Load the canonical MJCF fresh and apply the detailed overlay in memory."""
    cfg = cfg if cfg is not None else core.load_config()
    model = mujoco.MjModel.from_xml_path(str(_REPO_ROOT / MJCF_REL))
    return apply_detailed_actuators(model, cfg, scale=scale)


def load_detailed_residential(cfg=None, scale=1.0):
    """Load the residential-composed model and apply the detailed overlay.

    Composition uses the read-only
    ``simulation/environments/residential.py`` loader; the overlay then
    modifies the compiled in-memory model only.
    """
    cfg = cfg if cfg is not None else core.load_config()
    from simulation.environments.residential import load_residential_environment

    model = load_residential_environment(cfg)
    return apply_detailed_actuators(model, cfg, scale=scale)


def detailed_controller(cfg, model, scale=1.0):
    """StandingController on ``model`` with its torque clip set to candidate peaks.

    ``control/standing.py`` itself is untouched: the controller is built
    normally (config gains/velocity limits/limits) and only its
    ``torque_max`` clip is replaced, in this module, with the scaled
    candidate peaks. Saturation is therefore measured against the real
    candidate limit, not the config requirement.
    """
    controller = standing.StandingController(cfg, model)
    controller.torque_max = candidate_peaks(cfg, scale=scale).copy()
    return controller


def _run_loop(
    model,
    cfg,
    scale=1.0,
    duration_s=10.0,
    impulse_ns=0.0,
    impulse_onset_s=IMPULSE_ONSET_S,
    impulse_duration_s=IMPULSE_DURATION_S,
):
    """Step ``model`` under the detailed joint-PD controller; log standing columns.

    The impulse (when positive) follows the Mission 003 convention in
    ``control/balance.py``: a world-frame +X force on the pelvis body
    (its centre of mass, zero applied moment) of
    ``impulse_ns / impulse_duration_s`` newtons for
    ``impulse_duration_s`` seconds from ``impulse_onset_s``.
    """
    scale = _valid_scale(scale)
    duration_s = _valid_duration_s(duration_s)
    dt = float(model.opt.timestep)
    steps_planned = round(duration_s / dt)

    log = {column: [] for column in standing.LOG_COLUMNS}
    failure_reasons = []
    state_finite = True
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
    integrated_impulse = np.zeros(3, dtype=float)
    active_steps_applied = 0
    both_feet_env_contact_steps = []
    robot_env_nonfoot_contact_steps = []

    if impulse_ns and float(impulse_ns) > 0.0:
        from control import balance

        force_world = balance.disturbance_force(
            float(impulse_ns), 0.0, duration_s=float(impulse_duration_s)
        )
        onset_step = round(float(impulse_onset_s) / dt)
        active_steps_planned = round(float(impulse_duration_s) / dt)
    else:
        balance = None
        force_world = np.zeros(3, dtype=float)
        onset_step = -1
        active_steps_planned = 0

    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    data.xfrc_applied[:] = 0.0
    mujoco.mj_forward(model, data)
    controller = detailed_controller(cfg, model, scale=scale)
    scene = standing._resolve_scene(model)
    pelvis_body = scene["body_pelvis"]
    torso_body = scene["body_torso_link"]
    foot_right_body = scene["body_right_foot_link"]
    foot_left_body = scene["body_left_foot_link"]

    if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
        failure_reasons.append("initial state is non-finite at reset")
        state_finite = False
    else:
        controller.reset(data.qpos)
        initial_xy = np.asarray(data.xpos[pelvis_body], dtype=float)[:2].copy()
        for step_index in range(steps_planned):
            if balance is not None:
                if step_index == onset_step:
                    balance.set_disturbance_wrench(data, pelvis_body, force_world)
                elif step_index == onset_step + active_steps_planned:
                    balance.set_disturbance_wrench(data, pelvis_body, np.zeros(3))
            control = controller.compute(data, dt)
            mujoco.mj_step(model, data)
            steps_completed = step_index + 1
            t = steps_completed * dt

            if balance is not None and onset_step <= step_index < (
                onset_step + active_steps_planned
            ):
                active_steps_applied += 1
                integrated_impulse = integrated_impulse + force_world * dt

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
                failure_reasons.append(
                    f"non-finite simulation state at t={t:.3f} s "
                    f"(step {steps_completed})"
                )
                break

            ctrl = np.asarray(data.ctrl, dtype=float)[controller.act_ids]
            applied = np.asarray(data.actuator_force, dtype=float)[controller.act_ids]
            q_hinge = np.asarray(data.qpos, dtype=float)[controller.qpos_adr]
            qdot_hinge = np.asarray(data.qvel, dtype=float)[controller.dof_adr]
            limits = controller.torque_max

            utilisation_cmd = np.abs(ctrl) / limits
            utilisation_applied = np.abs(applied) / limits
            saturation_steps += int(bool(control["saturated"].any()))
            velocity_limited_steps += int(bool(control["velocity_limited"].any()))

            command_excess = float(max(0.0, np.max(np.abs(ctrl) - limits)))
            applied_excess = float(max(0.0, np.max(np.abs(applied) - limits)))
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
                float(np.max(np.abs(ctrl - applied)))
                if max_commanded_applied_diff_nm is None
                else max(
                    max_commanded_applied_diff_nm,
                    float(np.max(np.abs(ctrl - applied))),
                )
            )
            max_command_utilisation_overall = (
                float(np.max(utilisation_cmd))
                if (max_command_utilisation_overall is None)
                else max(
                    max_command_utilisation_overall,
                    float(np.max(utilisation_cmd)),
                )
            )
            max_applied_utilisation_overall = (
                float(np.max(utilisation_applied))
                if max_applied_utilisation_overall is None
                else max(
                    max_applied_utilisation_overall,
                    float(np.max(utilisation_applied)),
                )
            )
            speed_excess = float(
                max(0.0, np.max(np.abs(qdot_hinge) - controller.velocity_max))
            )
            max_hinge_speed_excess_overall = (
                speed_excess
                if max_hinge_speed_excess_overall is None
                else max(max_hinge_speed_excess_overall, speed_excess)
            )

            limit_violation = float(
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
            right_contact, left_contact, non_foot_contact = standing._contact_flags(
                data, scene
            )
            # Environment contact (any world-body geom, e.g. residential
            # corridor/ramp), distinct from the floor-plane flags above.
            right_env = left_env = nonfoot_env = False
            right_feet = scene["geoms_right_foot_link"]
            left_feet = scene["geoms_left_foot_link"]
            for cidx in range(int(data.ncon)):
                contact = data.contact[cidx]
                cg1, cg2 = int(contact.geom1), int(contact.geom2)
                if int(model.geom_bodyid[cg1]) == 0:
                    env_geom, other = cg1, cg2
                elif int(model.geom_bodyid[cg2]) == 0:
                    env_geom, other = cg2, cg1
                else:
                    continue
                if other in right_feet:
                    right_env = True
                elif other in left_feet:
                    left_env = True
                elif int(env_geom) != scene["floor_geom"]:
                    nonfoot_env = True
            both_feet_env_contact_steps.append(bool(right_env and left_env))
            robot_env_nonfoot_contact_steps.append(bool(nonfoot_env))
            pelvis_pos = np.asarray(data.xpos[pelvis_body], dtype=float)

            log["t_s"].append(float(t))
            log["pelvis_x_m"].append(float(pelvis_pos[0]))
            log["pelvis_y_m"].append(float(pelvis_pos[1]))
            log["pelvis_z_m"].append(float(pelvis_pos[2]))
            log["pelvis_tilt_deg"].append(standing._tilt_deg(data, pelvis_body))
            log["torso_tilt_deg"].append(standing._tilt_deg(data, torso_body))
            log["max_utilisation"].append(
                float(
                    max(
                        np.max(utilisation_cmd),
                        np.max(utilisation_applied),
                    )
                )
            )
            log["max_commanded_torque_nm"].append(float(np.max(np.abs(ctrl))))
            log["max_applied_torque_nm"].append(float(np.max(np.abs(applied))))
            log["right_foot_x_m"].append(float(data.xpos[foot_right_body][0]))
            log["right_foot_y_m"].append(float(data.xpos[foot_right_body][1]))
            log["left_foot_x_m"].append(float(data.xpos[foot_left_body][0]))
            log["left_foot_y_m"].append(float(data.xpos[foot_left_body][1]))
            log["right_foot_contact"].append(bool(right_contact))
            log["left_foot_contact"].append(bool(left_contact))
            log["both_feet_contact"].append(bool(right_contact and left_contact))
            log["non_foot_floor_contact"].append(bool(non_foot_contact))
            log["max_joint_limit_violation_rad"].append(limit_violation)
            log["max_hinge_speed_rad_s"].append(float(np.max(np.abs(qdot_hinge))))
            log["saturation"].append(bool(control["saturated"].any()))
            log["velocity_limited"].append(bool(control["velocity_limited"].any()))
        if steps_completed < steps_planned and state_finite:
            failure_reasons.append(
                f"run stopped after {steps_completed} of {steps_planned} steps"
            )

    return {
        "log": log,
        "controller": controller,
        "dt_s": dt,
        "steps_planned": steps_planned,
        "steps_completed": steps_completed,
        "state_finite": bool(state_finite),
        "failure_reasons": failure_reasons,
        "saturation_steps": saturation_steps,
        "velocity_limited_steps": velocity_limited_steps,
        "initial_xy": initial_xy,
        "max_command_excess_nm": max_command_excess_nm,
        "max_applied_excess_nm": max_applied_excess_nm,
        "max_commanded_applied_diff_nm": max_commanded_applied_diff_nm,
        "max_command_utilisation_overall": max_command_utilisation_overall,
        "max_applied_utilisation_overall": max_applied_utilisation_overall,
        "max_hinge_speed_excess_overall": max_hinge_speed_excess_overall,
        "integrated_impulse_world_ns": integrated_impulse,
        "active_impulse_steps_applied": active_steps_applied,
        "both_feet_env_contact": both_feet_env_contact_steps,
        "robot_env_nonfoot_contact": robot_env_nonfoot_contact_steps,
    }


def run_detailed_standing(model, cfg=None, scale=1.0):
    """10 s standing on a detailed model, evaluated on the standing 18 criteria.

    Same metrics/criteria machinery as ``control.standing.run_standing``
    (which loads the canonical model itself and therefore cannot be used
    unchanged here); torque utilisation/excess are measured against the
    scaled candidate peaks. The result is reported exactly, pass or fail.
    """
    cfg = cfg if cfg is not None else core.load_config()
    run = _run_loop(
        model,
        cfg,
        scale=scale,
        duration_s=float(standing.STANDING_CRITERIA["duration_s"]),
    )
    nominal = core.root_height_offset(cfg)
    metrics = standing._compute_metrics(
        log=run["log"],
        cfg=cfg,
        nominal=nominal,
        dt=run["dt_s"],
        steps_planned=run["steps_planned"],
        steps_completed=run["steps_completed"],
        state_finite=run["state_finite"],
        failure_reasons=run["failure_reasons"],
        saturation_steps=run["saturation_steps"],
        velocity_limited_steps=run["velocity_limited_steps"],
        initial_xy=run["initial_xy"],
        max_command_excess_nm=run["max_command_excess_nm"],
        max_applied_excess_nm=run["max_applied_excess_nm"],
        max_commanded_applied_diff_nm=run["max_commanded_applied_diff_nm"],
        max_command_utilisation_overall=run["max_command_utilisation_overall"],
        max_applied_utilisation_overall=run["max_applied_utilisation_overall"],
        max_hinge_speed_excess_overall=run["max_hinge_speed_excess_overall"],
    )
    criteria = standing.evaluate_criteria(metrics, cfg)
    failure_reasons = list(run["failure_reasons"])
    passed = bool(
        run["state_finite"]
        and run["steps_completed"] == run["steps_planned"]
        and criteria
        and all(row["passed"] for row in criteria)
    )
    if not passed and not failure_reasons:
        failure_reasons = [
            f"criterion failed: {row['name']}" for row in criteria if not row["passed"]
        ]
        metrics["failure_reasons"] = list(failure_reasons)
    return {
        "passed": passed,
        "simulation_ok": bool(run["state_finite"]),
        "state_finite": bool(run["state_finite"]),
        "failure_reasons": list(failure_reasons),
        "metrics": metrics,
        "criteria": criteria,
        "controller": {
            "kp_scale": 1.0,
            "kv_scale": 1.0,
            "torque_limit_source": "candidate_peak",
            "actuator_scale": float(scale),
        },
        "actuator_scale": float(scale),
        "log": run["log"],
    }


def run_detailed_residential(model, cfg=None, scale=1.0, duration_s=2.0):
    """Step a residential-composed detailed model for ``duration_s`` (default 2 s).

    Reports finiteness and the both-feet floor-contact fraction over the
    whole run. No pass threshold is frozen for this check; the measured
    fraction is reported as-is.
    """
    cfg = cfg if cfg is not None else core.load_config()
    duration_s = _valid_duration_s(duration_s)
    run = _run_loop(model, cfg, scale=scale, duration_s=duration_s)
    log = run["log"]
    both = np.asarray(log["both_feet_contact"], dtype=bool)
    fraction = float(np.mean(both)) if both.size else None
    both_env = np.asarray(run["both_feet_env_contact"], dtype=bool)
    fraction_env = float(np.mean(both_env)) if both_env.size else None
    return {
        "state_finite": bool(run["state_finite"]),
        "steps_planned": run["steps_planned"],
        "steps_completed": run["steps_completed"],
        "duration_s": float(duration_s),
        "both_feet_contact_fraction": fraction,
        "both_feet_floor_contact_fraction": fraction,
        "both_feet_environment_contact_fraction": fraction_env,
        "non_foot_environment_contact_steps": int(
            np.sum(np.asarray(run["robot_env_nonfoot_contact"], dtype=bool))
        ),
        "non_foot_floor_contact_steps": int(
            np.sum(np.asarray(log["non_foot_floor_contact"], dtype=bool))
        ),
        "failure_reasons": list(run["failure_reasons"]),
        "actuator_scale": float(scale),
        "log": log,
    }


def run_detailed_impulse_recovery(model, cfg=None, scale=1.0):
    """Frozen 15 N s pelvis impulse test: joint-PD standing to t=12 s.

    At t=2.0 s a 15 N s +X impulse is applied at pelvis COM height
    (300 N for 0.05 s via ``xfrc_applied``, zero moment -- the Mission
    003 ``control/balance.py`` convention) while the joint-PD standing
    controller holds the zero pose. PASS iff, exactly as frozen in the
    module constants: pelvis_z in [0.880, 0.920] m at the end, max tilt
    (pelvis and torso) in the final 2 s <= 5 deg, both-feet contact
    >= 95% of final-2 s steps, and non-foot floor contact == 0 steps in
    the final 2 s. Thresholds are never adjusted after a run.
    """
    cfg = cfg if cfg is not None else core.load_config()
    run = _run_loop(
        model,
        cfg,
        scale=scale,
        duration_s=IMPULSE_TRIAL_DURATION_S,
        impulse_ns=IMPULSE_N_S,
        impulse_onset_s=IMPULSE_ONSET_S,
        impulse_duration_s=IMPULSE_DURATION_S,
    )
    log = run["log"]
    t = np.asarray(log["t_s"], dtype=float)
    final_lo = IMPULSE_TRIAL_DURATION_S - IMPULSE_FINAL_WINDOW_S
    final = (t >= final_lo - 1e-9) & (t <= IMPULSE_TRIAL_DURATION_S + 1e-9)

    def _max_or_none(values):
        arr = np.asarray(values, dtype=float)[final] if t.size else np.array([])
        return float(np.max(arr)) if arr.size and np.all(np.isfinite(arr)) else None

    pelvis_z_final = (
        float(np.asarray(log["pelvis_z_m"], dtype=float)[-1]) if t.size else None
    )
    if pelvis_z_final is not None and not np.isfinite(pelvis_z_final):
        pelvis_z_final = None
    pelvis_tilt_final = _max_or_none(log["pelvis_tilt_deg"])
    torso_tilt_final = _max_or_none(log["torso_tilt_deg"])
    tilt_candidates = [
        v for v in (pelvis_tilt_final, torso_tilt_final) if v is not None
    ]
    max_tilt_final = max(tilt_candidates) if len(tilt_candidates) == 2 else None
    both_final = (
        float(np.mean(np.asarray(log["both_feet_contact"], dtype=bool)[final]))
        if np.any(final)
        else None
    )
    non_foot_final = (
        int(np.sum(np.asarray(log["non_foot_floor_contact"], dtype=bool)[final]))
        if np.any(final)
        else None
    )
    z_lo, z_hi = IMPULSE_PELVIS_Z_RANGE_M
    checks = {
        "pelvis_z_final_in_range": bool(
            pelvis_z_final is not None and z_lo <= pelvis_z_final <= z_hi
        ),
        "max_tilt_final_2s_at_most_5deg": bool(
            max_tilt_final is not None and max_tilt_final <= IMPULSE_MAX_TILT_FINAL_DEG
        ),
        "both_feet_final_2s_at_least_95pct": bool(
            both_final is not None and both_final >= IMPULSE_BOTH_FEET_FRACTION_FINAL
        ),
        "non_foot_floor_contact_final_2s_zero": bool(
            non_foot_final is not None
            and non_foot_final <= IMPULSE_NON_FOOT_STEPS_FINAL
        ),
        "state_finite_and_steps_completed": bool(
            run["state_finite"] and run["steps_completed"] == run["steps_planned"]
        ),
    }
    passed = bool(all(checks.values()))
    return {
        "passed": passed,
        "checks": checks,
        "impulse_ns": IMPULSE_N_S,
        "impulse_onset_s": IMPULSE_ONSET_S,
        "impulse_duration_s": IMPULSE_DURATION_S,
        "integrated_impulse_world_ns": [
            float(v) for v in run["integrated_impulse_world_ns"]
        ],
        "integrated_impulse_magnitude_ns": float(
            np.linalg.norm(run["integrated_impulse_world_ns"])
        ),
        "trial_duration_s": IMPULSE_TRIAL_DURATION_S,
        "steps_planned": run["steps_planned"],
        "steps_completed": run["steps_completed"],
        "state_finite": bool(run["state_finite"]),
        "pelvis_z_final_m": pelvis_z_final,
        "pelvis_z_range_m": [float(z_lo), float(z_hi)],
        "pelvis_max_tilt_final_2s_deg": pelvis_tilt_final,
        "torso_max_tilt_final_2s_deg": torso_tilt_final,
        "max_tilt_final_2s_deg": max_tilt_final,
        "both_feet_contact_fraction_final_2s": both_final,
        "non_foot_floor_contact_steps_final_2s": non_foot_final,
        "failure_reasons": list(run["failure_reasons"]),
        "actuator_scale": float(scale),
        "log": log,
    }


__all__ = [
    "AK10_9_BACKLASH_DEG_UNMODELLED_GAP",
    "AK80_9_JOINTS",
    "IMPULSE_BOTH_FEET_FRACTION_FINAL",
    "IMPULSE_DURATION_S",
    "IMPULSE_FINAL_WINDOW_S",
    "IMPULSE_MAX_TILT_FINAL_DEG",
    "IMPULSE_NON_FOOT_STEPS_FINAL",
    "IMPULSE_N_S",
    "IMPULSE_ONSET_S",
    "IMPULSE_PELVIS_Z_RANGE_M",
    "IMPULSE_TRIAL_DURATION_S",
    "MODELLED_BACKLASH_RAD",
    "MODELLED_CANDIDATE_DAMPING_NMS_PER_RAD",
    "apply_detailed_actuators",
    "candidate_for_joint",
    "candidate_peaks",
    "detailed_controller",
    "load_detailed_model",
    "load_detailed_residential",
    "run_detailed_impulse_recovery",
    "run_detailed_residential",
    "run_detailed_standing",
    "torque_shortfall_report",
]
