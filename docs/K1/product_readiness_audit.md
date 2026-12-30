# K1 Digital Humanoid Product Readiness Audit

**Repository:** C:\Users\himan\Downloads\robs
**Branch:** main (working tree)
**Producer:** Software Engineer (Agent 1)
**Consumer:** Coordinator (K1 gate review) + A2/A3 (future implementers who consume the gap findings)
**Mode:** Read-only audit. No implementation. No modifications to CAD, URDF, MJCF, configuration, or any existing repo file. No commits, pushes, or merges.
## Conventions applied

These rules come from the task and the repo:

- K1 adds new content only; existing validated work stays unchanged. (K1 research audit.md)
- A simulation differs from physical validation. (simulation/README.md; mission evidence.)
- URDF and MJCF are generated from requirements/atlas01_config.json; they are generated only. tests/test_models.py fails on drift.
- Standard IDs are verified from live sources. This report cites only values present in the repo.
- Provisional specifications are separate from verified specifications; they carry a provisional label.
## 1. Executive summary

K1 (legacy config name ATLAS-01) ships as a provisional digital prototype at release v0.1-alpha. The canonical config requirements/atlas01_config.json states its own status explicitly: PROVISIONAL_DIGITAL_PROTOTYPE, with the claim "Digital engineering model. Not physically validated. Not manufacturing-ready." That claim governs every finding in this audit.

The package is internally consistent and well-engineered for a digital prototype. One source of truth drives URDF, MJCF, and CAD spec generation. Generated files carry the config sha256 and pass drift tests. The validator runs 16/16 structural checks. The MuJoCo model compiles and steps numerically. A nominal simulated standing hold passes 18/18 pre-registered criteria with 5/5 deterministic repeats. Geometry is procedural primitives only, so there is no third-party asset licensing exposure.
For external robotics manufacturers and AI-training teams, the package needs work before external transfer. Every gap below is classified P0-P3. Four gaps need attention.

Manufacturing handoff needs a BOM and drawing sheets. mechanical/bom/ and mechanical/drawings/ are empty placeholders. The CAD is zero-pose primitives; it lacks fillets, mounting patterns, bearings, fasteners, tolerances, and drawing sheets. mechanical/cad/README.md labels it as preliminary.

An AI training interface needs an observation space and an action space. The repository lacks an observation space and an action space. An RL training pipeline is needed. ros2/ and IsaacLab/ directories exist but are empty. PRD section 4 lists learned policies, Isaac Lab, and ROS 2 nodes as out of scope for v0.1-alpha (requirements/PRODUCT_REQUIREMENTS.md).
Supplier-verified sensor and actuator specifications need hardware selection. The actuation block is PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS sourced from ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA. Sensor models carry the same provisional classification. K1/research/manufacturer_datasheets/component_index.md records published datasheets for component classes only, with explicit non-selection and non-conformance.

Physical validation needs a test campaign. All standing/balance evidence is simulation-internal. simulation/README.md states that a simulation differs from physical validation.

Packaging and onboarding are fragmented. Documentation exists but is scattered across docs/, K1/research/, per-folder READMEs, and requirements/. A unified external onboarding guide is needed. An installable package is needed. A consolidated coordinate-frames/units consumer doc is needed.

Priority distribution: multiple P0 blockers (manufacturing handoff, AI training interface, sensor/actuator specifications), P1 items (simulation reproducibility boundaries, third-party dependency licensing, packaging/onboarding), and P2/P3 items (documentation consolidation, scenario library growth). The recommended sequence starts with the P0 blockers because they are prerequisites for any external customer engagement.
## 2. Existing capabilities (with file references)

### 2.1 Canonical configuration
- requirements/atlas01_config.json single source of truth
: 26 links, 25 actuated joints plus 1 floating root joint, link masses, joint limits, torque and velocity maxima
, actuation block, 5 declared sensors, simulation defaults, torque justification, validation rules. Status PROVISIONAL_DIGITAL_PROTOTYPE, release v0.1-alpha.
- scripts/generate_models.py generates robot-description/urdf/atlas01.urdf, simulation/mujoco/atlas01.xml, and mechanical/cad/atlas01_cad_spec.json from the config; --check mode verifies on-disk files match the config byte-for-byte; output is deterministic.
- scripts/validate_config.py runs 16/16 structural checks: schema, unique names, rooted-tree graph, DoF count, joint definitions, primitive-only geometry, mass budget, height target, COM band, mirror pairs, torque sizing, actuation coverage, sensors, camera clearance, provisional-claims check.
- tests/test_models.py runs 15 cross-model tests: URDF/MJCF in sync with config, 26 links plus world, 25 revolute plus 1 floating joint, 25-DoF mechanism with nq=32/nv=31, MJCF and URDF compile to the same mechanism in MuJoCo, forward kinematics agree with atlas_core, joint limits equal config, positive-definite inertias, sensors present in MJCF and absent from URDF, 250-step numerical stepping without failure.
### 2.2 CAD and geometry
- mechanical/cad/atlas01_cad_spec.json generated solid placement spec: 26 solids (one per visual primitive), 4x4 world matrices at zero pose, ground plane z=0, units m, status PROVISIONAL_DIGITAL_PROTOTYPE.
- mechanical/cad/atlas01_assembly.FCStd plus atlas01_assembly.step: FreeCAD 26.3.0 outputs, 26 solids, 26 link groups, volume 0.077046 m3, bbox z 0.000 to 1.700 m.
- mechanical/cad/verify_assembly.py: FreeCAD-internal verifier, placement error 4.9e-17 vs spec matrices, volume error 6.9e-18 m3 vs exact primitive formulas.
- robot-description/meshes/ contains only .gitkeep; no mesh assets (DD-06 primitive-only geometry; R-11 no external assets).
### 2.3 Simulation model

- simulation/mujoco/atlas01.xml: generated MJCF, 27 bodies, 53 geoms, 25 hinge joints, 1 free joint, 25 torque motors (gear 1.0), floor plane at z=0, IMU site plus gyro on torso, 2 head cameras, 2 foot-contact touch sites, floor-only robot collision.
- simulation/actuators/actuator_models.py: in-memory actuator imperfection models (torque, damping, armature variation; command scaling; limit verification); MJCF on disk never edited.
- simulation/sensors/sensor_models.py: in-memory sensor imperfection models (noise, bias, dropout, latency, frequency); nominal placements from config.
- simulation/environments/environment_models.py: in-memory environment imperfection models (friction, slope, terrain geometry, payload); nominal friction from config; everything else provisional with replacement trigger.
- simulation/results/foundational_checks.json plus .md: machine-readable and table-form foundational checks including FreeCAD verifier verdict and zero-control step probe.
- simulation/results/mission_002_standing.*: simulated nominal standing hold, 18/18 criteria pass, 5/5 repeats identical, pelvis z mean 0.899785 m, max pelvis deviation 0.000215 m.
### 2.4 Scenario and test scaffolding

- requirements/scenarios/: 6 JSON files: actuator_variation.json, combined_uncertainty.json, delay_variation.json, nominal.json, sensor_variation.json, terrain_variation.json, plus schema.json.
- tests/: 18 test files covering config, models, actuation, actuator models, sensor models, balance, standing, kinematics, CAD spec, mechanical interference, environment models, mission 004 experiments, evidence integrity, verification suite exits.
- control/standing.py: simulated joint-space PD standing controller (config-sourced gains and limits; torque clipped to torque_max_nm).
- control/balance.py: balance/recovery controller (Mission 003 area).
### 2.5 Standards and supplier research (K1, additive only)

- K1/research/audit.md: K1 root conventions and preserved evidence (read-only audit record).
- K1/research/coverage_report.md: evidence-tier source coverage template (published tier only; rows 2, 4, 5, 7 empty).
- K1/research/k1_engineering_baseline_report.md: engineering baseline record at main @ f009781.
- K1/research/manufacturer_datasheets/component_index.md: published datasheets for 6 component classes (maxon EC 45 flat / GP 42 C; Panasonic/Sanyo 18650; Bosch BNO055; Same Sky AMT23; Intel RealSense D435i; Alumeco 6061-T6); all tier published, applicability directional only, no supplier selected.
- K1/research/standards/safety_standards.md: verified ISO/IEC/BIS standard IDs; applicability directional only, full texts paywalled, no conformance claimed.
- K1/research/robotics_benchmarks/nist_ground_robot_tests.md plus nist_humanoid_baseline.md: NIST framework references, methodological only.
### 2.6 Documentation

- README.md: repo-level what is proven / what is not table, quick start, repository map, next task.
- robot-description/README.md: generated descriptions, do-not-hand-edit rule, regenerate procedure.
- simulation/README.md: model contents, results scope, reproduce commands.
- mechanical/cad/README.md: CAD status, FreeCAD verification table, explicit preliminary status.
- mechanical/drawings/INDEX.md: placeholder index for future drawing sheets (all sheets TARGET, none authored).
- docs/agents/: domain.md, issue-tracker.md, triage-labels.md.
- docs/K1/agent3_model_integration_report.md: agent 3 model integration report (additive only).
- requirements/PRODUCT_REQUIREMENTS.md, DESIGN_DECISIONS.md (DD-01..DD-14), RISK_REGISTER.md (R-01..R-20).
- Coordinate frames/units: requirements/atlas01_config.json meta.units (m, kg, rad, s, N, N*m, rad/s) and frames (right-handed, +X forward, +Y robot-left, +Z up, origin on ground plane between feet); DD-02; PRD section 2.
## 3. Missing deliverables (with file references)

### 3.1 Manufacturing handoff (P0)

- mechanical/bom/: empty (.gitkeep only); no BOM, no part numbers, no specifications, no classifications.
- mechanical/drawings/: INDEX.md placeholder only; zero drawing sheets authored (all six planned sheets are TARGET status: GA, joint register, link mass, actuator mounting, BOM, mechanical interface).
- mechanical/cad/: contains zero-pose primitives with no tolerances, fastener specs, mating features, bearings, mounting patterns, or fillets.
- robot-description/meshes/: empty (.gitkeep only); no mesh assets for tooling or visualization handoff.
### 3.2 AI training interfaces (P0)

- The AI training interface needs an observation space.
- It needs an action space.
- It needs an RL training pipeline.
- It needs a policy loader.
- It needs a trainer entrypoint.
- ros2/ needs content.
- IsaacLab/ needs content.
- A simulation environment class needs reset()/step() methods.
- requirements/scenarios/ needs a scenario-to-training-interface adapter.
### 3.3 Sensor and actuator specifications (P0)

- requirements/atlas01_config.json needs supplier-verified actuator parameters.
- The actuation block is PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS sourced from ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA.
- simulation/sensors/sensor_models.py needs supplier-verified sensor specifications.
- simulation/actuators/actuator_models.py needs supplier-verified actuator data.
- K1/research/manufacturer_datasheets/component_index.md records published datasheets for component classes only, with explicit non-selection and non-conformance.
### 3.4 Physical validation (P0)

- Physical validation needs a test campaign. All standing/balance evidence is simulation-internal.
- simulation/README.md states that a simulation differs from physical validation.
- All masses/inertias/dimensions/joint limits are labelled PROVISIONAL_ESTIMATE or DERIVED_ESTIMATE_* in meta.validation_state.
### 3.5 Packaging and external onboarding (P1)

- Packaging needs an installable package.
- Onboarding needs a consolidated guide.
- A single consumer-facing document needs coordinate frames and units.
- CI needs configuration.
- Release notes need artifacts.
### 3.6 Documentation consolidation (P2)

- Documentation needs an index or map for external consumers.
- K1/research/coverage_report.md rows 2, 4, 5, 7 need content.
### 3.7 Scenario library growth (P3)

- requirements/scenarios/ needs a scenario registry.
- It needs a scenario-to-evidence mapping doc.
- It needs an external scenario contribution guide.
## 4. Evidence and file references (per finding)

| # | Finding | Status | Exact path(s) | Evidence |
|---|---------|--------|---------------|----------|
| F1 | Config is provisional digital prototype | Verified | requirements/atlas01_config.json lines 3-7 | meta.status = PROVISIONAL_DIGITAL_PROTOTYPE; meta.claim = Digital engineering model. Not physically validated. Not manufacturing-ready. |
| F2 | URDF generated, in sync with config | Verified | robot-description/urdf/atlas01.urdf; scripts/generate_models.py; tests/test_models.py | URDF banner carries config sha256; --check reports up to date; drift test passes |
| F3 | MJCF generated, in sync with config | Verified | simulation/mujoco/atlas01.xml; scripts/generate_models.py; tests/test_models.py | MJCF banner carries config sha256; 25 hinge + 1 free joint, nq=32, nv=31, body mass 47.3 kg |
| F4 | URDF and MJCF describe same mechanism | Verified | tests/test_models.py | Cross-model tests pass; FK agreement with atlas_core |
| F5 | CAD spec generated, FreeCAD-verified | Verified | mechanical/cad/atlas01_cad_spec.json; mechanical/cad/atlas01_assembly.FCStd; mechanical/cad/atlas01_assembly.step; mechanical/cad/verify_assembly.py | 26 solids; placement error 4.9e-17; volume error 6.9e-18 m3; bbox z 0.000-1.700 m; FreeCAD 26.3.0 |
| F6 | BOM needed | Needed | mechanical/bom/ | Directory contains only .gitkeep; BOM file needed |
| F7 | Drawings needed | Needed | mechanical/drawings/INDEX.md | All six planned sheets listed as TARGET; drawing sheets await authorship |
| F8 | CAD not manufacturing-ready | Verified limitation | mechanical/cad/README.md | CAD README describes preliminary primitives without manufacturing information |
| F9 | Mesh assets needed | Needed | robot-description/meshes/ | Directory contains only .gitkeep; DD-06 primitive-only geometry |
| F10 | Observation/action space needed | Needed | tests/, requirements/scenarios/, control/ | gymnasium/gym interface needed; observation vector spec needed; action space spec needed |
| F11 | RL training pipeline needed | Needed | IsaacLab/ (empty); ros2/ (empty); control/ | PRD section 4 lists learned policies, Isaac Lab, ROS 2 nodes as out of scope for v0.1-alpha |
| F12 | Actuation parameters assumed, not supplier data | Verified provisional | requirements/atlas01_config.json lines 78-81 | actuation.status = PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS; actuation.source = ASSUMED_CONTROL_DESIGN_PLACEHOLDER_NOT_SUPPLIER_DATA; simulation control parameters assumed, not measured |
| F13 | Sensor specifications provisional | Verified provisional | simulation/sensors/sensor_models.py lines 118-135 | PROVENANCE.classification = provisional; supplier_data = False; replacement trigger documented |
| F14 | Actuator models provisional | Verified provisional | simulation/actuators/actuator_models.py lines 55-69 | PROVENANCE.classification = provisional; supplier_data = False; replacement trigger documented |
| F15 | Physical validation absent | Verified limitation | simulation/README.md lines 49-51; README.md lines 10-26 | A simulation differs from physical validation; README evidence table lists unproven items |
| F16 | Validation states are estimates | Verified | requirements/atlas01_config.json lines 18-26 | meta.validation_state: dimensions/masses/joint limits/actuator torque/velocity = PROVISIONAL_ESTIMATE*; inertias = DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY; external assets = NONE_PROCEDURAL_PRIMITIVES_ONLY |
| F17 | No external assets (no licensing exposure) | Verified positive | robot-description/meshes/; tests/test_models.py line 77; requirements/RISK_REGISTER.md R-11 | URDF has no mesh tag; test asserts no mesh references; R-11: no external assets exist; geometry is procedural primitives only |
| F18 | Third-party dependencies present | Verified | requirements.txt | mujoco, numpy, opencv-python-headless, pytest; MuJoCo is a third-party physics engine requiring license review for external redistribution |
| F19 | FreeCAD used for CAD verification | Verified | mechanical/cad/README.md line 11 | FreeCAD 26.3.0 used; tool dependency for CAD hand-off path |
| F20 | Installable package needed | Needed | Repository root | pyproject.toml needed; setup.py needed; pyproject configuration needed |
| F21 | CI needed | Verified risk | requirements/RISK_REGISTER.md R-13 | Single maintainer; CI needed |
| F22 | Coordinate frames/units documented | Verified | requirements/atlas01_config.json lines 9-17, 39-47; requirements/DESIGN_DECISIONS.md DD-02; requirements/PRODUCT_REQUIREMENTS.md section 2 | Units m/kg/rad/s/N/N*m/rad/s; right-handed +X forward +Y robot-left +Z up; origin on ground plane between feet |
| F23 | Scenario library present | Verified | requirements/scenarios/ | 6 scenario JSONs plus schema.json; scenario validator scripts/validate_scenarios.py passes 6/6 |
| F24 | Test suite present and passing | Verified | tests/ (18 files); README.md line 34 | python -m pytest -q passes; full suite 190 passed (baseline report); 197 passed (agent 3 report) depending on branch state |
| F25 | Self-collision disabled (R-08 open) | Verified limitation | simulation/mujoco/atlas01.xml; requirements/DESIGN_DECISIONS.md DD-14; requirements/RISK_REGISTER.md R-08 | Robot collision geoms contype="2" conaffinity="1"; floor only; 46 robot-robot contacts with penetration up to ~0.07 m at zero pose |
| F26 | Grasp site / end-effector frame needed | Verified limitation | docs/K1/agent3_model_integration_report.md section 7 item 1 | grasp_site needed; hand grasp frame needed |
| F27 | Root translation/orientation actuators needed | Verified limitation | docs/K1/agent3_model_integration_report.md section 7 items 2-3 | Root is a free joint only; damping_root_free_joint = 0.0 |
## 5. Blockers

The following are P0 blockers for external transfer of K1 as a reusable digital humanoid package. None are resolved by this audit (read-only).
- B1 - Manufacturing handoff needs a BOM and drawing sheets before an external manufacturer can quote or build.
- B2 - AI training interface needs an observation/action space before external AI-training teams can connect policies.
- B3 - Supplier-verified sensor and actuator specifications need hardware selection.
- B4 - Physical validation needs a test campaign. All evidence is simulation-internal.
These blockers are independent. None can be deferred behind another. None are resolved by the existing simulation evidence.
## 6. Priority classification (P0-P3) table

| Priority | ID | Category | Gap | Exact path(s) | Customer impact | Next concrete action |
|----------|----|----------|-----|---------------|-----------------|---------------------|
| P0 | G1 | CAD & manufacturing handoff | BOM needed | mechanical/bom/ | External manufacturer cannot source or quote parts; no part numbers or specifications exist | Author a preliminary BOM (BOM-001 to BOM-026) linking each link to a specification class; avoid fabricating measurements |
| P0 | G2 | CAD & manufacturing handoff | Drawings needed | mechanical/drawings/INDEX.md | No drawing sheets exist; all six planned sheets are TARGET only | Author the first drawing sheet (GA or joint register) from mechanical/cad/atlas01_cad_spec.json and docs/mechanical/joint_interface_spec.md |
| P0 | G3 | CAD & manufacturing handoff | CAD not manufacturing-ready | mechanical/cad/README.md | No tolerances, fasteners, bearings, mounting patterns, or fillets; zero-pose primitives only | Define tolerance and mating-feature scope; add fillets/mounting features only after an approved design change |
| P0 | G4 | AI training interfaces | Observation/action space needed | tests/, requirements/scenarios/, control/ | AI-training teams cannot connect policies to the simulator; no observation vector or action space contract | Define observation and action spaces (gymnasium-style) tied to config-declared sensors and 25 torque motors |
| P0 | G5 | AI training interfaces | RL training pipeline needed | IsaacLab/ (empty); ros2/ (empty); control/ | No training entrypoint, policy loader, or trainer for external teams | Decide training stack (Isaac Lab / RL library) and add a minimal reset()/step() environment wrapper |
| P0 | G6 | Sensor/actuator specs | Supplier-verified actuator data needed | requirements/atlas01_config.json lines 78-81 | Torque/gains are assumed placeholders; control results do not transfer to hardware | Replace actuation block with supplier-measured parameters once hardware is selected (replacement trigger already documented) |
| P0 | G7 | Sensor/actuator specs | Supplier-verified sensor data needed | simulation/sensors/sensor_models.py | No noise density, bias, or update-rate specs from suppliers | Replace sensor imperfection parameters with supplier-measured values once hardware is selected |
| P0 | G8 | Physics/simulation | Physical validation needed | simulation/README.md; simulation/results/mission_002_standing.* | All claims are simulation-internal; external customers cannot rely on standing/balance claims | Commission physical validation test campaign; avoid relabeling existing simulation evidence as physical |
| P1 | G9 | Physics/simulation | Reproducibility bounded to nominal sim | simulation/environments/environment_models.py; simulation/results/ | Environment variations (friction, slope, terrain, payload) are provisional and in-memory only; no hardware-in-the-loop reproducibility | Document the exact reproducibility protocol (config sha256, MuJoCo version, Python/numpy versions) already captured in evidence environment blocks |
| P1 | G10 | Third-party licensing | MuJoCo license unreviewed for redistribution | requirements.txt (mujoco) | MuJoCo is a third-party dependency; external distribution of a package depending on it requires license review | Review MuJoCo license terms for redistribution in an external robotics package; record the verdict |
| P1 | G11 | Third-party licensing | FreeCAD dependency for CAD path | mechanical/cad/README.md (FreeCAD 26.3.0) | CAD hand-off path requires FreeCAD; external teams need the same tool version | Record FreeCAD 26.3.0 as a documented tool dependency for CAD verification |
| P1 | G12 | Packaging & onboarding | Installable package needed | Repository root (no pyproject.toml/setup.py) | External teams cannot pip-install or vendor the package | Add packaging metadata and install instructions for external consumers |
| P1 | G13 | Packaging & onboarding | Onboarding guide needed | docs/, K1/research/, per-folder READMEs | Information scattered; no single entry point for external manufacturers or AI-training teams | Author an onboarding guide aggregating coordinate frames, units, interface contracts, and quick start |
| P1 | G14 | Packaging & onboarding | CI needed | requirements/RISK_REGISTER.md R-13 | Regressions can slip silently for external consumers | Set up CI to run validate_config.py, generate_models.py --check, and the pytest suite |
| P2 | G15 | Documentation | Documentation scattered, no index | docs/, K1/research/, requirements/, READMEs | External consumers cannot navigate the documentation efficiently | Add a documentation index/map at docs/ root |
| P2 | G16 | Documentation | Coverage report rows needed | K1/research/coverage_report.md rows 2, 4, 5, 7 | No peer-reviewed, dataset, battery/material, or Indian-standards research recorded | Populate coverage report rows against authoritative sources; avoid guessed standard IDs, dates, or URLs |
| P2 | G17 | CAD & manufacturing handoff | Mesh assets needed | robot-description/meshes/ | No visualization/tooling meshes for external consumers | Decide mesh strategy (procedural-only vs. authored meshes) and document it |
| P3 | G18 | AI training interfaces | Scenario-to-training adapter needed | requirements/scenarios/ | Scenarios exist but are not wired to any training interface | Add scenario runner that emits observations/actions through the new training interface |
| P3 | G19 | CAD & manufacturing handoff | xacro layer absent by design | robot-description/xacro/README.md | External ROS 2 pipelines may expect xacro | If required, generate xacro from config with sha256 banner and drift check (do not hand-maintain) |
| P3 | G20 | Physics/simulation | Self-collision disabled (R-08 open) | simulation/mujoco/atlas01.xml; requirements/DESIGN_DECISIONS.md DD-14 | Simulation permits poses a real robot cannot reach; contact-rich control invalid in sim | Address zero-pose overlaps and enable self-collision before contact-rich control work |
Priority definitions: P0 blocks external transfer / customer engagement; P1 is required before first external customer can use the package; P2 is required for sustained external use; P3 is enhancement for maturity.
## 7. Recommended implementation sequence

This sequence orders the gaps above into workable increments. It is a plan recommendation only; no implementation is performed by this audit.
1. Close B1/B2 (manufacturing handoff, P0): Author a preliminary BOM in mechanical/bom/ and the first manufacturing drawing sheet in mechanical/drawings/, sourced from mechanical/cad/atlas01_cad_spec.json and existing docs/mechanical/ specifications. Avoid fabricating tolerances, measurements, or part numbers; mark everything provisional until supplier data exists.
2. Close G4/G5 (AI training interface, P0): Define observation and action spaces tied to the config-declared sensors (IMU, 2 cameras, 2 foot contacts) and 25 torque motors, then add a minimal simulation environment wrapper with reset()/step(). Decide the training stack (Isaac Lab or RL library) first; IsaacLab/ and ros2/ are existing empty directories ready for this.
3. Close G6/G7 (sensor/actuator specs, P0): Execute the documented replacement triggers in simulation/actuators/actuator_models.py and simulation/sensors/sensor_models.py: replace assumed parameters with supplier-measured values once hardware is selected. Avoid promoting PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS to verified.
4. Close G8 (physical validation boundary, P0): Commission a physical validation test campaign. Existing Mission 002 evidence must remain labeled simulation-only; avoid relabeling.
5. Close G9-G14 (reproducibility, licensing, packaging, onboarding, CI, P1): Record the MuJoCo license verdict; document FreeCAD 26.3.0 as the CAD verification tool; add package metadata and install instructions; write the external onboarding guide aggregating frames/units/interfaces; enable CI for the validator, drift check, and test suite.
6. Close G15-G16 (documentation, P2): Add a docs/ index; populate empty K1/research/coverage_report.md rows against authoritative sources only; avoid guessed standard IDs, dates, or URLs.
7. Close G17-G20 (maturity, P2/P3): Decide the mesh strategy; address self-collision (R-08) before contact-rich control; add the scenario-to-training adapter; generate xacro only if an external ROS 2 pipeline requires it.
## Audit boundary statement

This report is read-only. The only file created is docs/K1/product_readiness_audit.md. Existing repo files stay unchanged. A2's M8 (simulation/environments/residential.py) and A3's M9 (robot-integration files) were not touched. No provisional specification is described as manufacturing-ready. No compatibility is claimed without file-level evidence cited above. No standard ID, measurement, tolerance, BOM entry, or actuator spec was invented; every numeric value cited is present in the repository. All claims about what exists reference exact repo paths listed in sections 2 and 4.
