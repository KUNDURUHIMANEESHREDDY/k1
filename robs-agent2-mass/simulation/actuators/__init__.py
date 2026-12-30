"""ATLAS-01 configurable actuator imperfection models (Mission 004, Task 6).

Applies per-joint +/-10% (or sweep) actuator parameter variation to an
in-memory MuJoCo model and to control commands, and verifies torque and speed
limits remain enforced under variation. All robot numbers come from
requirements/atlas01_config.json via atlas_core at runtime; nothing is
hard-coded. Actuator values are provisional (static-load-case sizing targets,
no supplier data) with an explicit replacement trigger.

Public API:
    apply_actuator_variation_to_model
    apply_actuator_variation_to_command
    verify_limits_enforced
    ACTUATION_VARIATION_PARAMETERS
"""

from __future__ import annotations

from .actuator_models import (
    ACTUATION_VARIATION_PARAMETERS,
    apply_actuator_variation_to_command,
    apply_actuator_variation_to_model,
    verify_limits_enforced,
)

__all__ = [
    "ACTUATION_VARIATION_PARAMETERS",
    "apply_actuator_variation_to_command",
    "apply_actuator_variation_to_model",
    "verify_limits_enforced",
]
