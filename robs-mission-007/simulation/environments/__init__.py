"""ATLAS-01 configurable environment imperfection models (Mission 004, Task 8).

Applies friction, slope, terrain geometry and payload variations to an
in-memory MuJoCo model. The runner's ``terrain_variation`` block flows into
these functions through a bridge hook
(``experiments.runner.controller_bridge.apply_environment_variation``). All
robot numbers come from requirements/atlas01_config.json via atlas_core at
runtime; nothing is hard-coded. Environment values are provisional (no supplier
data for floor/terrain characteristics) with an explicit replacement trigger.

Public API:
    FRICTION_NOMINAL
    apply_friction
    apply_slope
    apply_terrain_geometry
    apply_payload
    apply_all_environment_variations
    environment_provenance
"""

from __future__ import annotations

from .environment_models import (
    FRICTION_NOMINAL,
    apply_all_environment_variations,
    apply_friction,
    apply_payload,
    apply_slope,
    apply_terrain_geometry,
    environment_provenance,
)

__all__ = [
    "FRICTION_NOMINAL",
    "apply_all_environment_variations",
    "apply_friction",
    "apply_payload",
    "apply_slope",
    "apply_terrain_geometry",
    "environment_provenance",
]
