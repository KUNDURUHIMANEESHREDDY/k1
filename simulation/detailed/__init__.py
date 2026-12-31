"""ATLAS-01 detailed-actuator overlay (Phase B Task B2).

In-memory MuJoCo model overlay applying the B1-proposed CubeMars
candidate actuators (docs/K1/component_selection_proposal.md section 3-4)
to a loaded canonical or residential-composed model. Nothing on disk in
the canonical paths changes: the overlay modifies the loaded ``MjModel``
object only.

Public API:
    apply_detailed_actuators
    load_detailed_model
    load_detailed_residential
    torque_shortfall_report
    detailed_controller
    run_detailed_standing
    run_detailed_residential
    run_detailed_impulse_recovery
"""

from __future__ import annotations

from .overlay import (
    apply_detailed_actuators,
    detailed_controller,
    load_detailed_model,
    load_detailed_residential,
    run_detailed_impulse_recovery,
    run_detailed_residential,
    run_detailed_standing,
    torque_shortfall_report,
)

__all__ = [
    "apply_detailed_actuators",
    "detailed_controller",
    "load_detailed_model",
    "load_detailed_residential",
    "run_detailed_impulse_recovery",
    "run_detailed_residential",
    "run_detailed_standing",
    "torque_shortfall_report",
]
