"""Evidence provenance helpers for ATLAS-01.

Run ID generation, git fingerprinting, SHA-256 hashing, provenance manifest
assembly, and evidence destination overwrite protection. Foundation layer for
the evidence integrity architecture
(documentation/evidence_integrity_architecture_proposal.md).

Conventions: UTF-8 no BOM, LF line endings for all file writes.
All functions accept explicit paths; no hardcoded repo-relative paths.
"""

from __future__ import annotations

import datetime
import fnmatch
import hashlib
import json
import subprocess
from pathlib import Path


# ------------------------------------------------------------------ run ID


def generate_run_id(mission_name: str) -> str:
    """Build a unique run identifier: ``<mission>-<UTC_ts>-<short_sha>``.

    UTC timestamp format is ``YYYYMMDDTHHMMSSZ``. The short git SHA is the
    first 7 characters of HEAD; falls back to ``"unknown"`` when git is
    unavailable. Deterministic for the same mission, second, and commit.
    """
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )
    sha = _short_git_sha()
    return f"{mission_name}-{timestamp}-{sha}"


def _short_git_sha() -> str:
    """First 7 characters of HEAD, or ``"unknown"`` if git is unavailable."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()[:7]
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        pass
    return "unknown"


# ------------------------------------------------------- git fingerprinting


def get_git_fingerprint(repo_root: Path) -> dict:
    """Capture the git state of the working tree at *repo_root*.

    Returns ``{"commit": str, "branch": str, "dirty": bool, "diff_stat": str}``.
    When git is unavailable or *repo_root* is not a git repository, returns
    unknown values with an additional ``"warning"`` key.
    """
    repo_root = Path(repo_root)
    if not repo_root.is_dir():
        return {
            "commit": "unknown",
            "branch": "unknown",
            "dirty": None,
            "diff_stat": "",
            "warning": f"directory does not exist: {repo_root}",
        }
    try:
        commit = _git_stdout(repo_root, ["git", "rev-parse", "HEAD"])
        branch = _git_stdout(
            repo_root, ["git", "rev-parse", "--abbrev-ref", "HEAD"]
        )
        diff_stat = _git_stdout(repo_root, ["git", "diff", "--stat"])

        # Dirty detection: tracked modifications (exit 0 = clean, 1 = dirty).
        diff_check = subprocess.run(
            ["git", "diff", "--quiet"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=10,
        )
        tracked_dirty = diff_check.returncode != 0

        # Untracked files (excluding gitignored).
        untracked = _git_stdout(
            repo_root, ["git", "ls-files", "--others", "--exclude-standard"]
        )
        has_untracked = bool(untracked.strip())

        return {
            "commit": commit,
            "branch": branch,
            "dirty": tracked_dirty or has_untracked,
            "diff_stat": diff_stat,
        }
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError, RuntimeError):
        return {
            "commit": "unknown",
            "branch": "unknown",
            "dirty": None,
            "diff_stat": "",
            "warning": "git unavailable or not a git repository",
        }


def _git_stdout(repo_root: Path, args: list[str]) -> str:
    """Run a git command and return stripped stdout, or raise RuntimeError."""
    result = subprocess.run(
        args,
        cwd=repo_root,
        capture_output=True,
        text=True,
        timeout=10,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"git command failed ({result.returncode}): {' '.join(args)}\n"
            f"stderr: {result.stderr.strip()}"
        )
    return result.stdout.strip()


# --------------------------------------------------------- SHA-256 hashing


def hash_file(path: Path) -> str:
    """Compute the SHA-256 hex digest of a single file.

    Raises ``FileNotFoundError`` if the file does not exist.
    Raises ``PermissionError`` if the file cannot be read.
    """
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hash_directory(
    path: Path,
    exclude_patterns: list[str] | None = None,
) -> dict[str, str]:
    """Compute SHA-256 for every file under *path* (recursively).

    Returns ``{relative_path: sha256_hex, ...}`` with keys relative to
    *path*. Files matching any *exclude_patterns* entry (``fnmatch`` against
    the relative path) are skipped. Unreadable files are skipped silently.

    Raises ``FileNotFoundError`` if *path* is not an existing directory.
    """
    path = Path(path)
    if not path.is_dir():
        raise FileNotFoundError(f"directory does not exist: {path}")

    excludes = exclude_patterns or []
    result: dict[str, str] = {}
    for file_path in sorted(path.rglob("*")):
        if not file_path.is_file():
            continue
        rel = str(file_path.relative_to(path)).replace("\\", "/")
        if any(fnmatch.fnmatch(rel, pat) for pat in excludes):
            continue
        try:
            result[rel] = hashlib.sha256(file_path.read_bytes()).hexdigest()
        except OSError:
            continue  # skip unreadable files
    return result


# --------------------------------------------------- provenance manifest


def generate_provenance_manifest(
    run_id: str,
    mission_name: str,
    config_path: Path,
    schema_paths: list[Path],
    scenario_paths: list[Path],
    runner_version: str,
    dependency_versions: dict[str, str],
    git_fingerprint: dict,
    exit_code: int,
    started_at: str,
    finished_at: str,
) -> dict:
    """Assemble the provenance manifest dictionary.

    Hashes the config, schema, and scenario files. Does not write to disk.
    The ``complete`` field is ``True`` only when *exit_code* is 0.
    """
    config_path = Path(config_path)

    schema_hashes: dict[str, str] = {}
    for p in schema_paths:
        p = Path(p)
        schema_hashes[str(p)] = hash_file(p)

    scenario_hashes: dict[str, str] = {}
    for p in scenario_paths:
        p = Path(p)
        scenario_hashes[str(p)] = hash_file(p)

    return {
        "run_id": run_id,
        "mission": mission_name,
        "config_sha256": hash_file(config_path),
        "schema_hashes": schema_hashes,
        "scenario_hashes": scenario_hashes,
        "runner_version": runner_version,
        "dependency_versions": dependency_versions,
        "git": git_fingerprint,
        "exit_code": exit_code,
        "started_at": started_at,
        "finished_at": finished_at,
        "complete": exit_code == 0,
    }


def write_provenance_manifest(manifest: dict, output_path: Path) -> None:
    """Write the provenance manifest as JSON (LF endings, UTF-8 no BOM).

    Creates parent directories if they do not exist. Uses sorted keys and
    indent 2 for deterministic output.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    output_path.write_text(text, encoding="utf-8", newline="\n")


# ------------------------------------------- overwrite-protection gate


def check_evidence_destination(destination: Path) -> None:
    """Overwrite-protection gate: fail if the destination already exists.

    Creates parent directories if they do not exist. Never silently
    overwrites.

    Raises ``FileExistsError`` if *destination* exists.
    """
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(
            f"Evidence destination {destination} already exists. "
            f"Use a new run ID or remove the destination manually."
        )
    destination.parent.mkdir(parents=True, exist_ok=True)


def create_run_directory(base_dir: Path, run_id: str) -> Path:
    """Create a run directory with ``raw/`` and ``summary/`` subdirectories.

    Returns the created run directory path. Raises ``FileExistsError`` if
    the run directory already exists (overwrite protection).
    """
    base_dir = Path(base_dir)
    run_dir = base_dir / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    (run_dir / "raw").mkdir()
    (run_dir / "summary").mkdir()
    return run_dir