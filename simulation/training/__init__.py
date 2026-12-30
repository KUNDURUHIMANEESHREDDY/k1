"""ATLAS-01 MuJoCo training-interface wrapper (K1-M10-A).

Exposes the proposed reset()/step() training contract over the canonical,
read-only MuJoCo model (simulation/mujoco/atlas01.xml). All robot numbers are
read from requirements/atlas01_config.json via atlas_core at runtime; nothing
is hard-coded. Simulation only - not physical validation.

Public API:
    MuJoCoTrainingEnv
"""

from __future__ import annotations

from .mujoco_env import MuJoCoTrainingEnv

__all__ = ["MuJoCoTrainingEnv"]
