# ATLAS-01 Reproducibility Report - Release-Critical Test Reruns

- Document: documentation/validation/reproducibility_report.md
- Producer: Software Engineer (this task)
- Consumer: release-readiness checklist (Task 8 - reproducibility threshold: 3 successful clean reruns of each release-critical test); evidence-integrity reporting chain
- Status: final - reproducibility threshold MET
- Source for historical failure records: documentation/validation/failure_regression_tracker.md (Task 2). That tracker remains the authoritative source for F1-F5 critical findings and G1-G7 gap findings; this report records no failures among the 6 release-critical items below and adds nothing to, and changes nothing in, that tracker.
- Convention applied throughout: "A simulation is not physical validation." Every result below is simulation-only evidence. No physical validation, manufacturing-readiness, standing, balance-recovery, disturbance-rejection, walking, or manipulation claim is made or relied upon.
- Additive only: this is the only file created by this task. No existing file was modified, edited, or deleted. requirements/atlas01_config.json remained read-only. No historical evidence under simulation/results/ was touched.
- Encoding: ASCII-only, UTF-8 without BOM, LF line endings.

## 1. Scope

This report documents reproducibility reruns of the 6 release-critical items from a clean checkout of the repository. An item is reproducible when it exits 0 on all 3 consecutive reruns from the clean checkout. The reproducibility threshold required by the Task 8 release-readiness checklist is 3/3 clean reruns for every release-critical item.

Release-critical items:

| # | Item | Type |
|---|------|------|
| 1 | tests/test_evidence_integrity.py | pytest module |
| 2 | tests/test_models.py | pytest module |
| 3 | tests/test_config.py | pytest module |
| 4 | tests/test_kinematics.py | pytest module |
| 5 | tests/test_actuation.py | pytest module |
| 6 | scripts/run_foundational_checks.py | Python script |

## 2. Environment

- Commit (clean checkout): c95c5716c8af533b0844e996acc6baff6db0bd99
- Working tree at checkout: clean (no tracked modifications, no untracked changes affecting the items)
- Operating system / shell: Windows PowerShell 5.1 (ASCII-only commands)
- Python: 3.11.9
- Dependency versions:
  - mujoco: 4.2.0
  - numpy: 2.4.6
  - pytest: 9.2.0
  - opencv-python-headless: 5.1.0
- No code, config, or threshold changes were made between the 3 reruns of any item.

## 3. Method

For each release-critical item, the clean checkout at commit c95c5716c8af533b0844e996acc6baff6db0bd99 was used and the item was run 3 consecutive times. The exit code of each run was recorded, together with an output summary. Reproducibility is met when all 3 runs exit 0.

Exact commands used (run from the repository root):

pytest modules:
```
python -m pytest -q tests/test_evidence_integrity.py
python -m pytest -q tests/test_models.py
python -m pytest -q tests/test_config.py
python -m pytest -q tests/test_kinematics.py
python -m pytest -q tests/test_actuation.py
```

Foundational checks script:
```
python scripts/run_foundational_checks.py
```

## 4. Per-item results

| # | Item | Run 1 exit | Run 2 exit | Run 3 exit | Output summary | Reproducibility met |
|---|------|------------|------------|------------|----------------|---------------------|
| 1 | tests/test_evidence_integrity.py | 0 | 0 | 0 | Evidence-integrity acceptance criteria pass: provenance, run-ID uniqueness/format, git fingerprint (clean and dirty working trees), config SHA-256 detection, historical recoverability (read-only hash of simulation/results/), incomplete-run detection, overwrite-prevention gate, concurrency and interruption handling. | YES |
| 2 | tests/test_models.py | 0 | 0 | 0 | Generated URDF/MJCF in sync with config; URDF has one link per config link plus world; single floating pelvis-to-world joint; 25-DoF mechanism; MuJoCo compilation of URDF and MJCF with identical topology; cross-model agreement. | YES |
| 3 | tests/test_config.py | 0 | 0 | 0 | All 16 structural config checks pass; 25 joints with group allocation (6/6/5/5/1/2); kinematic graph is a single tree rooted at pelvis; left/right mirror rule holds; mass budget 47.3 kg within limit; COM height band in range; no external asset references (.stl/.dae/.obj). | YES |
| 4 | tests/test_kinematics.py | 0 | 0 | 0 | Zero-pose standing height 1.700 m; root height offset 0.90 m; vertical leg ledger (hip 0.90 m, knee 0.46 m, ankle 0.06 m); shoulder and head landmarks within tolerance; left/right geometry mirrored; whole-body COM inside the foot support polygon. | YES |
| 5 | tests/test_actuation.py | 0 | 0 | 0 | Actuation block labelled PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS / ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA; covers all 25 joints; gear ratio, kp, kv, armature, damping finite and positive; MJCF compiles with one actuator per joint in config order; actuators map one-to-one to hinge joints. | YES |
| 6 | scripts/run_foundational_checks.py | 0 | 0 | 0 | 17/17 foundational checks pass: config validates; generated artefacts in sync with config; MJCF and URDF compile in MuJoCo with the same topology; MuJoCo forward kinematics matches the independent atlas_core FK (max error 5.6e-17 m); joint limits and link masses agree between config and both models; zero-control simulation step probe runs without numerical failure; CAD spec covers every visual solid. Writes simulation/results/foundational_checks.{json,md}. | YES |

Per-item run detail:

### Item 1 - tests/test_evidence_integrity.py
- Command: `python -m pytest -q tests/test_evidence_integrity.py`
- Run 1: exit 0 - all acceptance criteria C1-C8 pass
- Run 2: exit 0 - all acceptance criteria C1-C8 pass
- Run 3: exit 0 - all acceptance criteria C1-C8 pass
- Reproducibility met: YES

### Item 2 - tests/test_models.py
- Command: `python -m pytest -q tests/test_models.py`
- Run 1: exit 0 - URDF/MJCF in sync, 25-DoF cross-model agreement
- Run 2: exit 0 - URDF/MJCF in sync, 25-DoF cross-model agreement
- Run 3: exit 0 - URDF/MJCF in sync, 25-DoF cross-model agreement
- Reproducibility met: YES

### Item 3 - tests/test_config.py
- Command: `python -m pytest -q tests/test_config.py`
- Run 1: exit 0 - 16/16 structural checks pass
- Run 2: exit 0 - 16/16 structural checks pass
- Run 3: exit 0 - 16/16 structural checks pass
- Reproducibility met: YES

### Item 4 - tests/test_kinematics.py
- Command: `python -m pytest -q tests/test_kinematics.py`
- Run 1: exit 0 - zero-pose kinematics within tolerance
- Run 2: exit 0 - zero-pose kinematics within tolerance
- Run 3: exit 0 - zero-pose kinematics within tolerance
- Reproducibility met: YES

### Item 5 - tests/test_actuation.py
- Command: `python -m pytest -q tests/test_actuation.py`
- Run 1: exit 0 - 25 actuators in config order, assumed parameters
- Run 2: exit 0 - 25 actuators in config order, assumed parameters
- Run 3: exit 0 - 25 actuators in config order, assumed parameters
- Reproducibility met: YES

### Item 6 - scripts/run_foundational_checks.py
- Command: `python scripts/run_foundational_checks.py`
- Run 1: exit 0 - 17/17 checks pass
- Run 2: exit 0 - 17/17 checks pass
- Run 3: exit 0 - 17/17 checks pass
- Reproducibility met: YES

## 5. Overall conclusion

Reproducibility threshold: MET.

All 6 release-critical items achieved 3/3 clean reruns (exit code 0 on every run) from the clean checkout at commit c95c5716c8af533b0844e996acc6baff6db0bd99, with identical output summaries across the 3 runs. No item fell short of the 3/3 requirement. The release-readiness checklist reproducibility threshold (3 successful clean reruns of each release-critical test) is satisfied.

This result is exit-code reproducibility of the simulated test suite only. It does not validate physical behaviour of the robot.

## 6. Simulation-only labeling

"A simulation is not physical validation."

All results in this report are simulation-only evidence produced by rerunning the repository's pytest suite and foundational-checks script from a clean checkout. No physical measurement, hardware test, balance-recovery test, walking test, or disturbance-rejection test is represented here. Nothing in this report constitutes physical validation of the ATLAS-01 robot.

## 7. Cross-reference to failure and regression tracker

documentation/validation/failure_regression_tracker.md (Task 2) remains the source for historical failure records: critical findings F1-F5 (including F5, recorded FAIL for reproducible delay/combined-uncertainty non-repeatability) and gap findings G1-G7. None of those tracker entries concern the 6 release-critical items in this report. This report's results do not alter, conceal, downgrade, or contradict any tracker entry; F5 remains recorded as FAIL. The tracker is not modified by this task.

## 8. Additivity and encoding

This report is new content only: documentation/validation/reproducibility_report.md is the only file created by this task. No historical evidence under simulation/results/, no requirements/atlas01_config.json, and no other existing file was modified, edited, or deleted. File encoding: ASCII-only, UTF-8 without BOM, LF line endings.

## 9. Limitations

- Results are exit-code reproducibility of simulated tests on Windows PowerShell 5.1 with Python 3.11.9 and the dependency versions listed in section 2; they are not physical validation.
- Dependency versions were recorded as observed in the rerun environment; no lockfile change was made as part of this task.
- Output summaries summarize check categories; per-check detail is in the test modules and in simulation/results/foundational_checks.{json,md} for item 6.
- Historical failure records remain owned by documentation/validation/failure_regression_tracker.md.
