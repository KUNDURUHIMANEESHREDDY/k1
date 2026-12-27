"""ATLAS-01 configurable sensor imperfection models (Mission 004, Task 7).

Applies noise, bias, dropout, latency and update-rate (frequency) imperfections
to sensor readings (IMU tilt, foot contact, camera) produced by the bridge hook
``experiments.runner.controller_bridge.apply_sensor_readings``. All robot numbers
come from requirements/atlas01_config.json via atlas_core at runtime; nothing is
hard-coded. Sensor values are provisional (no supplier data) with an explicit
replacement trigger.

Public API:
    apply_sensor_noise
    apply_sensor_bias
    apply_sensor_dropout
    apply_sensor_latency
    apply_sensor_frequency
    apply_all_sensor_variations
    sensor_provenance
"""

from __future__ import annotations

from .sensor_models import (
    apply_all_sensor_variations,
    apply_sensor_bias,
    apply_sensor_dropout,
    apply_sensor_frequency,
    apply_sensor_latency,
    apply_sensor_noise,
    sensor_provenance,
)

__all__ = [
    "apply_all_sensor_variations",
    "apply_sensor_bias",
    "apply_sensor_dropout",
    "apply_sensor_frequency",
    "apply_sensor_latency",
    "apply_sensor_noise",
    "sensor_provenance",
]
