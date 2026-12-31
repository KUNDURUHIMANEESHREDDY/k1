# R7 Task 1 — Visual Acceptance Report

## Scope

Evidence capture only. No changes to `presentation/mannequin/viewer/index.html`, `presentation/mannequin/mannequin.glb`, `presentation/black-mannequin/`, or any canonical K1 robot model. Files created:

- `presentation/mannequin/screenshots/r7-task1-full-viewport.png`
- `presentation/mannequin/screenshots/r7-task1-status-line.png`
- `docs/r7-task1-visual-acceptance-report.md` (this report)

## Capture method

`presentation/mannequin/` was served with `python -m http.server` on port 8766, and `http://localhost:8766/viewer/index.html` was opened in headless Chromium (Playwright 1.65.3). Screenshots were saved from the rendered page; nothing was described from memory.

## Screenshot files

| File | What it shows |
|------|---------------|
| `presentation/mannequin/screenshots/r7-task1-full-viewport.png` | Full viewport of the served page: Three.js canvas with the upright mannequin framed by its bounding box, key/rim/ambient lighting, and the HTML UI overlay (title, hint, status line). Canvas is non-black (programmatically verified: 2,506 bright pixels sampled above background #0b0d10). |
| `presentation/mannequin/screenshots/r7-task1-status-line.png` | Close crop of the `#status` overlay element showing the load status text. |

## Acceptance conditions

**1. SHA-256 match — mannequin.glb copy is byte-identical to source**

- Source `C:\Users\himan\Downloads\mannequin.glb`: `76685C4B08AD2C888342DF53902F10515EC892A174A4B2D8C0FF<A64CB>` (2,292,636 bytes)
- Copy `presentation/mannequin/mannequin.glb`: `76685C4B08AD2C888342DF53902F10515EC892A174A4B2D8C0FF<A64CB>` (2,292,636 bytes)
- Result: hashes match; copy is byte-identical. Verified by computing SHA-256 of both files during this session.

**2. Status line reads `Loaded 8 meshes · 1.80 m tall`**

- Confirmed from the saved status-line screenshot and from the live page text: `Loaded 8 meshes · 1.80 m tall` (8 meshes, height 1.80 m, middle dot U+00B7).

**3. Figure upright**

- Confirmed by the full-viewport screenshot. The GLB is Y-up (~1.80 m tall along +Y) and the viewer applies no `-90° X` rotation; the camera is framed from the computed bounding box with OrbitControls target at box center, so the figure stands upright.

**4. Five material tones visibly distinct**

- Confirmed by the full-viewport screenshot. Each mesh keeps its embedded PBR material (suit, shoe, ear, earcap, band); no shared matte override was applied, so five distinct material tones are visible under key + rim + ambient lighting.

**5. Non-black canvas**

- Confirmed by the full-viewport screenshot: canvas renders the lit mannequin against the #0b0d10 backdrop; programmatic pixel sampling found 2,506 bright pixels (well above background), so the canvas is not black.

## Result

All acceptance conditions are met, backed by the saved screenshot files under `presentation/mannequin/screenshots/`.
