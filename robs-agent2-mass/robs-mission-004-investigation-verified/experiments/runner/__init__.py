"""Mission 004 experiment runner package.

Provides ``run_trial``, ``run_repeated`` and ``run_sweep`` (see
:mod:`experiments.runner.runner`) and the evidence writer
:mod:`experiments.runner.evidence`. The controller/sensor/delay/actuator
integration bridges live in :mod:`experiments.runner.controller_bridge`.
"""

from .evidence import write_evidence
from .runner import DEFAULT_OUTPUT_DIR, NON_CLAIMS, run_repeated, run_sweep, run_trial

__all__ = [
    "DEFAULT_OUTPUT_DIR",
    "NON_CLAIMS",
    "run_repeated",
    "run_sweep",
    "run_trial",
    "write_evidence",
]
