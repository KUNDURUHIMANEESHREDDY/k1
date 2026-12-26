# ATLAS-01 Risk Register

Severity: C critical, H high, M medium, L low. Likelihood: H/M/L. Reviewed at each workstream gate.

| ID | Risk | Sev | Lik | Consequence | Mitigation / current state |
| --- | --- | --- | --- | --- | --- |
| R-01 | Inertia and mass estimates are wrong (uniform density over primitives) | H | H | Simulation dynamics mislead the controller design | Labelled estimate in config and docs. Real masses must come from a mass budget backed by component data before control tuning. |
| R-02 | Torque sizing comes from one static case | H | H | Joints too weak for walking or too heavy for the mass budget | Margin reported per joint by the validator. Dynamic load case is Day 2 work. No actuator is selected. |
| R-03 | Bipedal balance is hard; no controller exists | C | H | The robot cannot stand; everything downstream of standing is blocked | Out of scope for Mission 001 by design. Standing controller is the first Day 2 task and will be tested against the measured pelvis height target (0.90 m). |
| R-04 | FreeCAD macro execution (CLOSED) | M | L | The CAD hand-off was a claim without evidence | Closed: FreeCAD 26.3.0 installed; macro built FCStd (26 solids) and STEP; `verify_assembly.py` confirmed placements, volumes and bbox z 0.000 to 1.700 m. Re-run `run_foundational_checks.py` after any config change. |
| R-05 | 25-DoF allocation may be wrong for the product | H | M | Rework of links, masses, URDF and CAD if decided late | Alternatives A1-A4 documented with cost. Allocation is config data, so a change is a config edit plus regeneration. Needs the reviewer's decision before mechanical detail work. |
| R-06 | Arms lose a wrist DoF; manipulation dexterity is limited | M | M | Grasp orientation constrained to two DoF | Documented in DD-04 and PRD A1. Adding `wrist_pitch` per arm is a config change and takes the robot to 27 DoF. |
| R-07 | Foot is a single rigid box, no toe or compliance | M | M | Foot placement and push-off will be crude; contact forces unrealistic | Out of scope for Day 1. Foot geometry is config data and can be replaced without touching the generator. |
| R-08 | Self-collision between neighbouring links is not modelled | M | H | Simulation may allow poses a real robot cannot reach | Collision geometry exists per link but adjacent-link exclusion has not been configured. Address before any contact-rich control work. |
| R-09 | Cumulative model drift between config and generated files | H | L | Three descriptions of different robots | Sha256 stamp in every generated file plus a drift test that regenerates and compares bytes. |
| R-10 | MuJoCo version differences change parsing or defaults | M | L | Model loads differently after an upgrade | MuJoCo version recorded in the evidence JSON. URDF and MJCF both compile and are cross-checked, so a parser regression is visible. |
| R-11 | Third-party asset licensing | H | L | Legal exposure before any investment conversation | No external assets exist. Geometry is procedural primitives only, enforced by a test that rejects mesh references. |
| R-12 | Overclaiming in a pitch or review | H | M | Credibility loss | Non-claims list in the PRD and README. Evidence files record what was actually run. Validation states are enumerated in the config and checked by a test. |
| R-13 | Single maintainer, no CI | M | M | Regressions slip silently | Test suite and checks are one command each. CI is not set up and is a follow-up. |
| R-14 | Mass budget is 47.3 of 55 kg, leaving 7.7 kg | M | L | Headroom consumed by enclosures, cabling, battery, grippers | Headroom tracked by the validator against the budget on every run. |