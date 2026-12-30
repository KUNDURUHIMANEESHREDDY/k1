# A3 — Combined Humanoid Model Readiness Decision

**Status:** Decision document submitted for coordinator approval. Read-only consolidation — no files modified during this review.

**Inputs consolidated:**
1. `docs/K1/legacy_humanoid_integration_audit.md` (Task 1 — legacy-to-K1 compatibility audit)
2. `control/standing.py` + `simulation/results/mission_002_standing.json` (A3 humanoid review + evidence audit)
3. `simulation/environments/residential.py` + `tests/test_residential_environment.py` (A3 environment review)

---

## 1. Accepted decisions

| # | Decision | Coordinator position | Status |
|---|----------|---------------------|--------|
| 1 | Adopt all 18 standing criteria | Approve | Approved |
| 2 | Reuse existing `StandingController` (no rewrite) | Approve | Approved |
| 3 | Keep root actuation disabled | Approve | Approved |
| 4 | Code-only grasp targeting from `right_hand_link` | Approve as design direction | Approved (design direction only) |
| 5 | Fresh 10-second standing experiment | Defer authorization | Deferred |
| 6 | Defer dynamic locomotion | Approve | Approved |

**Basis for approved decisions:**
- Decision 1: All 18 `STANDING_CRITERIA` match `mission_002_standing.json` criteria_definitions exactly (control/standing.py lines 30-50).
- Decision 2: `StandingController` is 25/25 joint-compatible with K1 torque actuators; joint-PD torque control already implemented; gains/limits from canonical config.
- Decision 3: K1 has no root actuators by design; standing uses joint torques (hip/ankle strategy).
- Decision 4: K1 has no `grasp_site` or end-effector frame; hands are rigid boxes. Code-only IK from link positions avoids canonical change.
- Decision 5: Deferred pending contact-validation tests and resolution of duplicate-floor/friction ambiguities (Section 2).
- Decision 6: Static-load-case margins only; no duty cycle, thermal, or gearbox data; supplier selection needed before locomotion claims.

---

## 2. Unresolved risks and evidence gaps

| Risk | Severity | Source | Required resolution |
|------|----------|--------|---------------------|
| **Robot–floor / robot–wall / robot–furniture contact** | Medium (verify, not block) | MuJoCo contact rule is OR: `(contype_i & conaffinity_j) != 0 OR (contype_j & conaffinity_i) != 0`. Robot `contype=2, conaffinity=1` vs floor/wall/furniture `contype=1, conaffinity=1` → `(2&1)=0 OR (1&1)=1` → contact permitted. Verified by Mission 002 evidence (both_feet_contact_fraction=1.0). Needs experimental confirmation in composite environment. | Add contact-validation tests to verify robot feet contact floor in composite before standing experiment. |
| **Robot self-collision** | Filtered (by design) | Robot vs Robot: `(2&1)=0 OR (2&1)=0` → no contact. CAD overlap (46 pairs / ~0.07 m) is a separate mechanical-design concern (R-08, Task 8 gate), not a MuJoCo contact issue. | Track under Task 8 gate; not a standing criterion. |
| **Duplicate floor contact** | Low (verify) | Two floors exist: canonical `floor` (atlas01.xml line 13) and `res_floor` (residential.py line 431), both contype=1/conaffinity=1. Potential duplicate contact points or friction ambiguity. | Verify single effective floor contact in composite; confirm no duplicate contact artifacts. |
| **Floor friction ambiguity** | Medium | Canonical floor friction `1 0.5 0.1` (atlas01.xml line 13); residential floor friction `[0.6, 0.3, 0.1]` (residential.py line 149), synthetic/provisional, no world-DB entry. | Confirm which friction applies in composite; replace provisional value with measured data per replacement trigger. |
| **Ramp–floor intersection** | Low (verify) | Ramp body placed at `_RAMP_POS_Z` (residential.py line 119) may intersect floor plane. | Verify no unintended ramp–floor contact in composite. |
| **Corridor–floor overlap** | Low (verify) | Corridor floor box at z=0.005 (residential.py line 467) overlaps main floor plane at z=0. | Verify no unintended corridor–floor contact in composite. |
| Torque parameters provisional | High | `atlas01_config.json`: `PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS`, `ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA` | Supplier selection and actuator validation before dynamic locomotion claims. |
| Self-collision disabled (~0.07 m CAD penetration at zero pose) | Medium | R-08 open; `verify_mechanical.py` DD-14 | Acceptable for standing (collision-filtered); may need review for locomotion. |
| Floor friction provisional | Medium | `residential.py` line 149: `[0.6, 0.3, 0.1]`, no world-DB entry | Replace with supplier-measured flooring/footwear friction per replacement trigger. |
| No block/shelf in canonical model | Medium | `atlas01.xml` + residential fragment: no block/shelf objects | Add runtime block/shelf scene (additive XML, no canonical change) for manipulation tests. |
| Historical Mission 002 evidence not rerun | High | `simulation/results/mission_002_standing.json` — 5 runs, all pass, repeatability 1e-09 | Fresh standing experiment on K1 required before claiming standing as newly verified. |
| K1 status `PROVISIONAL_DIGITAL_PROTOTYPE` | High | `atlas01_config.json` meta.status | Not physically validated; not manufacturing-ready. |

---

## 3. Standing acceptance criteria (18, pre-registered)

All from `control/standing.py` STANDING_CRITERIA (lines 30-50), matching `mission_002_standing.json` exactly:

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | finite_simulation_state | state finite at every step |
| 2 | steps_completed | == 5000 (10.0 s at 0.002 s) |
| 3 | pelvis_z_mean_m | within 0.900 +/- 0.020 m |
| 4 | pelvis_z_max_deviation_m | <= 0.050 m |
| 5 | pelvis_vertical_drift_m | <= 0.010 m |
| 6 | pelvis_horizontal_drift_m | <= 0.050 m |
| 7 | pelvis_max_tilt_deg | <= 5.0 deg |
| 8 | torso_max_tilt_deg | <= 5.0 deg |
| 9 | max_joint_limit_violation_rad | <= 0.001 rad |
| 10 | both_feet_contact_fraction | >= 0.95 of window steps |
| 11 | non_foot_floor_contact_steps_window | == 0 |
| 12 | right_foot_slip_m | <= 0.020 m |
| 13 | left_foot_slip_m | <= 0.020 m |
| 14 | max_command_excess_nm | <= 1e-06 N m |
| 15 | max_applied_excess_nm | <= 1e-06 N m |
| 16 | max_utilisation_window | <= 0.80 |
| 17 | max_hinge_speed_window_rad_s | <= 0.10 rad/s |
| 18 | max_hinge_speed_excess_over_velocity_max_rad_s | <= 1e-09 rad/s |

Repeatability: 5 runs, all pass, metrics identical within 1e-09.

---

## 4. Bounded implementation proposal

**Not authorized yet.** This is the scope to be approved before Task 3 begins.

### Files a future implementation would need to modify (proposed, not yet authorized)

| File | Role | Action |
|------|------|--------|
| `control/standing.py` | StandingController joint-PD torque control | Reuse as-is; verify K1 compatibility (already done). No changes expected unless test harness integration needed. |
| `tests/test_standing_readiness.py` | NEW — standing readiness test suite | CREATE: model wiring, zero pose, 10 s standing run, 18 criteria, repeatability. |
| `tests/test_contact_resolution.py` | NEW — robot-floor contact verification | CREATE: verify robot collision geoms contact floor in composite environment. |
| `simulation/results/mission_002_standing.json` | Mission 002 evidence | Regenerate only if fresh standing experiment is authorized and run. |
| `scripts/run_mission002_standing.py` | Standing experiment runner | May need K1-specific invocation for fresh experiment. |

### Proposed tests (bounded, acceptance-gated)

1. **Model wiring:** all 25 joint names resolve, all 25 actuator IDs resolve as torque motors, actuator_trnid maps correctly, no root actuators present.
2. **Contact resolution:** robot feet contact floor in composite environment (resolves the contype/conaffinity question experimentally).
3. **Zero pose:** pelvis at z=0.9000 m, feet on floor, no robot-robot contacts at zero pose.
4. **Standing run:** 10.0 s joint-PD torque hold; all 18 criteria pass; failure_reasons empty.
5. **Repeatability:** 5 runs; all pass; scalar metrics identical within 1e-09.
6. **Limit enforcement:** joint pushed past limit → torque drives back; torque clipped to torque_max_nm; velocity-limit guard zeroes torque at speed limit.
7. **Zero-control stepping (baseline):** robot falls under gravity; no NaN; confirms model loads (NOT balance validation).

### Acceptance conditions for implementation start

- [ ] Contact configuration resolved (robot feet contact floor experimentally)
- [ ] 18 STANDING_CRITERIA adopted as acceptance standard
- [ ] Fresh standing experiment authorized (10.0 s, joint-PD torque control)
- [ ] Bounded implementation scope approved by coordinator
- [ ] No canonical XML or configuration changes without separate approval

---

## 5. Phase A — Separate implementation authorization (contact validation)

**Scope:** Fix the residential environment and add contact-validation tests. No standing experiment, no locomotion, no controller changes.

**Files to modify (Phase A only, not yet authorized):**
| File | Action |
|------|--------|
| `tests/test_contact_resolution.py` | CREATE — verify robot feet contact floor in composite environment |
| `tests/test_duplicate_floor.py` | CREATE — verify single effective floor contact in composite |
| `tests/test_ramp_corridor_contact.py` | CREATE — verify no unintended ramp–floor or corridor–floor contact |
| `simulation/environments/residential.py` | EDIT — confirm/clarify floor friction and duplicate floor handling (no canonical XML change) |

**Phase A tests:**
1. **Contact resolution:** robot feet contact floor in composite environment (experimental confirmation of contype/conaffinity OR rule).
2. **Duplicate floor:** single effective floor contact; no duplicate contact artifacts from canonical `floor` + `res_floor`.
3. **Ramp–floor intersection:** no unintended contact between ramp body and floor plane.
4. **Corridor–floor overlap:** no unintended contact between corridor floor box and main floor plane.
5. **Friction confirmation:** identify which friction value applies in composite (canonical `1 0.5 0.1` vs residential `[0.6, 0.3, 0.1]`).

**Phase A acceptance conditions:**
- [ ] Robot feet contact floor experimentally confirmed in composite
- [ ] Single effective floor contact verified (no duplicate contact artifacts)
- [ ] No unintended ramp–floor or corridor–floor contact
- [ ] Floor friction source identified and documented

**Not in Phase A:** standing controller, standing experiment, locomotion, grasp integration, canonical XML changes.

---

## 6. What remains blocked (no implementation until resolved)

1. **Coordinator approval of this combined A3 decision document** — this is the current gate.
2. **Phase A authorization** — separate implementation scope for contact validation (above).
3. **Phase A test evidence review** — contact-validation test results must be reviewed before fresh standing experiment authorization.
4. **Fresh standing experiment authorization** (Decision 5, deferred) — Mission 002 evidence is historical; K1 standing not newly verified.
5. **Task 3 scope** — bounded implementation plan for standing controller integration.
6. **M10 scope** — not yet defined or authorized.

---

## 7. Repository freeze status

- No files created, modified, deleted, or renamed during this consolidation.
- No commits or pushes performed.
- Task 3: Not authorized.
- M10: Not authorized.
- No standing or locomotion experiments run.
- Phase A: Not authorized.
- Next step: explicit coordinator approval of this decision document, then Phase A implementation authorization.

---

## 8. Status correction (<PII type="DATE" id="12"/>, coordinator)

Sections 6-7 above are superseded by later events; §1-5 decisions and criteria remain in force.

- Phase A was subsequently implemented and independently verified (`docs/K1/phase_a_independent_verification.md`): duplicate `res_floor` removed from `simulation/environments/residential.py`; 31 targeted contact/environment tests and 228-test full suite PASS per that report; canonical `atlas01.xml` sha256 unchanged (`0e567ef7…968`).
- G-7 (`docs/K1/g7_standing_experiment_report.md`, 5.0 s / 3 runs / 14 criteria via temporary runner) is **preliminary evidence only** and does not satisfy the 18-criteria / 10.0 s / 5-run acceptance pre-registered in §3.
- User authorized <PII type="DATE" id="13"/>: run the canonical acceptance experiment as-is via `scripts/run_mission002_standing.py`, independent re-verification, then a local commit on `main` (no push). Perturbation testing requires separate pre-registration and is deferred.
- Canonical config/URDF/MJCF/CAD remain unmodified.
