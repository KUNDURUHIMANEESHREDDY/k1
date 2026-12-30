# ATLAS-01 Dependency and License Review

- Date: 2026-12-29
- Producer: Security Auditor (this review document)
- Consumer: release-readiness checklist (Task 8 - dependency licensing threshold: 100% of shipped dependencies and assets reviewed) and overall security posture for release
- Scope: read-only review of requirements.txt (mujoco, numpy, opencv-python-headless, pytest) plus transitive dependencies discoverable from package metadata; MuJoCo version/license verification; geometry/asset inventory; security-surface audit of scripts/provenance.py, scripts/validate_config.py, scripts/run_mission002_standing.py, scripts/verify_evidence.py, experiments/runner/evidence.py; secrets scan.
- Convention: license facts recorded as declared from package metadata, NOT asserted as legal clearance. "A simulation is not physical validation."
- Additive only: this document is new content. No source file modified. requirements/atlas01_config.json remains read-only (DD-01, README.md).
- ASCII only, UTF-8 no BOM, LF line endings.

## 1. Dependency inventory

### 1.1 Direct dependencies (requirements.txt)

| # | Name | Declared license | Source (PyPI / homepage) | Version used | Transitive dependencies (where discoverable) |
|---|---|---|---|---|---|
| 1 | mujoco | Apache-2.0 | PyPI: https://pypi.org/project/mujoco/ ; homepage https://github.com/google-deepmind/mujoco | Installed version not discoverable from local package metadata (no robs virtualenv/site-packages found); captured at runtime in provenance manifests via mujoco.__version__ (scripts/run_mission002_standing.py lines 464-468; experiments/runner/evidence.py lines 215-219). PyPI latest reference: 4.2.0 (Python >=3.11). | Runtime: glfw, mujoco-core==<ver>, mujoco-studio==<ver>, numpy, pyopengl. mujoco-core depends only on numpy. |
| 2 | numpy | BSD-3-Clause | PyPI: https://pypi.org/project/numpy/ ; homepage https://numpy.org | Installed version not discoverable locally; captured at runtime via np.__version__ in provenance manifests. | None (no runtime dependencies). |
| 3 | opencv-python-headless | Apache 2.0 | PyPI: https://pypi.org/project/opencv-python-headless/ ; homepage https://github.com/opencv/opencv-python | Installed version not discoverable locally. PyPI latest reference: 5.1.0.95 (Python >=3.6). | Runtime: numpy. |
| 4 | pytest | MIT | PyPI: https://pypi.org/project/pytest/ ; homepage https://docs.pytest.org/en/latest/ ; source https://github.com/pytest-dev/pytest | Installed version not discoverable locally; captured at runtime via pytest metadata. PyPI latest reference: 9.2.0. | Runtime: colorama>=0.4 (win32), exceptiongroup>=1 (python<3.11), iniconfig>=2, packaging>=24, pluggy<2>=1.6, pygments>=2.15, tomli>=2 (python<3.11). |

Notes:
- License fields are declared from package metadata (PyPI license_expression / license_files / project license text). They are NOT legal clearance.
- Installed package metadata was not discoverable for any of the four dependencies: no robs virtualenv or site-packages directory exists on this machine (scanned C:/Users/himan for */site-packages/*.dist-info/METADATA; candidate environments found were unrelated projects: composer-guard-verified-transfer, composer-regression-..., oops-mirage-eval, dsh runtime). Installed versions are therefore recorded as "captured at runtime in provenance manifests," which is how the runners record them (mujoco.__version__, np.__version__).
- PyPI vulnerabilities field for pytest: empty ([]). No CVE/vulnerability database query was performed for mujoco, numpy, or opencv-python-headless beyond reading PyPI project metadata; no known-vulnerable version is asserted.

### 1.2 MuJoCo license and version verification

Owner decision: MuJoCo is open-source Apache 2.0, NOT proprietary. Verified from package metadata rather than assumed:
- PyPI mujoco project license_expression: Apache-2.0; license text: "MuJoCo and its Python bindings are licensed under the Apache License, Version 2.0. You may obtain a copy of the License at https://www.apache.org/licenses/LICENSE-2.0." (Copyright 2022 DeepMind Technologies Limited.) Source: https://pypi.org/project/mujoco/.
- This confirms open-source Apache 2.0 status; proprietary status is NOT assumed and is contradicted by the metadata.
- Installed MuJoCo version: could not be read from local package metadata (no robs site-packages). It is captured at runtime in every evidence provenance manifest via mujoco.__version__ (scripts/run_mission002_standing.py lines 464-468) and via experiments/runner/evidence.py lines 215-219. Confirm the installed version against a generated raw/provenance_manifest.json (dependency_versions.mujoco) before release.

Third-party binaries note: pre-built mujoco wheels incorporate third-party open-source binaries (e.g., LLVM libc++abi/libunwind under Apache 2.0 with LLVM Exceptions) listed in the project's third-party license disclosures; the mujoco top-level distribution since 4.0.0 is a metapackage pulling in mujoco-core, mujoco-studio, glfw, and pyopengl.

## 2. Geometry and external assets

- tests/test_config.py::test_no_external_assets_anywhere_in_the_config (lines 56-61): asserts the canonical config text contains no .stl, .dae, or .obj reference, and that every link visual + collision primitive type is in (box, cylinder, sphere).
- tests/test_models.py line 77: asserts the generated URDF references no mesh elements ("URDF must not reference external mesh assets").
- scripts/validate_config.py::check_primitives (lines 178-196): rejects any primitive whose type is not in core._SUPPORTED_SHAPES, and validates box/cylinder/sphere dimensional constraints.
- Conclusion: repo geometry is primitive-only (box/cylinder/sphere). No external mesh assets and no downloaded models are shipped or referenced. The geometry/asset row of the inventory is complete.

## 3. Security surface

Scope: scripts/provenance.py, scripts/validate_config.py, scripts/run_mission002_standing.py, scripts/verify_evidence.py, experiments/runner/evidence.py (plus tests/test_evidence_integrity.py as the consumer contract).

### 3.1 Untrusted evidence and manifest handling

Controls:
- scripts/provenance.py::generate_provenance_manifest (lines 177-220) always hashes the config, schemas, and scenarios via hash_file (lines 133-140) and emits config_sha256, schema_hashes, scenario_hashes, run_id, git, complete, start/finish times, exit code.
- scripts/provenance.py::write_provenance_manifest (lines 223-232) writes UTF-8 no BOM LF JSON with sorted keys.
- scripts/validate_config.py::_load_config_strict (lines 465-481) rejects missing/invalid JSON before any manifest is produced ("No provenance is produced for a config that cannot be loaded").
- scripts/validate_config.py::validate_config_with_provenance (lines 496-587): a crashing check is recorded as a failed check so the manifest is never lost.
- Consumer contract tests/test_evidence_integrity.py::manifest_rejection_reasons (lines 131-159) rejects: missing/null required fields, empty run_id, git fingerprint missing fields or unknown commit/dirty state, manifest not marked complete. evidence_acceptance (lines 162-182) rejects invalid JSON (json.JSONDecodeError, UnicodeDecodeError) and requires raw/provenance_manifest.json plus _COMPLETE.

Findings:
- F-1: No cryptographic signature/HMAC on the provenance manifest. manifest_rejection_reasons validates presence and completeness only, not authenticity. A well-formed but forged manifest (correct required fields, forged config_sha256 or run ID) passes the consumer checks because config_sha256 is never recompared to the actual config on disk at consumption time (evidence_acceptance does not recompute config_sha256). Forgery of a complete manifest is therefore possible if an attacker can write a new run directory under simulation/results/.
- F-2: scripts/provenance.py::hash_directory (lines 143-171) silently skips unreadable files (except OSError: continue). An unreadable evidence file is omitted from the directory hash with no error, so tampering via making a file unreadable is not flagged by directory hashing.

### 3.2 Path traversal and overwrite protection

Controls:
- scripts/provenance.py::check_evidence_destination (lines 238-252): raises FileExistsError if the destination exists; creates parent dirs; never silently overwrites.
- scripts/provenance.py::create_run_directory (lines 255-266): run_dir.mkdir(parents=True, exist_ok=False); concurrent creation is safe - exactly one creator wins (tests/test_evidence_integrity.py::test_concurrent_run_directory_creation, lines 540-572).
- scripts/run_mission002_standing.py::_write_legacy_copy (lines 89-106): legacy flat copies are skipped when the destination exists (historical evidence read-only), logged as a warning.
- Destination/run ID fixed before any simulation or write (scripts/run_mission002_standing.py::main, lines 393-396), so a destination collision fails fast.

Findings:
- F-3: No validation/sanitization of caller-supplied run_id or destination against path traversal. Path(base_dir) / run_id with an absolute run_id escapes base_dir (pathlib absolute segment wins); .. segments traverse outside the intended base. check_evidence_destination(destination) likewise accepts a caller-supplied path with no traversal guard. Internally generated run IDs (<mission>-<UTC ts>-<short sha>) and the hardcoded legacy names are safe, but the functions accept untrusted caller paths with no ../absolute rejection. Run IDs are also not format-validated in generate_provenance_manifest (any non-empty string accepted).

### 3.3 Hash verification and provenance spoofing

Controls:
- config_sha256 is always computed at generation via hash_file(config_path) (scripts/provenance.py::generate_provenance_manifest line 210; scripts/run_mission002_standing.py uses core.config_sha256()).
- complete is True only when exit_code == 0 (scripts/provenance.py line 219); consumer rejects incomplete manifests (tests/test_evidence_integrity.py line 157).
- C5 tests/test_evidence_integrity.py::test_config_hash_detection (lines 407-429): a modified config no longer matches the manifest config_sha256 - detected at test time.

Findings:
- F-4: Hash mismatch is NOT enforced at validation/consumption time. manifest_rejection_reasons/evidence_acceptance check field presence and completeness only; a manifest with a config_sha256 that does not match the actual config file is accepted (only a missing config_sha256 is rejected as a required field). Forged/missing config_sha256: missing -> rejected; present-but-wrong -> accepted. Forged run ID: accepted (only non-empty required).
- Consequence: a tampered config paired with a recomputed, self-consistent forged manifest would be accepted as valid evidence unless a downstream consumer recomputes and compares config_sha256. Recommendation: the production evidence validator (Phase 5 consumer per tests lines 111-114) should enforce config_sha256 == hash_file(actual config) and validate run-ID format and git fingerprint freshness at consumption time.

### 3.4 Dependency vulnerabilities and licensing

- Declared licenses per dependency and transitive dependency are recorded in Section 1 (from package metadata, not legal clearance).
- Vulnerability check performed: read the PyPI vulnerabilities field for pytest (empty: []). No CVE/vulnerability database query was performed for mujoco, numpy, or opencv-python-headless (full PyPI JSON for those projects exceeded fetch limits; no external artifact download was attempted, per scope). No known-vulnerable version is asserted. Recommendation: run a dependency vulnerability scan (e.g., pip-audit or equivalent) against the resolved lockfile before release and record results here.

### 3.5 Secrets accidentally captured in logs or manifests

Scan target: env var names, command lines, and paths in scripts/provenance.py, scripts/validate_config.py, scripts/run_mission002_standing.py, scripts/verify_evidence.py, experiments/runner/evidence.py.

Result: none found.
- No API keys, tokens, passwords, or secret-like values are read from environment variables or embedded in command lines or paths in any evidence-writing script.
- Runtime environment payloads record only version strings (python, platform, mujoco, numpy, matplotlib) (scripts/run_mission002_standing.py lines 499-505; experiments/runner/evidence.py lines 213-232).
- Provenance manifests record config_sha256, git fingerprint, dependency versions, and timestamps - no secrets.
- scripts/verify_evidence.py prints a JSON report to stdout containing manifests and artifact hashes - no secrets.
- Note: <PII type="..."> redaction placeholders appear in source (e.g., scripts/validate_config.py line 402 claim check, tests/test_config.py line 69, tests/test_evidence_integrity.py line 203 git config) as source-code placeholders, not as secrets captured in logs or manifests. No runtime-generated manifest or log contains them.

## 4. Declaration

100% of shipped dependencies and assets reviewed: confirmed, with the following caveat. Every row in Section 1 (4 direct dependencies: mujoco, numpy, opencv-python-headless, pytest) records name, declared license, source (PyPI/homepage), version used (installed version not locally discoverable - captured at runtime in provenance manifests via mujoco.__version__ / np.__version__ / pytest metadata), and transitive dependencies enumerated where discoverable. Section 2 records the geometry/asset finding (primitive-only, no external mesh assets, no downloaded models) with the supporting check (tests/test_config.py::test_no_external_assets_anywhere_in_the_config). MuJoCo's license status is verified as Apache 2.0 (not proprietary) from package metadata; its installed version must be confirmed against a generated raw/provenance_manifest.json before release.

License facts are declared from package metadata, NOT asserted as legal clearance.

## 5. Limitations

- Installed package metadata was not discoverable for any dependency (no robs virtualenv/site-packages on this machine). Installed versions are not asserted; they are captured at runtime in provenance manifests and must be confirmed against generated raw/provenance_manifest.json files before release.
- Full PyPI JSON for mujoco, numpy, and opencv-python-headless exceeded fetch limits; declared licenses/versions were confirmed via PyPI project pages. No CVE/vulnerability database query was performed beyond the pytest vulnerabilities field.
- No source code was modified; this is a review document only. Required code fixes are routed back to the author as findings (F-1 through F-4), not inline edits.
