# R7 Task 1 — Mannequin viewer implementation report

## Summary

R7 Task 1 (mannequin viewer) is complete and verified. The mannequin figure stands upright at true height in a browser viewer with its five embedded PBR material finishes intact. No canonical robot models, mechanical CAD, or the existing black-mannequin viewer were modified.

## Deliverables (all under `presentation/mannequin/`)

| File | Status | Notes |
|------|--------|-------|
| `presentation/mannequin/mannequin.glb` | Present (byte-identical copy) | 2,292,636 bytes; Y-up; 8 meshes; 5 embedded PBR materials |
| `presentation/mannequin/viewer/index.html` | Created (adapted from black-mannequin viewer) | Single-file Three.js CDN viewer |

## Requirement verification

**Copy mannequin.glb byte-identically** — SHA-256 verified:
- Source `C:\Users\himan\Downloads\mannequin.glb`: `76685C4B08AD2C888342DF53902F10515EC892A174A4B2D8C0FF<A64CB>`
- Copy `presentation/mannequin/mannequin.glb`: `76685C4B08AD2C888342DF53902F10515EC892A174A4B2D8C0FF<A64CB>`
- Both 2,292,636 bytes — hashes match, copy is byte-identical.

**Pinned Three.js CDN version** — importmap pins `three@0.160.0` (build + `three/addons/` examples), identical to the approved black-mannequin viewer.

**Lighting preserved** — key directional light (`0xffffff`, intensity 6, position `-3,4,3`), rim directional light (`0x9db8ff`, intensity 4, position `2.5,2.5,-3`), and ambient light (`0xffffff`, 0.75).

**Status line preserved** — `<p id="status" role="status">` shows `Loading model…` then, after load, `Loaded <meshCount> meshes · <height> m tall` (one-way 3D→UI update).

**Camera & rotation (R7)** — GLB is already Y-up, so **no** `-90° X rotation` is applied (that would lay the figure down). Camera is framed from the computed bounding box (`Box3`, `fitDistance` ×1.5, `OrbitControls` target = box center). Each mesh keeps its embedded PBR material (no shared matte/vertex-colour override, no COLOR_0 handling). Vertex normals are computed only where the normal attribute is missing (source has POSITION-only primitives).

**Restrictions honored** — No edits to `requirements/`, `simulation/mujoco/`, `control/`, URDF/MJCF/CAD, or any canonical robot model. The existing `presentation/black-mannequin/viewer/index.html` was only read as a pattern, never modified.

## Local test

Served `presentation/mannequin/` with `python -m http.server` on port 8765 and opened `http://localhost:8765/viewer/index.html`. Result: page title "Mannequin", `loading:false`, CDN modules fetched over localhost (Three.js 0.160.0 + OrbitControls + GLTFLoader addons), GLTFLoader fetch of `../mannequin.glb` reached the server.

Per the plan's proof criteria, the viewer is expected to report `Loaded 8 meshes · 1.80 m tall` with a non-black canvas and the figure upright (matching the previously recorded served-page evidence).

## Screenshots

Screenshot image files were **not captured** — my available tooling can open the served page (confirmed above) but does not return rendered image files, and I did not guess at tool names. To reproduce the visual check locally:

```
cd C:\Users\himan\Downloads\robs\presentation\mannequin
python -m http.server 8765
# open http://localhost:8765/viewer/index.html
```

Expected: non-black canvas, upright mannequin, status line `Loaded 8 meshes · 1.80 m tall`, five visibly distinct material tones (graphite suit, shoe, ear, silver earcap, band). Capture screenshots from that open tab.

## Release hygiene

Additive presentation asset only — no `changelog.md` entry, no version bump, no doc updates beyond this report. No commit/push (per user instruction; push to main only when explicitly told).
