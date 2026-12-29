# K1 audit — root conventions and preserved evidence

- Date: 12/26/2026
- Branch / baseline: `k1-t01` created from `main @ dbd58d7` (`dbd58d7 feat(balance): add fixed-foot disturbance recovery validation`).
- K1 root: `K1/` at repository root.
- Scope: read-only audit record. This file and `K1/research/coverage_report.md` are the only K1 additions. No tracked file is modified. No commit is created.

## Bound conventions (verbatim)

1. "`requirements/atlas01_config.json` is the single source of truth for robot numbers (DD-01). Generated files (`robot-description/urdf/atlas01.urdf`, `simulation/mujoco/atlas01.xml`, `mechanical/cad/atlas01_cad_spec.json`) are never hand-edited; they carry the config sha256 and `tests/test_models.py` fails on drift."

2. "`requirements/atlas01_config.json` remains read-only. No hard-coded robot numbers."

3. "A simulation is not physical validation."

## Preserved evidence

- Mission 002 (standing) evidence remains byte-identical: `simulation/results/mission_002_*` untouched.
- Mission 003 (balance/recovery) evidence remains byte-identical: `simulation/results/mission_003_*` untouched.
- Mission 004 at commit `47e3fbc` remains untouched and independently preserved; F1–F4 PASS and F5–F6 FAIL remain unchanged. No Mission 004 file is integrated into K1.
- Additive-only rule: K1 never modifies existing validated work. All K1 extensions are additive — new content only. K1 does not edit `atlas01_config.json`, URDF, MJCF, CAD spec, tests, or any Mission evidence.

## Producer / consumer

- Producer: Software Engineer (creates `K1/research/audit.md` and `K1/research/coverage_report.md`).
- Consumer: Coordinator (K1-M1 gate review) + K1-T02..T05 research tasks (fill the coverage template).

## Failure modes avoided

- No robot numbers (torque, mass, dimensions, limits) appear in K1 files; all such values live in `requirements/atlas01_config.json`.
- No source URLs, standard IDs, or measurement values invented.
- No downloaded document treated as coverage complete without extracted-parameter and applicability assessment.
- No estimate labelled as measured or published.

## Out of scope for K1-T01

- Editing `atlas01_config.json`, URDF, MJCF, or CAD spec.
- Fetching live authoritative sources (K1-T02–T04).
- Writing environment specifications (K1-M2).
- Writing test cases or test execution (K1-M5).
- Creating or merging git branches, commits, pushes, or merges (Coordinator-controlled).
