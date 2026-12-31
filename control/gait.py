"""ATLAS-01 gait controller: Anim_Walk leg pattern -> per-step leg targets (M10).

Simulated walking pattern only. Not physical validation: forward motion, if
any, must emerge from stance-foot friction in MuJoCo under
``StandingController.target_rad`` writes (see ``simulation.mannequin_bridge
.run_walk``); this module only produces deterministic target angles from a
phase clock. No wall clock and no randomness are used anywhere here.

Pattern source
--------------
Leg angles come from the ``Anim_Walk`` rows of
``presentation/black-mannequin/exports/joint_dump.csv`` converted with the
bridge ``bone_quat_to_joint_angle`` / ``BLENDER_AXIS_SIGN`` mapping (the
leg entries of that table: hip pitch forward swing = -local X, knee flexion
= +local X, ankle pitch toe-up = -local X, mirrored roll/yaw signs for the
left leg; same Blender->robot frame mapping as R8). The conversion itself
stays in the bridge; :meth:`GaitController.from_walk_csv` builds the pattern
through it via a lazy import (the bridge imports this module, so a top-level
import here would be circular).

Timeline / ramps
----------------
``reset()`` starts the clock at t=0 with amplitude 0, ramping linearly to
``amplitude_scale`` over ``ramp_up_s``. ``begin_stop()`` starts a linear
ramp-down to zero over ``ramp_down_s``; once amplitude reaches zero the phase
clock freezes (targets stay at the standing zero). Phase advances by
``stride_frequency_hz * dt`` cycles while running or ramping down.

Each target is ``amplitude * scale * pattern(phase)`` per joint group
(hip/knee/ankle pitch or hip yaw/ankle roll), optionally blended toward a
flat-foot ankle target (``ankle_flat_scale``: 0 = clip ankle, 1 = ankle =
-(hip_pitch - knee_pitch) of the scaled targets, i.e. foot flat to the
ground), and clamped to ``joint_limits`` when supplied. Missing joints in
the pattern produce zero targets.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
for _dir in (_REPO_ROOT, _SCRIPTS_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

LEG_JOINTS = (
    "right_hip_yaw",
    "right_hip_roll",
    "right_hip_pitch",
    "right_knee_pitch",
    "right_ankle_pitch",
    "right_ankle_roll",
    "left_hip_yaw",
    "left_hip_roll",
    "left_hip_pitch",
    "left_knee_pitch",
    "left_ankle_pitch",
    "left_ankle_roll",
)

_SIDES = ("right", "left")


def _phases_and_angles(times, angles, cycle_duration_s):
    """Normalized [0, 1] phase samples with a wrapped loop point appended."""
    t = np.asarray(times, dtype=float).reshape(-1)
    a = np.asarray(angles, dtype=float).reshape(-1)
    if t.shape != a.shape or t.size == 0:
        raise ValueError("pattern times/angles must be non-empty and equally long")
    if not (np.all(np.isfinite(t)) and np.all(np.isfinite(a))):
        raise ValueError("pattern times/angles must be finite")
    if cycle_duration_s is None:
        if t.size >= 2:
            frame_dt = float(np.median(np.diff(t)))
            if frame_dt <= 0.0:
                raise ValueError("pattern times must be strictly increasing")
            period = float(t[-1] - t[0]) + frame_dt
        else:
            period = 1.0
    else:
        period = float(cycle_duration_s)
    if period <= 0.0:
        raise ValueError(f"cycle duration must be positive, got {period}")
    phases = (t - t[0]) / period
    if phases[-1] < 1.0 - 1e-9:
        phases = np.concatenate([phases, [1.0]])
        a = np.concatenate([a, a[:1]])
    return phases, a, period


class GaitController:
    """Phase-clocked leg target generator from a converted walk pattern.

    ``walk_angles`` maps a leg joint name to ``(times_s, angles_rad)`` samples
    of one looped cycle (e.g. produced from Anim_Walk by the bridge). State
    (``time_s``, ``phase_cycles``, ``amplitude``, ``stopping``, ``stopped``)
    is inspectable for tests; call :meth:`advance` once per sim step or set
    state via :meth:`reset` / :meth:`begin_stop`.
    """

    def __init__(
        self,
        walk_angles,
        *,
        joint_limits=None,
        cycle_duration_s=None,
        stride_frequency_hz=1.0,
        phase_offset_cycles=0.0,
        ramp_up_s=0.5,
        ramp_down_s=0.5,
        amplitude_scale=1.0,
        hip_pitch_scale=1.0,
        knee_pitch_scale=1.0,
        ankle_pitch_scale=1.0,
        yaw_roll_scale=1.0,
        ankle_flat_scale=0.0,
    ):
        if not walk_angles:
            raise ValueError("walk_angles must contain at least one leg joint pattern")
        unknown = sorted(set(walk_angles) - set(LEG_JOINTS))
        if unknown:
            raise ValueError(f"walk_angles keys must be leg joints, got {unknown}")
        self.stride_frequency_hz = float(stride_frequency_hz)
        if self.stride_frequency_hz <= 0.0:
            raise ValueError("stride_frequency_hz must be positive")
        self.phase_offset_cycles = float(phase_offset_cycles)
        self.ramp_up_s = float(ramp_up_s)
        self.ramp_down_s = float(ramp_down_s)
        if self.ramp_up_s < 0.0 or self.ramp_down_s < 0.0:
            raise ValueError("ramp durations must be non-negative")
        self.amplitude_scale = float(amplitude_scale)
        self.hip_pitch_scale = float(hip_pitch_scale)
        self.knee_pitch_scale = float(knee_pitch_scale)
        self.ankle_pitch_scale = float(ankle_pitch_scale)
        self.yaw_roll_scale = float(yaw_roll_scale)
        self.ankle_flat_scale = float(ankle_flat_scale)
        self.joint_limits = {
            name: (float(lo), float(hi))
            for name, (lo, hi) in (joint_limits or {}).items()
        }
        self._pattern = {}
        periods = []
        for name, (times, angles) in walk_angles.items():
            phases, values, period = _phases_and_angles(
                times, angles, cycle_duration_s
            )
            self._pattern[name] = (phases, values)
            periods.append(period)
        self.cycle_duration_s = float(periods[0])
        self.reset()

    @classmethod
    def from_walk_csv(cls, clip_csv, cfg, clip_name="Anim_Walk", **kwargs):
        """Build a GaitController from a joint_dump.csv clip via the bridge.

        Lazy bridge import: the bridge imports this module at its top level,
        so importing it here at module load would be circular.
        """
        from simulation.mannequin_bridge import _clip_joint_angles, load_clip_csv

        clips = load_clip_csv(clip_csv)
        walk_angles = {
            joint: _clip_joint_angles(clips, clip_name, joint, cfg)
            for joint in LEG_JOINTS
        }
        limits = {
            joint["name"]: tuple(float(v) for v in joint["limit_rad"])
            for joint in cfg["joints"]
            if joint["name"] in LEG_JOINTS
        }
        kwargs.setdefault("joint_limits", limits)
        return cls(walk_angles, **kwargs)

    def reset(self):
        self.time_s = 0.0
        self.phase_cycles = 0.0
        self._stop_start_s = None
        self._frozen_phase_cycles = None

    @property
    def phase(self):
        """Current gait phase as a fraction of a cycle, in [0, 1)."""
        total = self.phase_offset_cycles + self.phase_cycles
        return float(total - np.floor(total))

    @property
    def stopping(self):
        return self._stop_start_s is not None and not self.stopped

    @property
    def stopped(self):
        if self._stop_start_s is None:
            return False
        if self.ramp_down_s <= 0.0:
            return True
        return self.time_s - self._stop_start_s >= self.ramp_down_s

    @property
    def amplitude(self):
        if self._stop_start_s is not None:
            if self.ramp_down_s <= 0.0:
                return 0.0
            frac = 1.0 - (self.time_s - self._stop_start_s) / self.ramp_down_s
            return float(self.amplitude_scale * max(0.0, frac))
        if self.ramp_up_s <= 0.0:
            return float(self.amplitude_scale)
        return float(self.amplitude_scale * min(1.0, self.time_s / self.ramp_up_s))

    def begin_stop(self):
        """Start the ramp-down to zero from the current clock time."""
        if self._stop_start_s is None:
            self._stop_start_s = float(self.time_s)

    def _group_scale(self, joint_name):
        if joint_name.endswith("hip_pitch"):
            return self.hip_pitch_scale
        if joint_name.endswith("knee_pitch"):
            return self.knee_pitch_scale
        if joint_name.endswith("ankle_pitch"):
            return self.ankle_pitch_scale
        return self.yaw_roll_scale

    def pattern_targets(self, phase_cycles, amplitude):
        """Pure pattern evaluation: scaled/clamped targets at a phase/amp."""
        frac = float(phase_cycles - np.floor(phase_cycles))
        amp = float(amplitude)
        raw = {}
        for joint in LEG_JOINTS:
            entry = self._pattern.get(joint)
            if entry is None:
                raw[joint] = 0.0
            else:
                phases, values = entry
                raw[joint] = float(np.interp(frac, phases, values))
        out = {}
        for joint in LEG_JOINTS:
            out[joint] = amp * self._group_scale(joint) * raw[joint]
        if self.ankle_flat_scale:
            s = self.ankle_flat_scale
            for side in _SIDES:
                hip = out[f"{side}_hip_pitch"]
                knee = out[f"{side}_knee_pitch"]
                flat = -(hip - knee)
                key = f"{side}_ankle_pitch"
                out[key] = out[key] + s * (flat - out[key])
        for joint, (lo, hi) in self.joint_limits.items():
            if joint in out:
                out[joint] = float(np.clip(out[joint], lo, hi))
        return out

    def targets(self):
        """Leg targets (dict over all 12 leg joints) at the current state."""
        return self.pattern_targets(
            self.phase_offset_cycles + self.phase_cycles, self.amplitude
        )

    def advance(self, dt):
        """Advance the clock by one sim step and return the new targets."""
        dt = float(dt)
        if dt <= 0.0:
            raise ValueError(f"dt must be positive, got {dt}")
        was_stopped = self.stopped
        self.time_s += dt
        if not was_stopped:
            self.phase_cycles += self.stride_frequency_hz * dt
            if self.stopped:
                self._frozen_phase_cycles = float(self.phase_cycles)
        if self._frozen_phase_cycles is not None:
            self.phase_cycles = self._frozen_phase_cycles
        return self.targets()
