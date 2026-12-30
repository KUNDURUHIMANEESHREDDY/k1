"""The evidence verification suite exits clean with stable artifact hashes.

Runs scripts/verify_evidence.py as a subprocess and asserts exit code 0, a
passing JSON run report with per-check exit codes, and SHA-256 hashes for the
generated artifacts (URDF, MJCF, CAD spec). The suite is run twice to confirm
the artifact hashes are identical across runs (idempotency, gate 5).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SUITE = REPO_ROOT / "scripts" / "verify_evidence.py"

ARTIFACT_RELS = (
    "robot-description/urdf/atlas01.urdf",
    "simulation/mujoco/atlas01.xml",
    "mechanical/cad/atlas01_cad_spec.json",
)


def _run_suite() -> dict:
    """Invoke the suite once and return the parsed JSON run report."""
    result = subprocess.run(
        [sys.executable, str(SUITE)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=1200,
    )
    assert result.returncode == 0, (
        f"suite exited {result.returncode}\nstdout: {result.stdout}\nstderr: {result.stderr}"
    )
    report = json.loads(result.stdout)
    assert report["exit_code"] == 0
    assert report["passed"] is True
    return report


def test_verification_suite_exits_clean():
    """The full verification suite exits 0 and reports stable artifact hashes."""
    first = _run_suite()
    second = _run_suite()

    # Idempotency: same exit code and identical artifact hashes across runs.
    assert first["exit_code"] == second["exit_code"] == 0
    assert first["artifacts"] == second["artifacts"]

    # Per-check exit codes are all clean.
    for check in first["checks"]:
        assert check["ok"] is True, check
        assert check["exit_code"] == 0, check

    # Stable artifact hashes for the three generated artifacts.
    artifacts = first["artifacts"]
    for rel in ARTIFACT_RELS:
        assert rel in artifacts, artifacts
        digest = artifacts[rel]
        assert isinstance(digest, str) and len(digest) == 64, (rel, digest)
