# ATLAS-01 Mechanical Overlap Disposition - Task 9.1

**Repository:** `C:\Users\himan\Downloads\robs`
**Branch:** `main` (working tree; `agent-2-mass-budget` workstream)
**Base commit:** `f009781b03d73e7e5dc605132461d2f1d5404079`
**Status:** ADDITIVE - new document only; no canonical file modified
**Producer:** Software Engineer (Agent 2)
**Consumer:** Task 8 acceptance baseline (`docs/K1/mechanical_acceptance_review.md`), QA/Code Reviewer
**Related:** `docs/mechanical/interference_report.md` (Task 7), `mechanical/cad/verify_mechanical.py`, `tests/test_mechanical_interference.py`, `requirements/DESIGN_DECISIONS.md`

---

## 1. Purpose

Disposition each of the 10 non-adjacent zero-pose overlaps flagged in the Task 8 interference report (section 3). For every overlap this document records component identities (`link_a`, `link_b`), intersection volume, penetration-depth estimate, geometric location at the zero pose, whether the overlap is intentional (joint-adjacent-by-design vs unintended), and an engineering justification, classified with exactly three permitted labels and without applying any automatic volume threshold.

This document does **not** change the Task 8 PASS baseline (33 total / 15 joint-adjacent / 8 near-joint-2hop / 10 non-adjacent; DD-14 / R-08 unchanged), does **not** modify canonical files (`requirements/atlas01_config.json`, URDF, MJCF, CAD spec, tests), and proposes **no** component redesign.

## 2. Classification vocabulary (exactly three permitted labels)

No other label may be used. Volume alone is never sufficient for any label.

| Label | Meaning |
|---|---|
| `ACCEPTABLE WITH JUSTIFICATION` | Requires explicit engineering rationale (e.g., intentional zero-pose primitive proximity, no motion-path conflict). Volume alone is not sufficient. |
| `REDESIGN REQUIRED` | A redesign or geometry change is required before physical release; user must review proposed criteria before any redesign is authorized. Reserved in this task: **not applied to any overlap** (redesign not authorized here; see section 4). |
| `UNRESOLVED` | Insufficient evidence to classify; remains an open tracked item. An overlap without sufficient geometric or motion-path evidence remains `UNRESOLVED`, rather than being assumed acceptable. |

## 3. Summary table - all 10 non-adjacent overlaps

Volumes are the verifier-exact values from `mechanical/cad/verify_mechanical.py` (FreeCAD 26.3.0, exit 0); the rounded values in parentheses match the Task 8 interference report (section 3). All 10 overlaps are at the zero pose; none is joint-adjacent-by-design.

| # | link_a | link_b | Common volume (m3) | Penetration-depth estimate | Geometric location (zero pose) | Intentionality | Disposition |
|---|---|---|---|---|---|---|---|
| 1 | pelvis | right_thigh_link | 0.00039638 (reported 0.0003964) | ~0.03 m (thigh top into pelvis underside) | Top of right thigh cylinder (z ~ 0.50-0.86 m) intruding into underside of pelvis box (z ~ 0.83-0.97 m) at the right hip; overlap z ~ 0.83-0.86 m, y ~ -0.13 to -0.025 m | Unintended (non-adjacent; 4-hop chain, not joint-adjacent-by-design) | `UNRESOLVED` |
| 2 | pelvis | left_thigh_link | 0.00039638 (reported 0.0003964) | ~0.03 m (thigh top into pelvis underside) | Top of left thigh cylinder (z ~ 0.50-0.86 m) intruding into underside of pelvis box (z ~ 0.83-0.97 m) at the left hip; overlap z ~ 0.83-0.86 m, y ~ 0.025 to 0.13 m | Unintended (non-adjacent; 4-hop chain, not joint-adjacent-by-design) | `UNRESOLVED` |
| 3 | right_hand_link | right_thigh_link | 0.000091969 (reported 0.0000920) | ~0.015 m (y-overlap thickness) | Outer (y-negative) edge of right hand box overlapping the side of the right thigh cylinder at hip height; z ~ 0.715-0.815 m, y ~ -0.175 to -0.16 m | Unintended (non-adjacent; arm vs leg, not joint-adjacent-by-design) | `UNRESOLVED` |
| 4 | left_hand_link | left_thigh_link | 0.000091969 (reported 0.0000920) | ~0.015 m (y-overlap thickness) | Outer (y-positive) edge of left hand box overlapping the side of the left thigh cylinder at hip height; z ~ 0.715-0.815 m, y ~ 0.16 to 0.175 m | Unintended (non-adjacent; arm vs leg, not joint-adjacent-by-design) | `UNRESOLVED` |
| 5 | right_forearm_link | right_thigh_link | 0.000010934 (reported 0.0000109) | ~0.015 m (z-overlap), ~0.018 m (y-overlap) | Lower end of right forearm cylinder overlapping the top region of the right thigh cylinder; z ~ 0.845-0.86 m, y ~ -0.175 to -0.157 m | Unintended (non-adjacent; arm vs leg, not joint-adjacent-by-design) | `UNRESOLVED` |
| 6 | left_forearm_link | left_thigh_link | 0.000010934 (reported 0.0000109) | ~0.015 m (z-overlap), ~0.018 m (y-overlap) | Lower end of left forearm cylinder overlapping the top region of the left thigh cylinder; z ~ 0.845-0.86 m, y ~ 0.157 to 0.175 m | Unintended (non-adjacent; arm vs leg, not joint-adjacent-by-design) | `UNRESOLVED` |
| 7 | right_forearm_link | right_hip_roll_link | 0.000005795 (reported 0.0000058) | ~0.005 m (y-overlap thickness) | Lower end of right forearm cylinder overlapping the lower part of the right hip_roll cylinder at the hip; z ~ 0.845-0.90 m, y ~ -0.162 to -0.157 m | Unintended (non-adjacent; arm vs hip link, not joint-adjacent-by-design) | `UNRESOLVED` |
| 8 | left_forearm_link | left_hip_roll_link | 0.000005795 (reported 0.0000058) | ~0.005 m (y-overlap thickness) | Lower end of left forearm cylinder overlapping the lower part of the left hip_roll cylinder at the hip; z ~ 0.845-0.90 m, y ~ 0.157 to 0.162 m | Unintended (non-adjacent; arm vs hip link, not joint-adjacent-by-design) | `UNRESOLVED` |
| 9 | right_forearm_link | right_hip_yaw_link | 0.000002684 (reported 0.0000027) | ~0.003 m (y-overlap thickness) | Lower end of right forearm cylinder overlapping the right hip_yaw cylinder; z ~ 0.845-0.90 m, y ~ -0.16 to -0.157 m | Unintended (non-adjacent; arm vs hip link, not joint-adjacent-by-design) | `UNRESOLVED` |
| 10 | left_forearm_link | left_hip_yaw_link | 0.000002684 (reported 0.0000027) | ~0.003 m (y-overlap thickness) | Lower end of left forearm cylinder overlapping the left hip_yaw cylinder; z ~ 0.845-0.90 m, y ~ 0.157 to 0.16 m | Unintended (non-adjacent; arm vs hip link, not joint-adjacent-by-design) | `UNRESOLVED` |

**Disposition tally:** 10 x `UNRESOLVED`, 0 x `ACCEPTABLE WITH JUSTIFICATION`, 0 x `REDESIGN REQUIRED`.

## 4. Individual dispositions

### 4.1 Overlap 1 - pelvis <-> right_thigh_link
- **Component identities:** `link_a` = `pelvis`, `link_b` = `right_thigh_link` (solids `pelvis_solid_0`, `right_thigh_link_solid_0`).
- **Intersection volume:** 0.00039638 m3 (reported as 0.0003964 m3).
- **Penetration-depth estimate:** ~0.03 m vertical intrusion - thigh cylinder top (z ~ 0.86 m) into pelvis box underside (z ~ 0.83 m) within the shared x-y footprint. Derived from primitive bounding overlap, not a per-pair verified depth.
- **Geometric location:** Right hip. Top of the right thigh cylinder (cylinder radius 0.075 m, length 0.36 m, centred at (0, -0.1, 0.68) m) intrudes into the underside of the pelvis box (size [0.2, 0.26, 0.14] m, centred at (0, 0, 0.90) m). Overlap region: z ~ 0.83-0.86 m, x ~ [-0.075, 0.075] m, y ~ [-0.13, -0.025] m.
- **Intentionality:** Unintended. Non-adjacent (pelvis -> hip_yaw -> hip_roll -> hip_pitch -> thigh, a 4-hop chain); not joint-adjacent-by-design. Acknowledged as zero-pose primitive proximity by DD-14 ("pelvis and hip links") but not joint-adjacent-by-design.
- **Engineering justification:** This is the largest non-adjacent overlap (tied with overlap 2). It lies in the same leg kinematic chain at the hip and DD-14 documents this overlap type as a known zero-pose primitive consequence under the floor-only collision policy (self-collision disabled; R-08 open; no geometry change made). However, acceptability cannot be declared: no joint-limit-pose / motion-path analysis exists (planned follow-on, interference report section 5), no per-pair penetration depth is computed by the verifier (common volume only), and volume alone is explicitly insufficient (no automatic threshold). DD-14 keeps R-08 open - it does not close this overlap per-pair.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check; confirmation of no motion-path conflict.

### 4.2 Overlap 2 - pelvis <-> left_thigh_link
- **Component identities:** `link_a` = `pelvis`, `link_b` = `left_thigh_link` (solids `pelvis_solid_0`, `left_thigh_link_solid_0`).
- **Intersection volume:** 0.00039638 m3 (reported as 0.0003964 m3).
- **Penetration-depth estimate:** ~0.03 m vertical intrusion (mirror of overlap 1).
- **Geometric location:** Left hip (mirror of overlap 1 at y = +0.1 m). Overlap region: z ~ 0.83-0.86 m, x ~ [-0.075, 0.075] m, y ~ [0.025, 0.13] m.
- **Intentionality:** Unintended. Non-adjacent (4-hop chain); not joint-adjacent-by-design. Acknowledged primitive proximity per DD-14.
- **Engineering justification:** Mirror of overlap 1; same reasoning applies (largest non-adjacent overlap, same kinematic chain, DD-14 documented, R-08 open, no motion-path analysis, no per-pair depth, volume alone insufficient).
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check; confirmation of no motion-path conflict.

### 4.3 Overlap 3 - right_hand_link <-> right_thigh_link
- **Component identities:** `link_a` = `right_hand_link`, `link_b` = `right_thigh_link` (solids `right_hand_link_solid_0`, `right_thigh_link_solid_0`).
- **Intersection volume:** 0.000091969 m3 (reported as 0.0000920 m3).
- **Penetration-depth estimate:** ~0.015 m y-overlap thickness (hand box edge into thigh cylinder side). Derived from primitive bounding overlap.
- **Geometric location:** Right hip-thigh region. Outer (y-negative) edge of the right hand box (size [0.1, 0.08, 0.1] m, centred at (0, -0.2, 0.765) m) overlapping the side of the right thigh cylinder. Overlap region: z ~ 0.715-0.815 m, x ~ [-0.05, 0.05] m, y ~ [-0.175, -0.16] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs leg; not connected by 1 or 2 joints); not joint-adjacent-by-design.
- **Engineering justification:** DD-14 documents "hands and forearms through the thighs" as a known zero-pose overlap type under the floor-only collision policy. However, this is an arm-over-leg overlap with no kinematic adjacency, and no motion-path analysis exists to confirm it is harmless across arm or leg motion. Volume alone is insufficient. R-08 remains open.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check covering arm and leg motion; confirmation of no motion-path conflict.

### 4.4 Overlap 4 - left_hand_link <-> left_thigh_link
- **Component identities:** `link_a` = `left_hand_link`, `link_b` = `left_thigh_link` (solids `left_hand_link_solid_0`, `left_thigh_link_solid_0`).
- **Intersection volume:** 0.000091969 m3 (reported as 0.0000920 m3).
- **Penetration-depth estimate:** ~0.015 m y-overlap thickness (mirror of overlap 3).
- **Geometric location:** Left hip-thigh region (mirror of overlap 3 at y = +0.2/+0.1 m). Overlap region: z ~ 0.715-0.815 m, x ~ [-0.05, 0.05] m, y ~ [0.16, 0.175] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs leg); not joint-adjacent-by-design.
- **Engineering justification:** Mirror of overlap 3; same reasoning applies (DD-14 documented type, arm-over-leg non-adjacency, no motion-path analysis, volume alone insufficient, R-08 open).
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check covering arm and leg motion; confirmation of no motion-path conflict.

### 4.5 Overlap 5 - right_forearm_link <-> right_thigh_link
- **Component identities:** `link_a` = `right_forearm_link`, `link_b` = `right_thigh_link` (solids `right_forearm_link_solid_0`, `right_thigh_link_solid_0`).
- **Intersection volume:** 0.000010934 m3 (reported as 0.0000109 m3).
- **Penetration-depth estimate:** ~0.015 m z-overlap, ~0.018 m y-overlap (forearm lower end into thigh top region). Derived from primitive bounding overlap.
- **Geometric location:** Right hip-thigh region. Lower end of the right forearm cylinder (radius 0.043 m, length 0.22 m, centred at (0, -0.2, 0.955) m) overlapping the top region of the right thigh cylinder. Overlap region: z ~ 0.845-0.86 m, x ~ [-0.043, 0.043] m, y ~ [-0.175, -0.157] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs leg); not joint-adjacent-by-design.
- **Engineering justification:** DD-14 documented overlap type ("hands and forearms through the thighs") under floor-only collision. Smallest-volume class of the hand/forearm-to-thigh overlaps, but still non-adjacent with no motion-path confirmation. Volume alone insufficient; R-08 open.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check covering arm and leg motion; confirmation of no motion-path conflict.

### 4.6 Overlap 6 - left_forearm_link <-> left_thigh_link
- **Component identities:** `link_a` = `left_forearm_link`, `link_b` = `left_thigh_link` (solids `left_forearm_link_solid_0`, `left_thigh_link_solid_0`).
- **Intersection volume:** 0.000010934 m3 (reported as 0.0000109 m3).
- **Penetration-depth estimate:** ~0.015 m z-overlap, ~0.018 m y-overlap (mirror of overlap 5).
- **Geometric location:** Left hip-thigh region (mirror of overlap 5). Overlap region: z ~ 0.845-0.86 m, x ~ [-0.043, 0.043] m, y ~ [0.157, 0.175] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs leg); not joint-adjacent-by-design.
- **Engineering justification:** Mirror of overlap 5; same reasoning applies.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check covering arm and leg motion; confirmation of no motion-path conflict.

### 4.7 Overlap 7 - right_forearm_link <-> right_hip_roll_link
- **Component identities:** `link_a` = `right_forearm_link`, `link_b` = `right_hip_roll_link` (solids `right_forearm_link_solid_0`, `right_hip_roll_link_solid_0`).
- **Intersection volume:** 0.000005795 m3 (reported as 0.0000058 m3).
- **Penetration-depth estimate:** ~0.005 m y-overlap thickness (forearm lower end into hip_roll cylinder side). Derived from primitive bounding overlap.
- **Geometric location:** Right hip. Lower end of the right forearm cylinder overlapping the lower part of the right hip_roll cylinder (radius 0.062 m, length 0.06 m, centred at (0, -0.1, 0.87) m). Overlap region: z ~ 0.845-0.90 m, x ~ [-0.043, 0.043] m, y ~ [-0.162, -0.157] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs hip link); not joint-adjacent-by-design.
- **Engineering justification:** DD-14 documents "pelvis and hip links" as a known zero-pose overlap type. Forearm-to-hip_roll is non-adjacent (arm vs leg kinematic tree) with no motion-path confirmation. Volume alone insufficient; R-08 open.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check; confirmation of no motion-path conflict.

### 4.8 Overlap 8 - left_forearm_link <-> left_hip_roll_link
- **Component identities:** `link_a` = `left_forearm_link`, `link_b` = `left_hip_roll_link` (solids `left_forearm_link_solid_0`, `left_hip_roll_link_solid_0`).
- **Intersection volume:** 0.000005795 m3 (reported as 0.0000058 m3).
- **Penetration-depth estimate:** ~0.005 m y-overlap thickness (mirror of overlap 7).
- **Geometric location:** Left hip (mirror of overlap 7). Overlap region: z ~ 0.845-0.90 m, x ~ [-0.043, 0.043] m, y ~ [0.157, 0.162] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs hip link); not joint-adjacent-by-design.
- **Engineering justification:** Mirror of overlap 7; same reasoning applies.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check; confirmation of no motion-path conflict.

### 4.9 Overlap 9 - right_forearm_link <-> right_hip_yaw_link
- **Component identities:** `link_a` = `right_forearm_link`, `link_b` = `right_hip_yaw_link` (solids `right_forearm_link_solid_0`, `right_hip_yaw_link_solid_0`).
- **Intersection volume:** 0.000002684 m3 (reported as 0.0000027 m3).
- **Penetration-depth estimate:** ~0.003 m y-overlap thickness (forearm lower end into hip_yaw cylinder side). Derived from primitive bounding overlap.
- **Geometric location:** Right hip. Lower end of the right forearm cylinder overlapping the right hip_yaw cylinder (radius 0.06 m, length 0.06 m, centred at (0, -0.1, 0.87) m). Overlap region: z ~ 0.845-0.90 m, x ~ [-0.043, 0.043] m, y ~ [-0.16, -0.157] m. Smallest non-adjacent overlap.
- **Intentionality:** Unintended. Non-adjacent (arm vs hip link); not joint-adjacent-by-design.
- **Engineering justification:** DD-14 documented overlap type ("pelvis and hip links"). Smallest volume of the 10, but volume is not an acceptance rule; non-adjacent with no motion-path confirmation. Volume alone insufficient; R-08 open.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check; confirmation of no motion-path conflict.

### 4.10 Overlap 10 - left_forearm_link <-> left_hip_yaw_link
- **Component identities:** `link_a` = `left_forearm_link`, `link_b` = `left_hip_yaw_link` (solids `left_forearm_link_solid_0`, `left_hip_yaw_link_solid_0`).
- **Intersection volume:** 0.000002684 m3 (reported as 0.0000027 m3).
- **Penetration-depth estimate:** ~0.003 m y-overlap thickness (mirror of overlap 9).
- **Geometric location:** Left hip (mirror of overlap 9). Overlap region: z ~ 0.845-0.90 m, x ~ [-0.043, 0.043] m, y ~ [0.157, 0.16] m.
- **Intentionality:** Unintended. Non-adjacent (arm vs hip link); not joint-adjacent-by-design.
- **Engineering justification:** Mirror of overlap 9; same reasoning applies.
- **Disposition:** `UNRESOLVED`.
- **Evidence relied on:** Verifier run (exit 0), CAD spec primitive geometry, DD-14, DD-06.
- **Evidence missing / required to resolve:** Per-pair penetration depth; joint-limit-pose (motion-path) interference check; confirmation of no motion-path conflict.

### 4.11 Notes on the reserved redesign label
The label `REDESIGN REQUIRED` (redesign or geometry change required before physical release; user must review proposed criteria before any redesign is authorized) is **reserved and not applied to any overlap** in this disposition. No redesign is proposed or authorized here, consistent with the Task 8 restriction that no component redesign is in scope and that redesign criteria must be reviewed by the user first.

## 5. Supporting evidence
- **Verifier reproduction (due diligence):** `freecadcmd mechanical/cad/verify_mechanical.py` under FreeCAD 26.3.0 exited 0 and emitted `ATLAS_MECH_INTERFERENCE` JSON reporting 33 overlapping pairs: 15 joint-adjacent, 8 near-joint-2hop, 10 non-adjacent; R-08 reference preserved (46 contacts quoted, ~0.07 m penetration; computed overlapping pairs 33). Exact non-adjacent volumes match the Task 8 report's rounded values (see section 3). No canonical file was read or written by the verifier beyond its normal read-only operation.
- **CAD spec geometry:** `mechanical/cad/atlas01_cad_spec.json` provides one primitive solid per link with placement matrices at the zero pose (DD-09). Geometric locations and penetration-depth estimates in sections 3-4 are derived from these primitive dimensions and placements (boxes/cylinders, SI metres, DD-02 frame).
- **DD-14 (`requirements/DESIGN_DECISIONS.md`):** Floor-only robot collision policy. At the zero pose, non-adjacent link primitives overlap (documented examples include hands and forearms through the thighs, pelvis and hip links); self-collision disabled; R-08 stays open (46 robot-robot contacts at the zero pose with penetration up to about 0.07 m); no geometry, dimension, mass or limit change was made to remove the overlap.
- **DD-06 (`requirements/DESIGN_DECISIONS.md`):** Primitive-only geometry, zero external assets - the robot is a mannequin; overlaps are a consequence of primitive placement at the zero pose, not mesh-fit issues.
- **Task 8 acceptance baseline (`docs/K1/mechanical_acceptance_review.md`):** Criterion 5 (interference findings and R-08 preservation) PASS; open item 1 records the 10 non-adjacent overlaps as flagged, not dispositioned, requiring engineering disposition before any physical release. Task 8 PASS baseline remains unchanged by this document.
- **Test contract (`tests/test_mechanical_interference.py`):** 6 tests pass, including `test_overlap_pair_counts` (33 / 15 / 8 / 10), `test_r08_preserved` (46 contacts / ~0.07 m), and `test_non_adjacent_overlaps_documented` (all 10 non-adjacent overlaps classified and listed).
- **Explicit method constraint:** No automatic volume threshold (e.g., 0.001 m3) was applied to any overlap. Volume alone cannot establish whether an overlap is harmless; every overlap above is `UNRESOLVED` pending motion-path evidence.

## 6. Unresolved questions
The following items remain open and are tracked here rather than assumed resolved:

1. **Per-pair penetration depth:** The verifier reports common volume only; no per-pair penetration depth is computed. The estimates in sections 3-4 are derived from primitive bounding overlap and are not verified penetration depths.
2. **Joint-limit-pose / motion-path interference:** Not yet executed (planned follow-on, interference report section 5; Task 8 open item 2). Without it, no overlap can be confirmed free of motion-path conflict, so none is classified `ACCEPTABLE WITH JUSTIFICATION`.
3. **Harmlessness across motion:** Whether any of the 10 overlaps is harmless during arm or leg motion is unknown; zero-pose only has been checked.
4. **Classification criteria review:** The criteria for applying `ACCEPTABLE WITH JUSTIFICATION` versus the reserved `REDESIGN REQUIRED` redesign label must be reviewed by the user before any redesign is authorized. No redesign is proposed in this document.
5. **R-08 status:** R-08 remains open per DD-14 (46 contacts / ~0.07 m penetration); this document claims no per-overlap closure of R-08.

## 7. Conformance - invariants honored
- Task 8 counts preserved: 33 total / 15 joint-adjacent / 8 near-joint-2hop / 10 non-adjacent (unchanged).
- DD-14 and R-08 unchanged: R-08 quoted as 46 robot-robot contacts at the zero pose with penetration up to about 0.07 m; not concealed, not downgraded, not reclassified.
- No canonical files modified: `requirements/atlas01_config.json`, URDF, MJCF, CAD spec, and tests untouched (additive-only rule; new document under `docs/mechanical/` only).
- No component redesign proposed; reserved redesign label not applied.
- No automatic volume threshold applied to any overlap.
- Task 8 acceptance PASS remains unchanged; this document is the disposition input to QA/Code Review against that baseline.

## 8. Disposition outcome
All 10 non-adjacent zero-pose overlaps are classified **`UNRESOLVED`**. None is concealed; none is declared acceptable without engineering justification; no redesign is proposed. All 10 remain open tracked items pending per-pair penetration depth, joint-limit-pose (motion-path) interference analysis, and user review of the classification criteria before any redesign is authorized.

*This is a digital engineering disposition document only. A simulation is not physical validation. No physical interference testing or manufacturing-readiness claim is made.*
