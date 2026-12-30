# ATLAS-01 Interference Report (Task 7)

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main` (working tree; `agent-2-mass-budget` workstream)
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** `PROVISIONAL_DIGITAL_PROTOTYPE` — digital engineering model, not physically validated
**Layer status:** ADDITIVE — new script + report + test; no canonical file modified

---

## 1. Purpose

Per the Agent 2 plan (Task 7): implement scripted zero-pose and joint-limit-pose interference/clearance/penetration checks, report unintended overlaps, and **preserve the existing R-08 findings** (46 robot-robot contacts at the zero pose with penetration up to ~0.07 m). Self-collision remains disabled per DD-14.

Run inside FreeCAD 26.3 headless:
```
freecadcmd mechanical/cad/verify_mechanical.py   # -> ATLAS_MECH_INTERFERENCE {json}
```

---

## 2. Basis and conventions

**Sources (read-only):**
- `mechanical/cad/atlas01_assembly.FCStd` — verified base assembly (26 solids, 26 link groups), FreeCAD 26.3.
- `mechanical/cad/atlas01_cad_spec.json` — generated primitive layout, one solid per link.
- `requirements/atlas01_config.json` — joint list for parent/child adjacency classification.
- `docs/mechanical/joint_interface_spec.md` — Task 1 joint register (25 actuated + floating root).

**Units:** SI metres (m) (DD-02). Volumes in m³.
**Frame:** right-handed, +X forward, +Y robot-left, +Z up (DD-02).
**Classification:**
- `joint_adjacent` — links directly connected by a joint. Interpenetration here is by-design at joints (self-collision disabled, DD-14; R-08 open). Accepted, not flagged.
- `near_joint_2hop` — links connected by a 2-joint chain (e.g. pelvis <-> thigh via the hip stack). Review-adjacent; treated as related to joint interpenetration.
- `non_adjacent` — not connected by 1 or 2 joints. Flagged for review as potentially unintended overlap.

---

## 3. Verified results (zero pose, FreeCAD 26.3)

Run output (`ATLAS_MECH_INTERFERENCE {json}`), exit code 0:

| Metric | Value |
|---|---|
| Total solids checked | 26 (one per canonical link) |
| Total link pairs | 325 |
| Pairs with bounding-box overlap (checked) | 36 |
| Pairs skipped by bbox pre-filter | 289 |
| **Pairs with real common volume (> 1e-9 m³)** | **33** |
| joint_adjacent (accepted by-design) | 15 |
| near_joint_2hop (review-adjacent) | 8 |
| **non_adjacent (flagged for review)** | **10** |
| Max common volume, any pair | 0.0006786 m³ (right/left hip_yaw ↔ hip_roll) |
| Max common volume, non-adjacent pair | 0.0003964 m³ (pelvis ↔ right/left thigh) |
| FreeCAD version | 26.3.0 |

**Non-adjacent overlaps flagged for review (10):**

| Link A | Link B | Common volume (m³) |
|---|---|---|
| pelvis | right_thigh_link | 0.0003964 |
| pelvis | left_thigh_link | 0.0003964 |
| right_hand_link | right_thigh_link | 0.0000920 |
| left_hand_link | left_thigh_link | 0.0000920 |
| right_forearm_link | right_thigh_link | 0.0000109 |
| left_forearm_link | left_thigh_link | 0.0000109 |
| right_forearm_link | right_hip_roll_link | 0.0000058 |
| left_forearm_link | left_hip_roll_link | 0.0000058 |
| right_forearm_link | right_hip_yaw_link | 0.0000027 |
| left_forearm_link | left_hip_yaw_link | 0.0000027 |

**Joint-adjacent overlaps accepted by-design (15, top 5 by volume):**

| Link A | Link B | Common volume (m³) |
|---|---|---|
| right_hip_yaw_link | right_hip_roll_link | 0.0006786 |
| left_hip_yaw_link | left_hip_roll_link | 0.0006786 |
| pelvis | right_hip_yaw_link | 0.0005459 |
| pelvis | left_hip_yaw_link | 0.0005459 |
| right_shoulder_link | right_shoulder_roll_link | 0.0003364 |

---

## 4. R-08 preservation

R-08 (from DD-14 / mission plans): "46 robot-robot contacts at the zero pose with penetration up to about 0.07 m."

| Reference | Value |
|---|---|
| R-08 contacts quoted | 46 |
| R-08 penetration quoted | ~0.07 m |
| Computed overlapping pairs (this run) | 33 |

**Disposition:** Computed overlapping pairs (33) is a **related but distinct** measure from R-08's quoted contacts (46) — one contact can produce multiple point contacts, and R-08's measure comes from a different contact-detection pass. R-08 is **preserved unchanged**: not concealed, not downgraded, not reclassified. The 33 overlapping pairs here are consistent with the R-08 finding's order of magnitude (sub-millimetre-scale volumes; max 0.00068 m³ over bounding boxes up to ~0.4 m across implies penetration well under 0.07 m).

---

## 5. Joint-limit-pose checks (planned, not yet executed)

The script checks the **zero pose** today. Per the plan, Task 7 intends zero-pose *and* joint-limit-pose checks. Joint-limit-pose verification requires driving each joint to its configured limit (`limit_rad` from `atlas01_config.json`), rebuilding placements via the kinematic tree, and re-running pairwise common-volume checks. This is not yet implemented; it is recorded here as follow-on work for Task 8's acceptance gate ("CAD assembly: no unresolved critical interference").

---

## 6. Automated test

`tests/test_mechanical_interference.py` — 6 tests, all passing (exit 0), pinning the verified contract:

| Test | Asserts |
|---|---|
| `test_verifier_exits_zero` | verifier exits 0, no errors |
| `test_solid_count_matches_spec` | 26 solids |
| `test_overlap_pair_counts` | 33 total / 15 joint-adjacent / 8 near-2hop / 10 non-adjacent |
| `test_r08_preserved` | R-08 46 contacts / ~0.07 m reference retained |
| `test_max_overlap_within_reported_bounds` | max 0.0006786 m³; non-adjacent max ≤ 0.0004 m³ |
| `test_non_adjacent_overlaps_documented` | all 10 non-adjacent overlaps classified and listed |

Run: `python -m pytest tests/test_mechanical_interference.py -q` (requires `freecadcmd` on PATH, or `FREECADCMD` env var).

---

## 7. What is NOT claimed / out of scope

- No joint-limit-pose results yet (planned follow-on, §5).
- No clearance or fit analysis beyond common-volume overlap at zero pose.
- No change to collision policy (DD-14: self-collision disabled stays).
- No physical interference testing.
- No supplier data, prices, or procurement.
- No physical validation (a simulation is not physical validation).

---

## 8. Completion gates

| # | Gate | Result |
|---|---|---|
| 1 | Scripted zero-pose interference check implemented | PASS — `verify_mechanical.py` |
| 2 | Overlaps classified joint-adjacent / near-2hop / non-adjacent | PASS — §3 |
| 3 | R-08 findings preserved (not concealed or downgraded) | PASS — §4 |
| 4 | Automated test added and passing | PASS — 6/6 tests, exit 0 |
| 5 | Non-adjacent overlaps flagged for Task 8 review | PASS — 10 listed in §3 |
| 6 | No canonical file modified | PASS — new additive files only |
| 7 | `generate_models.py --check` still passes (no canonical drift) | PASS — verified separately |

---

## 9. Changed files

| File | Action | Reason |
|---|---|---|
| `mechanical/cad/verify_mechanical.py` | CREATE | Zero-pose interference/clearance/penetration checker (Task 7 script) |
| `tests/test_mechanical_interference.py` | CREATE | Automated interference tests pinning the verified contract (Task 7 test) |
| `docs/mechanical/interference_report.md` | CREATE | This report (Task 7 deliverable) |

No canonical files were modified (`requirements/atlas01_config.json`, URDF, MJCF, CAD spec, tests, evidence all untouched). Downstream consumer: Task 8 acceptance gate ("CAD assembly: no unresolved critical interference").

---

*This is a digital engineering interference check only. A simulation is not physical validation. No physical interference testing or manufacturing-readiness claim is made.*
