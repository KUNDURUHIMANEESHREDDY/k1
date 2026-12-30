# Mission 005 — Humanoid Architecture Resolution & Self-Collision Engineering

## Status
INVESTIGATION REPORT AND PLAN — AWAITING USER APPROVAL

Branch: none yet (to be created from Mission 003 @ `dbd58d7`)
Worktree: none yet (to be created separately from Mission 004)
Base commit: `dbd58d7` (Mission 003)

---

## 1. Alignment & Categorization

**Category:** FEATURE (architecture investigation + validation framework, no implementation of canonical changes)

**Goal:** Improve ATLAS-01 engineering credibility by reviewing/resolving A1–A5 architecture decisions, investigating R-08 self-collision, and building a reproducible collision validation framework. Investigation + recommendations only — no canonical architecture changes without explicit approval.

**Preservation rules:**
- Do not modify `requirements/atlas01_config.json` without approval.
- Do not modify Mission 002 or Mission 003 evidence.
- Do not alter Mission 003's standing/recovery controllers.
- Do not modify Mission 004's branch or files.
- Do not push, merge, or cherry-pick without separate explicit approval.
- No physical validation or manufacturing-readiness claims.

---

## 2. Investigation Report

### Conventions in scope

| Convention | Source | Relevance to Mission 005 |
|------------|--------|-------------------------|
| DD-01: "`atlas01_config.json` is the only hand-written definition of the robot." | `requirements/DESIGN_DECISIONS.md` | All architecture numbers live in config; URDF/MJCF/CAD are generated. Any A1–A5 change is a config edit + regeneration. |
| DD-02: "Right-handed, +X forward, +Y robot-left, +Z up." | `requirements/DESIGN_DECISIONS.md` | Frame convention for collision geometry and joint axes. |
| DD-03: One link per actuated degree of freedom. | `requirements/DESIGN_DECISIONS.md` | Each new DoF (wrist pitch, waist pitch/roll, head roll) adds a link + actuator mass. |
| DD-04: 25-DoF allocation (legs 12 + arms 10 + waist 1 + neck 2). | `requirements/DESIGN_DECISIONS.md` | A1–A5 are explicitly listed as open decisions with cost of omissions. |
| DD-05: Mirrored axis convention (`axis_right = (-ax, ay, -az)`). | `requirements/DESIGN_DECISIONS.md` | Governs new joint axes for left/right symmetry. |
| DD-06: Primitive-only geometry, zero external assets. | `requirements/DESIGN_DECISIONS.md` | Collision shapes are box/cylinder/sphere only; no meshes. |
| DD-07: Inertia derived from collision primitives (uniform density). | `requirements/DESIGN_DECISIONS.md` | Any geometry change affects derived inertia; must be regenerated. |
| DD-14: Floor-only robot collision policy (self-collision disabled). | `requirements/DESIGN_DECISIONS.md` | R-08 is OPEN; Mission 005 investigates the actual overlap geometry. |
| R-08: Robot self-collision disabled (46 contacts, up to 0.07 m penetration at zero pose). | `requirements/RISK_REGISTER.md` | Core subject of Task B. |
| R-05: 25-DoF allocation may be wrong for the product. | `requirements/RISK_REGISTER.md` | Links to A1–A5 decisions. |

### Existing objects this change extends

| File | Role |
|------|------|
| `requirements/atlas01_config.json` | Canonical robot config (25 DoF, primitive geometry, assumed actuator params). Read-only unless user approves changes. |
| `robot-description/urdf/atlas01.urdf` | Generated URDF (from config sha256 `83f65fb7d012`). |
| `simulation/mujoco/atlas01.xml` | Generated MJCF (floor-only collision: `contype="2"`, `conaffinity="1"`). |
| `mechanical/cad/atlas01_cad_spec.json` | Generated CAD spec (one solid per visual primitive). |
| `scripts/generate_models.py` | Generator (emits URDF/MJCF/CAD from config). |
| `scripts/validate_config.py` | Validator (16/16 checks). |
| `control/standing.py` | Mission 002 PD standing controller (read-only). |
| `tests/test_balance.py` | Mission 003 tests (read-only). |

### Genuinely new surface

| File | Role |
|------|------|
| `docs/mission_005_audit.md` | Repository + branch + architecture audit |
| `docs/mission_005_architecture_review.md` | A1–A5 decision analysis with alternatives |
| `docs/mission_005_collision_analysis.md` | Self-collision geometry audit and classification |
| `docs/mission_005_decision_register.md` | A1–A5 decision register (current, alternatives, recommended, risks, dependencies, approval status) |
| `docs/mission_005_validation_plan.md` | Reproducible collision validation framework |
| `.opencode/state/mission_005_plan.md` | Mission 005 plan (this file) |

### Stored vs derived vs projected

| Classification | Items |
|----------------|-------|
| Stored | Canonical config only (unchanged unless user approves). Generated URDF/MJCF/CAD are derived, never hand-edited. |
| Derived per step | Collision penetration depths, overlap volumes, link inertias, mass budget, DoF count. |
| Evidence | Generated JSON/MD validation outputs; report tables consume derived values. |

### Producers and consumers

| Producer | Consumer |
|----------|----------|
| `docs/mission_005_audit.md` | User (approval decision on baseline state) |
| `docs/mission_005_architecture_review.md` | User (review of A1–A5 alternatives) |
| `docs/mission_005_collision_analysis.md` | User (review of R-08 findings) |
| `docs/mission_005_decision_register.md` | User (approve/reject recommended designs) |
| `docs/mission_005_validation_plan.md` | User (approve validation framework before implementation) |
| `.opencode/state/mission_005_plan.md` | Coordinator (task tracking) |

### Open questions for the user

1. **Base commit:** Mission 003 at `dbd58d7` is the most advanced baseline. Mission 004 is at `bafacb9` (older). Use `dbd58d7` as Mission 005 base? [User to confirm or propose alternative.]
2. **Scope of recommendations:** Mission 005 produces recommendations only; no canonical config/model changes without separate approval. Confirm this boundary.
3. **Collision correction approach:** Should Mission 005 propose specific geometry changes (link offsets, primitive dimensions) for approval, or only classify existing overlaps?

---

## 3. Plan Generation (Task List)

All tasks are investigation/documentation only. No canonical architecture changes until user approves the decision register and collision correction proposal.

| # | Task | Intent (own words) | Files to create/edit | Producer | Consumer |
|---|------|-------------------|---------------------|----------|----------|
| 1 | Repository and branch audit | Confirm Mission 003 base commit `dbd58d7`, create independent `mission-005` branch and worktree separate from Mission 004, record exact repo state. | CREATE `.opencode/state/mission_005_plan.md` (this file); CREATE branch `mission-005`; CREATE worktree | Coordinator (plan) | Subagent (execution context) |
| 2 | Architecture audit | Inspect URDF, MJCF, CAD spec, config; document current 25-DoF architecture, link masses, joint limits, collision primitives. | CREATE `docs/mission_005_audit.md` | Subagent | User |
| 3 | A1–A5 recommendations | For each architecture decision (wrist pitch, waist pitch/roll, head roll, fingers, foot/toe): analyze purpose, consequences, alternatives, recommend one design with reasoning. | CREATE `docs/mission_005_architecture_review.md` | Subagent | User |
| 4 | Self-collision geometry audit | Inspect collision primitives in URDF/MJCF; identify overlapping links and collision pairs; classify legitimate vs unintended penetration; identify root cause (dimensions, placement, offsets, simplified geometry). | CREATE `docs/mission_005_collision_analysis.md` | Subagent | User |
| 5 | Collision validation design | Design reproducible tests: zero-pose validity, joint-range sweeps, limb-limb interactions, penetration depth, contact reporting. Record tested poses/configs. | CREATE `docs/mission_005_validation_plan.md` | Subagent | User |
| 6 | Engineering impact assessment | Evaluate whether proposed architecture supports walking, standing/recovery, arm manipulation, grasping, sensors, manufacturing, ROS 2, Isaac Lab. Produce dependency map. | CREATE `docs/mission_005_decision_register.md` (includes impact assessment) | Subagent | User |
| 7 | Independent review | Code Reviewer + Security Auditor review of Mission 005 documents. | — | Reviewer subagents | User |
| 8 | Return complete review packet | Summarize branch, base commit, files, A1–A5 recommendations, self-collision findings, tests executed, review results, risks, changes requiring approval. | — | Coordinator | User |

### First-task checkpoint

After plan approval, I will restate Task 1 in full (branch creation + worktree setup) and wait for explicit go-ahead before delegating.

---

## 4. Confirmation Required

Please review the Investigation Report and Plan above. If approved, I will proceed to restate Task 1 (repository and branch audit: create `mission-005` branch and worktree from `dbd58d7`) and await your explicit go-ahead before delegating it.
