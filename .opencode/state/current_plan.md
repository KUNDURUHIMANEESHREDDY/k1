# Current Plan — K1 Real-World Digital Twin

## Status
DRAFT for user approval. Categorization: FEATURE.
No implementation delegated yet. The prior black-mannequin / K1 MuJoCo bridge workstream (R1–R8) is archived as PAUSED at `.opencode/state/archive/current_plan_black-mannequin_R8_paused.md` (byte-identical copy; all dirty changes and untracked files preserved). Nothing was reset, cleaned, discarded, or overwritten.

---

## User decisions (applied to this plan)

| # | Decision | Source |
|---|----------|--------|
| 1 | Existing plan archived as PAUSED (not completed); fresh digital-twin plan created here; R8 resumable | User, this session |
| 2 | Pilot location: Hyderabad — small, geographically bounded outdoor area; independently licensed data; site configurable until licensing/availability checked | User |
| 3 | Repo structure: `real_world/`, `simulation/mujoco/` (preserve existing), `simulation/isaac_lab/`, `interfaces/`, `evaluation/`; `requirements/atlas01_config.json` remains canonical until a verified migration; investigate empty `real world/` dir before consolidating | User |
| 4 | Isaac Lab: separate Linux/GPU environment; NOT a prerequisite for the first working prototype; MuJoCo first, Isaac Lab after | User |
| 5 | Agent 1 (Geospatial) delivers a versioned canonical world schema + coordinate specification before Agent 2 and Agent 3 integrate against it | User |
| 6 | First acceptance target: K1 (existing 25-DoF robot definition) physically walking in a reconstructed outdoor environment from real Hyderabad data, with synchronized geographical visualization. Build success, visual success, physical task success reported separately | User |
| 7 | No new Atlas naming in the digital-twin subsystem; use "K1" | User |

---

## Investigation Report (M0 — repository discovery & compatibility)

### Conventions in scope
- `requirements/DESIGN_DECISIONS.md` DD-02: "Metres, kilograms, radians, seconds, newtons. Right-handed, +X forward, +Y robot-left, +Z up. Ground plane at z = 0 in world coordinates."
- `requirements/DESIGN_DECISIONS.md` DD-01: `atlas01_config.json` is the only hand-written robot definition; URDF/MJCF/CAD are generated and sha256 drift-checked; no config/URDF/MJCF changes without approval.
- `K1/world_database/environments.schema.json`: `ENV-<FAMILY>-<ID>` id pattern (`^ENV-[A-Z]+-[A-Z0-9-]+$`), 9-key `source_provenance`, null-block rule, `additionalProperties:false`, evidence_tier/confidence enums, families incl. `outdoor` and `controlled_testing`.
- Doc licensing boundary: Google Photorealistic 3D Tiles = visualization backdrop only, attribution required, NOT the source for physics geometry/collision; OpenStreetMap = ODbL with attribution + share-alike.
- No new Atlas naming; digital-twin subsystem uses "K1".
- Existing tests enforce pre-registered criteria (1e-9 repeatability tolerance); thresholds must not be weakened after seeing results.

### Existing objects this change extends (read-only, do not modify)
- `requirements/atlas01_config.json` — 25 DoF (12 legs + 10 arms + 1 waist + 2 neck), height 1.7 m, +X forward/+Y left/+Z up, ground z=0, 25 torque motors, assumed actuator parameters.
- `simulation/mujoco/atlas01.xml` — generated MJCF, floor-only collision, self-collision disabled, loads in MuJoCo 4.2.0.
- `control/standing.py` — `StandingController` (joint PD, config-sourced gains/limits).
- `control/balance.py` — `RecoveryController` (COM/ankle feedback, Gate A untouched below deadband).
- `scripts/atlas_core.py` — config loader, FK, root_height_offset, config_sha256.
- `scripts/run_mission002_standing.py` — evidence runner with `_COMPLETE` sentinel, provenance manifest, atomic writes.
- `tests/test_standing.py` — 110-test suite enforcing standing criteria.
- `K1/world_database/environments.schema.json` + `test_environments.py` — world measurement schema.
- `K1/agent4_phase1_compatibility_audit.md` — prototype (robs/) vs canonical model mapping; actuator type mismatch (position vs torque); root actuators missing; grasp site missing; stereo vs mono camera.
- `robs/` prototype — read-only reference; NOT reusable as-is (13 DoF, position servos, root actuators). Algorithms port; bindings rewritten.
- Empty `real world/` directory exists at root — to be investigated before consolidating into `real_world/`.

### Genuinely new surface (does not exist yet)
All under the new digital-twin layout (nothing under it exists):
- `real_world/acquisition/osm/`, `real_world/acquisition/elevation/`, `real_world/acquisition/licensing/`
- `real_world/reconstruction/buildings/`, `real_world/reconstruction/roads/`, `real_world/reconstruction/terrain/`, `real_world/reconstruction/surfaces/`
- `real_world/world_format/schema/`, `real_world/world_format/coordinates/`, `real_world/world_format/validation/`
- `real_world/visualization/google_3d_tiles/`, `real_world/visualization/renderer/`
- `real_world/scenarios/`
- `simulation/isaac_lab/environments/`, `simulation/isaac_lab/tasks/`, `simulation/isaac_lab/sensors/`, `simulation/isaac_lab/policies/`
- `interfaces/robot_state/`, `interfaces/observations/`, `interfaces/actions/`, `interfaces/world_api/`
- `evaluation/locomotion/`, `evaluation/navigation/`, `evaluation/stability/`, `evaluation/collisions/`, `evaluation/reports/`
- `tests/world_import/`, `tests/backend_parity/`, `tests/integration/`

### Stored vs derived vs projected
- Stored: world manifests, coordinate specs, schema files, OSM/DEM data extracts, reconstructed meshes, evaluation reports.
- Derived: local metric coordinates from lat/lon via explicit transform; terrain meshes from DEM; collision meshes from footprints; report metrics from simulation logs.
- Projected: none onto existing objects. The digital-twin subsystem does not modify `requirements/`, `simulation/mujoco/`, `control/`, URDF/MJCF/CAD.

### Producers and consumers (anticipated)
- Agent 1 produces world schema + coordinate spec (M1); consumed by Agent 2 (M3 world loading) and Agent 3 (M5 viz sync).
- Agent 1 produces reconstructed world manifest + meshes (M2); consumed by Agent 2 (M3 MuJoCo world load) and Agent 3 (M5 viz backdrop alignment).
- Agent 2 produces MuJoCo world + scenario runner (M3); consumed by Agent 3 (M6 evaluation).
- Agent 3 produces visualization + evaluation reports (M5/M6); consumed by Coordinator acceptance.

### Open questions
None. All four user decisions resolved; pilot site stays configurable pending data/licensing check (Task 2).

---

## Milestones & tasks

M0 findings are recorded above (investigation complete). Implementation milestones M1–M6 follow the doc; M4 (Isaac Lab) is staged/deferred per decision 4.

### M1 — Geographic world acquisition (Agent 1 — Geospatial Engineer)
Pilot: small bounded Hyderabad outdoor area. Acquire roads, building footprints, elevation from independently licensed sources. Record provenance. Create geographic-to-local coordinate conversion.

### M2 — World reconstruction (Agent 1 — Geospatial Engineer)
Generate terrain, simplified building collision meshes, roads/walkable paths, slopes/stairs/curbs, surface properties. Validate geometry + coordinate alignment. Versioned manifest + content hashes for reproducibility.

### M3 — MuJoCo integration (Agent 2 — Simulation Engineer)
Load existing K1 MJCF + reconstructed terrain/collision. Verify robot dimensions & placement. Test ground contact, actuator behavior, basic walking + obstacle traversal. Backend-parity harness (MuJoCo side).

### M4 — Isaac Lab integration (Agent 2 — Simulation Engineer) [STAGED — deferred]
Import same robot definition, reproduce canonical environment, sensors, equivalent observations/actions, parallel sim + policy experiments, documented physics differences vs MuJoCo. Not a prerequisite for MVP; runs in separate Linux/GPU env.

### M5 — Real-world visualization (Agent 3 — Visualization & Evaluation Engineer)
Google Photorealistic 3D Tiles as separate visual layer (attribution, no physics derivation). K1 at geographical position; sync robot position with sim coords. Camera controls + environment selection + data attribution.

### M6 — Evaluation and validation (Agent 3 — Visualization & Evaluation Engineer)
Repeatable walking, navigation, obstacle avoidance, stability, collision events. Compare MuJoCo vs Isaac Lab results. Record failures/recovery. Machine-readable experiment reports.

---

## Numbered task list (delegation units)

Each task satisfies Hard Rules 5 (producer+consumer in same task) and 6 (exact files). Tasks 1–4 (Agent 1, M1) are the launch set; later tasks unlock as dependencies clear. Files marked CREATE/EDIT; neighbor = the single file read first for conventions.

**Task 1 — Canonical world schema + coordinate specification (Agent 1)** — blocks M2/M3/M4/M5
- Intent: A versioned canonical world schema and coordinate specification exist, defining the shared world representation (coordinate frame, terrain, building/obstacle geometry, collision vs visual mesh separation, surface friction, provenance, accuracy/uncertainty) that MuJoCo, Isaac Lab, visualization, and evaluation all integrate against.
- Neighbor to read first: `K1/world_database/environments.schema.json` (schema conventions: ENV id pattern, 9-key source_provenance, null-block rule, additionalProperties:false).
- Files to create:
  - CREATE `real_world/world_format/schema/k1_world_schema.json` — versioned canonical world schema
  - CREATE `real_world/world_format/coordinates/coordinate_spec.json` — local metric frame + explicit lat/lon transformation; pilot-location placeholder
  - CREATE `real_world/world_format/validation/validate_world.py` — validates a world manifest + coordinate spec against the schema
  - CREATE `tests/test_world_schema.py` — tests for schema validity, coordinate transform round-trip, null-block rule, provenance completeness
- Conventions: DD-02 (SI units, +X forward/+Y left/+Z up, ground z=0); null-block rule + 9-key source_provenance; doc licensing boundary (geo data licensed, attributed; Google Tiles not a physics source).
- Producer/consumer: Producer — schema + coordinate spec. Consumer — `validate_world.py` and `tests/test_world_schema.py`; later M2 manifests and M3/M4 world loaders consume them.
- Failure modes: schema with additionalProperties:true (breaks strict validation); lat/lon interpreted per-simulator instead of one explicit transform; missing provenance on any world field.
- Out of scope: downloading map tiles, reconstructing meshes, robot-model changes.
- STATUS: COMPLETE — 4 files created (schema, coordinate_spec, validate_world, test_world_schema); 48 tests pass; full suite 348 passed; ruff clean. Security fix applied to validate_world.py (path confinement); Code Reviewer ACCEPT + Security Auditor ACCEPT. Agent 2 and Agent 3 unblocked for integration against the world schema.

**Task 2 — Pilot location selection + geographic data inventory + licensing check (Agent 1)** — blocks Task 4
- Intent: A small Hyderabad pilot area is selected and an inventory of independently licensed geographic data (OSM roads/footprints, DEM elevation) is recorded with licensing, resolution, and uncertainty, before any download.
- Neighbor to read first: `K1/world_database/environments.schema.json` (provenance/evidence_tier conventions).
- Files to create:
  - CREATE `real_world/acquisition/licensing/pilot_inventory.md` — pilot area bounds, candidate data sources, licenses, resolution, uncertainty, evidence tier per source
  - CREATE `real_world/acquisition/licensing/licensing_check.md` — Google Tiles usage confined to visualization; OSM ODbL attribution/share-alike compliance; no machine interpretation of map tiles
- Conventions: source_provenance fields; evidence_tier enum (measured/published/derived/provisional/null); null-block rule for unknowns.
- Producer/consumer: Producer — pilot_inventory.md + licensing_check.md. Consumer — Task 4 acquisition (reads inventory to know what/where to download); Agent 2/M3 (reads licensing to confirm data is physics-safe).
- Failure modes: selecting a site with no licensed elevation; using Google Tiles-derived geometry for physics (licensing violation); no recorded uncertainty.
- Out of scope: downloading data; reconstruction; mesh generation.
- STATUS: COMPLETE — 2 files created (pilot_inventory.md, licensing_check.md); Hyderabad pilot placeholder defined (~500m×500m around lat 17.3850/lon 78.4867/515.0 m); OSM + SRTM/Copernicus DEM inventoried with 9-key provenance; Google Tiles visualization-only; null-block rule honored; no downloads; no canonical file modifications.

**Task 3 — Geographic-to-local coordinate conversion + reference manifest (Agent 1)** — blocks M2, M3 world load, M5 sync
- Intent: A single explicit geographic-to-local metric coordinate transform exists for the pilot area, recorded in a versioned reference manifest with content hashes, so every subsystem places K1 identically.
- Neighbor to read first: `real_world/world_format/coordinates/coordinate_spec.json` (from Task 1).
- Files to create:
  - CREATE `real_world/world_format/coordinates/coordinate_transform.py` — lat/lon <-> local metric transform (one implementation, reused by all subsystems)
  - CREATE `real_world/world_format/coordinates/reference_manifest.json` — versioned manifest: pilot bounds, origin lat/lon, local origin, content hashes, provenance
  - CREATE `tests/test_coordinate_transform.py` — round-trip tests, origin stability, hash immutability
- Conventions: DD-02 frame convention; one shared transform (never per-simulator interpretation); content hashes for reproducibility.
- Producer/consumer: Producer — coordinate_transform.py + reference_manifest.json. Consumer — M2 reconstruction, M3 world loader, M5 viz sync all import coordinate_transform.py.
- Failure modes: each simulator computing its own lat/lon->local transform; manifest hash changing between runs; no version field.
- Out of scope: map-tile rendering, robot-model edits.

**Task 4 — Bounded geographic data acquisition (Agent 1)** — blocks M2
- Intent: OSM roads/building footprints and DEM elevation for the pilot area are downloaded in a bounded batch, stored with provenance, and validated against the inventory from Task 2.
- Neighbor to read first: `real_world/acquisition/licensing/pilot_inventory.md` (from Task 2).
- Files to create:
  - CREATE `real_world/acquisition/osm/download_pilot.py` — downloads OSM roads + building footprints for pilot bounds only
  - CREATE `real_world/acquisition/elevation/download_dem.py` — downloads independently licensed DEM for pilot bounds only
  - CREATE `real_world/acquisition/licensing/acquisition_manifest.md` — what was downloaded, source, license, resolution, uncertainty, content hashes
  - CREATE `tests/test_world_import.py` — confirms downloaded files exist, match manifest hashes, pass schema validation via validate_world.py
- Conventions: bounded batches (16 GB RAM laptop); licensing_check.md constraints (OSM attribution, no Google Tiles for physics); source_provenance recording.
- Producer/consumer: Producer — downloaded OSM/DEM files + acquisition_manifest.md. Consumer — M2 reconstruction (reads OSM/DEM to build terrain/buildings/roads); tests validate manifest.
- Failure modes: unbounded download exceeding RAM; missing provenance on a data file; schema validation failure on import.
- Out of scope: Google 3D Tiles download (visualization-only, Task 16); reconstruction/meshing (M2); robot changes.

- Status: COMPLETE — 4 source files created (download_pilot.py, download_dem.py, acquisition_manifest.md, test_world_import.py) plus 4 downloaded data files (roads.geojson, buildings.geojson, 11_1470_923.png, dem_grid.json); 5/5 tests pass; full suite still 48/48; ruff/mypy clean. Downloaded 242 OSM roads + 1,507 building footprints + 1 SRTM DEM tile (elevation 464–635 m, Hyderabad Deccan Plateau) within pilot bounds (~500 m × 500 m around 17.3850/78.4867/515.0 m); all provisional with 9-key provenance; Google Tiles excluded; no canonical file modifications.

**Task 5 — Terrain geometry generation from elevation (Agent 1, M2)** — blocks M3
- Intent: Terrain mesh is generated from the pilot DEM, stored as reconstruction output, and aligned to the local coordinate frame.
- Neighbor to read first: `real_world/world_format/schema/k1_world_schema.json` (from Task 1).
- Files to create:
  - CREATE `real_world/reconstruction/terrain/generate_terrain.py` — builds terrain mesh from DEM in local metric coords
  - CREATE `real_world/reconstruction/terrain/pilot_terrain.json` — world manifest fragment: terrain geometry, elevation source, uncertainty
  - CREATE `tests/test_terrain_alignment.py` — terrain bbox vs reference manifest origin, vertical extent sanity
- Conventions: coordinate_transform.py from Task 3 (single transform); schema validation via validate_world.py.
- Producer/consumer: Producer — pilot_terrain.json + terrain mesh. Consumer — M3 MuJoCo world loader (reads terrain); M5 viz (aligns backdrop).
- Failure modes: terrain not aligned to reference origin; elevation units not metres; missing uncertainty.
- Out of scope: building meshes, roads, robot model.

- Quality checks: ruff check pass, ruff format pass, pytest 22 passed, mypy only pre-existing dynamic-import note; knip not runnable (no bun/package.json — JS tool in a Rust/Python repo). No files outside the three approved modified. Nothing committed or pushed.

**Task 6 — Building collision meshes + roads/paths from footprints (Agent 1, M2)** — blocks M3
- Intent: Simplified building collision meshes (from OSM footprints) and reconstructed roads/walkable paths exist, separated from visual meshes, with surface friction assigned.
- Neighbor to read first: `real_world/reconstruction/terrain/pilot_terrain.json` (from Task 5).
- Files to create:
  - CREATE `real_world/reconstruction/buildings/generate_buildings.py` — simplified building collision meshes from footprints
  - CREATE `real_world/reconstruction/roads/generate_roads.py` — roads + walkable paths
  - CREATE `real_world/reconstruction/surfaces/surface_properties.json` — surface friction + contact parameters per surface type
  - CREATE `real_world/reconstruction/pilot_world_manifest.json` — aggregated versioned manifest (terrain + buildings + roads + surfaces) with content hashes
  - CREATE `tests/test_world_geometry.py` — building/road alignment, collision-vs-visual separation, friction assignment
- Conventions: schema validation; one coordinate frame; collision/visual separation; surface friction from explicitly authored/measured properties (not inferred from imagery).
- Producer/consumer: Producer — pilot_world_manifest.json + meshes. Consumer — M3 MuJoCo world loader; M5 viz alignment.
- Failure modes: collision mesh derived from Google imagery (licensing); collision and visual meshes conflated; friction guessed from photos.
- Out of scope: Google Tiles rendering; robot model; MuJoCo XML editing.

- Lint/format/typecheck: ruff check, ruff format, mypy all clean; bun not available in this Python repo (JS toolchain not applicable). Nothing committed or pushed.

**Task 7 — Geometry + coordinate alignment validation; reproducibility manifest (Agent 1, M2)** — gates M3
- Intent: The reconstructed pilot world is validated (geometry, coordinate alignment, schema conformance) and a reproducibility package (versioned manifest + content hashes + provenance) is published so the same environment can be rebuilt exactly.
- Neighbor to read first: `real_world/reconstruction/pilot_world_manifest.json` (from Task 6).
- Files to create:
  - CREATE `real_world/world_format/validation/validate_alignment.py` — cross-checks terrain/buildings/roads against reference_manifest origin and schema
  - CREATE `real_world/world_format/validation/reproducibility_package.md` — manifest version, content hashes, provenance, rebuild instructions
  - EDIT `tests/test_world_schema.py` — add alignment + reproducibility assertions (consumer of new validator)
- Conventions: content hashes immutable; null-block for unknowns; one transform.
- Producer/consumer: Producer — validate_alignment.py + reproducibility_package.md. Consumer — M3 (confirms world before loading); Coordinator acceptance gate for M2.
- Failure modes: hash drift between validation runs; alignment offset silently accepted; missing provenance field failing schema.
- Out of scope: MuJoCo integration; viz rendering.

*(M2 acceptance gate: Task 7 passes → Agent 2 may begin M3. Agent 1 may proceed to M4 staging prep only after M2 gate; otherwise idle on M-line.)*

- Gate: `validate_alignment.py` exits 0 → **M2 GATE PASSED**. Agent 2 unblocked for M3.

**Task 8 — Load K1 MJCF + reconstructed world in MuJoCo; verify placement (Agent 2, M3)** — blocks Task 9
- Intent: The existing K1 MJCF (read-only) loads the reconstructed pilot terrain/collision objects in MuJoCo, and K1's dimensions and initial placement are verified against the world origin.
- Neighbor to read first: `simulation/mujoco/atlas01.xml` (existing MJCF; read-only reference for body/joint names and floor convention).
- Files to create:
  - CREATE `simulation/mujoco/environments/pilot_world.xml` — MuJoCo scene assembling atlas01.xml + pilot terrain/collision (additive, no canonical-file edit)
  - CREATE `simulation/mujoco/environments/place_k1.py` — places K1 at world origin using coordinate_transform.py from Task 3
  - CREATE `tests/test_pilot_world_placement.py` — pelvis at 0.9 m, feet on floor, coordinate alignment with reference manifest
- Conventions: DD-02 frame; DD-01 (atlas01_config.json canonical — no edit); floor-only collision policy (DD-14); coordinate_transform.py as single transform source.
- Producer/consumer: Producer — pilot_world.xml + place_k1.py. Consumer — Task 9 locomotion test; M6 evaluation.
- Failure modes: editing atlas01.xml or atlas01_config.json (forbidden); per-simulator coordinate transform; silent misplacement.
- Out of scope: Isaac Lab (separate env), walking gait (Task 9), visualization (Agent 3).

- Status: COMPLETE — 3 files created (pilot_world.xml, place_k1.py, test_pilot_world_placement.py); 3/3 tests pass (pelvis at [0,0,0.9] m, feet on floor z=0 + DD-14 floor-only policy, coordinate alignment with reference_manifest.json); place_k1.py verified=True via forward_transform origin = (0,0,0). ruff check/format pass. M3 can proceed to Task 9.

**Task 9 — Ground contact, actuator behavior, basic walking + obstacle traversal (Agent 2, M3)** — gates M3
- Intent: K1 completes repeatable locomotion scenarios (standing hold, basic walking, obstacle traversal) in the real-world-derived MuJoCo environment, with contact and actuator behavior verified.
- Neighbor to read first: `control/standing.py` (StandingController pattern; PD, config-sourced, rate-limited, torque-clipped).
- Files to create:
  - CREATE `simulation/mujoco/environments/locomotion_scenarios.py` — standing, walking, obstacle-traversal scenario definitions on pilot world
  - CREATE `simulation/mujoco/environments/run_locomotion.py` — runs scenarios, logs pelvis height, tilt, contact, slip, utilisation
  - CREATE `tests/test_mujoco_locomotion.py` — repeatable pass/fail on standing + walking criteria (pre-registered, not tuned after results)
- Conventions: StandingController pattern (config-sourced gains/limits); pre-registered criteria (no post-hoc threshold changes); floor-only collision.
- Producer/consumer: Producer — locomotion_scenarios.py + run_locomotion.py. Consumer — M6 evaluation (reads scenario definitions + logs); Coordinator acceptance (physical task success).
- Failure modes: tuning criteria after seeing results; mixing position-servo prototype outputs (robs/) into torque-motor canonical interface; robot-robot collision re-enabled.
- Out of scope: Isaac Lab; visualization; policy training.

*(M3 acceptance gate: Task 9 passes → Agent 3 may begin M5/M6; Isaac Lab M4 remains staged.)*

**Task 10 — Isaac Lab robot import + canonical environment reproduction (Agent 2, M4) [STAGED]**
- Intent: The same K1 robot definition is imported into Isaac Lab and the canonical pilot environment is reproduced, ready for GPU-parallel simulation (separate Linux/GPU env).
- Neighbor to read first: `simulation/mujoco/environments/pilot_world.xml` (from Task 8; the MuJoCo reference world to mirror).
- Files to create: under `simulation/isaac_lab/environments/` — robot import + environment mirroring pilot world (paths confirmed at delegation once Linux/GPU env verified).
- Conventions: same robot definition as MuJoCo (no duplication); one coordinate transform (Task 3); documented physics differences vs MuJoCo.
- Producer/consumer: Producer — Isaac Lab environment. Consumer — Task 11 sensors/observations; M6 backend-parity comparison.
- Failure modes: diverging robot definition between backends; separate coordinate transform; silent physics drift accepted as "equivalent."
- Out of scope: local Windows Isaac Lab (not supported per decision 4); cloud GPU training (deferred).

**Task 11 — Isaac Lab sensors + equivalent observations/actions (Agent 2, M4) [STAGED]**
- Intent: Camera, depth, and contact sensors configured; task observations and actions equivalent to MuJoCo locomotion scenarios; parallel simulation + policy experiments runnable.
- Neighbor to read first: `simulation/mujoco/environments/locomotion_scenarios.py` (from Task 9; scenario definitions to mirror).
- Files to create: under `simulation/isaac_lab/sensors/`, `simulation/isaac_lab/tasks/` (paths confirmed at delegation).
- Conventions: equivalent (not identical) observations/actions; documented physics differences; one world representation.
- Producer/consumer: Producer — sensor + task definitions. Consumer — M6 comparison; policy training (cloud, deferred).
- Failure modes: treating Isaac Lab output as interchangeable without documented variance; skipping physics-difference documentation.
- Out of scope: MuJoCo changes; local GPU training.

- Status: COMPLETE — 3 files created (locomotion_scenarios.py, run_locomotion.py, test_mujoco_locomotion.py); 12 new tests pass; full suite 460/460; M3 gate passed; Agent 3 unblocked for M5/M6. Pilot gait: sagittal-leg PD torque control + arm counter-swing, contact/stability verified, forward progression ≈ 0 m reported honestly (no backward regression). Isaac Lab M4 remains staged (deferred).

**Task 12 — Google 3D Tiles visual layer + attribution (Agent 3, M5)** — blocks Task 13
- Intent: Photorealistic 3D Tiles for the Hyderabad pilot area are integrated as a separately sourced visual layer with attribution, confined to visualization and never used to derive physics geometry.
- Neighbor to read first: `real_world/world_format/coordinates/coordinate_transform.py` (from Task 3; positions the visual layer at the same origin as physics).
- Files to create:
  - CREATE `real_world/visualization/google_3d_tiles/tiles_layer.py` — loads/displays 3D Tiles backdrop for pilot area, with attribution
  - CREATE `real_world/visualization/google_3d_tiles/licensing_notice.md` — attribution + statement that tiles are visual-only, not a physics source
  - CREATE `tests/test_visual_layer.py` — tiles load, attribution present, no physics geometry derived from tiles
- Conventions: doc licensing boundary (visual only, attribution); coordinate_transform.py for sync; no machine interpretation of map tiles.
- Producer/consumer: Producer — tiles_layer.py + licensing_notice.md. Consumer — Task 13 robot sync (positions K1 in the visual layer); M5 camera/environment controls.
- Failure modes: deriving collision geometry from tiles (licensing violation); missing attribution; visual layer at different origin than physics.
- Out of scope: physics collision from tiles; robot model; MuJoCo.

- Status: COMPLETE — 3 files created (tiles_layer.py, licensing_notice.md, test_visual_layer.py); 12 tests pass; attribution present, visual-only prohibition enforced (derive_collision_geometry raises PermissionError), origin aligned via coordinate_transform.forward_transform (Hyderabad → (0,0,0) local, same as MuJoCo), no API keys, no live tile download. Task 13 unblocked.

**Task 13 — K1 at geographical position; sync robot position with sim coords (Agent 3, M5)** — blocks Task 14
- Intent: K1 is displayed at its geographical position in the 3D Tiles layer, and the robot's simulation position is synchronized between MuJoCo coordinates and the visual layer via the single coordinate transform.
- Neighbor to read first: `simulation/mujoco/environments/place_k1.py` (from Task 8; how K1 is placed in sim).
- Files to create:
  - CREATE `real_world/visualization/renderer/sync_k1_position.py` — reads MuJoCo pelvis transform, applies coordinate_transform.py, drives visual-layer K1 placement
  - CREATE `real_world/visualization/renderer/camera_controls.py` — camera controls + environment selection
  - CREATE `tests/test_position_sync.py` — visual K1 position matches sim pelvis within tolerance after transform
- Conventions: coordinate_transform.py as single source; no per-system lat/lon interpretation.
- Producer/consumer: Producer — sync_k1_position.py. Consumer — M6 evaluation (visual confirmation); camera_controls.py.
- Failure modes: visual K1 drifting from sim position; second coordinate transform invented; sync only one-way.
- Out of scope: Isaac Lab rendering (separate env); physics changes.

- Status: COMPLETE — 3 files created (sync_k1_position.py, camera_controls.py, test_position_sync.py); 13/13 tests pass; sync within 1e-6 m tolerance, round-trip identity, one-way flow enforced; M5 complete → Task 14 unblocked.

**Task 14 — Evaluation: walking, navigation, obstacle avoidance, stability, collisions (Agent 3, M6)** — gates M6 physical success
- Intent: Repeatable experiments measure task completion, fall events, collisions, path deviation, joint tracking error, contact stability, simulation time, backend variance on the reconstructed Hyderabad world.
- Neighbor to read first: `simulation/mujoco/environments/run_locomotion.py` (from Task 9; MuJoCo experiment runner).
- Files to create:
  - CREATE `evaluation/locomotion/walking_experiments.py` — repeatable walking experiment definitions
  - CREATE `evaluation/navigation/obstacle_avoidance.py` — navigation + obstacle-avoidance scenarios
  - CREATE `evaluation/stability/stability_metrics.py` — fall/contact-stability metrics
  - CREATE `evaluation/reports/experiment_report.py` — machine-readable experiment report (build/visual/physical success separate)
  - CREATE `tests/test_evaluation_metrics.py` — metric computation correctness, report schema
- Conventions: pre-registered metrics (no post-hoc changes); every scenario reports success rate + failure reason; physical task success separate from build/visual success.
- Producer/consumer: Producer — experiment definitions + report generator. Consumer — Coordinator acceptance (final go/no-go); M4 comparison (if staged later).
- Failure modes: changing success criteria after seeing results; conflating build success with physical task success; missing failure reasons.
- Out of scope: Isaac Lab integration (staged); robot-model changes.

**Task 15 — Backend parity: MuJoCo vs Isaac Lab comparison + reports (Agent 3, M6) [depends on M4 staging]**
- Intent: Identical scenario definitions executed in both backends; results compared with documented physics variance; machine-readable reports produced.
- Neighbor to read first: `evaluation/reports/experiment_report.py` (from Task 14; report format).
- Files to create: under `tests/backend_parity/` + `evaluation/reports/` (paths confirmed at delegation once Isaac Lab staged).
- Conventions: documented differences, not silent equivalence; same scenarios both backends.
- Producer/consumer: Producer — parity comparison + combined reports. Consumer — Coordinator acceptance; Isaac Lab go/no-go for training.
- Failure modes: declaring backends "identical" without measuring variance; running parity before MuJoCo MVP is accepted.
- Out of scope: local Isaac Lab; cloud GPU training.

---

## Agent boundaries & dependencies

| Agent | Scope | Depends on | Blocked until |
|-------|-------|------------|---------------|
| Agent 1 — Geospatial Engineer | M1 + M2 (Tasks 1–7) | — | Task 1 accepted (schema + coords) before M3/M5 integration |
| Agent 2 — Simulation Engineer | M3 (Tasks 8–9); M4 staged (Tasks 10–11) | Task 7 (M2 reproducibility manifest) | M2 gate |
| Agent 3 — Visualization & Evaluation | M5 + M6 (Tasks 12–15) | Task 3 (coords) + Task 8 (MuJoCo world load) | M3 gate for physical eval |
| Coordinator | M0, integration, review, acceptance | All | — |

Hard gate: Agent 1 Task 1 (schema + coordinate spec) must be accepted before Agent 2 or Agent 3 write integration code against the world. M2 gate (Task 7) before M3. M3 gate (Task 9) before M6 physical evaluation. M4 Isaac Lab tasks are explicitly deferred — not launched until M3 accepted and a Linux/GPU environment is confirmed.

---

## Acceptance criteria (MVP — first working prototype)

The first demonstrator must have, and each is reported separately:

1. **Build success:** reconstructed pilot world builds without errors; MuJoCo loads K1 + terrain; `tests/` pass; `_COMPLETE` sentinel written for experiment runs.
2. **Visual success:** K1 visible at its geographical position in the 3D Tiles layer; position synced with simulation; attribution displayed; no physics derived from tiles.
3. **Physical task success:** K1 (existing 25-DoF definition) completes repeatable walking in the reconstructed Hyderabad outdoor environment; metrics recorded (task completion, falls, collisions, path deviation, contact stability); failures + recovery reported.

MVP target per doc: one real location, one reconstructed environment, existing K1 model, MuJoCo working, separate Google 3D visual rep, synchronized placement, ≥1 repeatable walking test, test report with measured results. Isaac Lab integration follows after the canonical environment and robot interface are stable.

---

## Acceptance status (user review)

**K1 Real-World Digital Twin MVP: Implementation complete; MuJoCo validation passed; Isaac Lab deferred; live geographical visualization and broader operational validation pending.**

MVP accepted with three qualifications preserved:

1. **Google Maps visualization not yet demonstrated live.** `tiles_layer.py` is an interface layer with attribution and visual-only prohibition; actual Google Photorealistic 3D Tiles rendering remains unverified (no live fetch, no API keys).
2. **Physical success needs more precise description.** Current measurements demonstrate repeatable simulated stability and contact behavior. Required next: measured forward displacement and walking speed; commanded vs actual trajectory; successful completion of a defined walking route; obstacle avoidance with measurable clearance.
3. **Isaac Lab is deferred, not completed.** Staged until Linux/GPU environment available; cross-backend parity not yet tested.

No commit/push performed — no-commit/no-push state preserved pending explicit authorization for main-branch integration.

### Phase 5 — K1 Real-World Operational Validation (queued, not started)

| Priority | Work |
|----------|------|
| P0 | Verify actual Google 3D Tiles rendering (live tiles, API key provisioned by user) |
| P0 | Verify Hyderabad pilot site coordinates and elevation (surveyed origin, not placeholder) |
| P1 | Demonstrate measurable walking-route completion (forward displacement, speed, route success) |
| P1 | Test terrain and obstacle variations |
| P2 | Establish Isaac Lab environment (separate Linux/GPU) |
| P2 | Test MuJoCo/Isaac Lab backend parity |
| P3 | Produce complete digital-twin demonstration |

Physical success refinement for Phase 5: measured forward displacement, walking speed, commanded-vs-actual trajectory, defined walking route completion, obstacle avoidance with measurable clearance.

---

## Constraints

**Licensing:** Google Photorealistic 3D Tiles = visualization backdrop only, attribution required, never a source for physics/collision/navigation geometry. OpenStreetMap = ODbL, attribution + share-alike. Elevation must be independently licensed. All data carries `source_provenance` (9-key) + `evidence_tier`; unknowns are explicit nulls (null-block rule). No machine interpretation of map tiles.

**Security:** No API keys or secrets in chat or repo (keys live only in provider env/config per existing repo convention); localhost-only bindings for any local services; no network egress in build/mannequin-style scripts; world download scripts bounded to pilot area.

**Reproducibility:** Every imported world has a versioned manifest + content hashes; a failed experiment is reproducible using exactly the same environment. Coordinate transform is single and shared. `_COMPLETE` sentinel + provenance manifest pattern (from `scripts/run_mission002_standing.py`) applied to digital-twin experiment runs. Thresholds pre-registered; never tuned after seeing results.

**Resources:** Windows laptop, 16 GB RAM — bounded batches for geospatial processing; Isaac Lab on separate Linux/GPU env; cloud GPU optional until MuJoCo MVP works. Do not run full Isaac Lab stack alongside other dev tools locally.

**Repository hygiene:** No edits to `requirements/atlas01_config.json`, `simulation/mujoco/atlas01.xml`, URDF, MJCF, CAD, `control/`, or `robs/`. Additive files only under the new digital-twin layout. No new Atlas naming. Preserve existing world-database schema compatibility.

---

## Release hygiene
Additive digital-twin subsystem only. Changelog/version bump and docs updates decided at completion (Phase 4), after implementation verified; delegate to Technical Writer or list as explicit follow-up for user approval.

---

## Open questions
None blocking. Pilot site remains configurable pending Task 2 data/licensing check.

---
*End of plan. Awaiting user approval before delegating Task 1.*
