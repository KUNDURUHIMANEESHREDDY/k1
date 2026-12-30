"""Evidence integrity acceptance-criteria tests.

Each test maps to an acceptance criterion (proposal Section 4) and the
Section 5 testing strategy in
documentation/evidence_integrity_architecture_proposal.md, plus additional
tests for concurrent run-directory creation, process interruption, git
working-tree states, evidence hash verification, and git-unavailable
fallback.

Test isolation rules honored here:

- Every evidence write goes to a pytest ``tmp_path`` directory; the historical
  tree under ``simulation/results/`` is only read (hashed), never written.
- The canonical config ``requirements/atlas01_config.json`` is only read;
  tests that need a mutable config operate on a byte copy inside ``tmp_path``.
- Git working-tree tests run against temporary repositories created under
  ``tmp_path``; the repository the suite runs from is never modified.

A simulation is not physical validation: these tests prove the evidence
integrity controls (overwrite prevention, provenance, completion sentinel,
hashing), not the physical behaviour of the robot.
"""

from __future__ import annotations

import copy
import datetime
import json
import re
import subprocess
import threading

import pytest

import atlas_core
import provenance
import run_mission002_standing as mission002
import validate_config

RUN_ID = "mission-test-20250101T120000Z-abc1234"
RUN_ID_A = "mission-alpha-20250101T120000Z-abc1234"
RUN_ID_B = "mission-beta-20250101T120001Z-abc1234"

STUB_GIT_FINGERPRINT = {
    "commit": "a" * 40,
    "branch": "main",
    "dirty": False,
    "diff_stat": "",
}

RUN_ID_PATTERN = re.compile(r"^mission-test-\d{8}T\d{6}Z-([0-9a-f]{7}|unknown)$")


# ------------------------------------------------------------------- helpers


def _config_copy(tmp_path, name="atlas01_config.json"):
    """Byte copy of the canonical config into *tmp_path*.

    The canonical config is read-only in tests; every test that needs a
    mutable config operates on this copy instead.
    """
    target = tmp_path / name
    target.write_bytes(atlas_core.DEFAULT_CONFIG.read_bytes())
    return target


def _build_manifest(tmp_path, **overrides):
    """A valid provenance manifest for tests, overridable field by field."""
    kwargs = {
        "run_id": RUN_ID,
        "mission_name": "mission-test",
        "config_path": _config_copy(tmp_path),
        "schema_paths": [],
        "scenario_paths": [],
        "runner_version": "1.0",
        "dependency_versions": {
            "python": "3.11.9",
            "platform": "win32",
            "numpy": "2.4.6",
        },
        "git_fingerprint": dict(STUB_GIT_FINGERPRINT),
        "exit_code": 0,
        "started_at": "2025-01-01T12:00:00Z",
        "finished_at": "2025-01-01T12:00:05Z",
    }
    kwargs.update(overrides)
    return provenance.generate_provenance_manifest(**kwargs)


def _normalize_summary(payload):
    """Strip fields that legitimately differ between two evidence runs."""
    normalized = copy.deepcopy(payload)
    for key in ("run_id", "run_dir", "timing"):
        normalized.pop(key, None)
    for run in normalized.get("runs", []):
        run.pop("wall_time_s", None)
    return normalized


def _normalize_markdown(text):
    """Drop the run-identity lines from a generated Markdown summary."""
    kept = [
        line
        for line in text.splitlines()
        if not line.startswith(("- run id:", "- run directory:"))
    ]
    return "\n".join(kept)


# Required provenance-manifest fields per acceptance criterion C6 (proposal
# Section 4). The production evidence validator (Phase 5 consumer) must enforce
# the same rule set; these tests pin the contract the manifest generator has to
# satisfy and the rejection checks a validator performs.
REQUIRED_MANIFEST_FIELDS = (
    "run_id",
    "mission",
    "config_sha256",
    "runner_version",
    "dependency_versions",
    "git",
    "exit_code",
    "started_at",
    "finished_at",
    "complete",
)

REQUIRED_GIT_FIELDS = ("commit", "branch", "dirty", "diff_stat")


def manifest_rejection_reasons(manifest):
    """Return why *manifest* is rejected as provenance; empty means accepted.

    A manifest is rejected when any required field is missing or null, when the
    run id is empty, when the git fingerprint lacks required fields or carries
    an unknown commit or dirty state, or when the manifest is not marked
    complete.
    """
    reasons = []
    for field in REQUIRED_MANIFEST_FIELDS:
        if field not in manifest:
            reasons.append(f"missing required field: {field}")
        elif manifest[field] is None:
            reasons.append(f"required field is null: {field}")
    run_id = manifest.get("run_id")
    if isinstance(run_id, str) and not run_id.strip():
        reasons.append("run_id is empty")
    git = manifest.get("git")
    if isinstance(git, dict):
        for field in REQUIRED_GIT_FIELDS:
            if field not in git:
                reasons.append(f"missing git fingerprint field: {field}")
        if git.get("commit") in (None, "", "unknown"):
            reasons.append("git commit is unknown")
        if git.get("dirty") is None:
            reasons.append("git dirty state is unknown")
    if manifest.get("complete") is not True:
        reasons.append("manifest is not marked complete")
    return reasons


def evidence_acceptance(run_dir):
    """Return why the run directory is rejected as valid evidence; empty = accepted.

    Mirrors the runner layout of scripts/run_mission002_standing.py: evidence
    is accepted only with a readable, valid provenance manifest under ``raw/``
    and the ``_COMPLETE`` completion sentinel at the run directory root.
    """
    reasons = []
    manifest_path = run_dir / "raw" / "provenance_manifest.json"
    if not manifest_path.is_file():
        reasons.append("no provenance manifest at raw/provenance_manifest.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            reasons.append(f"provenance manifest is not valid JSON: {exc}")
        else:
            reasons.extend(manifest_rejection_reasons(manifest))
    if not (run_dir / "_COMPLETE").is_file():
        reasons.append("no _COMPLETE completion sentinel")
    return reasons


@pytest.fixture
def git_repo(tmp_path):
    """A temporary git repository with one committed, LF-terminated file."""
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        result = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, f"git {' '.join(args)} failed: {result.stderr}"
        return result.stdout

    git("init")
    git("config", "core.autocrlf", "false")
    git("config", "user.email", "evidence-tests@atlas01.invalid")
    git("config", "user.name", "ATLAS-01 Evidence Tests")
    git("config", "commit.gpgsign", "false")
    (repo / "tracked.txt").write_text("original\n", encoding="utf-8", newline="\n")
    git("add", "tracked.txt")
    git("commit", "-m", "initial commit")
    return repo


# ------------------------------------------------- C1: overwrite prevention


def test_evidence_overwrite_prevention(tmp_path):
    """An existing evidence destination is never overwritten (C1, T1)."""
    base = tmp_path / "results"
    run_dir = provenance.create_run_directory(base, RUN_ID)
    evidence = run_dir / "raw" / "trial_rows.csv"
    evidence.write_text("trial,ok\n1,true\n", encoding="utf-8", newline="\n")
    before = provenance.hash_directory(run_dir)
    assert before == {"raw/trial_rows.csv": provenance.hash_file(evidence)}

    with pytest.raises(FileExistsError):
        provenance.create_run_directory(base, RUN_ID)
    with pytest.raises(FileExistsError):
        provenance.check_evidence_destination(run_dir)

    # The original run directory is untouched: same files, same contents.
    assert provenance.hash_directory(run_dir) == before
    assert evidence.read_text(encoding="utf-8") == "trial,ok\n1,true\n"
    assert [path.name for path in base.iterdir()] == [RUN_ID]

    # A fresh destination passes the gate and its parent is created.
    fresh = base / "mission-fresh" / "run"
    provenance.check_evidence_destination(fresh)
    assert fresh.parent.is_dir()


# ---------------------------------------------------- C2: provenance required


def test_provenance_manifest_requires_valid_fields(tmp_path):
    """A manifest without the required fields is incomplete or rejected (C2)."""
    # Valid fields: the manifest is generated successfully and accepted.
    manifest = _build_manifest(tmp_path)
    assert manifest["run_id"] == RUN_ID
    assert manifest["complete"] is True
    assert manifest_rejection_reasons(manifest) == []

    # run_id is a required argument: omitting it raises TypeError.
    with pytest.raises(TypeError):
        provenance.generate_provenance_manifest(
            mission_name="mission-test",
            config_path=_config_copy(tmp_path),
            schema_paths=[],
            scenario_paths=[],
            runner_version="1.0",
            dependency_versions={},
            git_fingerprint=dict(STUB_GIT_FINGERPRINT),
            exit_code=0,
            started_at="2025-01-01T12:00:00Z",
            finished_at="2025-01-01T12:00:05Z",
        )

    # An empty run_id produces a manifest that is rejected as incomplete.
    empty_run_id = _build_manifest(tmp_path, run_id="")
    assert "run_id is empty" in manifest_rejection_reasons(empty_run_id)

    # A non-zero exit code marks the manifest incomplete, not complete.
    failed = _build_manifest(tmp_path, exit_code=1)
    assert failed["complete"] is False
    assert "manifest is not marked complete" in manifest_rejection_reasons(failed)


# ------------------------------------------------------------- C1/C4: run ids


def test_run_id_uniqueness_and_format(monkeypatch):
    """Run ids are <mission>-<UTC timestamp>-<short sha> and unique per second."""
    moments = iter(
        [
            datetime.datetime(2025, 1, 1, 12, 0, 0, tzinfo=datetime.timezone.utc),
            datetime.datetime(2025, 1, 1, 12, 0, 1, tzinfo=datetime.timezone.utc),
        ]
    )

    class _FrozenClock:
        @staticmethod
        def now(tz=None):
            moment = next(moments)
            return moment.astimezone(tz) if tz is not None else moment

    monkeypatch.setattr(provenance.datetime, "datetime", _FrozenClock)

    first = provenance.generate_run_id("mission-test")
    second = provenance.generate_run_id("mission-test")

    assert RUN_ID_PATTERN.match(first), first
    assert RUN_ID_PATTERN.match(second), second
    # Different UTC seconds produce different run ids; the timestamp component
    # is the collision guard (a same-second collision is handled by the
    # overwrite-protection gate, tested separately).
    assert first != second
    assert first.startswith("mission-test-20250101T120000Z-")
    assert second.startswith("mission-test-20250101T120001Z-")


# ----------------------------------------------------------- C3: determinism


def test_reproducible_report_generation(tmp_path, monkeypatch):
    """The same inputs on the same commit produce identical evidence (C3).

    Runs the Mission 002 runner twice into two temporary base directories and
    compares the raw per-step log byte-for-byte and the generated JSON and
    Markdown summaries after stripping the fields that legitimately differ
    between runs (run id, run directory, wall-clock timings). The nominal
    standing run must pass for the comparison to be meaningful. This is the
    slow test in the suite: it runs the full five-repeat simulation twice.
    """
    # Legacy flat-path copies go to a temporary directory; the real
    # simulation/results tree is never written by this test.
    monkeypatch.setattr(mission002, "RESULTS_DIR", tmp_path / "legacy")

    base_first = tmp_path / "run-first"
    base_second = tmp_path / "run-second"
    assert mission002.main(["--out-dir", str(base_first)]) == 0
    assert mission002.main(["--out-dir", str(base_second)]) == 0

    first = next(base_first.iterdir())
    second = next(base_second.iterdir())
    assert first.is_dir() and second.is_dir()

    # Raw per-step log: byte-identical across the two runs.
    raw_first = (first / "raw" / "mission_002_standing_log.csv").read_bytes()
    raw_second = (second / "raw" / "mission_002_standing_log.csv").read_bytes()
    assert raw_first
    assert raw_first == raw_second

    # Summary JSON: identical after stripping run identity and wall times.
    json_first = json.loads(
        (first / "summary" / "mission_002_standing.json").read_text(encoding="utf-8")
    )
    json_second = json.loads(
        (second / "summary" / "mission_002_standing.json").read_text(encoding="utf-8")
    )
    assert _normalize_summary(json_first) == _normalize_summary(json_second)

    # Summary Markdown: identical after stripping the run identity lines.
    md_first = _normalize_markdown(
        (first / "summary" / "mission_002_standing.md").read_text(encoding="utf-8")
    )
    md_second = _normalize_markdown(
        (second / "summary" / "mission_002_standing.md").read_text(encoding="utf-8")
    )
    assert md_first == md_second

    # Both runs completed: sentinel present, manifest hashes the canonical config.
    for run in (first, second):
        assert (run / "_COMPLETE").is_file()
        manifest = json.loads(
            (run / "raw" / "provenance_manifest.json").read_text(encoding="utf-8")
        )
        assert manifest["config_sha256"] == atlas_core.config_sha256()
        assert manifest["complete"] is True


# ------------------------------------------------- C4: historical recoverability


def test_historical_recoverability(tmp_path):
    """New runs never touch earlier or historical evidence (C4)."""
    historical = atlas_core.REPO_ROOT / "simulation" / "results"
    historical_before = provenance.hash_directory(historical)

    base = tmp_path / "results"
    run_alpha = provenance.create_run_directory(base, RUN_ID_A)
    (run_alpha / "raw" / "trial_rows.csv").write_text(
        "trial,ok\n1,true\n", encoding="utf-8", newline="\n"
    )
    (run_alpha / "summary" / "report.json").write_text(
        json.dumps({"run": "alpha"}) + "\n", encoding="utf-8", newline="\n"
    )
    provenance.write_provenance_manifest(
        _build_manifest(tmp_path, run_id=RUN_ID_A),
        run_alpha / "raw" / "provenance_manifest.json",
    )
    alpha_snapshot = provenance.hash_directory(run_alpha)

    run_beta = provenance.create_run_directory(base, RUN_ID_B)
    (run_beta / "raw" / "trial_rows.csv").write_text(
        "trial,ok\n1,false\n", encoding="utf-8", newline="\n"
    )

    # The first run directory is unchanged after the second run was added.
    assert provenance.hash_directory(run_alpha) == alpha_snapshot
    # Both run directories coexist under the mission base.
    assert sorted(path.name for path in base.iterdir()) == sorted([RUN_ID_A, RUN_ID_B])
    # Historical evidence under simulation/results is byte-identical.
    assert provenance.hash_directory(historical) == historical_before


# ---------------------------------------------------- C5: config hash detection


def test_config_hash_detection(tmp_path):
    """A manifest config hash that stops matching the config is detected (C5)."""
    canonical_before = atlas_core.config_sha256()
    config = _config_copy(tmp_path)
    manifest = _build_manifest(tmp_path, config_path=config)

    # Unchanged config: the manifest hash matches the file and the canonical hash.
    assert manifest["config_sha256"] == provenance.hash_file(config)
    assert manifest["config_sha256"] == canonical_before

    # Modify the temporary copy (the canonical config is never touched).
    modified = json.loads(config.read_text(encoding="utf-8"))
    modified["meta"]["claim"] = str(modified["meta"]["claim"]) + " (modified by test)"
    config.write_text(
        json.dumps(modified, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    # The manifest no longer matches the modified config: mismatch detected.
    assert manifest["config_sha256"] != provenance.hash_file(config)
    assert manifest["config_sha256"] != atlas_core.config_sha256(config)

    # The canonical config itself is untouched by this test.
    assert atlas_core.config_sha256() == canonical_before


# --------------------------------------------- C6: missing provenance rejection


def test_missing_provenance_rejection(tmp_path):
    """Evidence without a complete, valid provenance manifest is rejected (C6)."""
    base = tmp_path / "results"

    # Evidence with a valid manifest and sentinel is accepted.
    accepted = provenance.create_run_directory(base, RUN_ID)
    (accepted / "raw" / "trial_rows.csv").write_text(
        "trial,ok\n1,true\n", encoding="utf-8", newline="\n"
    )
    provenance.write_provenance_manifest(
        _build_manifest(tmp_path), accepted / "raw" / "provenance_manifest.json"
    )
    mission002._write_completion_sentinel(accepted, "2025-01-01T12:00:05Z", 0)
    assert evidence_acceptance(accepted) == []

    # Evidence without any provenance manifest is rejected even with a sentinel.
    without_manifest = provenance.create_run_directory(
        base, "mission-no-manifest-20250101T120000Z-abc1234"
    )
    (without_manifest / "raw" / "trial_rows.csv").write_text(
        "data\n", encoding="utf-8", newline="\n"
    )
    mission002._write_completion_sentinel(
        without_manifest, "2025-01-01T12:00:05Z", 0
    )
    reasons = evidence_acceptance(without_manifest)
    assert any("provenance manifest" in reason for reason in reasons)

    # A manifest missing each required field in turn is rejected, naming the field.
    valid = _build_manifest(tmp_path)
    for field in REQUIRED_MANIFEST_FIELDS:
        broken = dict(valid)
        del broken[field]
        reasons = manifest_rejection_reasons(broken)
        assert reasons, f"manifest missing {field!r} was not rejected"
        assert any(field in reason for reason in reasons), (field, reasons)

    # A manifest with an incomplete git fingerprint is rejected too.
    broken_git = copy.deepcopy(valid)
    del broken_git["git"]["commit"]
    assert any(
        "commit" in reason for reason in manifest_rejection_reasons(broken_git)
    )


# ------------------------------------------------ C7: incomplete run detection


def test_incomplete_run_detection(tmp_path):
    """A run directory without the _COMPLETE sentinel is incomplete (C7, T5)."""
    base = tmp_path / "results"
    run_dir = provenance.create_run_directory(base, RUN_ID)
    (run_dir / "raw" / "trial_rows.csv").write_text(
        "trial,ok\n1,true\n", encoding="utf-8", newline="\n"
    )

    # No sentinel: the run is detected as incomplete and its evidence rejected.
    assert not (run_dir / "_COMPLETE").exists()
    reasons = evidence_acceptance(run_dir)
    assert any("_COMPLETE" in reason for reason in reasons)
    assert any("provenance manifest" in reason for reason in reasons)

    # With manifest and sentinel the same directory is complete and accepted.
    provenance.write_provenance_manifest(
        _build_manifest(tmp_path), run_dir / "raw" / "provenance_manifest.json"
    )
    mission002._write_completion_sentinel(run_dir, "2025-01-01T12:00:05Z", 0)
    assert (run_dir / "_COMPLETE").is_file()
    sentinel = json.loads((run_dir / "_COMPLETE").read_text(encoding="utf-8"))
    assert sentinel == {"finished_at": "2025-01-01T12:00:05Z", "exit_code": 0}
    assert evidence_acceptance(run_dir) == []


# ---------------------------------------------------- C8: dirty-tree flagging


def test_dirty_tree_flagging(git_repo, tmp_path):
    """Evidence from a dirty working tree is flagged dirty in its manifest (C8)."""
    clean = provenance.get_git_fingerprint(git_repo)
    assert clean["dirty"] is False
    assert clean["diff_stat"] == ""

    # A tracked-file modification flags the tree dirty with a non-empty diff stat.
    (git_repo / "tracked.txt").write_text("modified\n", encoding="utf-8", newline="\n")
    dirty = provenance.get_git_fingerprint(git_repo)
    assert dirty["dirty"] is True
    assert dirty["diff_stat"].strip()
    assert "tracked.txt" in dirty["diff_stat"]

    # The dirty fingerprint flows into a provenance manifest unchanged; a dirty
    # tree is recorded, not fatal (policy rejection happens downstream).
    manifest = _build_manifest(tmp_path, git_fingerprint=dirty)
    assert manifest["git"]["dirty"] is True
    assert manifest["git"]["diff_stat"] == dirty["diff_stat"]
    assert manifest_rejection_reasons(manifest) == []

    # An untracked file also flags the tree dirty.
    (git_repo / "untracked.txt").write_text("scratch\n", encoding="utf-8", newline="\n")
    untracked = provenance.get_git_fingerprint(git_repo)
    assert untracked["dirty"] is True


# ------------------------------------------- additional: concurrent creation


def test_concurrent_run_directory_creation(tmp_path):
    """Concurrent creators of one run id: exactly one wins, no corruption."""
    base = tmp_path / "results"
    outcomes = []
    barrier = threading.Barrier(8)

    def attempt():
        barrier.wait(timeout=30)
        try:
            provenance.create_run_directory(base, RUN_ID)
        except FileExistsError:
            outcomes.append("exists")
        except OSError as exc:  # any other race outcome is a failure, not a surprise
            outcomes.append(f"error:{type(exc).__name__}:{exc}")
        else:
            outcomes.append("created")

    threads = [threading.Thread(target=attempt) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)

    assert outcomes.count("created") == 1
    assert outcomes.count("exists") == 7
    assert not [outcome for outcome in outcomes if outcome.startswith("error:")]

    # The winning directory is intact: run dir plus raw/ and summary/ subdirs.
    run_dir = base / RUN_ID
    assert run_dir.is_dir()
    assert (run_dir / "raw").is_dir()
    assert (run_dir / "summary").is_dir()
    assert [path.name for path in base.iterdir()] == [RUN_ID]


# ------------------------------------------- additional: process interruption


def test_process_interruption_during_evidence_generation(tmp_path, monkeypatch):
    """An exception mid-write leaves the run incomplete, never complete evidence."""
    # Keep the test fast: skip the 25k-step simulation; the integrity property
    # under test lives in the evidence write phase after the simulation.
    monkeypatch.setattr(
        mission002.standing,
        "run_repeated",
        lambda cfg=None, repeats=5: {
            "repeats": 0,
            "runs": [],
            "nominal_log": None,
            "repeatability": {
                "repeats": 0,
                "all_runs_passed": False,
                "metrics_identical": False,
                "tolerance": 1e-9,
                "max_metric_diff": None,
                "differences": [],
                "scalar_metrics_compared": 0,
                "passed": False,
            },
            "passed": False,
            "wall_time_s": 0.0,
        },
    )

    def interrupted_plot(*args, **kwargs):
        raise RuntimeError("simulated process interruption during evidence generation")

    # The plot is written right after the raw log: interrupting here leaves a
    # partially written run directory.
    monkeypatch.setattr(mission002, "make_plot", interrupted_plot)
    monkeypatch.setattr(mission002, "RESULTS_DIR", tmp_path / "legacy")

    base = tmp_path / "results"
    with pytest.raises(RuntimeError, match="simulated process interruption"):
        mission002.main(["--out-dir", str(base)])

    run_dirs = list(base.iterdir())
    assert len(run_dirs) == 1
    run_dir = run_dirs[0]

    # Partial evidence exists (the raw log was written before the interruption)...
    assert (run_dir / "raw" / "mission_002_standing_log.csv").is_file()
    # ...but nothing after the interruption point was written.
    assert not (run_dir / "summary" / "mission_002_standing.json").exists()
    assert not (run_dir / "summary" / "mission_002_standing.md").exists()
    assert not (run_dir / "raw" / "provenance_manifest.json").exists()

    # The run is marked incomplete: no sentinel, and acceptance rejects it.
    assert not (run_dir / "_COMPLETE").exists()
    reasons = evidence_acceptance(run_dir)
    assert any("_COMPLETE" in reason for reason in reasons)
    assert any("provenance manifest" in reason for reason in reasons)


# ------------------------------------- additional: dirty and clean git trees


def test_git_fingerprint_dirty_and_clean_working_trees(git_repo):
    """The git fingerprint tracks working-tree state across a modify/restore cycle."""
    original = (git_repo / "tracked.txt").read_text(encoding="utf-8")

    clean = provenance.get_git_fingerprint(git_repo)
    assert clean["dirty"] is False
    assert clean["diff_stat"] == ""
    assert clean["commit"] and clean["commit"] != "unknown"
    assert clean["branch"]

    # Modify the tracked file: the tree reports dirty with a diff stat.
    (git_repo / "tracked.txt").write_text(
        "modified by test\n", encoding="utf-8", newline="\n"
    )
    dirty = provenance.get_git_fingerprint(git_repo)
    assert dirty["dirty"] is True
    assert dirty["diff_stat"].strip()
    assert "tracked.txt" in dirty["diff_stat"]
    assert dirty["commit"] == clean["commit"]
    assert dirty["branch"] == clean["branch"]

    # Restore the file: the tree reports clean again.
    (git_repo / "tracked.txt").write_text(original, encoding="utf-8", newline="\n")
    restored = provenance.get_git_fingerprint(git_repo)
    assert restored["dirty"] is False
    assert restored["diff_stat"] == ""


# --------------------------------------- additional: hash verification


def test_hash_verification_after_evidence_generation(tmp_path):
    """Evidence hashes pin every file; tampering with one is detected.

    The current manifest does not embed per-file evidence hashes (per-file
    hash chaining is a future hardening in proposal threat T6); this test pins
    the detection mechanism: provenance.hash_directory records every file, and
    any modification changes exactly that file's hash.
    """
    base = tmp_path / "results"
    run_dir = provenance.create_run_directory(base, RUN_ID)
    config = _config_copy(tmp_path)
    (run_dir / "raw" / "trial_rows.csv").write_text(
        "trial,ok\n1,true\n", encoding="utf-8", newline="\n"
    )
    (run_dir / "summary" / "report.md").write_text(
        "# report\n", encoding="utf-8", newline="\n"
    )
    manifest = _build_manifest(tmp_path, config_path=config)
    provenance.write_provenance_manifest(
        manifest, run_dir / "raw" / "provenance_manifest.json"
    )
    mission002._write_completion_sentinel(run_dir, "2025-01-01T12:00:05Z", 0)

    # The manifest's config hash matches the config file it was built from.
    assert manifest["config_sha256"] == provenance.hash_file(config)

    # Every evidence file is hashed and the run is accepted as complete evidence.
    recorded = provenance.hash_directory(run_dir)
    assert set(recorded) == {
        "raw/trial_rows.csv",
        "raw/provenance_manifest.json",
        "summary/report.md",
        "_COMPLETE",
    }
    assert evidence_acceptance(run_dir) == []

    # Tamper with one evidence file: exactly its hash changes.
    tampered = run_dir / "raw" / "trial_rows.csv"
    tampered.write_text("trial,ok\n1,false\n", encoding="utf-8", newline="\n")
    verified = provenance.hash_directory(run_dir)
    changed = {name for name in recorded if recorded[name] != verified.get(name)}
    assert changed == {"raw/trial_rows.csv"}
    assert provenance.hash_file(tampered) != recorded["raw/trial_rows.csv"]


# --------------------------------------- additional: git metadata unavailable


def test_git_metadata_unavailable_fallback(tmp_path, monkeypatch):
    """Without git metadata the fingerprint degrades to unknown values plus a warning."""

    def raise_file_not_found(*args, **kwargs):
        raise FileNotFoundError("git executable not found")

    monkeypatch.setattr(provenance.subprocess, "run", raise_file_not_found)

    fingerprint = provenance.get_git_fingerprint(tmp_path)
    assert fingerprint["commit"] == "unknown"
    assert fingerprint["branch"] == "unknown"
    assert fingerprint["dirty"] is None
    assert fingerprint["diff_stat"] == ""
    assert isinstance(fingerprint.get("warning"), str) and fingerprint["warning"]

    # Run ids degrade to the "unknown" sha suffix instead of failing.
    run_id = provenance.generate_run_id("mission-test")
    assert run_id.endswith("-unknown")

    # The provenance manifest is still generated with the unknown fingerprint,
    # but degraded provenance is not accepted as complete evidence.
    manifest = _build_manifest(tmp_path, git_fingerprint=fingerprint)
    assert manifest["git"]["commit"] == "unknown"
    assert manifest["git"]["dirty"] is None
    assert any("git" in reason for reason in manifest_rejection_reasons(manifest))

    # The validator still produces a manifest and records a git-unavailable warning.
    config = _config_copy(tmp_path)
    outcome = validate_config.validate_config_with_provenance(
        config, schema_paths=[], scenario_paths=[]
    )
    manifest = outcome["manifest"]
    assert manifest["git"]["commit"] == "unknown"
    assert any(
        "git provenance unavailable" in warning
        for warning in manifest.get("warnings", [])
    )

    # A missing directory degrades the same way, without invoking git at all.
    missing = provenance.get_git_fingerprint(tmp_path / "does-not-exist")
    assert missing["dirty"] is None
    assert "warning" in missing
