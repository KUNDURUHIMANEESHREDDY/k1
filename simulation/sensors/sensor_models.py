"""Configurable sensor imperfection models for ATLAS-01 (Mission 004, Task 7).

Applies noise, bias, dropout, latency and update-rate (frequency) imperfections
to sensor readings (IMU tilt, foot contact, camera) produced by the bridge hook
``experiments.runner.controller_bridge.apply_sensor_readings``. Imperfection
parameters come from the variation specification at runtime; nominal sensor
placements come from requirements/atlas01_config.json. No robot parameter is
hard-coded and no manufacturer specification is used: every sensor value is
provisional with an explicit replacement trigger.

The modified readings are exactly what the runner logs to the step log and feeds
to the metrics pipeline, so imperfection injected here reaches controller/metrics
inputs rather than being merely logged to a side file.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_SCRIPTS_DIR = _REPO_ROOT / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core

DISTRIBUTIONS = ("gaussian", "uniform")

_NUMERIC = (int, float)


def load_config():
    """Load the canonical robot config (single source of truth)."""
    return core.load_config()


def _sensors(cfg):
    return list(cfg.get("sensors", []))


def _sensor_reading_map(cfg):
    """Map each config-declared sensor to the reading key(s) it produces.

    The bridge exposes ``pelvis_tilt_deg`` and ``torso_tilt_deg`` (tilt) and the
    per-foot contact booleans. The torso IMU is the tilt reference and covers
    both tilt channels reported by the bridge. Foot contacts map to their
    per-foot boolean. Cameras are vision sensors and expose no numeric reading in
    this bridge, so they map to an empty list.
    """
    side_to_reading = {"left": "left_foot_contact", "right": "right_foot_contact"}
    mapping = {}
    for sensor in _sensors(cfg):
        name = sensor["name"]
        kind = sensor["type"]
        if kind == "imu":
            mapping[name] = ["pelvis_tilt_deg", "torso_tilt_deg"]
        elif kind == "foot_contact":
            side = "left" if "left" in name else "right"
            mapping[name] = [side_to_reading[side]]
        else:
            mapping[name] = []
    return mapping


def _resolve_readings(sensor_name, readings, sensor_map):
    """Resolve a variation-spec key to the reading key(s) it affects.

    The key may be a sensor name (resolved through ``sensor_map``) or a reading
    key already present in ``readings`` (applied directly). Returns the affected
    reading keys that exist in ``readings``.
    """
    if sensor_name in readings:
        return [sensor_name]
    if sensor_name in sensor_map:
        return [key for key in sensor_map[sensor_name] if key in readings]
    raise ValueError(
        f"unknown sensor or reading {sensor_name!r} in variation spec; "
        f"known sensors: {sorted(sensor_map)}"
    )


def _is_numeric(value):
    return isinstance(value, _NUMERIC) and not isinstance(value, bool)


def _effective_std(sub_spec):
    """Resolve the numeric noise std from a sub-spec.

    ``std`` is used directly when present; otherwise ``nominal_std * multiplier``
    (1x/2x/5x referencing a nominal std). All values come from the variation
    spec, never hard-coded.
    """
    if "std" in sub_spec:
        std = float(sub_spec["std"])
    else:
        std = float(sub_spec["nominal_std"]) * float(sub_spec.get("multiplier", 1.0))
    if not np.isfinite(std) or std <= 0.0:
        raise ValueError(f"noise std must be a finite positive number, got {std!r}")
    return std


def _flat_key(spec, key):
    return bool(spec) and key in spec


def _require_units(sub_spec, sensor_name, kind):
    units = sub_spec.get("units")
    if not isinstance(units, str) or not units.strip():
        raise ValueError(
            f'{kind} spec for {sensor_name!r} must declare a non-empty "units" string'
        )
    return units


_PROVENANCE = {
    "classification": "provisional",
    "basis": (
        "assumed sensor imperfection parameters (noise distribution/std/units, "
        "bias, update rate, dropout); no supplier data, no manufacturer "
        "specification, assumed design placeholders only"
    ),
    "supplier_data": False,
    "replacement_trigger": (
        "Replace with supplier-measured sensor parameters once hardware is "
        "selected. Config status is PROVISIONAL_DIGITAL_PROTOTYPE; no "
        "manufacturer specification exists for any sensor parameter."
    ),
    "source": (
        "requirements/atlas01_config.json sensors block (placements) plus the "
        "runtime variation_spec (imperfection parameters)"
    ),
}


def sensor_provenance():
    """Return the provenance classification for sensor values.

    Sensor values are provisional: no supplier data exists, with an explicit
    replacement trigger.
    """
    return dict(_PROVENANCE)


def _noise_value(rng, distribution, std):
    if distribution == "gaussian":
        return float(rng.normal(0.0, std))
    return float(rng.uniform(-std, std))


def _noise_entries(noise_spec):
    """Normalise a noise spec to a list of (sensor_name, sub-spec) entries.

    A flat spec (top-level ``distribution``/``std``) applies to every numeric
    reading and is represented with sensor_name ``None``. Otherwise each top-level
    key is a sensor name.
    """
    if not noise_spec:
        return []
    if _flat_key(noise_spec, "distribution") or _flat_key(noise_spec, "std"):
        return [(None, dict(noise_spec))]
    return [(name, sub) for name, sub in noise_spec.items() if isinstance(sub, dict)]


def apply_sensor_noise(readings, noise_spec, *, seed=None, rng=None):
    """Add noise to numeric sensor readings.

    ``noise_spec`` is either per-sensor ``{sensor_name: {distribution, std,
    units}}`` or a flat ``{distribution, std, units}`` applied to every numeric
    reading. ``distribution`` is ``"gaussian"`` (zero-mean, std = ``std``) or
    ``"uniform"`` (zero-mean, uniform in ``[-std, +std]``). ``std`` is the
    numeric noise standard deviation in the declared ``units``; alternatively
    ``nominal_std`` with a ``multiplier`` resolves to ``nominal_std * multiplier``.

    Returns a new readings dict; the input is not mutated.
    """
    if rng is None:
        rng = (
            np.random.default_rng(seed) if seed is not None else np.random.default_rng()
        )
    out = dict(readings)
    sensor_map = _sensor_reading_map(load_config())

    for sensor_name, sub in _noise_entries(noise_spec):
        distribution = sub["distribution"]
        std = _effective_std(sub)
        _require_units(
            sub, sensor_name if sensor_name is not None else "<flat>", "noise"
        )
        if distribution not in DISTRIBUTIONS:
            raise ValueError(
                f"unsupported noise distribution {distribution!r}; allowed: {DISTRIBUTIONS}"
            )
        if sensor_name is None:
            targets = [
                reading
                for reading, value in out.items()
                if not reading.startswith("_") and _is_numeric(value)
            ]
        else:
            targets = _resolve_readings(sensor_name, out, sensor_map)
        for reading in targets:
            value = out.get(reading)
            if not _is_numeric(value):
                continue
            out[reading] = float(value) + _noise_value(rng, distribution, std)
    return out


def apply_sensor_bias(readings, bias_spec):
    """Add a bias offset to numeric sensor readings.

    ``bias_spec`` is either per-sensor ``{sensor_name: {bias, units}}`` or a flat
    ``{bias, units}`` applied to every numeric reading. Returns a new readings
    dict; the input is not mutated.
    """
    out = dict(readings)
    sensor_map = _sensor_reading_map(load_config())

    if not bias_spec:
        return out
    if isinstance(bias_spec, _NUMERIC) and not isinstance(bias_spec, bool):
        # Schema-valid flat-number bias applied to every numeric reading.
        bias = float(bias_spec)
        targets = [
            reading
            for reading, value in out.items()
            if not reading.startswith("_") and _is_numeric(value)
        ]
        for reading in targets:
            out[reading] = float(out[reading]) + bias
        return out
    if _flat_key(bias_spec, "bias"):
        sub = dict(bias_spec)
        bias = float(sub["bias"])
        _require_units(sub, "<flat>", "bias")
        targets = [
            reading
            for reading, value in out.items()
            if not reading.startswith("_") and _is_numeric(value)
        ]
    else:
        targets = []
        entries = []
        for sensor_name, sub in bias_spec.items():
            if not isinstance(sub, dict):
                raise TypeError(
                    f"bias spec for {sensor_name!r} must be a dict, got "
                    f"{type(sub).__name__}"
                )
            entries.append((sensor_name, sub))
        for sensor_name, sub in entries:
            bias = float(sub["bias"])
            _require_units(sub, sensor_name, "bias")
            targets.extend(_resolve_readings(sensor_name, out, sensor_map))
    for reading in targets:
        value = out.get(reading)
        if not _is_numeric(value):
            continue
        out[reading] = float(value) + bias
    return out


def apply_sensor_dropout(readings, dropout_spec, *, seed=None, rng=None):
    """Randomly drop readings with the configured probability.

    Boolean (contact) readings become ``False`` (contact lost); numeric readings
    become NaN. Every dropout is recorded in ``out["_dropout_events"]`` so drops
    are never silent. Returns a new readings dict; the input is not mutated.
    """
    if rng is None:
        rng = (
            np.random.default_rng(seed) if seed is not None else np.random.default_rng()
        )
    out = dict(readings)
    events = list(out.get("_dropout_events", []))
    sensor_map = _sensor_reading_map(load_config())

    if not dropout_spec:
        out["_dropout_events"] = events
        return out
    if _flat_key(dropout_spec, "dropout_probability"):
        sub = dict(dropout_spec)
        probability = float(sub["dropout_probability"])
        if not 0.0 <= probability <= 1.0:
            raise ValueError(
                f"dropout probability must be in [0, 1], got {probability!r}"
            )
        targets = [
            reading
            for reading, value in out.items()
            if not reading.startswith("_") and value is not None
        ]
        for reading in targets:
            value = out[reading]
            if rng.random() >= probability:
                continue
            if _is_numeric(value):
                out[reading] = float("nan")
            elif isinstance(value, bool):
                out[reading] = False
            events.append({"reading": reading, "sensor": None, "dropped": True})
    else:
        for sensor_name, sub in dropout_spec.items():
            if not isinstance(sub, dict):
                raise TypeError(
                    f"dropout spec for {sensor_name!r} must be a dict, got "
                    f"{type(sub).__name__}"
                )
            probability = float(sub["dropout_probability"])
            if not 0.0 <= probability <= 1.0:
                raise ValueError(
                    f"dropout probability for {sensor_name!r} must be in [0, 1], "
                    f"got {probability!r}"
                )
            for reading in _resolve_readings(sensor_name, out, sensor_map):
                value = out.get(reading)
                if value is None or reading.startswith("_"):
                    continue
                if rng.random() >= probability:
                    continue
                if _is_numeric(value):
                    out[reading] = float("nan")
                elif isinstance(value, bool):
                    out[reading] = False
                events.append(
                    {"reading": reading, "sensor": sensor_name, "dropped": True}
                )
    out["_dropout_events"] = events
    return out


def apply_sensor_latency(readings, latency_spec):
    """Tag readings with measurement latency (ms).

    ``latency_spec`` is either per-sensor ``{sensor_name: {latency_ms}}`` or a
    flat ``{latency_ms}`` applied to every sensor. Returns readings tagged with
    ``_latency_ms`` (per sensor) and ``_latency_applied=True``. The latency does
    not change reading values; it records when the measurement was taken relative
    to the step.
    """
    out = dict(readings)
    sensor_map = _sensor_reading_map(load_config())

    if not latency_spec:
        out["_latency_ms"] = {}
        out["_latency_applied"] = False
        return out
    if _flat_key(latency_spec, "latency_ms"):
        ms = float(latency_spec["latency_ms"])
        latencies = {name: ms for name in sensor_map}
    else:
        latencies = {}
        for sensor_name, sub in latency_spec.items():
            if not isinstance(sub, dict):
                raise TypeError(
                    f"latency spec for {sensor_name!r} must be a dict, got "
                    f"{type(sub).__name__}"
                )
            latencies[sensor_name] = float(sub["latency_ms"])
    out["_latency_ms"] = latencies
    out["_latency_applied"] = bool(latencies)
    return out


def apply_sensor_frequency(readings, frequency_spec, *, step_index=None, dt=None):
    """Gate readings by sensor update rate (Hz).

    ``frequency_spec`` is either per-sensor ``{sensor_name: {update_rate_hz}}``
    or a flat ``{update_rate_hz}`` applied to every sensor. With ``step_index``
    and ``dt`` (s), a step has a fresh reading when
    ``step_index % steps_per_reading == 0`` where
    ``steps_per_reading = round(1 / (update_rate_hz * dt))``. Without timing
    information the reading is assumed fresh. Returns readings tagged with
    ``_fresh`` (whether this step has a fresh reading) and ``_update_rate_hz``.
    """
    out = dict(readings)
    sensor_map = _sensor_reading_map(load_config())

    if not frequency_spec:
        out["_fresh"] = True
        out["_update_rate_hz"] = {}
        return out
    if _flat_key(frequency_spec, "update_rate_hz"):
        rate = float(frequency_spec["update_rate_hz"])
        rates = {name: rate for name in sensor_map}
    else:
        rates = {}
        for sensor_name, sub in frequency_spec.items():
            if not isinstance(sub, dict):
                raise TypeError(
                    f"frequency spec for {sensor_name!r} must be a dict, got "
                    f"{type(sub).__name__}"
                )
            rates[sensor_name] = float(sub["update_rate_hz"])

    for rate in rates.values():
        if not np.isfinite(rate) or rate <= 0.0:
            raise ValueError(
                f"update_rate_hz must be a finite positive number, got {rate!r}"
            )

    fresh = True
    if step_index is not None and dt is not None:
        dt = float(dt)
        period_steps = [max(1, round(1.0 / (rate * dt))) for rate in rates.values()]
        fresh = all(int(step_index) % ps == 0 for ps in period_steps)
    out["_fresh"] = bool(fresh)
    out["_update_rate_hz"] = rates
    return out


def apply_all_sensor_variations(
    readings, variation_spec, *, seed=None, step_index=None, dt=None
):
    """Compose noise -> bias -> dropout -> latency -> frequency in defined order.

    ``variation_spec`` may contain ``noise``, ``bias``, ``dropout``, ``latency``
    and ``frequency`` sub-specs. A single seeded RNG is threaded through the
    stochastic stages (noise, dropout) so the same seed + spec yields identical
    readings. Returns the modified readings dict; the input is not mutated.
    """
    variation_spec = variation_spec or {}
    rng = np.random.default_rng(seed) if seed is not None else np.random.default_rng()
    out = apply_sensor_noise(readings, variation_spec.get("noise", {}), rng=rng)
    out = apply_sensor_bias(out, variation_spec.get("bias", {}))
    out = apply_sensor_dropout(out, variation_spec.get("dropout", {}), rng=rng)
    out = apply_sensor_latency(out, variation_spec.get("latency", {}))
    out = apply_sensor_frequency(
        out, variation_spec.get("frequency", {}), step_index=step_index, dt=dt
    )
    return out
