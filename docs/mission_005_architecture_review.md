# ATLAS-01 Architecture Review — Recommendations A1–A5

The repository is C:/Users/himan/Downloads/robs-mission-005. The branch is
mission-005 (HEAD dbd58d7, one commit ahead of main at bafacb9). The task is
Mission 005 Task 3 — investigation and documentation only. These are proposed
recommendations; none are approved. No canonical config, source, generated
model, controller, or evidence file was modified by this review.

## 1. Scope and constraints

This review evaluates the five open architecture decisions A1–A5 listed in
`requirements/PRODUCT_REQUIREMENTS.md` section 8 and recommends a defensible
direction for ATLAS-01. It builds on `docs/mission_005_audit.md` (Mission 005
Task 2), which records the repository state at base commit `dbd58d7`.

The following ground rules apply and all are honored:

- Documentation only. No edit to `requirements/atlas01_config.json`, the
  generated URDF/MJCF/CAD spec, `control/standing.py`, any test, or any
  evidence file. Every number below is read from the config, the audit, or the
  risk register; nothing here is a supplier specification or a measured value.
- Provisional values stay provisional. Actuator specs, masses, inertias,
  dimensions, and joint limits are labelled estimates in the config
  (`meta.validation_state`). No physical validation or manufacturing readiness
  is claimed for any recommendation.
- Strategic filter. A capability is recommended only if it materially improves
  the tasks ATLAS-01 is intended to perform enough to justify its added
  complexity. A 27-DoF design is not automatically better than 25 DoF.
- R-08 stays open. Robot self-collision remains disabled (floor-only collision
  policy, DD-14); no collision finding is disabled, ignored, or resolved by
  this review.
- Baseline targets respected. The 25-DoF allocation target and the 55 kg mass
  budget (47.30 kg allocated, 7.70 kg headroom) are reconciled for every
  recommendation.

## 2. Baseline architecture (25 DoF)

This section draws on `requirements/atlas01_config.json`,
`requirements/DESIGN_DECISIONS.md` (DD-01 through DD-14), and
`docs/mission_005_audit.md`.

| Group | Per side | Joints | DoF |
|---|---|---|---|
| Legs | 6 | hip_yaw, hip_roll, hip_pitch, knee_pitch, ankle_pitch, ankle_roll | 12 |
| Arms | 5 | shoulder_pitch, shoulder_roll, shoulder_yaw, elbow_pitch, wrist_roll | 10 |
| Waist | 1 | waist_yaw | 1 |
| Neck | 2 | neck_yaw, neck_pitch | 2 |
| Total | | | 25 |

Plus one unactuated floating root joint (world -> pelvis; the URDF emits a
virtual world link attached to pelvis with a floating joint, imported by
MuJoCo as a free joint, DD-08), giving 26 joints in URDF/MJCF.

Key baseline figures (provisional estimates unless noted).

- Mass totals 47.30 kg allocated vs 55.0 kg budget; headroom 7.70 kg. Split:
  legs 21.8 kg (46%), arms 10.0 kg (21%), torso 7.5 kg (16%), pelvis 5.5 kg
  (12%), head 2.0 kg (4%), neck 0.5 kg (1%).
- Height is 1.7000 m (target 1.7 m ± 0.005 m); whole-body COM is 0.8643 m
  (50.8% of height, band 0.45–0.6).
- Hands are rigid boxes 0.10 x 0.08 x 0.10 m, 0.9 kg each, no finger DoF,
  driven by wrist_roll only (limits ±1.57 rad, 8 N*m, 12 rad/s).
- Feet are rigid boxes 0.24 x 0.09 x 0.06 m, 1.2 kg each; ankle_pitch plus
  ankle_roll, which DD-04 defines as the minimum for the ankle strategy of
  balance; foot contact sites at [0.02, 0, -0.06]; floor friction [1.0, 0.5,
  0.1]; no centre of pressure measurement (R-07).
- Robot geoms collide with the floor only; self-collision is disabled
  (DD-14, R-08 open; 46 robot-robot contacts at zero pose, penetration up to
  ~0.07 m).
- Actuation uses assumed control-design placeholders
  (PROVISIONAL_ASSUMED_ACTUATOR_PARAMETERS), gear ratio 1.0, no supplier data,
  no hardware selected (DD-13).
- Scope excludes walking, balance recovery, manipulation, and safety claims
  for v0.1-alpha (PRD section 4); locomotion 0.5 m/s is a future target, not
  demonstrated (PRD section 2).

One link per actuated DoF (DD-03); each link carries its actuator-module mass
(DD-03 convention: 0.5–4.0 kg per actuated link). Primitive-only geometry
(DD-06); mirrored left/right axis convention enforced for all 11 pairs
(DD-05).

## 3. Strategic filter applied to every decision

Before the per-decision analysis, each candidate is screened against:

1. Task fit. ATLAS-01's demonstrated scope is simulated nominal standing
   (Mission 002) with fixed-foot disturbance recovery planned (Mission 003).
   Manipulation and locomotion are future or not in scope. A DoF that serves
   only an undefined task is not justified.
2. Cost. Every added DoF is +1 actuator, +1 link (DD-03), added mass
   (DD-03 convention 0.5–4.0 kg per actuated link), added control gains
   (DD-13 coverage exactly once per joint), and potential new self-collision
   geometry (R-08).
3. Mass budget. 7.70 kg headroom must also cover enclosures, cabling, battery
   (R-14 tracks headroom).
4. Irreversibility. DoF added to the allocation are a config edit plus
   regeneration (cheap to decide, expensive to unwind mechanically once
   detailed design starts — R-05).

The recommendation pattern used below is adopt now / adopt conditionally /
defer / do not add, each with a confidence level and the evidence that would
change it.

## 4. Decision A1 — Wrist pitch

### Current architecture

One wrist DoF per arm: wrist_roll, axis along the forearm, limits ±1.57 rad,
torque 8 N*m, velocity 12 rad/s. The hand is a rigid box (0.10 x 0.08 x 0.10 m,
0.9 kg) bolted to the forearm via the roll joint. Hand orientation therefore
has two free DoF, not three: roll about the forearm plus whatever the
shoulder–elbow chain can contribute. There is no wrist flexion.

### Functional limitations

- No wrist flexion — the hand cannot nod up or down relative to the forearm.
- No arbitrary 6-DoF hand pose — a 5-DoF arm cannot place a tool at an
  arbitrary position and orientation within the workspace (DD-04).
- Tool orientation is constrained — pouring, screwdriver alignment, writing, or
  placing an object with a required grasp plane must be compensated by
  shoulder and elbow, at reduced dexterity and potentially awkward postures.
- A parallel gripper (A4 workstream) needs wrist roll to orient its jaw; with
  roll only, the grasp plane is fixed relative to the forearm.

### Candidate alternatives

| Option | Description | DoF |
|---|---|---|
| A1-a | Status quo — wrist_roll only per arm | 25 |
| A1-b | Add wrist_pitch per arm (flexion about a transverse wrist axis) | 27 |
| A1-c | Add wrist_pitch plus wrist_yaw per arm | 29 |
| A1-d | Keep wrist_roll; solve orientation with a dedicated gripper mechanism (A4) | 25 plus gripper budget |

### Advantages and disadvantages

**A1-b (add wrist_pitch per arm)**

Advantages of this option

- Full 6-DoF tool pose per arm (3 shoulder + elbow + 2 wrist) — matches
  DD-04's stated rationale for the omission (full tool pose).
- Smallest high-value DoF addition: PRD section 8 states the cost as 2 more
  actuators, roughly 0.6 kg, and two more links (stated estimate, not measured).
- Fits the mass budget: roughly 0.6 kg stated vs 7.7 kg headroom -> about
  47.9 kg allocated, about 7.1 kg headroom remaining.
- Makes a future gripper usable: the gripper jaw orientation (roll) plus grasp
  plane (pitch) covers power and precision grasp orientations.
- One link per new DoF (DD-03) keeps the kinematic graph honest; no massless
  intermediates.

Drawbacks of this option

- Two more actuators and two more links; packaging a joint, actuator, and
  cable routing inside the 0.22 m forearm is a mechanical design problem with
  no design yet.
- New link primitives between forearm and hand create new overlap modes at the
  zero pose (hands and forearms already overlap thighs and pelvis — DD-14);
  R-08 self-collision must be re-checked, and floor-only collision masks any
  new robot-robot penetration.
- Actuator sizing for the new joint is an assumption: it would follow the
  wrist payload row of torque_justification (payload lever 0.10 m, 3 kg
  payload, 5 N*m floor) plus assumed gains per DD-13 — not supplier data.
- The 6-DoF arm chain exactly matches a 6-DoF pose task (finite IK solutions,
  no redundancy) — good for reach, not fault-tolerant near singularities.

**A1-a (status quo)**

This option costs nothing and risks nothing; validation stays unchanged
(16/16 checks, dof_target = 25). The downside is that the manipulation
dexterity ceiling remains and R-06 (arm wrist DoF) stays open.

**A1-c** rejected: diminishing returns, two more actuators for marginal yaw
capability the shoulder can already provide.

### Effects on DoF, mass, actuator count, control, collision geometry

- Adds two DoF (one per arm, mirror rule applied symmetrically), reaching 27
  total; one side only would violate mirror symmetry and the validator.
- Two more actuators (one per arm), wrist torque/velocity class; exact values
  are assumptions, not invented here.
- Mass rises by roughly 0.6 kg stated (PRD), giving about 47.9 kg allocated
  and about 7.1 kg headroom — within budget.
- The two new joints enter the zero-pose target and require actuation coverage
  exactly once (DD-13 validator); the standing controller clamps to the new
  limits automatically.
- Collision geometry gains two link primitives; re-check zero-pose overlaps;
  R-08 unchanged (floor-only).

### Simulation implications

- Regenerate URDF/MJCF/CAD spec from config (DD-01); sha256 drift detection
  (DD-01, tests/test_models.py) applies.
- dof_target in the config is 25; adopting A1-b requires a config edit to 27
  and the dof validation check must re-pass. That is a deliberate design-target
  change, not a side effect.
- Standing evidence (Mission 002) is unaffected at the zero pose unless the new
  joints are driven; no new controller code exists for wrist-pitch tasks.

### Manufacturing and integration implications

- Forearm packaging: joint, actuator, bearings, cable routing through a new
  axis in a 0.22 m forearm cylinder; no mating features, tolerances, or
  fasteners exist anywhere in the model (manufacturing-not-ready per PRD).
- Downstream hand design (A4): wrist pitch sets the grasp plane; gripper design
  must assume this axis exists or be redesigned if A1 is later dropped.

### Dependencies on other decisions

- Fingers/gripper dependency (A4) — wrist pitch and gripper jaw orientation
  combine to give full grasp-plane control; adding fingers without wrist pitch
  wastes the gripper's orientation capability.
- Waist dependency (A2) — waist lean also moves the hand; wrist pitch and
  waist pitch are partial substitutes for hand placement — adding both
  compounds cost for the same reach benefit.
- Self-collision dependency (R-08) — new forearm/hand links must pass the
  overlap check before robot-robot collision could ever be enabled.
- Regeneration dependency (DD-01/DD-09) — config edit -> regenerate ->
  validator -> CAD spec -> FreeCAD macro re-run (run_foundational_checks.py).

### Evidence versus assumptions

Requirements state the PRD section 8 cost (roughly 0.6 kg, 2 actuators, 2
links), the DD-04 full-tool-pose rationale, the mirror rule, and the
one-link-per-DoF convention.

Assumed values cover wrist_pitch torque, speed, mass, inertia, packaging, and
actuation gains; there is no measured hardware and no physical validation.

### Recommended option and confidence

A1-b, adopted conditionally. Add wrist_pitch per arm -> 27 DoF as the single
pre-designated first DoF increment, but only when a manipulation workstream is
approved. For the current release (v0.1-alpha, standing only), retain A1-a
(25 DoF).

The confidence level is medium-high. It is the cheapest DoF addition with the
clearest task fit (tool and grasp orientation), and it fits the mass headroom.
The conditionality exists because manipulation is a non-goal for this release
and the forearm packaging is unverified.

### Evidence that would change the recommendation

- A defined manipulation task (object, mass, grasp orientation, placement
  tolerance) showing wrist_roll plus shoulder and elbow suffices -> drop A1-b
  permanently.
- Measured actuator or volume data showing the forearm cannot package a
  wrist-pitch joint -> reduce scope or abandon A1; symmetric pairs mean both
  arms or neither (DD-05).
- An approved gripper design whose jaw orientation does not need wrist pitch.

## 5. Decision A2 — Waist pitch/roll

### Current architecture

One waist DoF: waist_yaw between pelvis and torso_link (origin [0, 0, 0.05],
limits ±0.79 rad, torque 60 N*m, kp 240). DD-04 rationale: torso
counter-rotation cancels the yaw reaction of each swing leg, which a walking
biped needs; pitch and roll were left out to keep the COM controller simple.
Torso mass 7.5 kg sits above the waist joint.

### Functional limitations

- No torso lean or crouch at the waist: forward lean for reaching must come
  from ankle pitch and hip pitch; crouching must come from knee and hip
  flexion only.
- The torso cannot pitch forward to lift or roll to sidestep within the torso
  itself; balance strategies are limited to the ankles and stepping (stepping
  is out of scope per R-18).
- Looking down or sideways at the feet is done by the neck (yaw ±1.22 rad,
  pitch -0.79 to 0.70 rad) rather than torso motion.

### Candidate alternatives

| Option | Description | DoF |
|---|---|---|
| A2-a | Status quo — waist_yaw only | 25 |
| A2-b | Add waist_pitch only | 26 |
| A2-c | Add waist_pitch plus waist_roll | 27 |
| A2-d | Split the torso into more links with distributed waist joints | 28+ |

### Advantages and disadvantages

**A2-c (waist_pitch plus waist_roll)**

Advantages of this option

- Crouch capability (DD-04 states this explicitly).
- Torso lean extends reach and shifts the whole-body COM without moving the
  feet — potentially useful for balance recovery (hip strategy) and for
  lifting postures.
- More human-like motion for the full-humanoid intent.

Drawbacks of this option

- Heavy joint high in the kinematic chain: the waist actuator carries torso +
  head + arms + payload (about 20 kg plus payload) — a torque-sizing gap
  because torque_justification (DD-10) covers single-leg support and arm
  payload levers, not waist pitch under load. Sizing would be a fresh
  assumption, not a specification.
- Mass high up worsens inverted-pendulum balance dynamics; the whole-body COM
  band check (0.45–0.6, current 50.8%) could be violated in crouched poses.
- COM control gets harder: DD-04 explicitly left pitch and roll out to keep
  the COM controller simple; the Mission 003 fixed-foot balance controller
  would need waist motion in its model.
- New links between pelvis and torso add overlap modes with the hip links
  (already overlapping at the zero pose — DD-14); R-08 re-check required.
- More complex torso joint: bearing, cable pass-through, packaging around the
  0.26 m wide pelvis and torso; no mechanical design exists.

**A2-b (pitch only)** is an incomplete subset: roll is needed for sideways lean
and level crouching; adding pitch alone creates an asymmetric capability with
little standalone value.

**A2-d** rejected: deepens the chain, adds mass and assumptions, with no task
justification.

### Effects on DoF, mass, actuator count, control, collision geometry

- Adds two DoF (pitch plus roll as a pair), reaching 27.
- Two more actuators at the waist; torque requirement would exceed anything in
  the current sizing table (carries about 20 kg at a long lever) — new
  assumption, not invented here.
- Mass consists of joint and links at the top of the chain; DD-03 convention
  0.5–4.0 kg per actuated link plus any torso-link mass redistribution is
  unspecified; consumes headroom unfavorably because it is high mass.
- Control complexity increases for the COM controller; balance evidence
  (Mission 003) would need re-running with waist motion.
- Collision geometry gains new pelvis–torso links; re-check overlaps; R-08
  floor-only policy unchanged.

### Simulation implications

- Regenerate descriptions; balance and standing evidence must be re-evaluated
  because the centroidal dynamics change (torso COM moves relative to pelvis).
- Contact strategy changes: crouching shifts centre-of-pressure support
  requirements; foot contact sites would need re-interpretation.

### Manufacturing and integration implications

- Waist joint packaging (bearing, pass-through, seals) is the most mechanically
  complex joint addition under review; no tolerances, fasteners, or mating
  features exist in the model.
- Wiring and routing from pelvis to torso must cross the new yaw, pitch, and
  roll axes.

### Dependencies on other decisions

- Foot and ankle dependency (A5) — lean and crouch change foot loading and
  centre of pressure; foot geometry (toe or pads) and ankle pitch and roll
  determine how that loading reaches the floor. Never size the waist without
  the foot strategy, and vice versa.
- Balance recovery dependency (R-03) — Mission 003 is fixed-foot only; a
  crouch strategy presumes a balance controller that can use waist motion, and
  none exists.
- Self-collision dependency (R-08) — new torso links must not add unresolved
  overlaps.
- Reach dependency (A1) — reach from waist lean competes with reach from
  wrist pitch.

### Evidence versus assumptions

Requirements state the DD-04 rationale (yaw needed for walking; pitch and
roll left out for COM simplicity) and the PRD section 8 cost (heavier complex
torso joint, harder COM control).

Assumed values cover waist pitch and roll torque, speed, mass; COM band in
crouch; balance-controller benefit. No crouch or lean requirement exists in
any requirement document.

### Recommended option and confidence

A2-a retained; defer A2-b and A2-c. Do not add waist pitch or roll now.

The confidence level is high. No requirement calls for crouch or lean; balance
recovery is not yet demonstrated (fixed-foot only; stepping out of scope per
R-18); the COM controller was deliberately kept simple; the mass lands in the
worst place for balance; and the torque-sizing case does not cover it. Revisit
when a crouch or lean requirement exists with a waist-capable balance
controller.

### Evidence that would change the recommendation

- A demonstrated task (for example picking from the floor, or sit-to-stand)
  where hip and ankle motion fail and waist pitch succeeds in simulation.
- A working balance controller showing the COM band maintained with waist
  motion, plus a torque-sized waist actuator within mass headroom.

## 6. Decision A3 — Head roll

### Current architecture

Two neck DoF: neck_yaw (torso_link to neck_link, limits ±1.22 rad, torque
5 N*m) and neck_pitch (neck_link to head, limits -0.79 to 0.70 rad, torque
5 N*m). The head is a 0.12 m-radius sphere, 2.0 kg, with two cameras (look
axis +X, 60 degree vertical FOV, 70 mm stereo baseline) whose origins are
validated to clear the head sphere geometry. The IMU is on torso_link.

### Functional limitations

- No head roll — the camera horizon cannot be rolled to match a tilted object or
  leveled under body roll.
- Gaze range is yaw ±70 degrees and pitch -45 to +40 degrees, which with 60
  degree FOV gives wide angular coverage without roll.

### Candidate alternatives

| Option | Description | DoF |
|---|---|---|
| A3-a | Status quo — neck_yaw plus neck_pitch | 25 |
| A3-b | Add neck_roll | 26 |
| A3-c | Add neck_roll plus software image stabilization | 26 plus software |

### Advantages and disadvantages

**A3-b (add neck_roll)**

Advantages of this option

- Camera roll alignment with tilted targets or the world horizon.
- Smallest DoF cost of any addition (+1).

Drawbacks of this option

- One more actuator in the smallest, highest package: a roll joint and
  actuator must fit in the 0.04 m neck cylinder below a 0.12 m head sphere;
  no packaging study exists.
- Head mass 2.0 kg at the top of the kinematic chain — the worst place for
  added mass with respect to balance and swing dynamics.
- No perception requirement needs roll: cameras are fixed parallel, FOV 60
  degrees, and yaw and pitch already aim them; image stabilization (A3-c) is
  software, not hardware, and is not in scope.
- Control needs another joint in the gaze chain with gains to assume (DD-13);
  R-08 overlap check for head and torso at extreme poses.

### Effects on DoF, mass, actuator count, control, collision geometry

- Adds one DoF, reaching 26.
- One more small neck actuator (torque class of neck_yaw and neck_pitch,
  5 N*m — an assumption, not a specification).
- Mass is a small head mass addition, but at the worst vertical location for
  balance.
- Control needs gaze controller gains for a new joint; no gaze controller
  exists yet (control/standing.py is joint-space PD only).
- Collision geometry gains a new head link roll axis; overlap check required;
  R-08 unchanged.

### Simulation implications

- Regenerate descriptions; head camera roll changes rendered frames if a
  perception workstream ever exists (the ros2/ directory is empty — future
  work).

### Manufacturing and integration implications

- Miniature roll joint in the neck: bearings, cable routing, seals in a
  constrained space; no mechanical design exists.

### Dependencies on other decisions

- Perception dependency — perception and vision workstream is not in scope
  (ros2/ is empty).
- Stabilization dependency — image stabilization is software, not in scope.
- Self-collision dependency (R-08) — re-check head/torso overlaps.

### Evidence versus assumptions

Requirements state PRD section 8 — a third neck DoF matters only for
stabilised vision, which is not in scope.

Assumed values cover neck_roll torque, speed, mass; any perception benefit.
No camera-roll requirement exists.

### Recommended option and confidence

A3-a retained; do not add neck roll.

The confidence level is high. The only claimed benefit (stabilised vision) is
out of scope; the camera FOV and yaw and pitch coverage already provide the
sensing orientations needed; the cost lands in the worst mass location for the
least packaging space. Revisit only if a stabilized-vision or camera-roll
requirement is added to scope.

### Evidence that would change the recommendation

- A perception requirement (for example horizon leveling under body roll, or
  tracking a tilted target outside yaw and pitch plus FOV coverage) that
  software cannot satisfy.

## 7. Decision A4 — Fingers

### Current architecture

Hands are single rigid bodies: boxes 0.10 x 0.08 x 0.10 m, 0.9 kg each, no
finger DoF, no tactile sensing, driven by wrist_roll only. PRD section 8:
"Gripper design, if required, is a separate workstream with its own actuator
budget." The 3 kg payload per hand is a static torque-sizing target for the
arm (shoulder_pitch lever 0.60 m), not a grasp requirement.

### Functional limitations

- No grasp at all — the hand cannot close around an object; manipulation is
  limited to fixed-hand push or carry.
- No grasp success criteria, no object model, no tactile sensing, and no
  robot-object contact modeling exists anywhere in the repository.

### Candidate alternatives

| Option | Description | DoF impact |
|---|---|---|
| A4-a | Status quo — rigid hand placeholder | 25 |
| A4-b | Parallel two-jaw gripper, one actuator per hand | +2 -> 27 |
| A4-c | Underactuated multi-finger hand (tendon driven, passive joints) | +2 actuated plus passive joints (DoF accounting unclear under DD-03) |
| A4-d | Fully actuated anthropomorphic hand (4-5 fingers x 2-4 DoF x 2 hands) | +16 to +40 -> 41-65 |

### Advantages and disadvantages

**A4-b (parallel gripper)**

Advantages of this option

- Simple grasp; jaw orientation via wrist_roll (A1-b makes this useful).
- Low actuator cost; separate actuator budget per PRD.

Drawbacks of this option

- Still no grasp task defined; grasp success criteria undefined.
- Robot-object contact is beyond the floor-only collision policy (DD-14);
  contact modes, grasp stability, and slip detection would all be new.

**A4-c** disadvantages: underactuated dynamics, tendon friction,
contact-rich simulation, and ambiguous DoF counting (DD-03 assumes one link
per actuated DoF — passive finger joints break that convention).

**A4-d** rejected explicitly: violates the not-simply-maximizing-DoF strategy;
would consume the mass budget many times over at the distal end of the arms
(shoulder_pitch is already the tightest arm margin at 1.13x).

### Effects on DoF, mass, actuator count, control, collision geometry

- DoF impact is zero for A4-a, plus two for A4-b (-> 27), and plus sixteen or
  more for A4-d (clearly out of proportion).
- Actuation uses a separate gripper budget (PRD); arm actuator margins would
  need re-validation because distal hand mass changes arm dynamics.
- Hand or distal mass is the worst place for arm dynamics; no finger mass
  data exists — any figure would be invented.
- Gripper control is independent of arm control; a grasp controller, contact
  detection, and success criteria do not exist.
- Robot-object contact is required — beyond DD-14 floor-only policy; R-08
  context (robot self-collision) is a prerequisite, not a substitute.

### Simulation implications

- Grasp simulation needs object models (none exist — DD-06 primitives only),
  contact modes, and contact-force logging; none of this is in scope.
- Foundational checks and standing evidence are unaffected by the rigid hand.

### Manufacturing and integration implications

- Hand mechanisms (bearings, tendons, routing, actuation packaging) are among
  the hardest mechanical design problems in humanoids; the model currently has
  no mating features, tolerances, or fasteners at all.

### Dependencies on other decisions

- Wrist pitch dependency (A1) — gripper jaw orientation (roll) plus grasp
  plane (pitch); fingers without wrist pitch lose orientation capability.
- Manipulation dependency — not in scope for v0.1-alpha (PRD section 4).
- Object and contact modeling dependency — absent; would be a new workstream.

### Evidence versus assumptions

Requirements state PRD section 8 (gripper is a separate workstream with its
own actuator budget) and the absence of finger DoF in the current allocation.

Assumed values cover any finger mass, actuator count, torque, or grasp force;
no grasp requirement exists anywhere in the requirements.

### Recommended option and confidence

A4-a retained; defer all actuated fingers to a separate gripper workstream
with its own actuator budget; do not add finger DoF to the 25-DoF allocation
now.

The confidence level is high. No grasp requirement, no object model, no contact
simulation, no control architecture, and no manufacturing design exist for
fingers. Adding them now would be DoF for DoF's sake. If a parallel gripper is
approved later, budget plus two DoF (both hands) and re-validate arm torque
margins and mass headroom.

### Evidence that would change the recommendation

- A defined grasp task (object, mass, grasp type, success criteria) with an
  approved object and contact modeling workstream -> start with A4-b, simplest
  first.

## 8. Decision A5 — Foot/toe geometry

### Current architecture

One rigid box per foot: 0.24 x 0.09 x 0.06 m, 1.2 kg each; ankle_pitch plus
ankle_roll per leg (DD-04: the minimum for the ankle strategy of balance);
foot contact sites at [0.02, 0, -0.06]; floor friction [1.0, 0.5, 0.1]; no toe
joint, no separate heel compliance, no measured centre of pressure (R-07,
severity M, likelihood M).

### Functional limitations

- The single contact patch per foot rules out heel strike, toe-off, and
  roll-over; push-off is crude.
- Foot placement is the only contact strategy; centre of pressure is not
  measured, so balance evidence cannot report CoP margins.
- Box-vs-plane contact only; no distributed pressure, no compliance.

### Candidate alternatives

| Option | Description | DoF impact |
|---|---|---|
| A5-a | Status quo — rigid box foot | 25 |
| A5-b | Actuated toe joint per foot (metatarsal) | +2 -> 27 |
| A5-c | Passive toe and heel contact pads (multiple geoms per foot, no actuation) | 0 delta DoF |
| A5-d | Rocker-bottom or rounded sole (approximated by boxes) | 0 delta DoF |

### Advantages and disadvantages

**A5-b (actuated toe per foot)**

Advantages of this option

- Toe-off for push-off and toe clearance in swing — relevant to the 0.5 m/s
  locomotion target and a more natural gait.

Drawbacks of this option

- Distal mass on the shank (shank link already 3.2 kg): mass far from the hip
  hurts swing-leg inertia; the model is already bottom-heavy (COM 50.8% of
  height, noted as a mild disadvantage for leg swing inertia).
- Control complexity: contact-mode switching (stance to heel strike to toe-off)
  and contact-loss detection do not exist; R-18 classifies contact loss as
  stepping_required or failure, and a stepping controller is explicitly out of
  scope.
- Toe actuation pays off only if a controller can exploit toe-off — none can
  yet.
- Contact geometry grows (toe pad geoms, friction tuning, contact solvers).

**A5-c and A5-d (passive pads or rocker sole, 0 delta DoF)**

Advantages of these options

- More realistic contact (heel strike, roll-over, distributed pressure);
  centre of pressure becomes measurable from multiple contact geoms; near-zero
  mass cost; no new actuated joints.
- Still primitives only (DD-06) — multiple boxes per foot are allowed.

Drawbacks of these options

- No active toe-off; still requires contact-mode logic to exploit; more
  contact geoms to tune and validate.

### Effects on DoF, mass, actuator count, control, collision geometry

- DoF impact is zero for A5-a, c, d; A5-b adds two -> 27, plus two actuators
  at the distal leg.
- A5-b adds distal shank or foot mass (the worst place for swing inertia);
  A5-c and d add only primitive geom mass (small, unspecified).
- Toe-off exploitation needs contact-mode logic that does not exist; the
  standing controller (Mission 002) is zero-pose PD; balance recovery
  (Mission 003) is fixed-foot only.
- Collision geometry uses foot-to-floor contact geoms; multiple pads mean
  multiple contact points per foot; R-08 (robot self-collision) is not
  directly affected because robot-to-floor collision is already enabled.

### Simulation implications

- Contact-mode logging, slip detection, and centre-of-pressure output would be
  new evidence channels; foundational checks would need contact-force
  validation if pads are added.
- A5-b without a contact-mode controller is simulation with no way to measure
  benefit — DoF added to no effect.

### Manufacturing and integration implications

- Toe pads or rocker sole: replaceable sole geometry, still within primitive
  policy; an actuated toe adds a mechanism (bearing, actuation, sealing) at
  the lowest, dirtiest, most impact-exposed location.

### Dependencies on other decisions

- Ankle mobility dependency — toe geometry is additive to the ankle strategy;
  analyze foot geometry and ankle mobility together; an actuated toe without
  ankle pitch and roll would be meaningless, and ankle pitch and roll without
  toe-off is the status quo.
- Waist dependency (A2) — crouching changes foot loading and
  centre-of-pressure requirements.
- Balance dependencies (R-03 and R-18) — balance recovery and stepping are not
  yet demonstrated; contact loss is classified as failure.
- Locomotion target — 0.5 m/s is future, not demonstrated.

### Evidence versus assumptions

Requirements state R-07 (rigid box, no toe or compliance, M/M), PRD section 8
(no toe joint), and DD-04 (ankle pitch plus roll equals the minimum for the
ankle strategy).

Assumed values cover any toe torque, speed, mass; any locomotion benefit; no
walking has been demonstrated.

### Recommended option and confidence

A5-a retained; defer A5-b. If locomotion enters scope, evaluate A5-c (passive
toe and heel pads) or A5-d (rocker sole) first — 0 delta DoF, low mass — and
only consider an actuated toe (A5-b) once a contact-mode controller exists
that can exploit toe-off.

The confidence level is medium-high. The rigid box plus 2-DoF ankle supports
the documented ankle balance strategy; actuation at the foot is the most
mass-unfavorable place to add DoF and has no controller to use it. The
medium level reflects that the 0.5 m/s locomotion target is real, if future,
and a toe joint is the standard way to support push-off — but not without a
controller first.

### Evidence that would change the recommendation

- Simulation evidence that rigid box plus ankle strategy fails a defined
  locomotion task (speed, gait, terrain); then try pads or rocker (0 delta
  DoF) before actuated toe.
- A contact-mode controller that can detect stance, heel strike, and toe-off,
  plus a measured benefit from toe-off in simulation.

## 9. Interactions between decisions

Decisions are not independent. The relevant pairs:

| Interaction | Consequence |
|---|---|
| A1 plus A4 | Wrist pitch sets the grasp plane; a gripper (A4-b) without wrist pitch has a fixed grasp plane relative to the forearm. Adopt A1 only if or when A4 is approved, or not at all. |
| A2 plus A5 | Waist lean or crouch shifts COM and foot loading; foot geometry (toe or pads) and ankle pitch and roll determine how that loading reaches the floor. Never size the waist without the foot strategy, and vice versa. |
| A3 plus perception | Head roll only pays off with a stabilized-vision perception workstream, which does not exist. |
| A1 plus A2 plus reach | Wrist pitch and waist pitch both extend hand reach; adopting both compounds cost for overlapping benefit. Pre-designate one (A1) as the first increment. |
| All plus R-08 | Every added link (A1, A2, A3) adds new zero-pose overlap modes; robot self-collision stays disabled and untested for any new geometry. |
| All plus mass budget | Headroom is 7.70 kg and must also cover enclosures, cabling, and battery (R-14). DoF additions consume headroom with no other identified use. |

## 10. DoF and mass-budget implications (recommended combination)

| Configuration | DoF | Delta | Allocated mass (kg) | Headroom (kg) | Status |
|---|---|---|---|---|---|
| Baseline (25 DoF) | 25 | — | 47.30 estimated | 7.70 | Current release baseline |
| Baseline plus A1-b (wrist pitch x2) | 27 | +2 | about 47.9 (about +0.6 stated) | about 7.1 | Pre-designated first increment, conditional on manipulation scope |
| Baseline plus A2-c (waist pitch plus roll) | 27 | +2 | unspecified torso-top joint plus links | consumed unfavorably | Deferred |
| Baseline plus A3-b (neck roll) | 26 | +1 | small head mass, high location | small | Do not add |
| Baseline plus A4-b (gripper x2) | 27 | +2 | separate actuator budget per PRD | separate budget | Separate workstream |
| Baseline plus A5-b (actuated toes x2) | 27 | +2 | distal shank or foot mass, unspecified | consumed at worst location | Deferred |
| Everything added except fingers | 32 | +7 | exceeds justified scope | likely exceeds headroom | Not recommended; DoF is not a target |
| Everything added including anthropomorphic fingers | 41–65 | +16 to +40 | implausible within budget | implausible | Explicitly rejected |

The recommended direction retains 25 DoF as the release baseline; pre-designates
A1 (wrist pitch per arm, +2 -> 27) as the single first increment when a
manipulation workstream is approved; defers A2, A3, A4, A5. This keeps the
platform coherent (one justified capability, not maximal DoF), protects the 7.7
kg headroom, and leaves every deferred decision revisable with evidence rather
than assumption.

## 11. Constraints honored (deliberately not changed)

- requirements/atlas01_config.json: untouched (sha256-stamped source of truth).
- Generated robot-description/urdf/atlas01.urdf,
  simulation/mujoco/atlas01.xml, and
  mechanical/cad/atlas01_cad_spec.json: untouched; drift checks still pass.
- control/standing.py and all controller code: untouched.
- All Mission 002 and Mission 003 evidence files: untouched.
- R-08: remains open; robot self-collision remains disabled (floor-only
  collision); no collision finding is disabled or ignored.
- No supplier specifications invented; no physical validation or manufacturing
  readiness claimed anywhere in this document.

## 12. Review gates (to be conducted independently)

1. Independent architecture review (Code Reviewer) — verify recommendations
   reconcile with DD-01 through DD-14, PRD section 8, and R-01 through R-20.
2. Independent robotics and simulation review — verify DoF, mass, and control
   claims, especially the waist COM argument and the foot and ankle
   contact-mode argument.
3. Disagreements and unresolved evidence gaps must be identified explicitly by
   the reviewers; this document lists the evidence gaps per decision
   (Evidence versus assumptions sections).
4. Remaining disagreements must be reported explicitly; no recommendation in
   this document is approved until both gates pass.

## 13. Open evidence gaps (summary)

- Wrist-pitch actuator mass, volume, and forearm packaging (A1).
- Waist pitch and roll torque under torso, head, arms, and payload load; COM
  band in crouch; waist-capable balance controller (A2).
- Any perception requirement needing camera roll (A3).
- Grasp task definition, object and contact modeling, gripper actuator budget
  (A4).
- Locomotion task definition; contact-mode controller; centre-of-pressure
  measurement; toe-off benefit evidence (A5).
- R-08 self-collision re-check for any added link (all link-adding options).
