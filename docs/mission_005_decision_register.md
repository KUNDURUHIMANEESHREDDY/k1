# ATLAS-01 Architecture Decision Register — A1–A5

**Repository:** C:/Users/himan/Downloads/robs-mission-005
**Branch:** mission-005 (HEAD dbd58d7)
**Source of review:** docs/mission_005_architecture_review.md
**Status of every entry below:** proposed — awaiting the independent architecture review
(Code Reviewer) and the independent robotics/simulation review. None of these
entries is approved. This register records no canonical config change, source
change, generated-model change, controller change, or evidence modification.

## 1. Register summary

| ID | Decision | Current design | Recommended design | DoF delta | Mass delta | Approval status |
|---|---|---|---|---|---|---|
| A1 | Wrist pitch | wrist_roll only per arm (5-DoF arms) | Add wrist_pitch per arm, conditional on a manipulation workstream -> 27 DoF | +2 conditional | about +0.6 kg stated (PRD) | Proposed, not approved |
| A2 | Waist pitch/roll | waist_yaw only | Retain; defer pitch and roll | 0 now (+2 if ever adopted) | unspecified, torso-top joint | Proposed, not approved |
| A3 | Head roll | neck_yaw + neck_pitch | Retain; do not add neck roll | 0 | 0 | Proposed, not approved |
| A4 | Fingers | Rigid hand placeholder, no finger DoF | Retain; defer to a separate gripper workstream with its own actuator budget | 0 now | separate budget | Proposed, not approved |
| A5 | Foot/toe geometry | Rigid box foot, ankle_pitch + ankle_roll | Retain; defer actuated toe; passive pads or rocker sole first if locomotion enters scope | 0 now (+2 if actuated toe adopted) | unspecified distal mass | Proposed, not approved |

**Recommended combination:** retain 25 DoF as the release baseline; pre-designate A1
as the single first increment (+2 -> 27) when manipulation scope is approved;
defer A2–A5. Total allocated mass stays 47.30 kg estimated (7.70 kg headroom)
until an increment is approved.

## 2. Entry A1 — Wrist pitch

### Current design

One wrist DoF per arm: wrist_roll, axis along the forearm, limits ±1.57 rad,
torque 8 N*m, velocity 12 rad/s. Hand is a rigid box 0.10 x 0.08 x 0.10 m,
0.9 kg, no wrist flexion. Hand orientation has two free DoF, not three.

### Alternatives considered

- A1-a: status quo, wrist_roll only (25 DoF).
- A1-b: add wrist_pitch per arm (27 DoF, full 6-DoF tool pose per arm).
- A1-c: add wrist_pitch plus wrist_yaw per arm (29 DoF) — rejected, diminishing returns.
- A1-d: keep wrist_roll; solve orientation with a dedicated gripper mechanism (A4).

### Recommended design

A1-b adopted conditionally: add wrist_pitch per arm -> 27 DoF, but only when a
manipulation workstream is approved. For the current release retain A1-a.

### Evidence and rationale

Requirements state the PRD section 8 cost (roughly 0.6 kg, 2 actuators, 2
links) and the DD-04 full-tool-pose rationale. Cheapest high-value DoF addition;
fits the 7.70 kg headroom (about 47.9 kg allocated, about 7.1 kg remaining);
makes a future gripper usable. All wrist_pitch torque, speed, mass, inertia,
and packaging values are assumed, not measured.

### Risks and trade-offs

- New forearm packaging problem; no mechanical design exists yet.
- New zero-pose overlap modes; R-08 self-collision re-check required before
  robot-robot collision could be enabled.
- 6-DoF arm chain exactly matches a 6-DoF pose task: finite IK, no redundancy.
- dof_target in the config would need a config edit from 25 to 27.

### Dependencies

A4 (wrist pitch sets the grasp plane), A2 (waist lean is a partial substitute
for hand placement), R-08 (overlap re-check), DD-01/DD-09 (regeneration and
drift detection).

### Approval status

Proposed. Awaits the independent architecture review and the independent
robotics/simulation review.

## 3. Entry A2 — Waist pitch/roll

### Current design

One waist DoF: waist_yaw between pelvis and torso_link, origin [0, 0, 0.05],
limits ±0.79 rad, torque 60 N*m, kp 240. Torso mass 7.5 kg above the waist.

### Alternatives considered

- A2-a: status quo, waist_yaw only (25 DoF).
- A2-b: add waist_pitch only (26 DoF) — rejected as an incomplete subset.
- A2-c: add waist_pitch plus waist_roll (27 DoF).
- A2-d: split torso into more links with distributed waist joints (28+) — rejected.

### Recommended design

A2-a retained; defer A2-b and A2-c. Do not add waist pitch or roll now.

### Evidence and rationale

DD-04 states the rationale (yaw needed for walking; pitch and roll left out
for COM simplicity) and PRD section 8 states the cost (heavier complex torso
joint, harder COM control). No crouch or lean requirement exists in any
requirement document. Balance recovery is not yet demonstrated (Mission 003 is
fixed-foot only; stepping out of scope per R-18).

### Risks and trade-offs

- Heavy joint high in the chain carrying torso, head, arms, payload; torque
  sizing has no covering static case.
- High mass worsens inverted-pendulum balance dynamics; COM band could be
  violated in crouched poses.
- New torso links add overlap modes with the hips; R-08 re-check required.

### Dependencies

A5 (lean/crouch changes foot loading; size waist and foot together), R-03
(balance controller would need waist motion), R-08 (overlap re-check), A1
(reach competition).

### Approval status

Proposed. Awaits the independent reviews.

## 4. Entry A3 — Head roll

### Current design

Two neck DoF: neck_yaw (limits ±1.22 rad, torque 5 N*m) and neck_pitch
(limits -0.79 to 0.70 rad, torque 5 N*m). Head is a 0.12 m-radius sphere,
2.0 kg, with two fixed parallel cameras (60 degree FOV, 70 mm baseline). IMU
on torso_link.

### Alternatives considered

- A3-a: status quo, neck_yaw + neck_pitch (25 DoF).
- A3-b: add neck_roll (26 DoF).
- A3-c: add neck_roll plus software image stabilization — stabilization is not
  in scope.

### Recommended design

A3-a retained; do not add neck roll.

### Evidence and rationale

PRD section 8 states a third neck DoF matters only for stabilised vision,
which is not in scope. Camera FOV plus yaw and pitch already provide the
sensing orientations needed. Head mass at the top of the chain is the worst
location for added mass; the 0.04 m neck cylinder has no packaging study.

### Risks and trade-offs

- Packaging a roll joint and actuator in the neck is unverified.
- No perception requirement needs roll; stabilization is software, out of scope.

### Dependencies

Perception/vision workstream (not in scope; ros2/ empty), image stabilization
(software, out of scope), R-08 overlap re-check.

### Approval status

Proposed. Awaits the independent reviews.

## 5. Entry A4 — Fingers

### Current design

Hands are single rigid bodies: boxes 0.10 x 0.08 x 0.10 m, 0.9 kg each, no
finger DoF, no tactile sensing, driven by wrist_roll only. PRD section 8
assigns gripper design to a separate workstream with its own actuator budget.
The 3 kg payload per hand is an arm torque-sizing target, not a grasp
requirement.

### Alternatives considered

- A4-a: status quo, rigid hand placeholder (25 DoF).
- A4-b: parallel two-jaw gripper, one actuator per hand (+2 -> 27).
- A4-c: underactuated multi-finger hand (+2 actuated plus passive joints;
  DoF accounting unclear under DD-03).
- A4-d: fully actuated anthropomorphic hand (+16 to +40 -> 41-65) — rejected.

### Recommended design

A4-a retained; defer all actuated fingers to a separate gripper workstream
with its own actuator budget; do not add finger DoF to the 25-DoF allocation
now.

### Evidence and rationale

No grasp requirement, object model, tactile sensing, or robot-object contact
modeling exists. Finger mass, actuator count, torque, and grasp force would
all be invented values. Distal hand mass harms arm dynamics (shoulder_pitch is
already the tightest arm margin at 1.13x).

### Risks and trade-offs

- Contact-rich simulation, grasp modes, slip detection are all new work.
- Robot-object contact exceeds the DD-14 floor-only policy.

### Dependencies

A1 (gripper jaw orientation needs wrist pitch), manipulation workstream (not
in scope), object/contact modeling (absent).

### Approval status

Proposed. Awaits the independent reviews.

## 6. Entry A5 — Foot/toe geometry

### Current design

One rigid box per foot: 0.24 x 0.09 x 0.06 m, 1.2 kg each; ankle_pitch plus
ankle_roll per leg (DD-04 minimum for the ankle strategy); foot contact sites
at [0.02, 0, -0.06]; floor friction [1.0, 0.5, 0.1]; no toe joint, no heel
compliance, no centre of pressure measurement (R-07).

### Alternatives considered

- A5-a: status quo, rigid box foot (25 DoF).
- A5-b: actuated toe joint per foot (+2 -> 27).
- A5-c: passive toe and heel contact pads, multiple geoms, no actuation (0 delta DoF).
- A5-d: rocker-bottom or rounded sole approximated by boxes (0 delta DoF).

### Recommended design

A5-a retained; defer A5-b. If locomotion enters scope, evaluate passive pads
or a rocker sole first (0 delta DoF); consider an actuated toe only once a
contact-mode controller can exploit toe-off.

### Evidence and rationale

R-07 registers the rigid-box limitation as M/M. The 0.5 m/s locomotion target
is future, not demonstrated. Actuation at the foot is the most mass-unfavorable
place to add DoF (distal shank mass hurts swing-leg inertia) and no controller
exists to exploit toe-off.

### Risks and trade-offs

- Actuated toe needs contact-mode switching and contact-loss detection, which
  do not exist; R-18 classifies contact loss as stepping_required/failure.
- Rigid box with ankle_pitch + ankle_roll supports the documented ankle
  balance strategy.

### Dependencies

Ankle mobility (ankle_pitch + ankle_roll present), A2 (crouch changes foot
loading), R-03/R-18 (balance recovery and stepping), locomotion target
(future).

### Approval status

Proposed. Awaits the independent reviews.

## 7. Interactions recorded in this register

- A1 plus A4: wrist pitch sets the grasp plane; adopt A1 only if or when A4
  is approved, or not at all.
- A2 plus A5: waist lean/crouch shifts COM and foot loading; never size the
  waist without the foot strategy.
- Every added link (A1, A2, A3) adds new zero-pose overlap modes; R-08 stays
  disabled and untested for new geometry.
- All additions consume the 7.70 kg headroom, which must also cover
  enclosures, cabling, battery.

## 8. Review gate outcomes (to be completed by reviewers)

1. Independent architecture review (Code Reviewer): pending.
   Reconcile with DD-01 through DD-14, PRD section 8, and R-01 through R-20.
2. Independent robotics/simulation review: pending.
   Verify DoF, mass, and control claims, especially the waist COM argument and
   the foot/ankle contact-mode argument.
3. Disagreements: none recorded yet.
4. Unresolved evidence gaps: wrist-pitch forearm packaging; waist torque under
   torso load; perception need for camera roll; grasp task definition;
   locomotion task definition; contact-mode controller; R-08 re-check for
   added links.

No entry in this register is approved until both review gates pass and any
disagreements are reported and resolved.
