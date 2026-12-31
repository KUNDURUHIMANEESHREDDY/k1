# Current Plan — Black Mannequin Full Figure (FreeCAD + Blender via MCP)

## Status
DRAFT for user approval (<PII type="DATE" id="100"/>). No implementation delegated yet.
Categorization: FEATURE (Task 2-3), CHORE (Task 1 setup).

## Skill-install chore (12/30/2026, user-directed)
User chose "Install the skill locally first": install `web3d-integration-patterns` from
`freshtechbro/claudedesignskills` (`.claude/skills/web3d-integration-patterns/`) into
`~/.config/opencode/skills/web3d-integration-patterns/`. Investigation note: local skills dir exists
(29 skills, layout `skills/<name>/SKILL.md`); target name free. Skill fetched and read: web-integration
meta-skill (Three.js+GSAP+R3F patterns) — it does NOT generate models from images and does NOT do
Blender modelling. Install only; bundled scripts are NOT executed during install. After install,
deliverable choice (web viewer vs Blender GLB import vs paid image-to-3D generation) returns to user.
STATUS: skill installed and loaded via skill tool.

## Revision R2 - web viewer deliverable (supersedes Tasks 2-3)
Superseded assumption: Blender/FreeCAD modelling tasks (import GLB in Blender, FreeCAD master).
Corrected decision (user): install web3d-integration-patterns skill first, then try it.
Revised plan still valid? No - Tasks 2-3 replaced by:
- Task 2 (Software Engineer): copy K1_graphite_humanoid_v1.glb from Downloads to presentation/black-mannequin/K1_graphite_humanoid_v1.glb; CREATE single-file presentation/black-mannequin/viewer/index.html - Three.js CDN importmap, GLTFLoader, OrbitControls, dark backdrop, key+rim lights, matte MeshStandardMaterial (vertexColors, roughness ~0.9; GLB has 0 materials, vertex colours graphite/dark/visor). Pattern 1 layered separation (3D layer / HTML UI overlay) per installed skill; NO React/GSAP/Motion (one library per property; static viewer needs none). Proof: serve folder via python -m http.server, load page, confirm canvas renders non-black + 40 meshes counted in console/DOM status line.
- Task 3: Code Reviewer on index.html + GLB copy (hash match vs Downloads original); Security Auditor N/A (no code execution surface beyond CDN scripts - note CDN pin in review).
Files allowed: presentation/black-mannequin/K1_graphite_humanoid_v1.glb, presentation/black-mannequin/viewer/index.html, this plan file.
Invariants: no K1 canonical edits; GLB copied byte-identical (sha256 recorded); no paid generation calls.
STATUS: COMPLETE. Task 2 built (GLB sha256 match 39BCA2C2..., served 200s, 40 meshes, upright 1.74 m, screenshot readable; COLOR_0 trim + computeVertexNormals fixes verified necessary). Task 3 Code Review APPROVED with independent served-page evidence. Coordinator ruling: dirty tree outside viewer = pre-existing concurrent work, not this task; favicon 404 = cosmetic deferred follow-up. Release hygiene: additive presentation asset only - no changelog entry, no version bump, no doc updates beyond MCP_SETUP.md.

## Revision R3 - model FROM images (supersedes R2 viewer as deliverable)
User correction: "the model, the humanoid, its not from the image" - R2 viewer displayed the attached GLB, which is NOT the wanted body. Viewer files remain on disk (not deleted) but are no longer the deliverable.
Corrected decision: paid image-to-3D in Blender via MCP generate_3d(image=absolute PNG path), one object per PNG (3 total), for: Downloads/0.png, Downloads/Gemini_Generated_Image_68b41b150c81b145.png, Downloads/Gemini_Generated_Image_70737dfdd588a786.png.
Blockers (user manual steps): Blender closed after server restart (9876 refused); all generators OFF in addon status (tripo/hunyuan3d/hyper3d/meshy off, premium none).
Invariants: user enters own provider API key in Blender addon prefs only - never in chat, never in repo/config by agent; generation calls cost user credits - one call per PNG, resume-by-job on timeout (no duplicate paid calls); no K1 canonical edits.
STATUS R3: SUPERSEDED by user "free only" - no paid generators, no API keys.

## Revision R4 - free procedural Blender build (active)
Superseded assumption: any paid image-to-3D generation (Meshy/Tripo/Hunyuan/Hyper3D/Premium all need key/credits).
Corrected decision: build ONE humanoid procedurally in Blender via MCP execute_blender_code (bpy), from visible reference description (0.png full figure + head JPEG, same character). The 2 landscape PNGs remain unread; build proceeds from the two readable references unless user describes them.
Spec (user approved, then refined from visible turnaround sheet): matte-black featureless humanoid, neutral standing pose ~1.74 m / ~7.5 heads tall, athletic slim build broad shoulders tapered waist, straight legs hip-width feet forward slight outward track, arms hanging relaxed slightly away from body fingers gently curled, smooth oval head flatish face plane, thin horizontal visor slit at eye level wrapping to both sides, small round metallic ear dials at slit height both sides, seam lines: diagonal shoulder seams, torso side panel seams armpit-to-hip, hip belt band, thigh front panel lines, outlined knee-cap panels, elbow caps, wrist bands, ankle cuffs, integrated slip-on shoe feet with sole line, full hands, matte graphite near-black fine grain soft sheen, seams recessed darker, dark backdrop hero + turnaround-style front/profile/back proof renders.
Task 2 (Software Engineer via blender MCP): CREATE presentation/black-mannequin/blender/build_humanoid.py (scripted record), presentation/black-mannequin/blender/black_mannequin.blend, presentation/black-mannequin/renders/hero_full.png, presentation/black-mannequin/renders/hero_bust.png. Method: scaled subdivision primitives per body part (no sculpting/GPU generation), smooth shading, Principled matte black roughness ~0.9 with subtle procedural noise bump, glossy dark dial + visor inset, seam torus rings. Proof: blender look screenshots (full + bust crop angles) non-black, standing bbox height 1.70-1.80 m.
Task 3: Code Reviewer visual/spec check vs references; Security Auditor N/A (bpy scene code only, no network/OS access in safe mode).
Prerequisite (user): reopen Blender 5.3, enable MCP addon if needed, 3D viewport sidebar MCP for Blender -> Connect to MCP server (9876 answers) - Blender closed at last check.
Files allowed: presentation/black-mannequin/blender/, presentation/black-mannequin/renders/, this plan file. Invariants: free only (no generator calls, no keys), no K1 canonical edits, GLB/viewer R2 files untouched.
STATUS R4: SUPERSEDED - user reconnected Blender and added API keys (tripo/hunyuan3d/hyper3d on, meshy off, addon 2.12 protocol 23).

## Revision R5 - accurate image-to-3D generation (active)
Superseded assumption: procedural primitive build for accuracy (primitives cannot match turnaround fidelity).
Corrected decision: Blender MCP generate_3d from the single-figure portrait Downloads/0.png (1086x1448, one full figure). The two landscape sheets contain multiple figures/views - unsuitable as single-object inputs; not generated from unless user asks.
Task 2 (Software Engineer via blender MCP): ONE pilot generate_3d(image="C:/Users/himan/Downloads/0.png", name="K1_graphite_humanoid_from_image", provider="auto", user_prompt="create a 3d model. accurate one") - resume by job handle on timeout, never duplicate the paid call. Then: look screenshots front/profile/back + three_quarter, report world_bounding_box, scale/ground to 1.74 m at z=0 if needed, save scene copy to presentation/black-mannequin/blender/black_mannequin_generated.blend via bpy save operator. STOP after pilot and report - no second generation, no material overrides, until Coordinator/user review the look.
Task 3: Code Reviewer compares screenshots vs turnaround spec (proportions, slit visor, ear dials, seams, hands/feet); if inaccurate, Coordinator asks user before any paid regeneration.
Invariants: user keys stay in Blender prefs only (never chat/repo); no K1 canonical edits; R2 viewer/GLB files untouched.
STATUS R5: FAILED all providers, one attempt each, no retries/duplicates, scene unchanged (Cube/Light/Camera only): Tripo "request failed / check internet"; Hunyuan3D localhost:8081 refused (local backend not running); Hyper3D "Connection aborted / write operation timed out". No .blend saved. Further generation requires user-side fix (network/proxy/key validity in Blender prefs, or start local Hunyuan backend) - Coordinator must not keep spending calls blind.

## Revision R6 - procedural build (active, user-approved)
Superseded: R5 generation (all providers failed). Build per R4 turnaround spec refined: total 1.74 m, head ~0.24 m, shoulder ~1.42, hip ~0.95, knee ~0.50; arms hanging close slightly abducted fingertips ~0.62; visor slit segmented wrap at eye level; metallic-rim ear dials both sides; seam rings/caps/bands (neck, shoulder, elbow, wrist, hip belt, knee, ankle); thigh/torso panel seam curves where feasible; hands palm+5 tapered fingers; integrated shoe feet with sole line; matte graphite Principled (roughness ~0.55, subtle noise bump), glossy visor; dark backdrop key+rim.
Task 2 (Software Engineer via blender MCP execute_blender_code, small steps): CREATE presentation/black-mannequin/blender/build_humanoid.py (record of executed code), presentation/black-mannequin/blender/black_mannequin_procedural.blend, presentation/black-mannequin/renders/hero_full.png + turnaround proof via look angles (front/right/back/three_quarter). Proof: bbox height 1.70-1.80 m, z-min 0, screenshots non-black and spec-matching.
Task 3: Code Reviewer vs turnaround sheet. Invariants: no generator calls/keys, safe-mode bpy only (import bpy/bmesh/mathutils), node lookup by type, no hardcoded enums.
STATUS R6: SUPERSEDED - procedural build subagent cancelled before any build; user then attached Downloads/mannequin.glb.

## Revision R7 - import mannequin.glb in Blender (active, user-approved)
Superseded: R6 procedural build + R5 generation.
New user-supplied asset Downloads/mannequin.glb verified by Coordinator parse: glTF2 trimesh, 2,292,636 bytes, 8 meshes (body 109,990 tris single sculpted mesh, shoes, ear_R/L, earcap_R/L, wristband_R/L), 127,782 tris total, Y-up bbox x[-0.507,0.507] y[0.002,1.800] z[-0.133,0.171], 5 PBR materials (suit graphite rough .65 metal .1, shoe, ear metal .8, earcap silver metal 1.0, band), POSITION-only attributes (no normals - compute on import), no textures/animations/skins, no separate visor mesh (slit presence to be determined visually).
Task 2 (Software Engineer via blender MCP): import via bpy.ops.import_scene.gltf into live scene, compute smooth normals if absent (bmesh calc_loop_triangles / mesh.update), report world bbox, scale/ground only if needed (height 1.80 -> report as-is; do not rescale unless user asks - note 1.80 vs 1.74 spec deviation), look renders front/right/back/three_quarter + rendered turnaround PNGs to presentation/black-mannequin/renders/turnaround_{front,profile,back,hero}.png, save presentation/black-mannequin/blender/mannequin_imported.blend. Assess vs turnaround sheet incl. visor slit visible or missing.
Prerequisite: Blender reconnected (9876 handshake failed at last check).
STATUS: skill installed (<PII type="DATE" id="100"/>, commit `1da73fe`, SKILL.md only upstream) and loaded via skill tool.

## Revision R2 — web viewer deliverable (supersedes Tasks 2-3)
Superseded assumption: Blender/FreeCAD modelling tasks (import GLB in Blender, FreeCAD master).
Corrected decision (user): install web3d-integration-patterns skill first, then try it.
Revised plan still valid? No — Tasks 2-3 replaced by:
- Task 2 (Software Engineer): copy `C:\Users\himan\Downloads\K1_graphite_humanoid_v1.glb` →
  `presentation/black-mannequin/K1_graphite_humanoid_v1.glb`; CREATE single-file
  `presentation/black-mannequin/viewer/index.html` — Three.js CDN importmap, GLTFLoader, OrbitControls,
  dark backdrop, key+rim lights, matte MeshStandardMaterial (vertexColors, roughness ~0.9; GLB has
  0 materials, vertex colours graphite [43,46,50] / dark [24,27,31] / visor [7,9,12]).
  Pattern 1 layered separation (3D layer / HTML UI overlay) per installed skill; NO React/GSAP/Motion
  (one library per property; static viewer needs none). Proof: serve folder via `python -m http.server`,
  load page, confirm canvas renders non-black + 40 meshes counted in console/DOM status line.
- Task 3: Code Reviewer on index.html + GLB copy (hash match vs Downloads original); Security Auditor N/A
  (no code execution surface beyond CDN scripts — note CDN pin in review).
Files allowed: `presentation/black-mannequin/K1_graphite_humanoid_v1.glb`, `presentation/black-mannequin/viewer/index.html`, this plan file.
Invariants: no K1 canonical edits; GLB copied byte-identical (sha256 recorded); no paid generation calls.

## Superseded assumptions (user corrections, <PII type="DATE" id="100"/>)
1. Superseded: "Single self-contained HTML + Three.js CDN" (Coordinator proposal) and "bust-only scope".
   Corrected: **FreeCAD + Blender, controlled via MCPs; full figure.**
2. Superseded: resuming the K1 standing-acceptance plan.
   Corrected: old plan archived verbatim to `.opencode/state/archive/current_plan_k1_standing_2026-12-30.md`
   (sha256 `4279AFA3…A858`, identical to pre-archive `current_plan.md`); this file is the new active plan.
   Original K1 plan remains valid as an archived record; it is no longer the active plan.
3. New invariants from the corrections:
   - Modelling is driven through MCP tools (blender + freecad MCP servers in OpenCode), not hand-written HTML.
   - Full figure: the reference frames head/neck/shoulders only; everything below the shoulders is
     invented in the same visual language (matte black cover, joint seams) and flagged as invented in the report.
   - No K1 canonical files touched: no edits to `requirements/`, `simulation/mujoco/`, `control/`, URDF/MJCF/CAD.

## Investigation Report

### Conventions in scope
- Repo `AGENTS.md` (root): single-context domain docs, GitHub issues via `gh`. No web/Three.js
  conventions exist in this repo (no `package.json` at root, `presentation/` holds only `.gitkeep`).
- Prior-plan invariant carried over: "no canonical config/URDF/MJCF/CAD edits" — this task creates
  files only under `presentation/black-mannequin/`, so the invariant holds by construction.
- Skill `3d-high-poly-models`: "Record the current triangle count and draw calls rather than labeling
  an asset high-poly from appearance alone" and "Match real dimensions and proportions first".
- Skill `3d-cloth-material` (nearest material neighbour): the reference surface reads as fine pebbled
  grain, not woven cloth — so no weave/fold shader; use Blender Principled BSDF + procedural noise
  bump/roughness. "Never set `sheen` to exactly 0 at runtime (0.0001)" applies if sheen is used.

### Existing objects this change extends
- `presentation/` (empty except `.gitkeep`) — new subfolder `presentation/black-mannequin/` is the home.
- FreeCAD 26.3.0 already installed: `%LOCALAPPDATA%\Programs\FreeCAD 26.3\bin\freecadcmd.exe`
  (`freecadcmd --version` → `FreeCAD 26.3.0 Revision: 20261203`). Not on PATH; use full path.
- `uv`/`uvx` present (`…\Python311\Scripts\uvx.exe`) — required by both MCP servers.
- OpenCode MCP config `C:\Users\himan\.config\opencode\opencode.json` — currently 8 servers
  (browse, accesslint, rea, gitnexus, exa, context7, mcp-compass, time); no blender/freecad yet.

### Genuinely new surface (does not exist yet)
- Blender itself: **not installed** (not on PATH, not in Program Files/winget list, no Start Menu entry).
- Blender MCP: `ahujasid/mcp-for-blender` (PyPI `mcp-for-blender`; `uvx mcp-for-blender`;
  addon via `uvx mcp-for-blender install-addon`; socket `localhost:9876`, no auth → keep localhost).
- FreeCAD MCP: `neka-nat/freecad-mcp` (PyPI `freecad-mcp` 0.1.35; `uvx freecad-mcp`; addon
  `addon/FreeCADMCP` copied into FreeCAD `Mod/`; RPC `127.0.0.1:9875`).
- All model files under `presentation/black-mannequin/` (see tasks).

### Stored vs derived vs projected
- Stored: `.FCStd` (FreeCAD master), `.blend` (Blender scene), exported STEP/GLB, rendered PNGs.
- Derived: render pixels and triangle counts, computed from the stored scenes at verification time.
- No database/schema state; nothing projected onto existing objects.

### Producers and consumers
- Task 1 produces working MCP config + installed Blender → consumed by Tasks 2-3 MCP calls.
- Task 2 (FreeCAD) produces dimensioned master + STEP/GLB exports → consumed by Task 3 Blender import
  and by Task 2's own bounding-box check.
- Task 3 (Blender) produces `.blend` + hero renders → consumed by Task 4 security/code review.

### Open questions
- None blocking approval. Two known risks gated inside Task 1:
  1. FreeCAD MCP compatibility with FreeCAD 26.3 is unverified (upstream verified against FreeCAD 1.1.3).
     Task 1 must ping the RPC server; fallback is driving the same Python API via `freecadcmd.exe`
     scripts, and STOP-and-report if both fail. Blender MCP requires Blender ≥ 3.0 (winget current is 5.3.x).
  2. OpenCode reads MCP config at startup — after Task 1 edits `opencode.json`, the user must restart
     OpenCode (and open Blender/FreeCAD with their MCP addons started) before MCP-live proof is possible.

## Tasks

### Task 1 — Install Blender + configure both MCPs (DevOps Engineer) — CHORE
Intent: Blender and both MCP servers are installed, configured localhost-only, and answering pings.
Files to read: `C:\Users\himan\.config\opencode\opencode.json` (existing `mcp.servers` shape).
Files to edit/create:
- EDIT `C:\Users\himan\.config\opencode\opencode.json` (backup `.bak` first): add `blender`
  (`uvx mcp-for-blender`, env `BLENDER_HOST=127.0.0.1`, `BLENDER_PORT=9876`,
  `BLENDER_MCP_SAFE_MODE=1`, `DISABLE_TELEMETRY=true`) and `freecad` (`uvx freecad-mcp`) servers,
  following the existing server-entry shape in that file.
- CREATE `presentation/black-mannequin/MCP_SETUP.md` — versions, commands run, addon paths, ping proof.
Run (exact): `winget install --id BlenderFoundation.Blender --exact --source winget`;
`uvx mcp-for-blender install-addon`; enable Blender addon "Interface: MCP for Blender";
clone `neka-nat/freecad-mcp`, copy `addon/FreeCADMCP` into FreeCAD user `Mod/` dir, enable
"MCP Addon" workbench, Start RPC Server (127.0.0.1:9875).
Proof required: `blender --version`, `freecadcmd.exe --version`, Blender addon server listening on
9876, FreeCAD RPC status answering. If MCP-live proof needs an OpenCode restart, Task 1 reports
"installed, awaiting restart" and the Coordinator asks the user to restart before Task 2.
Producer/consumer: Producer — MCP config + addons. Consumer — Task 2/3 MCP tool calls.
Out of scope: any modelling, any repo code changes, non-localhost binding, disabling safe mode.

### Task 2 — FreeCAD dimensioned master + hard parts (Software Engineer, via freecad MCP) — FEATURE
Intent: A dimensioned full-figure master exists in FreeCAD defining proportions and the two hero
details (eye-line slit, ear-side dials), exported for Blender.
Reference read (own words): featureless oval head, one thin horizontal slit at eye level, small glossy
circular dial on the side of the head at ear height, neck and shoulder seams; below-frame body invented
in the same matte-black language at ~1.75 m total height, neutral standing pose.
Files to create (all under `presentation/black-mannequin/`):
- `freecad/build_master.py` — scripted record of the MCP-built geometry (reproducible without MCP).
- `freecad/black_mannequin_master.FCStd`
- `exports/black_mannequin_master.step`, `exports/black_mannequin_master.glb`
Contents: proportion skeleton (head, neck, torso, arms, legs as dimensioned solids or placement
records), ear dial disc pair (both sides — symmetric extension of the one visible dial), visor slit
as a thin inset at eye level, seam rings at neck/shoulders/wrists/ankles.
Self-check in-task: reopen exported STEP/GLB, assert bounding-box height 1.70–1.80 m and dial/slit
present; print triangle count.
Producer/consumer: Producer — FCStd/STEP/GLB. Consumer — Task 3 import + this task's self-check.
Out of scope: organic surface sculpting and materials (Blender's job), K1 canonical files.

### Task 3 — Blender full figure, material, scene, hero renders (Software Engineer, via blender MCP) — FEATURE
Intent: The full figure renders as a matte-black featureless mannequin matching the reference's
head/visor/dial details, lit on a near-black backdrop.
Files to create (all under `presentation/black-mannequin/`):
- `blender/build_mannequin.py` — scripted record of the MCP-built scene (reproducible without MCP).
- `blender/black_mannequin.blend`
- `renders/hero_full.png` (full figure), `renders/hero_bust.png` (reference-angle head/chest crop)
Contents: organic body mesh (smoothed subdivision primitives merged into one figure, proportions from
Task 2 exports), imported dial + slit details positioned from Task 2, Principled BSDF near-black
(base ~#0d0d0f, roughness 0.85–0.95) with procedural fine-grain noise driving bump + roughness
variation, glossy dark dial (low roughness, dark teal-black tint), seam rings; dark backdrop,
key light camera-left/top + rim light, camera matching the reference 3/4 head angle for the bust crop.
Proof: both PNGs render non-blank (pixel variance > 0), `.blend` reopens, triangle count reported.
Producer/consumer: Producer — `.blend` + PNGs. Consumer — Task 4 reviewers.
Out of scope: rigging/animation, clothing, K1 canonical files, external asset downloads (Poly Haven/
Sketchfab disabled for this task).

### Task 4a — Security audit (Security Auditor)
Scope: `opencode.json` diff from Task 1 (localhost-only binding, safe mode on, telemetry off, no
secrets added), MCP addon provenance (ahujasid/mcp-for-blender, neka-nat/freecad-mcp pins),
`build_master.py`/`build_mannequin.py` (no network egress, no writes outside
`presentation/black-mannequin/` except the Task 1 config/addon paths).
### Task 4b — Code/visual review (Code Reviewer)
Scope: renders vs reference (oval featureless head, eye-line slit, side dial, matte grain, seam
placement, full-figure coherence below frame), exports exist, bounding-box/triangle proof in reports,
`git status` shows changes only under `presentation/black-mannequin/` + `.opencode/state/`.

## Release hygiene (Phase 4, after Task 4)
Additive presentation asset only: no `changelog.md` entry and no version bump expected; state that
explicitly in the final report. Docs = `MCP_SETUP.md` + final report; no other doc updates.

## Open questions (blocking approval)
None. Risks are gated inside Task 1 (FreeCAD 26.3 MCP compatibility; OpenCode restart for MCP-live proof).

## Final status (R7 complete)
R7 COMPLETE: mannequin.glb imported in Blender (8 objects, normals computed, height 1.80 m as-is vs 1.74 spec - deviation reported, not rescaled per instruction). Colour fix applied: suit linear (0.024,0.027,0.032) roughness 0.60 + noise-bump grain, shoe/ear/band darkened, earcap silver kept; lights key 160 rim 120. All 4 turnaround renders (front/profile/back/hero) re-rendered dark, Coordinator visually verified vs turnaround sheet: slit present front (does not wrap fully to dials, baked geometry), ear dials/wristbands/seams/hands/shoes match. Saved presentation/black-mannequin/blender/mannequin_imported.blend. Deferred: 1.80->1.74 m rescale, slit wrap, arm abduction baked in mesh. Release hygiene: additive assets only, no changelog, no version bump, no doc updates.

## Revision R8 - rig, clips, K1 MuJoCo bridge (active)
K1 robot brain in MuJoCo is the target. This replaces the R6 procedural build and the R5 generation attempts.
The atlas01_config.json file lists 25 joints (waist_yaw; neck_yaw/pitch; per arm shoulder_pitch/roll/yaw, elbow_pitch, wrist_roll; per leg hip_yaw/roll/pitch, knee_pitch, ankle_pitch/roll) with an axis and limits per joint. The robot frame is +X forward, +Y left, +Z up, height target 1.7 m. The Blender model faces -Y, is 1.80 m tall, arms abducted about 20-25 deg, wristbands at x ±0.41-0.48 and z 0.94-1.00, body made of one fused mesh.
R8 scope is standing plus upper-body acting under physics. StandingController holds the legs and balance while clips drive the waist, neck and arms. A MuJoCo walking gait controller is not part of R8; the walk clip is Blender-visual plus exported joint data for a later gait task.
Task 1 (Software Engineer, Blender MCP) adds an armature with 25 bones named exactly as the atlas joints plus a root pelvis bone. Rest positions follow the model limbs (shoulder approx (±0.21,0,1.45), elbow (±0.43,0,1.13), wrist (±0.47,0,0.97), hip (±0.10,0,0.95), knee (±0.11,0,0.51), ankle (±0.11,0,0.10)), checked against the mesh. Skin weights come from inverse distance to bone segments, top-3 normalized: body verts to all bones, shoes to foot bones, wristbands to hand/forearm, ears and earcaps to head bone. Pose test screenshots show a right elbow bend of 40 deg and an arm raise. The executed code is recorded in presentation/black-mannequin/blender/build_rig.py and the result saved to presentation/black-mannequin/blender/mannequin_rigged.blend.
Task 2 (Software Engineer, Blender MCP) keyframes three clips on the pose bones: idle (4 s breathing and sway), wave (right arm), and walk (1 s loop with hip, knee and ankle swing, counter arm swing, pelvis bob). It exports presentation/black-mannequin/exports/mannequin_animated.glb and a per-frame bone transform table at presentation/black-mannequin/exports/joint_dump.csv with columns clip, frame, time_s, bone, loc_x, loc_y, loc_z, quat_w, quat_x, quat_y, quat_z. A mid-walk frame screenshot should show the legs scissored and arms posed.
Task 3 (Software Engineer) creates simulation/mannequin_bridge.py. It loads joint_dump.csv, converts bone quaternions to atlas joint angles by projecting onto the config axis for each joint, with the Blender-to-robot frame mapping written in the module (model faces -Y in Blender, +X forward in MuJoCo, signs taken from the config axis vectors), then clamps angles to limit_rad. The run loads simulation/mujoco/atlas01.xml following the loader pattern in scripts/run_mission002_standing.py, steps MuJoCo with StandingController from control/standing.py, and overlays clip PD targets only on waist, neck and arm joints while the legs stay on StandingController. Tests go in tests/test_mannequin_bridge.py covering the CSV parse, synthetic axis projection cases and clamping. A headless run of 5 s of idle plus wave reports pelvis height range, maximum tilt using _tilt_deg from standing.py, and foot contact flags using _contact_flags.
Task 4 is Code Reviewer checking the rig deformation screenshots, the bridge tests, and the MuJoCo run metrics. Canonical atlas01 config and MJCF stay read-only, the source meshes stay unmodified, Blender work uses safe-mode bpy only, and no paid rig or generation service is used.

---

## Revision R7 - mannequin.glb into the project (<PII type="DATE" id="100"/>, user-directed)

User: attached `C:\Users\himan\Downloads\mannequin.glb`, chose "Put it in this project",
then chose new home `presentation/mannequin/` and append-to-this-plan handling (above R1-R6 kept).
Categorization: FEATURE (small - one asset + one viewer).

### Investigation Report (R7)

- **Source file (verified by parse, not assumption):** valid glTF 2.0 (generator: trimesh),
  2,292,636 bytes; 8 meshes (`body`, `shoes`, `ear_R`, `earcap_R`, `wristband_R`, `ear_L`,
  `earcap_L`, `wristband_L`); 5 embedded PBR materials (`suit` rough .65/metal .1,
  `shoe` .55/.05, `ear` .35/.8, `earcap` .35/1.0, `band` .3/.7); no skins, animations,
  cameras, textures or images; Y-up, overall height ~1.80 m (y 0.002-1.800), width ~1.01 m,
  depth ~0.28 m. Primitives carry POSITION only - **no NORMAL, no COLOR_0**.
- **Conventions in scope:** DD-06 (requirements/DESIGN_DECISIONS.md:55): "Every visual and
  collision shape is a box, cylinder or sphere. No mesh files, no downloaded models." - this
  governs the canonical robot model, so the GLB must live outside it (presentation-only, same
  carve-out as R2). Prior-plan invariant carried over: no edits to `requirements/`,
  `simulation/mujoco/`, `control/`, URDF/MJCF/CAD. `git status` clean under `presentation/`
  and this plan file at investigation time.
- **Existing objects this change extends:** `presentation/black-mannequin/viewer/index.html`
  is the neighbor/pattern (single-file Three.js CDN viewer, GLTFLoader + OrbitControls,
  key+rim lights, one-way status line). Its model-specific assumptions do NOT transfer and
  must not be copied: that GLB is Z-up (viewer applies -90 deg X rotation), has 0 materials
  with per-vertex colours (viewer assigns one matte vertex-colour material + COLOR_0 trim).
  This GLB is Y-up with embedded materials - copying those two behaviors renders it wrong
  (lying down and/or black).
- **Genuinely new surface:** `presentation/mannequin/mannequin.glb` (byte-identical copy) and
  `presentation/mannequin/viewer/index.html`. Nothing else.
- **Stored vs derived vs projected:** Stored - the GLB copy. Derived - vertex normals computed
  in the viewer at load (source has none), bounding-box camera framing, mesh-count status.
  Nothing projected onto existing objects; no schema/DB state.
- **Producers and consumers:** Task 1 producer - viewer page + copied GLB. Consumer - browser
  via `python -m http.server` from `presentation/mannequin/` (GLTFLoader fetch of
  `../mannequin.glb`), verified in Task 1 proof and Task 2 review.
- **Open questions:** none blocking (location and plan-handling decided by user above).

### Tasks (R7)

#### Task 1 - Copy model + viewer (Software Engineer) - FEATURE
Intent: The mannequin figure stands upright at true height in a browser viewer with its own
five material finishes intact.
- COPY `C:\Users\himan\Downloads\mannequin.glb` -> `presentation/mannequin/mannequin.glb`
  (byte-identical; record sha256 of source and copy, they must match).
- CREATE `presentation/mannequin/viewer/index.html` - adapt the black-mannequin neighbor
  viewer (same CDN importmap three@0.160.0, layered 3D/UI separation, lights, resize) with
  exactly these model deltas: load `../mannequin.glb`; **no** rotation (already Y-up);
  **keep each mesh's embedded material** (no shared matte/vertex-colour override, no COLOR_0
  handling); compute vertex normals only where the normal attribute is missing; frame camera
  from the computed bounding box; status line reports mesh count and height in metres.
- Proof: serve `presentation/mannequin/` via `python -m http.server`, load the page, confirm
  canvas renders non-black with the figure upright, status reports 8 meshes and ~1.80 m,
  and the five material tones are visibly distinct (suit vs shoe vs earcap metal).
- Producer/consumer: Producer - `mannequin.glb` + viewer. Consumer - GLTFLoader in the page
  itself (same task), then the Task 2 reviewer re-serving it.
- Out of scope: rigging/animation, any edit to `presentation/black-mannequin/`, K1 canonical
  files, converting/compressing the GLB, commit/push.

#### Task 2 - Review (Code Reviewer)
Scope: sha256 copy==source; viewer keeps embedded materials and applies no Z-up rotation;
normals computed; served-page evidence (non-black, 8 meshes, ~1.80 m) reproduced independently.
Security Auditor: N/A - static viewer, no business logic or infra change; same pinned CDN
(three@0.160.0) as the approved R2 viewer. Note the CDN pin in the review anyway.

### Release hygiene (R7, Phase 4)
Additive presentation asset only: no changelog entry, no version bump, no docs beyond this
plan. State explicitly in the final report.

### Files allowed (R7)
`presentation/mannequin/mannequin.glb`, `presentation/mannequin/viewer/index.html`,
this plan file. Everything else is out of scope.

### STATUS R7: COMPLETE
- Task 1: GLB copied byte-identical (SHA-256 source == copy, 2,292,636 bytes); viewer created
  (no rotation, embedded materials kept, normals computed where missing, bbox framing).
  Served proof: status `Loaded 8 meshes · 1.80 m tall`, canvas non-black, figure upright.
- Task 2: Code Reviewer APPROVED with independently reproduced evidence (hash match, served
  200s, screenshot pixel bbox, five finishes intact, CDN pinned three@0.160.0).
- Coordinator ruling on reviewer-flagged workspace FAIL: `presentation/black-mannequin/blender/`
  + `renders/` untracked files predate R7 Task 1 (19:14:48 vs 19:15:52) and belong to earlier
  R6 work — out of scope, not blocking. Segregate before any future commit (none made).
- Release hygiene: additive presentation asset only — no changelog entry, no version bump,
  no doc updates beyond this plan. No commit/push (per user instruction).

## Revision R8 — Merge unmerged remote branches into main (CHORE, <PII type="DATE" id="100"/>)
User go-ahead: "merge all" (after being shown the unmerged list). Categorization: CHORE.
Investigation note: local `main` = `origin/main` (`197cbd3`). Unmerged remotes:
`origin/mission-004` (`47e3fbc`, 1 commit) and `origin/mission-006` (`fa76005`, 2 commits);
`47e3fbc` is an ancestor of `fa76005` (verified `--is-ancestor` exit 0), so one merge of
`origin/mission-006` subsumes both. Merge-tree dry run (`git merge-tree --write-tree main
origin/mission-006`): only 12 conflicts, all add/add under
`simulation/results/mission_004/mission_004_*.{json,md}`; the other 41 files of the
three-dot diff are already byte-identical in main (merge-tree diff vs main = just those 12).
Conflict decision (evidence-based): keep OURS (main). Main's versions were regenerated in
`061b82a` ("feat(mission-006): add comparison and compatibility docs, update mission
results") — PASS with full criteria/repeats — while mission-006's are the older stub
(FAIL, 0 repeats, schema-validation errors). Taking theirs would downgrade main's evidence.
Task 1 (DevOps Engineer): path-limited `git stash push` of this dirty plan file only
(never `-u`; untracked `presentation/` files untouched and uncommitted);
`git merge --no-ff --no-commit origin/mission-006`; resolve the 12 conflicts with
`git checkout --ours`; commit the merge; verify: tree diff vs `197cbd3` empty,
`--is-ancestor` true for both `47e3fbc` and `fa76005`, `git branch -r --no-merged main`
empty; `git stash pop` to restore this file dirty exactly as before.
Invariants: merge only — NO push (not approved), no branch deletion, no commit of the
dirty plan or untracked presentation files, no history rewrite. On any failure:
`git merge --abort` + `git stash pop`, restoring the exact prior status-pool.
Release hygiene: graph-only merge (content tree unchanged) — no changelog, no version bump.
STATUS: COMPLETE — merge commit `c882d9f` (parents `197cbd3` + `fa76005`), tree identical
to `197cbd3`, 12 conflicts resolved ours-only, both mission commits ancestors of `main`,
no unmerged remotes, stash popped, dirty/untracked files preserved. Code Reviewer
APPROVED with independent graph/diff evidence. PUSHED (<PII type="DATE" id="100"/>, user "push"):
fast-forward `197cbd3..c882d9f` to `origin/main`, verified live via `ls-remote`
(`origin/main` = `c882d9f`); dirty plan + untracked `presentation/` files remained
uncommitted. Remote `mission-004`/`mission-006` branches left in place (now ancestors
of `origin/main`).
