# K1 Presentation Demo Script

**Project:** K1 (formerly ATLAS-01) — Humanoid Robotics Project
**Audience:** Internal demo / review
**Length:** 3–5 minutes
**Shell:** `presentation/index.html` (links to two accepted viewers, opens each independently)
**Canonical files touched:** none

---

## Format notes

- Two viewers open in separate browser tabs via normal links from `presentation/index.html` — no iframes, no cross-loading of GLBs.
- Each viewer loads its own GLB relative to its own viewer page (`../mannequin.glb` and `../K1_graphite_humanoid_v1.glb`).
- The two models are presented as deliberately distinct configurations: a coloured PBR mannequin vs. a graphite vertex-colour shell. Neither is an engineering representation of the canonical robot.
- No claims of physical validation; the canonical config is `PROVISIONAL_DIGITAL_PROTOTYPE`.

---

## Running order (3–5 minutes)

| Time | Segment | What to show / say |
|------|---------|--------------------|
| 0:00–0:45 | **Introduction** | Open `presentation/index.html`. State that K1 is a humanoid robotics project — a ~1.7 m, 47.30 kg digital prototype with 25 actuated joints and a free-floating root. Note the provisional status: not physically validated, not manufacturing-ready. Distinguish completed capabilities (the two accepted mannequin viewers) from planned capabilities (standing/locomotion under torque-motor control, grasp/manipulation, hardware selection, physical validation). |
| 0:45–1:45 | **Mannequin viewer** | Click "Open mannequin viewer". The viewer loads `mannequin.glb` (relative to `presentation/mannequin/viewer/`). Point out: upright Y-up figure (~1.80 m), PBR embedded materials, key/rim/ambient lighting, orbit controls (drag to orbit, scroll to zoom), and the one-way status line reporting mesh count and height. Drag and scroll briefly to prove interactivity. |
| 1:45–2:45 | **Graphite viewer** | Switch to the second tab (or open via the shell link). The viewer loads `K1_graphite_humanoid_v1.glb` (relative to `presentation/black-mannequin/viewer/`). Point out: Z-up source turned -90° about X to Y-up front-facing, per-vertex graphite colour on a shared matte material, orbit controls, one-way status line. Emphasize this is a distinct configuration — graphite shell, vertex colour — not interchangeable with the PBR mannequin. |
| 2:45–3:45 | **Completed vs planned** | Return to `presentation/index.html`. Walk the "Completed capabilities" (two viewers) and "Planned capabilities" (standing/locomotion, grasp/manipulation, hardware selection, physical validation) lists. Note open gaps in the canonical model: no grasp site, no root translation/orientation actuators, assumed actuator parameters. |
| 3:45–4:30 | **Navigation recap** | Click both viewer links again to show each opens independently, each loads its own GLB, each shows a non-black canvas and status line. |
| 4:30–5:00 | **Closing** | Restate: shell is additive-only under `presentation/` and `docs/K1/`; viewers and GLBs unchanged; R7 evidence untouched. Offer Q&A. |

---

## What success looks like

- `presentation/index.html` serves with HTTP 200.
- Both viewer links resolve; each viewer's canvas is non-black and its status line is present.
- The two models are visibly and verbally distinct.
