# K1 Phase B — Component selection proposal (per joint group)

## Status and scope

- **Status: PROPOSAL FOR USER APPROVAL.** Producer: this file. Consumer: user approval gate, then Phase B Task B2 detailed MuJoCo overlay build (`.opencode/state/current_plan.md`, Phase B).
- **No supplier or part number is selected by this proposal, and no conformance to any datasheet is claimed.** Part numbers below are datasheet identifiers from fetched manufacturer sources, used as proposal candidates only — the same discipline as `K1/research/manufacturer_datasheets/component_index.md` §Scope.
- **Evidence discipline (inherited verbatim in intent):** every manufacturer value below is taken from a publisher-published source fetched live on 2026-12-30 (manufacturer product page, catalog PDF, or datasheet PDF, retrieved via web fetch/search tools; see Appendix A fetch log). A value without a fetched source is recorded as a **gap**, not a number. Robot numbers come only from `requirements/atlas01_config.json`, extracted programmatically (script over the JSON; grouped by `torque_max_nm`, not hand-copied).
- **This file edits nothing else.** It does not amend `component_index.md`, `requirements/atlas01_config.json`, any MJCF/URDF/CAD, or any code. Candidates needing new index records are listed as follow-ups in §9.
- Evidence format per candidate follows the neighbor record: publisher, document/version identifier, original URL, verbatim parameters, uncertainty, applicability, limitations, evidence tier.

## 0. Verdict rules (proposal rules — user may revise at approval)

Config gives one number per joint (`torque_max_nm`, `velocity_max_rad_s`). No duty cycle / load spectrum exists in config, so this proposal applies the conservative reading, stated here for approval or rejection:

- **R1 (continuous torque):** candidate rated/continuous output torque ≥ `torque_max_nm`.
- **R2 (peak torque):** candidate peak/stall/intermittent output torque ≥ `torque_max_nm` (necessary, not sufficient).
- **R3 (speed):** candidate rated output speed ≥ `velocity_max_rad_s`. For a gearhead-only candidate: required input speed = `velocity_max` (rpm) × ratio must not exceed the manufacturer's stated maximum input speed; exceeding the stated *average* input-speed limit is recorded separately (lubrication-dependent).
- **R4 (mass, proposal heuristic):** candidate mass as % of the child-link mass in config. ≤50% = pass; >50% and ≤100% = **marginal** (actuator alone exceeds half the link's all-in mass budget); >100% = fail. Actuator mass is charged to the child link (the convention used in the coordinator pre-check for `neck_link`); physical placement (parent-side vs child-side mounting) is a B2/CAD decision that can move this charge — flagged wherever it decides a verdict.
- **FIT** = complete candidate (motor + gearhead + drive, as listed by the manufacturer) passes R1∧R2∧R3∧R4. **CONDITIONAL-MASS** = passes R1–R3, fails R4-marginal only. Everything else = **GAP**, with the failing rule named. A gearhead-only or motor-only candidate can never be FIT (system incomplete); it is recorded as gearhead/motor-class capacity evidence.

Sensitivity: under a relaxed R4 (≤100% child-link passes), neck and wrist_roll would become FIT (see §3). The user approval gate should rule on R1/R4 explicitly; every verdict below can be re-derived from the stated numbers.

## 1. Robot requirements (from `requirements/atlas01_config.json`, extracted programmatically)

- 25 joints, 26 links. Link masses sum **47.30 kg**; design mass budget **55.0 kg** (`design_targets.mass_budget_kg`); height 1.70 m. Headroom if link masses were structure-only: 7.7 kg for all actuators+sensors+battery+wiring. Config does not state that link masses are structure-only, so §3 also reports the additive accounting (47.3 kg + components).
- Joint groups by `torque_max_nm` (velocity and child link vary inside two groups — split where they do):

| Group | `torque_max_nm` | `velocity_max_rad_s` (= rpm) | n | Child link(s) + mass (kg) |
| --- | --- | --- | --- | --- |
| neck | 5 | 6.0 (57.3 rpm) | 2 | `neck_link` 0.5 (yaw), `head` 2.0 (pitch) |
| wrist_roll | 8 | 12.0 (114.6 rpm) | 2 | `hand_link` 0.9 |
| shoulder_yaw | 20 | 12.0 | 2 | `upper_arm_link` 1.3 |
| shoulder_roll + elbow_pitch | 30 | 12.0 | 4 | `shoulder_roll_link` 0.8 / `forearm_link` 1.2 |
| shoulder_pitch | 40 | 12.0 | 2 | `shoulder_link` 0.8 |
| ankle_roll | 50 | 10.0 (95.5 rpm) | 2 | `foot_link` 1.2 |
| waist_yaw | 60 | 4.0 (38.2 rpm) | 1 | `torso_link` 7.5 |
| hip_yaw | 60 | 12.0 | 2 | `hip_yaw_link` 0.9 |
| ankle_pitch | 100 | 12.0 | 2 | `ankle_link` 0.7 |
| hip_roll | 120 | 12.0 | 2 | `hip_roll_link` 0.9 |
| hip_pitch + knee_pitch | 150 | 12.0 | 4 | `thigh_link` 4.0 / `shin_link` 3.2 |

- Config-endpoint mechanical power implied by R1×R3 (computed `torque_max × velocity_max`, extremes only — not a load spectrum): neck 30 W, wrist 96 W, shoulder_yaw 240 W, 30 Nm group 360 W, shoulder_pitch 480 W, ankle_roll 500 W, waist_yaw 240 W, hip_yaw 720 W, ankle_pitch 1 200 W, hip_roll 1 440 W, hip/knee pitch 1 800 W per joint. Any candidate whose rated power (torque × speed at rated point) is far below these endpoints cannot meet R1∧R3 simultaneously at the endpoint unless its torque–speed curve permits it; the fetched rated points are checked directly in §3.

## 2. Indexed actuator pair — independently verified, fails everywhere

Neighbor record: `component_index.md` §1.1–2.1. Re-fetched live 2026-12-30; index values confirmed against manufacturer sources (Appendix A).

### 2.1 maxon EC 45 flat, example part 200142 (12 V, with Hall sensors)

| Field | Value |
| --- | --- |
| Publisher | maxon motor (maxon group), Sachseln, Switzerland |
| Document / version | maxon online product page for part 200142; catalog page EN-21-295, EC 45 flat Ø42.9 mm brushless 30 W (March 2021 edition in catalog PDF) |
| Original URL | https://www.maxongroup.com/maxon/view/product/200142 |

Verbatim (online product page, fetched; identical to index §1.1): nominal voltage 12 V; no-load speed 4390 rpm; no-load current 164 mA; nominal speed 3050 rpm; **nominal torque (max. continuous) 57.1 mNm**; nominal current 2.16 A; **stall torque 263 mNm**; stall current 10.4 A; max. efficiency 77%; terminal resistance (phase–phase) 1.16 Ω; terminal inductance 0.403 mH; torque constant 25.4 mNm/A; speed constant 375 rpm/V; speed/torque gradient 17.1 rpm/mNm; mechanical time constant 16.6 ms; rotor inertia 92.5 gcm²; weight 75 g; pole pairs 8; phases 3; max. speed 10 000 rpm.

Uncertainty: no tolerance band stated for torque/speed/current (manufacturer "nominal" values, "subject to change"). Limitations: (a) the EN-21-295 March 2021 catalog PDF table fetched in parallel lists the first 12 V column at 55 mNm nominal / 255 mNm stall / 2940 rpm nominal — a documentation discrepancy against the online page (57.1 / 263 / 3050). Both are manufacturer sources; §2.3 computes with the online/index values and shows the PDF variant changes nothing. (b) The manufacturer fact-finder listing returned in search marks 200142 "NRND"; availability must be verified before any reliance (gap G8). Evidence tier: published.

### 2.2 maxon GP 42 C planetary gearhead, example part 203118 (21:1)

| Field | Value |
| --- | --- |
| Publisher | maxon motor (maxon group) |
| Document / version | GP-42-C.pdf catalog (Version 2025, March edition), Planetary Gearhead GP 42 C Ø42 mm, 3.0–15.0 Nm, Ceramic version; part 203118 |
| Original URL | https://www.maxongroup.com/maxon/view/product/gear/planetary/gp42/203118 (PDF: https://www.maxongroup.com/medias/sys_master/root/9406824972318/GP-42-C.pdf) |

Verbatim (fetched catalog table, part 203118 column; identical to index §2.1): reduction 21:1 (absolute 21/1), 2 stages; max. continuous torque **7.5 Nm**; max. intermittent torque at gear output **11.3 Nm**; max. efficiency **81%**; average backlash (no load) 0.8°; mass inertia 14 gcm²; gearhead length L1 55.5 mm; weight 360 g; max. continuous input speed 8000 rpm; output bearing ball bearing, radial play max. 0.06 mm (12 mm from flange). Uncertainty: no tolerance band stated in fetched excerpt. Evidence tier: published.

### 2.3 Transparent output computation (motor torque × ratio × efficiency, with gearhead caps)

- Continuous output = 57.1 mNm × 21 × 0.81 = **0.97 Nm** (`0.0571 × 21 × 0.81 = 0.971`). Catalog-PDF variant: `0.055 × 21 × 0.81 = 0.94 Nm`. Either way < 5 Nm (smallest requirement, neck).
- Stall-based output = 263 mNm × 21 × 0.81 = **4.47 Nm** (PDF variant 4.34 Nm). Caveats stated, not hidden: applying continuous efficiency to stall is an approximation (catalog stall footnote excludes saturation), and the gearhead itself caps output at 7.5 Nm continuous / 11.3 Nm intermittent regardless of motor — so no GP 42 C 21:1 pairing can exceed 11.3 Nm intermittent at this stage count.
- Output speed: nominal 3050/21 = 145.2 rpm = 15.21 rad/s; no-load 4390/21 = 209.0 rpm = 21.89 rad/s. Speed passes R3 for neck (6 rad/s) and wrist (12 rad/s); torque fails R1/R2 everywhere (0.97 Nm continuous, 4.47 Nm peak-computed < 5 Nm minimum).
- Mass: 75 g + 360 g = **435 g/joint** → ×25 = **10.88 kg** for actuators alone. As % of child link: neck_yaw 87% (marginal-fail R4), wrist 48%, shoulder_roll/shoulder_pitch/ankle_pitch/hip joints 78–134% for the larger candidates in §4 (pair itself: hip_yaw 48%, knee 14%).

**Verdict (indexed pair): GAP ×10 groups — fails R1 and R2 at every joint.** The coordinator pre-check (≈0.97 Nm continuous / ≈4.5 Nm stall, below every requirement) is independently confirmed. The index contains no selectable actuator set for ATLAS-01; §3–§4 are the research expansion.

## 3. Joint-group table (main deliverable)

Best fetched **complete** candidate per group is from §4.1 (CubeMars integrated motor+planetary+driver actuators; manufacturer-stated rated/peak output torque already includes the internal 9:1/8:1 gearing, so no further ratio×efficiency multiplication applies — the multiplication was required only for the discrete maxon pair in §2.3). Gearhead-class capacity (Harmonic, §4.3) is summarized in the last column; it never upgrades a verdict by itself (R0 completeness).

| Group (req. torque / speed) | Indexed pair (§2) | Best fetched complete candidate (rated / peak; rated speed; mass; bus) | R1 | R2 | R3 | R4 (worst child in group) | Verdict (expansion) | Harmonic gearhead-class note (§4.3) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| neck 5 Nm / 6 rad/s | GAP (0.97/4.47 Nm) | CubeMars AK80-9 V3.0 KV100: 9 / 22 Nm; 390 rpm = 40.8 rad/s; 490 g; 48 V | ✓ 9≥5 | ✓ | ✓ | yaw 98% marginal; pitch 24.5% ✓ | **CONDITIONAL-MASS** (GAP under primary R4; neck_pitch joint alone FIT) | CSG-14 ratio 50: rated 7 Nm ≥5; input at 6 rad/s = 2 865 rpm ≤ avg grease limit 3 500 ✓ — gearhead capacity exists, motor pairing + mass unverified |
| wrist_roll 8 Nm / 12 rad/s | GAP | AK80-9 V3.0 KV100 (as above) | ✓ 9≥8 | ✓ | ✓ | 54% marginal (hand 0.9 kg) | **CONDITIONAL-MASS** | CSG-14/50 rated 7 <8 ✗; CSG-14/100 rated 10 ≥8 but input 11 459 rpm > grease max 8 500 ✗ |
| shoulder_yaw 20 Nm / 12 rad/s | GAP | CubeMars AK10-9 V3.0 KV60: 18 / 53 Nm; 235 rpm = 24.6 rad/s; 940 g; 48 V | ✗ 18<20 | ✓ 53≥20 | ✓ | 72% marginal | **GAP (R1)** | CSG-17/50 rated 21 ≥20; input 5 730 rpm ≤ max 7 300 ✓, avg-limit oil 6 500 ✓ / grease 3 500 ✗ — lubrication-dependent, motor pairing unverified |
| shoulder_roll + elbow_pitch 30 Nm / 12 rad/s | GAP | AK10-9: 18 / 53 Nm (as above) | ✗ | ✓ | ✓ | roll 118% ✗ / elbow 78% marginal | **GAP (R1; R4 also fails roll)** | CSG-20/50 rated 33 ≥30; input 5 730 ≤ max 6 500 ✓, avg oil ✓ / grease ✗ — conditional gearhead-only |
| shoulder_pitch 40 Nm / 12 rad/s | GAP | AK10-9: 18 / 53 Nm | ✗ | ✓ | ✓ | 118% ✗ (shoulder_link 0.8 kg) | **GAP (R1)** | CSG-20/80 rated 44 ≥40 but input 9 167 > max 6 500 ✗; CSG-20/50 rated 33 <40 ✗ |
| ankle_roll 50 Nm / 10 rad/s | GAP | AK10-9: 18 / 53 Nm | ✗ | ✓ | ✓ (24.6≥10) | 78% marginal (foot 1.2 kg) | **GAP (R1)** | CSG-25/50 rated 51 ≥50; input 4 775 ≤ max grease 5 600 ✓, avg oil 5 600 ✓ / grease 3 500 ✗ — conditional gearhead-only |
| waist_yaw 60 Nm / 4 rad/s (+ hip_yaw 60 / 12) | GAP | AK10-9: 18 / 53 Nm | ✗ | ✗ 53<60 | ✓ | waist 13% ✓ / hip_yaw 104% ✗ | **GAP (R1, R2; R4 hip_yaw)** | CSG-32/50 rated 99 ≥60; waist input @4 rad/s×50 = 1 910 rpm ✓; hip_yaw @12 rad/s input 5 730 > avg oil 4 600 ✗ (max 7 000 ✓) |
| ankle_pitch 100 Nm / 12 rad/s | GAP | AK10-9: 18 / 53 Nm | ✗ | ✗ | ✓ | 134% ✗ (ankle_link 0.7 kg) | **GAP (R1, R2, R4)** | CSG-32/50 rated 99 <100 ✗ (repeated peak 281 ≥100); CSG-40/50 rated 178 ≥100 but input 5 730 > max oil 5 600 ✗ |
| hip_roll 120 Nm / 12 rad/s | GAP | AK10-9: 18 / 53 Nm | ✗ | ✗ | ✓ | 104% ✗ | **GAP (R1, R2, R4)** | CSG-32/80 rated 153 ≥120 but input 9 167 > max 4 800 ✗; CSG-40/50 rated 178, input > max ✗ (as above) |
| hip_pitch + knee_pitch 150 Nm / 12 rad/s | GAP | AK10-9: 18 / 53 Nm | ✗ | ✗ | ✓ | thigh 24% ✓ / shin 29% ✓ (mass passes here) | **GAP (R1, R2)** | CSG-40/50 rated 178 ≥150 but input 5 730 rpm > max oil 5 600 / grease 4 000 ✗ — torque capacity exists at ratio 50/size 40, speed forbids it at 12 rad/s |

**Counts (primary rules R1–R4): FIT 0/10 groups; CONDITIONAL-MASS 2/10 (neck, wrist_roll — torque+speed pass, mass marginal); GAP 8/10 (continuous torque), of which the 50–150 Nm leg/shoulder groups also fail peak torque for every fetched complete actuator.** Under relaxed R4 (≤100% child-link passes), neck and wrist_roll become FIT (2/10); no other group changes — their blocker is continuous torque, not mass. Joint-level exception inside neck: `neck_pitch` (child `head` 2.0 kg) is FIT with AK80-9 V3.0 (490 g = 24.5%) or AK10-9 V3.0 (940 g = 47.0%) under primary rules; `neck_yaw` (child `neck_link` 0.5 kg) is CONDITIONAL-MASS at best (lightest fetched torque-fitting complete unit: AKE60-8 KV80, rated 5 Nm = requirement exactly with zero margin, 260 g = 52%).

System-mass accounting (computed, §1): 47.30 kg links + 25× indexed pair 10.88 kg = 58.18 kg already over the 55 kg budget before encoders (0.39 kg), cameras (0.15 kg), battery, or wiring. With fetched expansion actuators the position is worse per joint for AK10-class units (940 g ×25 = 23.5 kg). **No all-joint assignment from fetched candidates fits the 55 kg budget on additive accounting** — either link masses already include actuator mass (then R4 child-link % is the binding check, as applied above) or the budget is exceeded (then every group is GAP on system mass too). The user gate must settle which accounting config intends; this proposal does not silently pick one (gap G10).

## 4. Research-expansion candidates (fetched manufacturer sources)

### 4.1 Integrated QDD/planetary servo actuators — CubeMars AK/AKE series

Publisher: CubeMars (Nanchang Kude Intelligent Technology). All values below from cubemars.com product pages / manufacturer parameter PDFs fetched 2026-12-30 (Appendix A). "Rated torque" is the manufacturer's continuous rating at stated rated speed; "peak torque" is the manufacturer's short-duration rating. Uncertainty: no tolerance bands stated on fetched pages except where noted; ambient −20…+50 °C.

**AK80-9 V3.0 KV100** (https://cubemars.com/product/ak80-9-v3-0-robotic-actuator.html): rated voltage 48 V; reduction 9:1 planetary; **rated torque 9 Nm at rated speed 390 rpm; peak torque 22 Nm**; no-load speed 570 rpm; weight **490 g**; size Ø98×38.5 mm; dual encoders (comparison table: single/dual varies by listing — treat encoder count as unverified, gap). Applicability: neck/wrist candidate (§3). Limitations: motor-side speed at no-load = 570×9 = 5 130 rpm (relevant to AMT23 limit, §5.2).

**AK80-8 KV60** (comparison table on cubemars.com AK pages): 48 V; 8:1; rated 10 Nm at 243 rpm (25.4 rad/s); peak 25 Nm; 575 g; Ø98×43.9 mm. Heavier than AK80-9 V3.0 at similar torque — dominated candidate, recorded for completeness.

**AKE80-8 KV30** (QDD, no integrated driver): 48 V; 8:1; **rated 12 Nm at 150 rpm (15.7 rad/s); peak 30 Nm**; no-load 195 rpm; 570 g; Ø87×32 mm. Torque is the best fetched in this mass class but still <20 Nm — fails shoulder_yaw R1.

**AK70-9 V3.0 KV60**: 48 V; 9:1; rated 8.5 Nm at 260 rpm; peak 29.2 Nm; 540 g; Ø89×49 mm (manufacturer comparison table). Dominated by AK80-9 V3.0 on mass.

**AK10-9 V3.0 KV60** (https://www.cubemars.com/product/ak10-9-v3-0-kv60-robotic-actuator.html; parameter PDF `AK10-9-V3.0-KV60.pdf` on img.cubemars.com): rated voltage 48 V; **rated torque 18 Nm at rated speed 235 rpm; peak torque 53 Nm**; rated current 10.7 A, peak current 31.9 A; no-load 320 rpm; reduction 9:1; pole pairs 21; Kv 60 rpm/V; Kt 0.16 Nm/A (motor-side); phase–phase resistance 248 mΩ; phase–phase inductance 213 µH; rotor inertia 1002 gcm²; backlash 0.33° (parameter PDF); dual encoders — inner magnetic 21-bit, outer magnetic 15-bit; **weight 940 g**; size Ø98×61.7 mm; rated power listed 442 W (cross-check computed: 18 Nm × 235 rpm = 443 W ✓). This is the strongest fetched complete actuator and still fails R1 for every group ≥20 Nm and R2 for ≥60 Nm.

**AKE60-8 KV80** (QDD): 24 V; 8:1; rated 5 Nm at 180 rpm; peak 12.5 Nm; 260 g; Ø69×25 mm (manufacturer comparison table). Only fetched unit light enough to be marginal-feasible at `neck_link` 0.5 kg, at exactly the 5 Nm requirement (zero margin).

Evidence tier (all §4.1): published (manufacturer product pages/PDFs). Limitation common to §4.1: continuous ratings are manufacturer ratings at stated conditions, not measured ATLAS-01 values; peak-torque duration/thermal limits are not stated on fetched pages (gap G1/G2).

### 4.2 Frameless direct-drive motors — Kollmorgen TBM(S) series (motor-only class)

Publisher: Kollmorgen. Source: TBM Frameless Motor Selection Guide PDF (https://www.kollmorgen.com/sites/default/files/Kollmorgen_TBM_Frameless_Motor_Selection_Guide.pdf) and product page specs table, fetched 2026-12-30.

Verbatim performance data (continuous stall torque Tc / peak stall torque Tp, 25 °C winding, nominal): TBM(S)-6051 A/B (Ø60.35 mm): Tc 1.08/0.925 Nm, Tp 5.08/3.53 Nm, 571 g, design voltage 48/24 V, inertia 4.75×10⁻⁵ kg·m², Rm 0.763/0.288 Ω, Lm 0.60/0.22 mH. TBM(S)-7646 A/B (Ø75.97 mm): Tc 2.18/2.13 Nm, Tp 6.74/5.51 Nm, 1079 g, inertia 8.19×10⁻⁵ kg·m². TBM(S)-12955 A/B (Ø128.93 mm): **Tc 10.4/9.88 Nm, Tp 36.2/31.0 Nm**, design voltage 100/48 V, rated continuous power 920/585 W; mass and inertia for the 129 frame were not present in the fetched excerpt (gap G9). Series summary on manufacturer page: standard windings 24/48 VDC (129 frame also 100 V).

Applicability: direct-drive (no gearhead) eliminates gearhead caps and backlash, and the 12955-A continuous stall torque (10.4 Nm) exceeds neck/wrist requirements at zero speed — but stall torque is not torque at 6–12 rad/s output, mass is unverified, and pairing with any gearhead (e.g. §4.3) plus a driver is unanalysed. **Verdict: motor-class capacity evidence only; system GAP for all groups.** Friction/cogging data fetched (e.g. 6051: max static friction 0.056 Nm, cogging 0.019 Nm p-p) enter the B2 overlay (§8) if this class is approved for a joint.

### 4.3 Strain-wave (harmonic) gearheads — Harmonic Drive CSF/CSG (gearhead-only class)

Publisher: Harmonic Drive LLC. Sources: CSF & CSG catalog PDF incl. rating tables (https://www.harmonicdrive.net/_hd/content/documents/csf-csg.pdf, Rev 20161027 excerpt) and General Catalog CSF-2A/CSF-2UH rating tables (https://www.harmonicdrive.net/media/3370/general-catalog.pdf), fetched 2026-12-30.

Verbatim definitions (catalog): "Rated torque indicates allowable continuous load torque at 2000 rpm input speed"; repeated-peak and momentary-peak limits are separate columns; maximum/average input speed given per size for oil and grease lubrication separately. Selected CSG ratings (ratio: rated / repeated peak / momentary peak Nm; max input rpm oil/grease; avg input limit oil/grease): size 14 (Ø50 mm) r50: 7.0/23/46, 14000/8500, 6500/3500. Size 17 (Ø60) r50: 21/44/91; r100: 31/70/143; max 10000/7300, avg 6500/3500. Size 20 (Ø70) r50: 33/73/127; r80: 44/96/165; r100: 52/107/191; max 10000/6500, avg 6500/3500. Size 25 (Ø85) r50: 51/127/242; r80: 82/178/332; r100: 87/204/369; max 7500/5600, avg 5600/3500. Size 32 (Ø110) r50: 99/281/497; r80: 153/395/738; r100: 178/433/841; max 7000/4800, avg 4600/3500. Size 40 (Ø135) r50: 178/523/892; r80: 268/675/1270; r100: 345/738/1400; max 5600/4000, avg 3600/3000. CSF-2A size 14 r100 rated 7.8 Nm (repeated 28, momentary 54) for contrast (CSG is the high-torque variant). Catalog features text states "Zero backlash" for CSF gearing (no numeric backlash value in fetched excerpt).

What this proves and does not prove: gearhead-only torque capacity up to 345 Nm rated exists in sizes Ø50–135 mm, but (a) input-speed limits bind hard at the config's 12 rad/s output speed (§3 arithmetic: ratio 50 needs 5 730 rpm input, ratio 80 needs 9 167, ratio 100 needs 11 459 — exceeding grease maxima and most average limits); (b) housed-unit (CSF-2UH) mass was **not** present in fetched excerpts (gap G2); (c) efficiency curves were not in the fetched excerpt, so no motor-torque × ratio × efficiency computation can be completed without inventing η (gap G2); (d) no motor pairing/thermal analysis exists. **Verdict: gearhead-class capacity documented; system GAP for all groups.** This is the most promising expansion direction for the 20–60 Nm groups (sizes 17–32 at ratio 50) *if* a follow-up research task fetches housed-unit mass + efficiency + a paired frameless motor (§4.2) with thermal checks at speed.

### 4.4 Cycloidal reducers — explicit gap

No verifiable complete cycloidal candidate was found in this session. Attempted manufacturer sources (Appendix A): Nidec Kinex cycloidal catalog (nidec-dtc.com), Sumitomo Cyclo 6000 / precision gearbox catalogs (assets.sumitomodrive.com), SHIMPO ER-series material via distributor catalogs. Fetched excerpts were distributor reproductions or lacked the required quintet (continuous/peak torque + speed + mass + dimensions + voltage for a motor-integrated unit); per discipline these are recorded as **"no verifiable source found in this session"**, not filled from memory (gap G3). Note most cycloidal catalogs are gearhead-only in any case, inheriting the §4.3 completeness problem.

## 5. Sensors

### 5.1 Torso IMU — Bosch BNO055 (index §4.1, excerpt gaps now fetched)

Publisher: Bosch Sensortec GmbH. Document BST-BNO055-DS000-18 rev 1.8, October 2021 (sales part 0 273 141 209). URL: https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bno055-ds000.pdf (direct PDF fetch exceeded tool size limit; manufacturer PDF text retrieved via web search extraction — Appendix A).

Verbatim from datasheet Table 1.2 ("Electrical and physical characteristics, measurement performance"), now closing the index-excerpt gap flagged in index §4.1: gyroscope zero-rate offset (slow/fast cancellation off, 25 °C) typ **±1 °/s** (spread −3…+3 °/s); zero-rate offset over temperature typ **±0.015 °/s/K** (max ±0.03); gyro output noise rms **0.1 °/s typ / 0.3 °/s max at BW = 47 Hz (@ 0.014 °/s/√Hz)**; accelerometer output noise density **150 µg/√Hz typ / 190 max** (2 g range, normal mode); accel nonlinearity 0.5%FS typ / 2%FS max; magnetometer zero-B offset ±40 µT typ (±2 µT after calibration in fusion mode), temp drift ±0.23 typ / ±0.37 max µT/K, output noise 0.6 µT (regular preset) / 1.0 µT (low-power x,y) / 1.4 µT (low-power z). Index-verified retained values: triaxial 14-bit accel, 16-bit gyro ±2000 °/s, LGA-28 3.8×5.2×1.13 mm, standby current 40 µA.

Still **gap** (not in fetched excerpt): accelerometer zero-g offset, chip/board mass, operating-mode current draw, fused-output (NDOF) accuracy. Verdict: **class-proven for B2 IMU noise modelling (§8); mass/power budget GAP (G4).** No conformance claimed.

### 5.2 Joint encoders — Same Sky AMT23 ×25 (index §4.2, re-verified)

Publisher: Same Sky (formerly CUI Devices). Document: AMT23 series datasheet amt23.pdf. URL: https://www.sameskydevices.com/product/resource/amt23.pdf (manufacturer PDF re-verified via search extraction; index values consistent).

Verbatim/index-confirmed: resolution 12-bit (4096) or 14-bit (16384) absolute single-turn; accuracy **0.2°**; update rate 25 µs (12-bit) / 100 µs (14-bit); supply 3.8–5.5 V (typ 5 V), current 16 mA with unloaded output; weight **15.7 g**; axial play ±0.3 mm; max rotational speed **8000 RPM (12-bit) / 4000 RPM (14-bit)**; −40…+105 °C; SSI 3-wire with checksum.

Totals for 25 joints (computed): mass 25 × 15.7 g = **392.5 g**; supply power at typ 5 V × 16 mA × 25 = **2.0 W**. Quantization (computed): 12-bit 0.0879°, 14-bit 0.0220° — both finer than the 0.2° accuracy, so accuracy dominates the B2 encoder model. **Speed-limit interaction (computed):** AMT23 mounted on a motor shaft sees motor speed; AK80-9 V3.0 no-load motor speed 570 rpm × 9 = 5 130 rpm exceeds the 14-bit 4000 rpm limit (12-bit 8000 rpm OK); AK10-9 worst case 320×9 = 2 880 rpm OK both. Encoder bit-depth choice is therefore coupling-dependent — recorded in §8, not silently resolved. Verdict: **class-proven; totals FIT within budget headroom if the budget closes (it does not yet, §3/G10).**

### 5.3 Head camera — Intel RealSense D435i (index §5.1; mass now verified)

Publisher: Intel Corporation. Document: Intel RealSense Camera 400 Series Product Family Datasheet, Document 337029-017, **Revision 019, October 2024**. URL: https://www.intelrealsense.com/wp-content/uploads/2024/10/Intel-RealSense-D400-Series-Datasheet-October-2024.pdf

Verbatim (Table 3-52, D435/D435i/D435f/D435if mechanical dimensions): width 90 mm nominal (89.85–90.15), height 25 mm (24.85–25.15), depth 25 mm (24.85–25.15), **weight 75 g nominal** with datasheet note "The weight can be +/- 10% from the nominal" (bulk cameras ship without USB cap ≈2.3 g). Revision history note: the October 2019 revision listed 72 g nominal (68.4–75.6 g) — use of the later revision is stated; the 72 vs 75 g difference is documentation revision, not measurement. Retained index values: active IR stereo depth, <2% depth accuracy at 2 m, depth FOV 87°×58°, up to 1280×720@90 fps, RGB 1920×1080@30, integrated 6DoF IMU, USB-C 3.1 Gen 1, 90×25×25 mm.

Config lists **two** head cameras (`camera_head_left/right`). Mass: 2 × 75 g = **150 g** (computed; ±10% per unit). Power/USB bandwidth draw was not in the fetched excerpt (gap G10). Verdict: **mass verified from Intel source; class-proven, quantity (1 vs 2) is a user decision.**

### 5.4 Foot contact / force sensing — GAP + candidate class

Config sensors: `foot_contact_left/right` on foot links. **No candidate in the component index — confirmed GAP.** Candidate class proposed for follow-up research: six-axis force/torque (F/T) sensors and/or foot load-cell/FSR arrays. Fetched manufacturer evidence for the class (ATI Industrial Automation model listing/catalog, ati-ia.com, fetched 2026-12-30): Nano17 Ø17×14.5 mm, Fx/y ±50 N, Fz ±70 N, torque ±500 Nmm, mass 0.00907 kg (listing table; catalog Ø17×14.5); Nano25 Ø25×21.6 mm, ±250 N / ±1000 N, ±6 Nm; Nano43 Ø43×11.5 mm, ±36 N, ±500 Nmm, 0.0387 kg. Scale check (computed): config-weight force = 47.3 kg × 9.81 = 464 N total, ≈232 N per foot static single-support (before dynamics/budget mass) — the largest fetched Nano (Nano25, ±250 N Fz) is already marginal statically and undersized dynamically. **Verdict: GAP — leg-scale F/T or foot load-array candidate must be fetched (G5); do not extrapolate wrist-class ranges to feet.**

### 5.5 Joint torque sensing — GAP + candidate classes

No index candidate; no fetched per-joint sized candidate. Candidate classes for follow-up: (a) inline rotary torque transducers (strain-gauge shaft sensors) — range must cover 50–150 Nm (leg) / 5–40 Nm (arm) groups; (b) joint-mounted 6-axis F/T (class evidence §5.4: largest fetched ±6 Nm is two orders below hip/knee); (c) motor-current-derived torque estimation (CubeMars integrated drives report current/torque internally per §4.1 — an estimator using fetched Kt/current data, **not** a sensor; firmware torque-scaling verification outstanding). **Verdict: GAP for all groups (G5).** B2 may model current-based estimation explicitly labelled as estimation, but physical torque sensing remains unselected.

## 6. Battery — parametric only, explicitly NOT selected

No pack is selected. Sizing is deferred until B2 measures simulated power draw (per Phase B plan). Cell class from index §3.1, re-verified against Panasonic Energy's model page (https://energy.panasonic.com/na/business/products/lithium-ion/models/NCR18650GA): nominal voltage **3.60 V**, capacity **3350 mAh min / 3450 mAh typ** (fetched). Index-record values (distributor reproduction of Panasonic/Sanyo spec; manufacturer original not directly fetched — stated limitation): weight <49.5 g with tube, Ø18.35×65.05 mm, energy 12 Wh (UN38.3), max continuous discharge 10 A (8 A considering cycle life), charge 4.20±0.03 V/cell, discharge range −20…+60 °C.

Parametric formulas (inputs are user/B2 decisions; nothing below is a selection):

- Series count from bus voltage (once actuators fix `Vbus`): `Ns = ceil(Vbus / 3.6)` cells (illustrative computed examples only: 12 V→4s/14.4 V nom; 24 V→7s/25.2 V; 48 V→14s/50.4 V nom, 58.8 V max-charge — note CubeMars 48 V-class and maxon 12 V-class candidates imply incompatible buses; a single-bus decision is a gate item).
- Parallel count from energy: `Np = ceil(E_req_Wh / (12 Wh × DoD × η_conv))`, with `E_req_Wh = P_avg_B2 × duration_h`, and `DoD`, `η_conv` supplied by the user/B2 plan — **not assumed here**.
- Pack mass (index maximum cell mass): `m_pack ≥ Ns × Np × 0.0495 kg` (plus housing/BMS — unquantified gap).
- Current check: pack continuous current ≤ `Np × 8 A` (cycle-life value) must exceed B2 peak draw; ≤ `Np × 10 A` absolute.

**Label: NOT SELECTED. No runtime is claimed.**

## 7. Structural material 6061-T6 — CAD-phase only (sim inertias unchanged)

Index §6.1 (Alumeco 6061 sheet/strip/plate datasheet, EN AW-Al Mg1SiCu / UNS A96061; cross-check VTECH TDS ASTM B209/B221): T6 temper Rm min 260–290 MPa, Rp0.2 min 220–240 MPa by thickness; typical (non-guaranteed) density 2.70 g/cm³, elastic modulus 69 GPa, yield ≈276 MPa typical. **Applicability ruling for Phase B:** sim inertias/COM remain **DD-07 derived estimates** (`DERIVED_ESTIMATE_FROM_COLLISION_PRIMITIVES_UNIFORM_DENSITY`, mass spread over collision primitives) until a config change is separately approved. 6061-T6 therefore affects only a later CAD/manufacturing phase; it does not alter B2 overlay inertias, and no density-based recomputation is proposed here.

## 8. What enters the B2 overlay vs manufacturing-only gaps

| Component | Enters B2 overlay (fetched parameter → model use) | Stays manufacturing-only / gap |
| --- | --- | --- |
| maxon pair (if user keeps for reference) | Torque–speed endpoints (57.1 mNm @3050 rpm; stall 263 mNm; gradient 17.1 rpm/mNm), Rm 1.16 Ω, Lm 0.403 mH, rotor inertia 92.5 gcm², gearhead η≤81%, backlash 0.8°, gear inertia 14 gcm² (input-referred as catalogued), caps 7.5/11.3 Nm | Tolerances beyond play values, press-fit procedure, driver pairing, NRND availability (G8) |
| CubeMars AK/AKE | Rated/peak torque points (235 rpm/18 Nm, peak 53 Nm AK10-9; 390/9/22 AK80-9; 150/12/30 AKE80-8), no-load speeds, Rm/Lm (AK10-9: 248 mΩ/213 µH; others gap), rotor inertia (AK10-9 1002 gcm²; AK80-9 gap), backlash (AK10-9 0.33°), dual-encoder resolutions (AK10-9 21-bit inner/15-bit outer), bus 48 V (AKE60-8 24 V) | Peak-duration/thermal limits, AK80-series Rm/Lm/inertia (G1), driver firmware torque scaling verification |
| Kollmorgen TBM (if approved class) | Tc/Tp vs winding, Rm/Lm (fetched per size), inertia (60/76 frames), friction/cogging/viscous terms, heat-sink-conditioned ratings as stated limits | 129-frame mass/inertia (G9), embedded-bearing design, thermal mounting — CAD phase |
| Harmonic CSF/CSG (if approved class) | Rated/repeated/momentary torque tables, max/avg input-speed limits (oil/grease), ratios 50–160, "zero backlash" catalogue claim (model as 0 with claim cited, or exclude — user decision) | Housed mass, efficiency (§4.3), flexspline life derating, lubrication choice, tolerated tolerances article — G2 |
| AMT23 ×25 | Quantization 0.0879°/0.0220°, accuracy 0.2° (dominant), update 25/100 µs, 4000 rpm 14-bit ceiling (§5.2) | Shaft coupling runout, mounting tolerances — CAD phase |
| BNO055 torso | Gyro ZRO ±1 typ (−3…+3) °/s, TCO ±0.015 typ °/s/K, noise 0.1/0.3 °/s rms @47 Hz (0.014 °/s/√Hz), accel ND 150/190 µg/√Hz, mag offset/noise — white-noise + bias model per datasheet table | Accel zero-g offset, fused-mode accuracy, board mass/current (G4) |
| D435i head | Mass 75 g (±10%) for link-mass accounting if 1–2 units placed; depth <2% @2 m, FOV/range for scenario perception limits (simulated sensor only) | Power draw, thermal, cabling (G10) |
| Foot / joint-torque sensing | **Nothing enters yet** — no fetched sized candidate (§5.4/§5.5) | Entire candidate fetch (G5); B2 must label any contact model as simulated contact, not sensed force |
| Battery | Nothing (parametric §6) | Pack design after B2 power measurement |
| 6061-T6 | Nothing (DD-07 inertias stand, §7) | CAD phase |

General manufacturing-only gaps (all components): fits/tolerances (fetched exceptions: GP 42 C radial/axial play, AMT23 shaft tolerance +0/−0.015 mm, D435i dimensional min/nom/max), fasteners, bearings beyond GP 42 C output ball bearing / Harmonic cross-roller (housed types), mating drawings, connector/cable selection. None are invented here.

## 9. Gaps requiring new datasheet research (follow-ups; index NOT amended by this proposal)

- **G1 — Leg/arm complete actuators ≥20 Nm continuous:** fetched complete units top out at 18 Nm rated (AK10-9). Research larger integrated units or verified motor+gearhead+driver pairings with torque–speed curves at 12 rad/s output and thermal limits. Blocks shoulder_yaw→hip groups.
- **G2 — Harmonic system completion:** housed-unit (CSF-2UH/CSG-2UH) mass, efficiency vs torque/speed, and a paired motor (e.g. TBM frameless) with combined thermal/input-speed analysis. Blocks the promising 20–60 Nm gearhead-capacity path (§4.3).
- **G3 — Cycloidal complete candidate:** no verifiable fetched source (§4.4). Re-attempt with manufacturer-direct catalogs including mass/dimensions/input-speed limits.
- **G4 — BNO055 completion:** accel zero-g offset, operating current, carrier-board mass/power. (Noise/offset core values fetched §5.1.)
- **G5 — Force/torque sensing at leg scale:** foot F/T or load array sized ≥464 N static with dynamic margin (both feet); joint torque transducers 5–150 Nm by group. ATI wrist-class evidence (§5.4) proves the class, not the sizes.
- **G6 — Encoder coupling:** AMT23 bit-depth vs motor-shaft speed per selected actuator (§5.2: AK80-9 no-load 5 130 rpm breaks 14-bit ceiling); output-shaft encoder alternative if needed.
- **G7 — Battery:** manufacturer-direct cell datasheet (mass/current limits) to replace distributor reproduction; pack sizing after B2 (formula ready §6). Single-bus voltage decision (12 V maxon-class vs 48 V CubeMars-class vs other).
- **G8 — EC 45 flat 200142 availability:** manufacturer listing marks NRND in fetched search results; verify status before any reference reliance. Also resolve online-page vs EN-21-295 PDF nominal-torque discrepancy (57.1 vs 55 mNm) with maxon — immaterial to verdicts (§2.3).
- **G9 — Kollmorgen TBM 129 frame:** mass/inertia + driver pairing (excerpt gap).
- **G10 — Budgets & quantities:** config accounting intent for link masses vs component masses (§3 system-mass contradiction); D435i quantity (1 vs 2) and power draw; BNO055 board; wiring/harness mass. The 55 kg budget cannot be closed until G1/G2/G7 land.

**Summary for the approval gate:** indexed pair GAP everywhere (verified math §2). Fetched expansion yields **0 FIT / 2 CONDITIONAL-MASS (neck, wrist_roll) / 8 GAP** groups under stated rules (§3); gearhead-class torque capacity for 20–150 Nm exists on paper (Harmonic CSG) but is speed-, mass-, and pairing-incomplete. Sensors: BNO055/AMT23/D435i class-proven with totals computed (§5); foot and joint-torque sensing GAP. Battery parametric, NOT selected (§6). Material inertias remain DD-07 (§7). Approval should rule on R1 (continuous ≥ `torque_max`), R4 (mass heuristic/accounting), the single bus voltage, and which of G1–G3 to research before B2 builds its overlay.

## Appendix A — Fetch log (2026-12-30)

Direct page/PDF fetches attempted with the web fetch tool, with outcomes (failures recorded, not retried silently):

- https://www.maxongroup.com/maxon/view/product/200142 — verdict `authentication_required` (blocked). Evidence instead from manufacturer search-indexed product page text (same URL; values identical to index §1.1) and EN-21-295 catalog PDF text.
- https://www.maxongroup.com/medias/sys_master/root/9406824972318/GP-42-C.pdf — verdict `route_coverage_incomplete`. Evidence instead from manufacturer search-indexed catalog PDF text (same URL; §2.2 values).
- https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bno055-ds000.pdf — verdict `content_too_large`. Evidence instead from manufacturer PDF text via search extraction (Table 1.2 values §5.1; document BST-BNO055-DS000-18 rev 1.8 header verified in extraction).
- https://www.sameskydevices.com/product/resource/amt23.pdf — verdict `content_too_large`. Evidence instead from manufacturer PDF text via search extraction (resolution/accuracy verified; mass/current from index record).

Successful live manufacturer fetches relied on (via web search extraction of manufacturer domains/PDFs): maxon product page 200142 + EN-21-295 PDF + GP-42-C.pdf (Version 2025); CubeMars AK10-9 V3.0 KV60 / AK80-9 V3.0 KV100 / AK80-8 / AKE80-8 / AKE60-8 / AK70-9 pages and AK10-9 parameter PDF (img.cubemars.com); Kollmorgen TBM Selection Guide PDF + TBM series page; Harmonic Drive CSF/CSG catalog PDF (Rev 20161027) + General Catalog (CSF-2A/2UH tables); Bosch BNO055 datasheet PDF (above); Same Sky AMT23 datasheet PDF (above); Intel RealSense D400 Series Datasheet 337029-017 Rev 019 (Table 3-52 mass); Panasonic Energy NCR18650GA model page (3.60 V, 3350/3450 mAh); ATI Industrial Automation F/T model listing/catalog (Nano17/25/43).

Failed/explicit-gap attempts: cycloidal — Nidec Kinex catalog (nidec-dtc.com), Sumitomo Cyclo 6000 + precision gearbox catalogs (assets.sumitomodrive.com), SHIMPO ER-series via distributor; no complete manufacturer candidate with the required parameter quintet retrieved (§4.4/G3). Harmonic housed-unit mass/efficiency: sought in CSF-2UH materials (hds.co.jp, harmonicdrive.net product pages) — ratings fetched, mass/efficiency not in excerpts (G2). Panasonic manufacturer-direct 18650 cell PDF: not directly accessible; index distributor reproduction retained with limitation stated (§6/G7).

All arithmetic in §1–§6 was computed by script (config extraction grouped by `torque_max_nm`; conversions rad/s↔rpm; torque×ratio×efficiency; mass percentages; encoder totals; battery ceil formulas) and cross-checked (e.g. AK10-9 computed rated power 443 W vs manufacturer-listed 442 W).

## Appendix B — Arithmetic conventions

- Output torque (discrete motor+gearhead): `T_out = T_motor × ratio × η`, capped by gearhead continuous/intermittent ratings. Applied only in §2.3 (maxon pair). Integrated CubeMars units state output torque directly (internal gearing included) — no second multiplication.
- Speed: `rpm = rad/s × 60 / (2π)`; required gearhead input speed = output rpm × ratio.
- Mass %: candidate mass ÷ child-link `mass_kg` from config (§1 table).
- Encoder quantization: `360° / 2^bits`; totals are straight sums over 25 joints.
