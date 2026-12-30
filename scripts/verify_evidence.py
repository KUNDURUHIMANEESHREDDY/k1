"""ATLAS-01 evidence verification suite.

Runs the existing verification tools and asserts that every one exits clean:

  1. config validation       - scripts/validate_config.py
  2. generated-model drift   - scripts/generate_models.py --check
  3. foundational checks     - scripts/run_foundational_checks.py
  4. evidence-integrity tests - tests/test_evidence_integrity.py (via pytest)

On success the suite exits 0 and prints a JSON run report to stdout with one
entry per check (name, exit code, outcome, detail) plus SHA-256 hashes of the
generated artifacts (URDF, MJCF, CAD spec). The suite itself writes nothing to
disk: run_foundational_checks.py rewrites simulation/results/
foundational_checks.{json,md} byte-identical on this machine, which is
verified safe and leaves git status clean.

A simulation is not physical validation: this suite proves the automation is
green, not that the robot works.
"""

from __future__ import annotations

import contextlib
import datetime
import io
import json
import subprocess
import sys
from pathlib import Path

import atlas_core as core
import generate_models
import provenance
import run_foundational_checks
import validate_config

REPO_ROOT = core.REPO_ROOT
CONFIG_REL = Path("requirements") / "atlas01_config.json"
ARTIFACT_RELS = (
    generate_models.URDF_REL,
    generate_models.MJCF_REL,
    generate_models.CAD_SPEC_REL,
)
EVIDENCE_TESTS = Path("tests") / "test_evidence_integrity.py"
PYTEST_TIMEOUT_S = 900


def _utc_iso_now() -> str:
    """Current UTC time formatted as ISO-8601 with a Z suffix."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _tail(text: str, lines: int = 5) -> str:
    """Last non-empty lines of *text*, joined for a short detail string."""
    kept = [line for line in text.splitlines() if line.strip()][-lines:]
    return " | ".join(kept)


def run_config_validation() -> dict[str, object]:
    """Run scripts/validate_config.py checks in-process and return a report entry."""
    started_at = _utc_iso_now()
    outcome = validate_config.validate_config_with_provenance(core.DEFAULT_CONFIG)
    manifest = outcome["manifest"]
    exit_code = int(manifest["exit_code"])
    checks = outcome["checks"]
    return {
        "name": "config validation",
        "exit_code": exit_code,
        "ok": exit_code == 0,
        "started_at": started_at,
        "finished_at": _utc_iso_now(),
        "checks_total": len(checks),
        "checks_passed": sum(1 for check in checks if check["ok"]),
        "detail": f"{len(checks) - len(outcome['failed_checks'])}/{len(checks)} checks passed",
        "provenance": manifest,
    }


def run_drift_check() -> dict[str, object]:
    """Run scripts/generate_models.py --check and return a report entry."""
    started_at = _utc_iso_now()
    sha = core.config_sha256()
    stdout = io.StringIO()
    stderr = io.StringIO()
    exit_code = 1
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = int(generate_models.main(["--check"]))
    except SystemExit as exc:
        exit_code = int(exc.code or 0)
    detail = _tail(stdout.getvalue() or stderr.getvalue())
    if not detail:
        detail = f"generated-model drift check exit_code={exit_code} (config sha256 {sha[:12]})"
    return {
        "name": "generated-model drift",
        "exit_code": exit_code,
        "ok": exit_code == 0,
        "started_at": started_at,
        "finished_at": _utc_iso_now(),
        "detail": detail,
        "config_sha256": sha,
    }


def run_foundational_check() -> dict[str, object]:
    """Run scripts/run_foundational_checks.py and return a report entry."""
    started_at = _utc_iso_now()
    stdout = io.StringIO()
    stderr = io.StringIO()
    exit_code = 1
    try:
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            exit_code = int(run_foundational_checks.main())
    except SystemExit as exc:
        exit_code = int(exc.code or 0)
    detail = _tail(stdout.getvalue() or stderr.getvalue())
    if not detail:
        detail = f"foundational checks exit_code={exit_code}"
    return {
        "name": "foundational checks",
        "exit_code": exit_code,
        "ok": exit_code == 0,
        "started_at": started_at,
        "finished_at": _utc_iso_now(),
        "detail": detail,
    }


def run_evidence_integrity_tests() -> dict[str, object]:
    """Run tests/test_evidence_integrity.py through pytest and return a report entry."""
    started_at = _utc_iso_now()
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", str(EVIDENCE_TESTS), "-q"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=PYTEST_TIMEOUT_S,
        )
        exit_code = int(result.returncode)
        output = (result.stdout or "") + (result.stderr or "")
    except subprocess.TimeoutExpired:
        exit_code = 1
        output = f"evidence-integrity tests timed out after {PYTEST_TIMEOUT_S} seconds"
    detail = _tail(output)
    if not detail:
        detail = f"evidence-integrity tests exit_code={exit_code}"
    return {
        "name": "evidence-integrity tests",
        "exit_code": exit_code,
        "ok": exit_code == 0,
        "started_at": started_at,
        "finished_at": _utc_iso_now(),
        "detail": detail,
    }


def artifact_hashes() -> tuple[dict[str, str | None], bool]:
    """Capture stable SHA-256 hashes of the three generated artifacts."""
    hashes: dict[str, str | None] = {}
    ok = True
    for rel in ARTIFACT_RELS:
        path = core.REPO_ROOT / rel
        try:
            hashes[rel.as_posix()] = provenance.hash_file(path)
        except (FileNotFoundError, OSError):
            hashes[rel.as_posix()] = None
            ok = False
    return hashes, ok


def run_all() -> dict[str, object]:
    """Run every sub-check and assemble the JSON run report."""
    started_at = _utc_iso_now()
    checks = [
        run_config_validation(),
        run_drift_check(),
        run_foundational_check(),
        run_evidence_integrity_tests(),
    ]
    artifacts, artifacts_ok = artifact_hashes()
    failed = [check for check in checks if not check["ok"]]
    exit_code = 1 if failed or not artifacts_ok else 0
    return {
        "run_id": provenance.generate_run_id("verify_evidence"),
        "mission": "verify_evidence",
        "started_at": started_at,
        "finished_at": _utc_iso_now(),
        "exit_code": exit_code,
        "passed": exit_code == 0,
        "config": CONFIG_REL.as_posix(),
        "config_sha256": core.config_sha256(),
        "checks": checks,
        "artifacts": artifacts,
    }


def main(argv=None) -> int:
    """Entry point: run the suite, print the JSON report, return the exit code."""
    del argv  # no CLI options; the suite always runs the full check set
    report = run_all()
    print(json.dumps(report, indent=2))
    exit_code = report["exit_code"]
    return exit_code if isinstance(exit_code, int) else 1


if __name__ == "__main__":
    sys.exit(main())
