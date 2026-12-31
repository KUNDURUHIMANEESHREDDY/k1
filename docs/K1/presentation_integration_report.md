# K1 Presentation Shell - Integration Report

**Project:** K1 (formerly ATLAS-01) — Humanoid Robotics Project  
**Task:** Presentation shell linking the accepted mannequin viewer and the black-mannequin/graphite viewer  
**Status:** NOT RUN — pending local verification  
**Branch:** `main` (working tree; no commits or pushes made)  
**Date:** <PII type="DATE" id="27"/>  
**Files created:** `presentation/index.html`, `presentation/styles.css`, `presentation/evidence/README.md`, `docs/K1/presentation_demo_script.md`, `docs/K1/presentation_integration_report.md`  
**Canonical files edited:** none — `requirements/`, `simulation/mujoco/`, `control/`, URDF, MJCF, CAD untouched; viewers and GLBs untouched; R7 evidence untouched  
**Producer:** Software Engineer. **Consumer:** Coordinator review.

---

## Scope and binding conditions

| # | Condition | How this report honors it |
|---|-----------|---------------------------|
| 1 | No edits to `requirements/`, `simulation/mujoco/`, `control/`, URDF/MJCF/CAD | Zero canonical files edited; all new files are under `presentation/` and `docs/K1/` |
| 2 | Viewers and GLBs not modified | `presentation/mannequin/viewer/index.html`, `presentation/black-mannequin/viewer/index.html`, `mannequin.glb`, `K1_graphite_humanoid_v1.glb` are read-only here |
| 3 | No iframes; each viewer opens independently | Shell uses normal anchor links only (`mannequin/viewer/index.html`, `black-mannequin/viewer/index.html`) |
| 4 | GLB paths resolved relative to the viewer page, not the shell | Links navigate INTO each viewer folder so `../mannequin.glb` / `../K1_graphite_humanoid_v1.glb` resolve correctly |
| 5 | Viewers keep `three@0.160.0` CDN pin | No viewer files edited; CDN pin preserved |
| 6 | No commits or pushes | No git changes made by this task |
| 7 | No fabricated verification results | No HTTP server or browser was launched by this task; all browser-dependent checks are classified NOT RUN |

---

## Verification method

No local HTTP server was started and no browser was launched for this task, per the hybrid execution approach (Agent 1 creates files only; the user performs local verification separately). Therefore:

- `presentation/index.html` has NOT been served via HTTP
- `styles.css` has NOT been fetched over HTTP
- Neither viewer page has been loaded in a browser
- Neither GLB has been loaded or rendered
- Navigation between the shell and each viewer has NOT been exercised
- No screenshots have been captured or validated

The three PNG files referenced in `presentation/evidence/README.md` (`k1_shell_landing.png`, `k1_mannequin_viewer.png`, `k1_graphite_viewer.png`) are present on disk but their rendering has NOT been verified by this task. They are listed as unresolved dependencies pending your local verification.

---

## Acceptance criteria

| # | Criterion | Result | Evidence |
|---|-----------|--------|----------|
| 1 | Shell page `presentation/index.html` serves with 200 via local HTTP server | NOT RUN — pending local verification | Not served; no HTTP server started |
| 2 | Link to mannequin viewer resolves and the viewer loads `mannequin.glb` (non-black canvas, status line present) | NOT RUN — pending local verification | Viewer page not loaded; GLB not fetched or rendered |
| 3 | Link to graphite viewer resolves and the viewer loads `K1_graphite_humanoid_v1.glb` (non-black canvas, status line present) | NOT RUN — pending local verification | Viewer page not loaded; GLB not fetched or rendered |
| 4 | Two presentation models clearly labeled as distinct, not interchangeable engineering configurations | NOT RUN — pending local verification | Shell source labels them distinctly; rendering not verified |
| 5 | Project overview presents K1 as a humanoid robotics project; completed vs planned capabilities distinguished | NOT RUN — pending local verification | Shell source contains overview; rendering not verified |
| 6 | Demo sequence for a 3–5 minute presentation included | NOT RUN — pending local verification | `docs/K1/presentation_demo_script.md` present; not exercised |
| 7 | Screenshots captured of landing page and viewer navigation | NOT RUN — pending local verification | No browser launched; no screenshots captured by this task |
| 8 | Existing viewers, GLBs, and R7 evidence unchanged | NOT RUN — pending local verification | Additive-only creation under `presentation/` and `docs/K1/`; no edits to accepted viewers, GLBs, or R7 evidence |

**Overall: all 8 criteria NOT RUN — pending local verification.**

---

## Evidence traceability

| Claim | Source | Status |
|-------|--------|--------|
| Shell page HTTP status | `presentation/index.html` exists on disk | NOT RUN — not served |
| Stylesheet HTTP status | `presentation/styles.css` exists on disk | NOT RUN — not fetched |
| Mannequin viewer HTTP status | `presentation/mannequin/viewer/index.html` exists | NOT RUN — not loaded |
| Mannequin GLB HTTP status | `presentation/mannequin/mannequin.glb` exists | NOT RUN — not fetched |
| Graphite viewer HTTP status | `presentation/black-mannequin/viewer/index.html` exists | NOT RUN — not loaded |
| Graphite GLB HTTP status | `presentation/black-mannequin/K1_graphite_humanoid_v1.glb` exists | NOT RUN — not fetched |
| Status line element | viewer source read directly | Present in source; not observed in browser |
| GLTFLoader path (mannequin) | viewer source | `../mannequin.glb`; link targets viewer folder |
| GLTFLoader path (graphite) | viewer source | `../K1_graphite_humanoid_v1.glb`; link targets viewer folder |
| Three.js CDN pin | viewer source | `three@0.160.0`; viewers unedited |
| Screenshots | `presentation/evidence/` contains 3 PNGs | Present on disk; rendering NOT verified |
| Canonical files untouched | git working tree | Only new files under `presentation/` and `docs/K1/` |

---

## Deliverables

- `presentation/index.html` — K1 demo shell landing page
- `presentation/styles.css` — dark theme matching viewer conventions
- `presentation/evidence/README.md` — placeholder noting screenshot evidence pending local verification
- `docs/K1/presentation_demo_script.md` — 3–5 minute presentation demo sequence
- `docs/K1/presentation_integration_report.md` — this report

No commits or pushes were made. Nothing canonical or already-accepted was modified. All browser-dependent checks are classified `NOT RUN — pending local verification` and await your local HTTP server + browser verification.
