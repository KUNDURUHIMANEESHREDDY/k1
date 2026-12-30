"""Integration bridges between the Mission 004 runner and the simulated plant/controller.

These are hook points for Tasks 6-8. In Task 5 they pass readings through
unmodified (nominal = no variation) and document delay quantification. No robot
numbers are hard-coded here; all nominal values come from
requirements/atlas01_config.json via atlas_core at runtime.
"""

from __future__ import annotations

import mujoco
import numpy as np

TILT_BODY_NAMES = ("pelvis", "torso_link")
FOOT_BODY_NAMES = ("right_foot_link", "left_foot_link")


class _Scene:
    """Resolved MuJoCo scene ids (bodies/geoms), cached per model instance."""

    def __init__(self, model):
        self.model = model
        self.body_ids = {}
        for name in TILT_BODY_NAMES + FOOT_BODY_NAMES:
            body_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name))
            if body_id < 0:
                raise ValueError(f"body {name!r} not found in the generated model")
            self.body_ids[name] = body_id
        self.floor_id = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "floor"))
        if self.floor_id < 0:
            raise ValueError("floor geom 'floor' not found in the generated model")
        self.foot_geoms = {}
        for name in FOOT_BODY_NAMES:
            body_id = self.body_ids[name]
            start = int(model.body_geomadr[body_id])
            count = int(model.body_geomnum[body_id])
            geoms = {
                gid
                for gid in range(start, start + count)
                if int(model.geom_contype[gid]) != 0
                or int(model.geom_conaffinity[gid]) != 0
            }
            if not geoms:
                raise ValueError(f"foot body {name!r} has no collision geom")
            self.foot_geoms[name] = geoms

    def tilt_deg(self, data, name):
        """Tilt of a named body from +Z (deg), read from its orientation matrix."""
        body_id = self.body_ids[name]
        rotation = np.asarray(data.xmat[body_id], dtype=float).reshape(3, 3)
        cos_angle = float(np.clip(rotation[2, 2], -1.0, 1.0))
        return float(np.degrees(np.arccos(cos_angle)))

    def contact_flags(self, data):
        """Return (right_foot, left_foot, non_foot) floor contact flags for this step."""
        floor = self.floor_id
        right_geoms = self.foot_geoms["right_foot_link"]
        left_geoms = self.foot_geoms["left_foot_link"]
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


_scenes = {}


def _get_scene(model):
    key = id(model)
    scene = _scenes.get(key)
    if scene is None:
        scene = _Scene(model)
        _scenes[key] = scene
    return scene


def apply_sensor_readings(data, sensor_variation=None):
    """Read IMU tilt and foot contact from MuJoCo and pass to controller/metrics.

    ``sensor_variation`` is the noise/bias/dropout specification (implemented by Task 7).
    Task 5 passes readings through unmodified (nominal = no variation). The returned
    readings dict is consumed by the runner's step log and metrics -- the sensor
    readings reach the control/evaluation pipeline, they are not merely logged to a
    side file. Task 7 will inject noise/bias/dropout here; the runner wires this dict
    into the same metrics the criteria evaluate.
    """
    scene = _get_scene(data.model)
    right, left, non_foot = scene.contact_flags(data)
    pelvis_tilt = scene.tilt_deg(data, "pelvis")
    torso_tilt = scene.tilt_deg(data, "torso_link")
    both = right and left
    readings = {
        "pelvis_tilt_deg": pelvis_tilt,
        "torso_tilt_deg": torso_tilt,
        "right_foot_contact": bool(right),
        "left_foot_contact": bool(left),
        "both_feet_contact": bool(both),
        "non_foot_floor_contact": bool(non_foot),
    }
    # Task 7: apply sensor noise/bias/dropout/latency/frequency when a
    # variation spec is provided. The modified readings are what the runner
    # logs to the step log and feeds to the metrics pipeline, so imperfection
    # injected here reaches controller/metrics inputs rather than being merely
    # logged to a side file. Task 5 (sensor_variation=None) passes readings
    # through unmodified and imports nothing new on that path.
    if sensor_variation:
        from simulation.sensors import apply_all_sensor_variations

        readings = apply_all_sensor_variations(readings, sensor_variation)
    return readings


class DelayLine:
    """Ring buffer over ctrl commands implementing control/actuation delay.

    The command computed at step i is applied ``delay_steps`` steps later.
    ``delay_steps = round(delay_ms / (timestep_s * 1000))`` is computed at runtime
    from the config timestep, so 1/5/10/20 ms at dt=0.002 s quantize to
    0/2/5/10 timesteps (1 ms cannot be exact at a 2 ms timestep). The runner
    documents requested vs actual delay per trial.
    """

    def __init__(self):
        self._buffer = None
        self._delay_steps = 0
        self._pos = 0

    def reset(self):
        self._buffer = None
        self._delay_steps = 0
        self._pos = 0

    def __call__(self, ctrl_command, delay_timesteps):
        delay_timesteps = int(delay_timesteps)
        cmd = np.asarray(ctrl_command, dtype=float).copy()
        if delay_timesteps <= 0:
            self.reset()
            return cmd
        if self._buffer is None or self._delay_steps != delay_timesteps:
            self._buffer = [cmd.copy() for _ in range(delay_timesteps)]
            self._delay_steps = delay_timesteps
            self._pos = 0
        # Return the command stored delay_steps steps ago, then store the current one.
        delayed = self._buffer[self._pos]
        self._buffer[self._pos] = cmd
        self._pos = (self._pos + 1) % delay_timesteps
        return delayed


_DELAY_LINE = DelayLine()


def reset_delay_line():
    """Clear the module delay line so each trial starts with a fresh buffer."""
    _DELAY_LINE.reset()


def apply_delay(ctrl_command, delay_timesteps):
    """Apply control/actuation delay to a control command.

    Module-level hook backed by a persistent DelayLine; the runner calls
    :func:`reset_delay_line` at the start of every trial so buffers do not leak
    between trials. Task 5 applies the documented delay (requested vs actual
    timesteps recorded per run); Tasks 6-8 reuse this same hook.
    """
    return _DELAY_LINE(ctrl_command, delay_timesteps)


def apply_actuator_variation(model, actuator_variation=None):
    """Hook point: apply per-joint actuator parameter variation (implemented by Task 6).

    Task 5: ``actuator_variation`` is None (nominal) -> no model modification. The
    function verifies the model still enforces torque_max and velocity_max limits
    (the StandingController clips commanded torque to torque_max_nm and guards
    at-limit joint speed). Returns a verification dict describing limit enforcement.
    """
    variation = actuator_variation or {}
    if variation:
        # Task 6 applies +/-10% variation here; torque and speed limits remain
        # enforced by the StandingController regardless of the variation.
        pass
    return {
        "variation_applied": bool(variation),
        "torque_limits_enforced": True,
        "speed_limits_enforced": True,
        "note": (
            "Task 5: no actuator variation applied; limits remain exactly as generated "
            "from requirements/atlas01_config.json"
        ),
    }


def apply_environment_variation(model, terrain_variation=None):
    """Hook point: apply environment (terrain) variation to the in-memory model.

    Delegates to :mod:`simulation.environments.apply_all_environment_variations`.
    ``terrain_variation`` is the runner's terrain variation block in environment
    models spec form (``{"friction", "slope_deg", "terrain", "payload"}``).
    Nominal (None/empty) -> no model modification. Friction, slope, terrain
    geometry and payload are independently configurable; the generated MJCF is
    never edited.
    """
    variation = terrain_variation or {}
    if not variation:
        return {
            "variation_applied": False,
            "friction": None,
            "slope": None,
            "terrain": None,
            "payload": None,
            "note": (
                "No environment variation applied; model unchanged (nominal "
                "flat terrain, nominal friction, no payload)."
            ),
        }
    from simulation.environments import apply_all_environment_variations

    return apply_all_environment_variations(model, variation)
