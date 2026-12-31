# K1 Phase B expansion [EM] actuator research for the ≥60 Nm joint groups (60 / 100 / 120 / 150 Nm)

## Status and scope

- **Gate status: RESEARCH RECORD FOR THE USER GATE.** Producer: this file. Consumer: the user gate, then a B2 overlay-update task that replaces AK10-9 placeholders only where a candidate below qualifies. Neighbor and evidence format: {BT}docs/K1/component_selection_proposal.md{BT} (B1), especially §0 rules R1[EN]R4, §3 group table, §4 candidates, gaps G1/G2/G9. This file matches that format.
- **Question:** find manufacturer-verified *complete* actuators (motor + gearhead + driver, as sold) satisfying B1 rule R1 (continuous output torque ≥ {BT}torque_max{BT}) for the ≥60 Nm groups of ATLAS-01 [EM] or prove, class by class, that no fetched source supports such a candidate yet.
- **No part number is selected and no conformance is claimed.** Every manufacturer value below is taken from a publisher-published source fetched live on 30 December 2026 (manufacturer product page, catalog/manual PDF, or search-indexed text of the same manufacturer URL where direct fetch was blocked [EM] each such case is logged in Appendix A, following B1 Appendix A precedent). A value without a fetched source is recorded as a **gap**, not a number. Robot numbers come only from B1 §1 (programmatically extracted from {BT}requirements/atlas01_config.json{BT} there). Nothing else is edited: not the B1 proposal, not {BT}component_index.md{BT}, no code/config.
- **Headline result:** two fetched complete actuators meet R1 for a ≥60 Nm group on torque [EM] CubeMars AKH70-48 (74 Nm continuous) and Damiao DM-J10422P-2EC (100 Nm continuous). Only DM-J10422P-2EC also meets R3 and R4 for a target group, and it is **FIT for waist_yaw** (Section 5). AKH70-48 fails R3 for every target group (rated 28 rpm and no-load 35 rpm are both below waist_yaw 38.2 rpm). The remaining target groups are **GAP** under the conservative R1 ruling (continuous ≥ {BT}torque_max{BT} stands; peak-only fits do not close a group). Gearhead-class torque capacity at 100[EN]268 Nm exists (Harmonic CSG, SPINEA TwinSpin), but every such path is speed-barred at 12 rad/s by input-speed limits, and pairing completion (efficiency, motor torque at speed, driver, housed mass) remains open where noted.

## 0. Verdict rules (inherited from B1 §0, unchanged)

- **R1 (continuous torque):** candidate rated/continuous output torque ≥ {BT}torque_max_nm{BT}.
- **R2 (peak torque):** candidate peak/stall/intermittent output torque ≥ {BT}torque_max_nm{BT} (necessary, not sufficient).
- **R3 (speed):** candidate rated output speed ≥ {BT}velocity_max_rad_s{BT}. For a gearhead-only candidate: required input speed = {BT}velocity_max{BT} (rpm) × ratio must not exceed the manufacturer's stated maximum input speed; exceeding the stated *average* input-speed limit is recorded separately.
- **R4 (mass, B1 heuristic):** candidate mass as % of the child-link mass in config. ≤50% = pass; >50% and ≤100% = **marginal**; >100% = fail. Mass is charged to the child link (placement is a B2/CAD decision, flagged where it decides a verdict). Bigger units are also charged against the 55 kg system budget (B1 gap G10 accounting, §5).
- **FIT** = complete candidate passes R1∧R2∧R3∧R4. A gearhead-only, motor-only, or motor+gearhead-without-driver candidate can never be FIT; it is recorded as class capacity evidence only. Applying a gear ratio to a complete actuator whose rated torque already is output torque is forbidden (B1 §3 warning) [EM] no such multiplication is performed anywhere below.

## 1. Robot requirements for the target groups (from B1 §1)

| Group | {BT}torque_max_nm{BT} | {BT}velocity_max_rad_s{BT} (= rpm) | n | Child link(s) + mass (kg) |
| --- | --- | --- | --- | --- |
| waist_yaw | 60 | 4.0 (38.2 rpm) | 1 | {BT}torso_link{BT} 7.5 |
| hip_yaw | 60 | 12.0 (114.6 rpm) | 2 | {BT}hip_yaw_link{BT} 0.9 |
| ankle_pitch | 100 | 12.0 | 2 | {BT}ankle_link{BT} 0.7 |
| hip_roll | 120 | 12.0 | 2 | {BT}hip_roll_link{BT} 0.9 |
| hip_pitch + knee_pitch | 150 | 12.0 | 4 | {BT}thigh_link{BT} 4.0 / {BT}shin_link{BT} 3.2 |

Config-endpoint output power implied by R1×R3 (computed {BT}torque_max × velocity_max{BT}): waist_yaw 240 W, hip_yaw 720 W, ankle_pitch 1 200 W, hip_roll 1 440 W, hip/knee_pitch 1 800 W per joint. A driver/motor pairing whose fetched rated continuous power is below the endpoint cannot meet R1∧R3 at the endpoint even at 100% gearhead efficiency [EM] used only as a screen in §4.2, never as an efficiency claim.

## 2. Complete candidates fetched (motor + gearhead + driver, as sold)

### 2.1 CubeMars AKH70-48 V1.0 KV41 [EM] continuous torque ≥60 Nm, but rated speed below every target group

| Field | Value |
| --- | --- |
| Publisher | CubeMars (Nanchang Kude Intelligent Technology) |
| Document / version | Manufacturer product page (EN/KR/CN locales) + manufacturer product-search table; driver board AK70-4820-2D-A3 (https://cubemars.com/product/driver-board.html) listed by the manufacturer for AKH70-16/AKH70-48 |
| Original URL | https://cubemars.com/product/akh70-48-v-1-0-kv41-hollow-shaft-planetary-actuator.html |

Verbatim (manufacturer product page / search table, fetched this session): rated voltage **48 V**; rated power 217 W; **rated torque 74 Nm at rated speed 28 rpm**; rated current 6 A; **peak torque 222 Nm**; peak current 21 A; **no-load speed 35 rpm**; reduction **48:1** (three-stage planetary per manufacturer description); **weight 1396 g**; size **Ø90×81.5 mm**; number of encoders **2** [EM] "Integrated dual 21-bit magnetic encoders (motor-side and output-side)"; outer-loop encoder type magnetic, resolution 21 bit. KR/CN product pages state the module integrates brushless motor, planetary reducer, encoder **and driver board** all-in-one; the manufacturer driver-board page lists AK70-4820-2D-A3 for AKH70-16/AKH70-48.

Uncertainty/limitations: no tolerance band stated in fetched excerpts; **peak-torque duration/thermal limit not stated (gap)**; bore/hollow diameter not used (distributor listings conflict with the driver-board hollow dimension [EM] recorded as gap, immaterial here). Cross-check (computed): 74 Nm × 28 rpm = 217 W = manufacturer-listed rated power ✓.

Applicability arithmetic (computed): rated speed 28 rpm = **2.93 rad/s**; no-load 35 rpm = **3.67 rad/s**. Both below waist_yaw's 38.2 rpm (4 rad/s) and far below 114.6 rpm (12 rad/s).

### 2.2 CubeMars AK80-64 KV80

| Field | Value |
| --- | --- |
| Publisher | CubeMars |
| Document / version | Manufacturer product page specifications table (consistent across EN/CN/RU/FR/ES locales) + manufacturer product catalog PDF table |
| Original URL | https://cubemars.com/product/ak80-64-kv80-robotic-actuator.html |

Verbatim: rated voltage **24/48 V**; rated power 220 W; **rated torque 48 Nm at rated speed 23 rpm (24 V) / 48 rpm (48 V)**; rated current 7 A; **peak torque 120 Nm**; peak current 19 A; no-load speed 37/75 rpm; reduction **64:1**; **weight 850 g**; size **Ø98×61.9 mm**; single encoder (manufacturer table: "Single"); driver board included ("Yes").

Uncertainty/limitations: peak duration not stated (gap). Documentation discrepancy (recorded, immaterial): the manufacturer store page lists rated speed 40 rpm against the main product table's 23/48 rpm, and listed rated power 220 W vs computed 48 Nm × 48 rpm = 241 W at the 48 V point. Every variant is <60 Nm continuous and ≤48 rpm rated / ≤75 rpm no-load, so no variant changes any verdict.

### 2.3 CubeMars AK60-39 V3.0 KV80

| Field | Value |
| --- | --- |
| Publisher | CubeMars |
| Document / version | Manufacturer product page specifications table + parameter datasheet PDF ({BT}AK60-39-V3.0-datasheets.pdf{BT}, img.cubemars.com) |
| Original URL | https://www.cubemars.com/product/ak60-39-v3-0-kv80-robotic-actuator.html |

Verbatim: rated voltage **48 V**; rated power 176 W; **rated torque 24 Nm at rated speed 70 rpm**; rated current 4.5 A; **peak torque 72 Nm**; peak current 17 A; no-load speed 98 rpm; reduction **39:1** (two-stage planetary); **weight 750 g**; size **Ø79×67 mm**; **dual encoders**; integrated driver (manufacturer description: brushless motor + two-stage planetary gearbox + driver integrated). Cross-check (computed): 24 Nm × 70 rpm = 176 W ✓. Peak duration not stated (gap).

### 2.4 CubeMars AK10-9 V3.0 KV60 (B1 baseline, re-verified this session)

Manufacturer pages re-fetched this session confirm the B1 §4.1 record: 48 V; **rated 18 Nm at 235 rpm; peak 53 Nm**; rated current 10.7 A, peak 31.9 A; no-load 320 rpm; 9:1; dual encoders (21-bit inner / 15-bit outer per B1 parameter PDF); **940 g**; Ø98×61.7 mm. It remains the fetched CubeMars unit with the best torque-at-speed product among the 9:1 class, but 18 Nm continuous and 53 Nm peak fail R1 *and* R2 for every group in §1. Included here only as the reference point the B2 overlay currently uses.

### 2.5 RobStride RS04 (integrated humanoid-class line)

| Field | Value |
| --- | --- |
| Publisher | RobStride Dynamics Co., Ltd. |
| Document / version | Manufacturer product page + manufacturer manual PDF ({BT}product_manual_robStride04-37549d59.pdf{BT}, robstride.com/assets) |
| Original URL | https://robstride.com/products/robStride04 ; cited manual https://robstride.com/assets/product_manual_robStride04-37549d59.pdf ; current manual https://raw.githubusercontent.com/RobStride/Product_Information/main/Product%20Literature/CAN2.0/RS04/RS04User%20Manual260713.pdf ; current repo https://github.com/RobStride/Product_Information |

Verbatim: "Motor, reducer, and driver are 3 in 1"; rated voltage **48 V** (range 15[EN]60 V); **rated torque 40 Nm; rated load speed 167 rpm ±10%** (manual §1.3.4); **peak torque 120 Nm**; rated output power 700 W ±10%; size **120×120×56 mm**; **weight 1420 g ±20 g**; magnetic encoders ×2. Cross-check (computed): 40 Nm × 167 rpm = 700 W ✓. Limitations: **rated torque requires the aluminium heat sink specified in the manufacturer specification** (manufacturer Product_Information note); peak duration not stated (gap). Revision reconciliation, fetched this session: the 167 rpm rated load speed above is from the cited older manufacturer manual (robstride.com/assets vintage). The current official Product_Information manual (RS04User Manual260713.pdf) states rated load 40 N.m tested at 100 rpm, and the current official README table states rated torque 40 N·m / 35 N·m at 50 rpm (40 with the 345 mm by 345 mm aluminium heat sink, 35 with the 220 mm by 200 mm heat sink). Section 5 R3 cells for RS04 rely on the cited vintage (167 rpm, passes 114.6 rpm); under the current manual rated point (100 rpm) the 12 rad/s R3 cells fail, while waist_yaw R3 still passes (100 rpm and 50 rpm both ≥38.2 rpm). RS04 overall remains GAP everywhere because R1 fails at 40 Nm in both vintages. Line context corrected: RS03 fetched values are rated 20 Nm and peak 60 Nm (manufacturer manual https://www.robstride.com/assets/product_manual_robStride03-9c54db7a.pdf) [EM] RS04 remains the fetched RobStride continuous-torque ceiling at 40 Nm; RS06 (peak 36 Nm, 621 g, manufacturer page) remains dominated.

### 2.6 Damiao DM-J10010-2EC and DM-J10422P-2EC

| Field | Value |
| --- | --- |
| Publisher | Shenzhen Damiao Technology Co., Ltd. (深圳市达妙科技有限公司) |
| Document / version | Manufacturer product page (direct fetch succeeded; parameter table is an image, not text) + manufacturer manual PDF text via the official store CDN |
| Original URL | https://damiaokeji.com/?c=show&id=107 ; manual DM-J10010-2EC_User_Manual.pdf via cdn.shopify.com (Damiao official store) |

Verbatim (manufacturer page, fetched): **rated torque 40 Nm; peak torque 150 Nm**; dual encoders with single-turn absolute output position; motor-and-driver integrated design. Verbatim (official manual text, search-extracted; **not repeated in the fetched manufacturer page text** [EM] limitation stated): rated voltage 48 V; rated current 20 A; peak current 70 A; **rated speed 100 rpm; no-load maximum speed 150 rpm**. Mass, dimensions, encoder resolutions: **not in fetched manufacturer text (gap)** [EM] distributor figures (1.49 kg, Ø112×62 mm) are recorded as *not used* per discipline.

Applicability arithmetic (computed, manual values): rated speed 100 rpm = 10.47 rad/s [EM] passes waist speed, fails 12 rad/s groups; continuous 40 Nm fails R1 for every group in §1 regardless. DM-J10010-2EC values in this record stand as fetched; it is not the Damiao line ceiling [EM] see DM-J10422P-2EC below (added on coordinator re-review).

**DM-J10422P-2EC (fetched complete candidate).** Publisher: Shenzhen Damiao Technology Co., Ltd. Documents: manufacturer product page (direct fetch succeeded; parameter table is an image) + User Manual V1.1 parameter table (reproduced at https://wiki.aifitlab.com/damiao-docs/dm-j10422p-2ec-v11-motor-instruction-manual) + 2026 DAMIAO Product Selection Manual (official repo https://github.com/dmBots/dmBot). URLs: https://www.damiaokeji.com/index.php?c=show&id=126 ; https://github.com/dmBots/dmBot/blob/master/2026%20DAMIAO%20Product%20Selection%20Manual.pdf

Verbatim (manufacturer page): rated torque 100 Nm; peak torque 400 Nm; dual encoders with single-turn absolute output position; motor-and-driver integrated design; CAN FD up to 5 Mbps. Verbatim (Manual V1.1 table): rated voltage 48 V; rated current 44.5 A phase / 27.5 A supply; peak current 165.0 A / 48.9 A; rated torque 100.0 Nm; peak torque 400.0 Nm; rated speed 100 rpm; maximum no-load speed 120 rpm; reduction 1:22; outer diameter 110 mm; height 89.9 mm; through-hole 12 mm; weight ~2700 g. Selection-manual row as printed: DM-J10422P-2EC 100 400 120 100 22 110*89.9 ~2700 1047.2 Integrated.

### 2.7 Unitree GO-M8010-6 (bionic joint motor class)

| Field | Value |
| --- | --- |
| Publisher | Unitree Robotics (Yushu Technology) |
| Document / version | Manufacturer product page + manufacturer document-center specification page |
| Original URL | https://unitree.com/go1/motor (also https://www.unitree.com/mobile/go1/motor) ; https://support.unitree.com/home/en/Motor_SDK_Dev_Guide |

Verbatim (manufacturer): permanent-magnet synchronous motor with matched reducer, built-in FOC, built-in temperature sensing and absolute encoder; reduction ratio **6.33**; **maximum torque 23.7 Nm; maximum speed 30 rad/s at 24 V supply** (noted "measured at 24 °C"). Limitations: the manufacturer states a *maximum*, **no continuous/rated torque is stated** in the fetched pages, and no mass is stated in the fetched manufacturer text (distributor ~530 g figure not used). Unitree's whole-robot pages (G1/H1, direct-fetched) quote whole-machine joint maxima (e.g. G1 knee 90[EN]120 Nm) [EM] those are robot-level marketing maxima with no continuous rating, speed-at-torque, mass, or standalone actuator datasheet, and are **not** used as actuator evidence. Verdict for this class in §5: the only standalone manufacturer actuator datasheet fetched tops out at 23.7 Nm maximum [EM] below R2 for every target group, with R1 unstateable.

Evidence tier (§2.1[EN]2.7): published (manufacturer pages/PDFs), except where a limitation is stated per candidate.

## 3. Cycloidal classes

### 3.1 SPINEA DriveSpin DS110 / DS140 [EM] cycloidal actuator, but **not complete** (no integrated driver found)

Publisher: SPINEA, s.r.o. (now Cone Drive). Sources: manufacturer product pages https://spinea.com/en/products/drivespin/standard/ds110 and …/ds140 (search-extracted; direct fetch of ds110 returned a challenge marker, Appendix A).

Verbatim (manufacturer tables): **DS110** [EM] ratios **67 / 89 / 119**; **rated output torque Tr 122 Nm**; acceleration/braking output torque Tmax **244 Nm**; **rated input speed nr 2000 rpm**. **DS140** [EM] ratios **69 / 115**; **rated output torque 268 Nm**; Tmax **670 Nm**; rated input speed **2000 rpm** (CN manufacturer table row; EN page fields identical in fetched excerpts). DriveSpin integrates a servo motor with the TwinSpin cycloidal gear; **no integrated driver is stated in the fetched product pages** (servo drive is external, per the manufacturer's catalog structure listing motor parameters separately) [EM] therefore DriveSpin is recorded as motor+gearhead actuator-class evidence, **never FIT** under the completeness rule. Mass, dimensions, bus voltage, encoder inclusion: **not in fetched excerpts (gap)**.

Computed rated output speeds: DS110 2000/67 = **29.9 rpm** (ratio 67; 22.5 rpm at 89, 16.8 rpm at 119); DS140 2000/69 = **29.0 rpm** (17.4 rpm at 115). Both below waist_yaw's 38.2 rpm even before the completeness failure. Required input speeds (computed): DS110 ratio 67 needs 2 559 rpm at waist (38.2×67) [EM] above rated input 2 000 rpm, so even the 122 Nm rating does not apply at waist speed; needs 7 678 rpm at 12 rad/s. DS140 ratio 69 needs 2 635 rpm at waist (> rated 2 000) and 7 906 rpm at 12 rad/s.

### 3.2 SPINEA TwinSpin T-series [EM] cycloidal gearhead-class capacity only

Publisher: SPINEA. Source: manufacturer T-series page https://spinea.com/en/products/twinspin/t-series (direct fetch succeeded) + manufacturer catalog list PDFs.

Verbatim (manufacturer table rows, fetched): **TS110 ratio 33: rated output torque 122 Nm**, acceleration/deceleration 244 Nm, emergency-stop 610 Nm, **rated input speed 2000 rpm, cycle-effective 2000 rpm, max allowable input 3500 rpm**. **TS140 ratio 33: rated 268 Nm**, accel 670 Nm, emergency 1340 Nm, **rated input 2000 rpm, max allowable 3000 rpm**. Manufacturer notes fetched: T-series gears are "not completely sealed"; table load values are valid for nominal life L10 = 6000 h; continuous (S1) duty must be consulted with the manufacturer. Mass per size: **not in fetched excerpts (gap)** [EM] catalog mass tables were not extracted this session.

Computed input-speed check (gearhead-class only): ratio 33 needs **1261 rpm at waist** (38.2×33) ≤ rated 2000 ✓, but **3782 rpm at 12 rad/s** (114.6×33) > max allowable 3500 (TS110) / 3000 (TS140) ✗. TwinSpin therefore documents gearhead torque capacity for waist-class speeds only; no complete candidate.

### 3.3 Sumitomo Cyclo 6000 [EM] attempted, no servo joint candidate

Manufacturer sources attempted/fetched: Cyclo 6000 gearmotor catalog (Catalog #04.601.50.013, us.sumitomodrive.com) and reducer catalog (assets.sumitomodrive.com). Fetched verbatim scope: 23 sizes (5 lb to 5000 lb), torque rating 55 to 603 000 lb·in, selection tables based on motor input speeds 1750 / 1165 / 870 / 580 / 50 rpm, ratios 3:1[EN]119:1 single-stage. This is an **industrial AC-induction gearmotor/reducer line**: no integrated servo driver, no joint encoder, no servo continuous-torque-at-output-speed rating for joint use in fetched excerpts. Recorded as: **no verifiable complete cycloidal servo actuator found in this class**.

### 3.4 Nidec KINEX EH / Shimpo ER [EM] attempted, no verifiable numeric manufacturer candidate this session

Manufacturer sources attempted: NIDEC Drive Technology America KINEX cycloidal catalog (https://www.nidec-dtc.com/wp-content/uploads/downloads/catalogs/nidec-kinex-cycloidal-gear-reducer-catalog.pdf), KINEX EH Series Type N/C product pages (https://www.nidec-dtc.com/product/eh-series-type-n/ [EM] direct fetch returned {BT}blocked{BT}/challenge marker), EH 80N frame technical-data page. Fetched verbatim: the rated-torque *definition* ("the torque value that corresponds to the rated lifetime when operating at the rated output rotation speed") and that KINEX/EHG are **motor-ready gearheads/reducers** (gearhead-only in any case). No numeric frame row (rated torque + rated/max input speed + mass) was present in the fetched excerpts. Shimpo ER-series: only distributor-hosted catalog PDFs found (e.g. valin.com, electromate.com); no manufacturer-domain ER page was found in this session's searches [EM] Nidec Drive Technology's current cycloidal line is KINEX. Recorded as: **no verifiable manufacturer numeric source found this session** for either line; both are gearhead-only regardless.

## 4. Harmonic classes

### 4.1 FHA-C hollow-shaft servo actuators [EM] manufacturer actuator, driver external, speed-barred at 12 rad/s

Publisher: Harmonic Drive AG / Harmonic Drive LLC. Sources: manufacturer product page https://harmonicdrive.de/en/products/servo-actuators-with-hollow-shaft/fha-c.html and Engineering Data PDF ED_FHA_C_E_1018853_11_2019_V03 (direct PDF fetch {BT}content_too_large{BT}; tables search-extracted).
Verbatim (manufacturer): four sizes 17C/25C/32C/40C, ratios 50/100/160, maximum torque range **39[EN]823 Nm**, maximum output speed range **22[EN]96 rpm** across the fetched table variants (per-size excerpts: nmax 80/40/25 rpm and 70/35/22 rpm for the two voltage variants in the Engineering Data tables); **continuous stall torque T0** up to **354 Nm** in the largest fetched variant columns (73/151/232 Nm and 122/256/354 Nm sequences for sizes 17/25/32 in the two variants). Limitations: T0 is a **stall** (zero-speed) rating [EM] torque at 38.2 rpm or 114.6 rpm output was not present in fetched excerpts (torque[EN]speed curves not numerically extracted this session, gap); per-size mass mapping was not reliably present in excerpts (gap); the servo controller is a separate unit ("servo controller available" for the FHA-C family on the manufacturer site) [EM] FHA-C is therefore **not complete (driver external)** and never FIT. Decisive arithmetic regardless: **nmax ≤96 rpm < 114.6 rpm**, so R3 fails for every 12 rad/s group (hip_yaw, ankle_pitch, hip_roll, hip/knee_pitch) at any torque. For waist_yaw, size 17C nmax (80[EN]96 rpm) clears 38.2 rpm on speed, but stall torque ≠ torque at 38.2 rpm, so waist cannot be closed either.

### 4.2 Harmonic CSG/CSF housed gearheads + frameless pairing [EM] gearhead-class evidence; G2 partially resolved

Ratings and input-speed limits are as fetched in B1 §4.3 (Harmonic Drive CSF & CSG catalog, Rev 20161027 excerpt; General Catalog). Recomputed required input speeds (computed): waist 38.2 rpm × ratio = **1910 / 3056 / 3820 rpm** at ratios 50/80/100; 12 rad/s 114.6 rpm × ratio = **5730 / 9167 / 11459 rpm**.

| Gearhead (B1 fetched rating) | Waist input (1910 @r50) | 12 rad/s input (5730 @r50) | Housed mass |
| --- | --- | --- | --- |
| CSG-32/50 (rated 99 Nm) | 1910 ≤ avg grease 3500 ✓ | 5730 > avg oil 4600 ✗ (≤ max oil 7000, conditional) | standard: **not fetched** from manufacturer page this session (gap); CSF-32-50-2UH-LW: **2.2 kg** (manufacturer page, fetched) |
| CSG-32/80 (rated 153 Nm) | 3056 ≤ avg grease 3500 ✓ | 9167 > max oil 7000 ✗ | as above |
| CSG-40/50 (rated 178 Nm) | 1910 ✓ | 5730 > max oil 5600 ✗ | CSG-40-50-2UH-LW: **3.5 kg** (manufacturer page, fetched); standard CSG-40-50-2UH mass not fetched from manufacturer text this session (gap) |
| CSG-40/80 (rated 268 Nm) | 3056 ≤ avg oil 3600 ✓ / grease 3000 ✗ | 9167 ✗ | as above |
**G2 status [EM] housed mass: PARTIALLY CLOSED.** Fetched this session from manufacturer product pages: CSF-32-50-2UH-LW mass **2.2 kg** (rated 76 Nm, average-torque limit 108 Nm, repeated peak 216 Nm, momentary 382 Nm on the same page) and CSG-40-50-2UH-LW mass **3.5 kg**. The standard (non-LW) CSG-32/CSG-40 housed masses were not present in fetched manufacturer excerpts (the manufacturer's "30% lighter" LW statement is a ratio claim, not a per-size standard mass, and is not converted into one here). Even the gearhead alone busts R4 at several children (computed): CSG-40-LW 3.5 kg = 467% of {BT}ankle_link{BT} (0.7 kg), 389% of {BT}hip_roll_link{BT}/{BT}hip_yaw_link{BT} (0.9 kg), 88% of {BT}thigh_link{BT} (4.0 kg) [EM] before any motor or driver is added. CSF-32-LW 2.2 kg = 244% of {BT}hip_yaw_link{BT}, 314% of {BT}ankle_link{BT}, 29% of {BT}torso_link{BT}.

**G2 status [EM] efficiency: UNRESOLVED.** No numeric gearhead efficiency (vs load torque/input speed) was present in the fetched manufacturer excerpts this session; the catalogs present efficiency graphically/by definition in sections not extracted numerically. Per discipline, **no η value is invented and no motor-torque × ratio × η computation is completed**. What can be stated without η: the endpoint-power screen (§1, §4.2 pairing below) and the input-speed checks above.
**Frameless pairing screen (fetched numbers only).** The only frameless motor with fetched continuous data in B1 §4.2 is Kollmorgen TBM(S)-12955-A (continuous stall 10.4 Nm, peak stall 36.2 Nm, rated continuous power 920 W at 100 V variant [EM] B1 fetched). Endpoint output powers are waist 240 W, hip_yaw 720 W, ankle 1200 W, hip_roll 1440 W, hip/knee 1800 W. Even at η = 1 (unattainable bound, stated as a bound only), a 920 W continuous-power motor cannot supply the ankle/hip_roll/hip-knee endpoints; hip_yaw (720 W) would leave only 200 W for all losses. Stall torque is not torque at the required input speeds (1910[EN]5730 rpm), and the motor's torque at those speeds was not fetched. **Pairing verdict: GAP for all groups** (efficiency unresolved, motor torque-at-speed unresolved, driver pairing unresolved, combined mass [EM] motor 4.05 kg (§6/G9) + gearhead 2.2[EN]3.5 kg before driver/housing [EM] already exceeds R4 at every child except torso/thigh as computed in §5 notes).

## 5. Per-group verdicts (R1∧R2∧R3∧R4, complete candidates only)

Best fetched complete candidate per rule is shown. Mass % computed against the group's child link(s) (B1 §1 masses; worst child decides R4 where two children share a group).

| Group (req. torque / speed) | Closest complete candidates (rated @ rated speed; peak; mass) | R1 | R2 | R3 | R4 | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| waist_yaw 60 Nm / 4 rad/s (child torso 7.5 kg) | AKH70-48: 74@28rpm; 222; 1.396 kg | ✓ 74≥60 | ✓ | **✗ 28<38.2 rpm (no-load 35<38.2 too)** | ✓ 18.6% | **GAP (R3)** [EM] torque+mass pass, speed fails outright |
| | AK80-64 at 48V: 48@48rpm; 120; 0.850 kg | ✗ 48<60 | ✓ | ✓ 48≥38.2 | ✓ 11.3% | GAP (R1) |
| | RS04: 40@167rpm; 120; 1.420 kg | ✗ | ✓ | ✓ | ✓ 18.9% (heatsink caveat) | GAP (R1) |
| hip_yaw 60 Nm / 12 rad/s (child 0.9 kg) | AKH70-48 (as above) | ✓ | ✓ | ✗ 28 rpm vs 114.6 required | ✗ 155% | **GAP (R3, R4)** |
| | RS04: 40@167rpm | ✗ | ✓ | ✓ 167≥114.6 | ✗ 158% | GAP (R1, R4) |
| | AK10-9: 18@235rpm; 53; 0.940 kg | ✗ | ✗ 53<60 | ✓ | ✗ 104% | GAP (R1, R2, R4) |
| ankle_pitch 100 Nm / 12 rad/s (child 0.7 kg) | AKH70-48: 74 Nm continuous (max fetched) | **✗ 74<100** | ✓ 222 | ✗ | ✗ 199% | **GAP (R1, R3, R4)** |
| | RS04 / DM-J10010: 40 Nm continuous | ✗ | ✓ 120 / 150 | ✓ RS04 / ✗ DM (100<114.6 rated) | ✗ RS04 203% / DM mass gap | GAP (R1, R4) |
| hip_roll 120 Nm / 12 rad/s (child 0.9 kg) | AKH70-48 | **✗ 74<120** | ✓ 222 | ✗ | ✗ 155% | **GAP (R1, R3, R4)** |
| | RS04 / DM-J10010 | ✗ 40<120 | ✓ 120 (=) / 150 | ✓ / ✗ | ✗ / gap | GAP (R1, R4) |
| hip_pitch + knee_pitch 150 Nm / 12 rad/s (children thigh 4.0 / shin 3.2 kg) | AKH70-48 | **✗ 74<150** | ✓ 222 | ✗ 28<114.6 | ✓ 34.9% / 43.6% | **GAP (R1, R3)** [EM] mass passes here, torque-at-speed does not exist |
| | DM-J10010: peak 150 Nm | ✗ 40<150 | ✓ 150 (=) | ✗ rated 100<114.6 | mass gap | GAP (R1, R3) [EM] peak-exactly-at-requirement does not close R1 |

**Counts: FIT 0/5 target group-rows (waist_yaw, hip_yaw, ankle_pitch, hip_roll, hip/knee_pitch); GAP 5/5.** No fetched complete actuator satisfies R1∧R3 simultaneously for any ≥60 Nm group. This is a statement about fetched manufacturer sources this session, class by class (§7), not a claim that no such product exists anywhere.

Gearhead/actuator-class notes (never FIT): Harmonic CSG torque capacity covers 60 Nm at waist speeds (CSG-32/50 input 1910 rpm ✓) and 100[EN]150 Nm on torque alone, but 12 rad/s input speeds exceed CSG-40 maxima and CSG-32 average limits (§4.2); TwinSpin TS110/TS140 ratio-33 capacity covers waist speed (1261 rpm ≤ rated 2000) but not 12 rad/s (3782 > max); DriveSpin DS110/DS140 rated output speeds (29.9/29.0 rpm) fail even waist R3 and lack integrated drivers; FHA-C nmax ≤96 rpm fails all 12 rad/s groups.

System-mass note (B1 G10 accounting unchanged): 47.30 kg of link masses against the 55 kg budget leave 7.7 kg for all actuators+sensors+battery+wiring *if* link masses are structure-only [EM] an intent config does not state (B1 §3). Since no candidate passes R1∧R3 for any target group, no all-joint assignment exists to charge; per-joint masses above (0.75[EN]1.42 kg for the closest complete units, 2.2[EN]3.5 kg gearhead-only before motor/driver) are the binding figures until a qualifying candidate is fetched. The AKH70-48's 1.396 kg would additionally fail R4 at hip_yaw/ankle/hip_roll children even if its speed passed.

## 6. B1 gap resolutions in this session's scope

- **G9 (Kollmorgen TBM 129-frame mass/inertia): CLOSED.** Manufacturer selection guide (https://www.kollmorgen.com/sites/default/files/Kollmorgen_TBM_Frameless_Motor_Selection_Guide.pdf, search-extracted; direct fetch {BT}content_too_large{BT}): TBM(S)-12913 / -12941 / -12955 [EM] **weight 1.32 / 3.17 / 4.05 kg**; **rotor inertia Jm 2.71E-04 / 7.21E-04 / 9.37E-04 kg·m²**. Documentation discrepancy recorded: a CN-hosted revision of the same guide lists 3.25 / 4.15 kg for the two larger frames; the EN manufacturer-direct guide values above are used as primary (the 100 g difference changes no verdict [EM] the frame is already R4-infeasible at ankle/hip children per §4.2). Driver pairing for TBM remains open (not a G9 item).
- **G2 (Harmonic housed mass / efficiency): PARTIALLY CLOSED** [EM] see §4.2. Housed LW masses fetched (CSF-32-50-2UH-LW 2.2 kg; CSG-40-50-2UH-LW 3.5 kg, manufacturer product pages). Standard CSG-32-50-2UH housed mass: not fetched from manufacturer text this session (gap). Efficiency: unresolved (no numeric η fetched). Motor pairing/thermal: unresolved.
- **G1 (≥20 Nm continuous complete actuators, B1): NOT CLOSED, narrowed.** Continuous torque ≥60 Nm now has a fetched complete instance (AKH70-48, 74 Nm), but at 28 rpm rated / 35 rpm no-load it fails R3 for every group ≥ waist_yaw. The open problem is now precisely stated: **continuous torque and rated speed at the config endpoint in one complete unit** (≥60 Nm at ≥38.2 rpm for waist; ≥60/100/120/150 Nm at ≥114.6 rpm for the leg groups). No fetched source supports such a candidate yet.
- New gaps recorded this session (do not expand scope): peak-torque duration/thermal limits unstated for CubeMars AKH/AK80-64/AK60-39, RobStride RS04, Damiao DM-J10010-2EC; Damiao mass/dimensions/encoder resolutions; DriveSpin mass/voltage/encoder/driver details; FHA-C torque-at-speed and per-size masses; KINEX numeric frame rows.

## 7. Classes with no verifiable manufacturer source / no qualifying candidate

| Class attempted | Manufacturer sources attempted | Outcome |
| --- | --- | --- |
| Larger CubeMars AK/AKM integrated units | cubemars.com AK/AKH/AKA product pages, product-search table, catalog PDF, driver-board page | **Fetched.** Max continuous = AKH70-48 74 Nm @28 rpm (fails R3 everywhere ≥waist). No "AKM" complete-actuator line found on the manufacturer site this session (AKM search returned only AK-series pages); AKA60-6 fetched at 3 Nm rated / 9 Nm peak [EM] dominated. |
| Harmonic Drive CSF/CSG + frameless pairings | harmonicdrive.net/.de catalogs + product pages; Kollmorgen TBM guide | Gearhead ratings + LW housed masses fetched; efficiency and motor-at-speed pairing **not fetched** → pairing GAP (not "no source", but no completable source). |
| Cycloidal complete servo actuator (motor+gear+driver as sold) | SPINEA DriveSpin/TwinSpin (spinea.com); Sumitomo Cyclo 6000 (us./assets.sumitomodrive.com); Nidec KINEX EH (nidec-dtc.com); Shimpo ER (distributor only) | **No verifiable complete candidate.** DriveSpin = motor+gear, driver external, rated output ≤29.9 rpm. Cyclo 6000 = induction gearmotor. KINEX = gearhead-only, numeric rows not fetched. ER = no manufacturer page found. |
| Integrated humanoid-joint actuator lines (Unitree / RobStride / Damiao class) | unitree.com + support.unitree.com; robstride.com + manual PDFs; damiaokeji.com + official manual | **Fetched, all below R1.** Unitree GO-M8010-6: 23.7 Nm *maximum* (no continuous rating). RobStride ceiling RS04: 40 Nm continuous. Damiao ceiling DM-J10010-2EC: 40 Nm continuous (manufacturer page). Whole-robot torque marketing (Unitree G1/H1) rejected as non-datasheet evidence. |

## Appendix A [EM] Fetch log (30 December 2026)

Direct fetches with outcomes (failures recorded, not retried silently; search-extraction of the same manufacturer URL used where noted, per B1 precedent):

- https://www.cubemars.com/categorys/ak-series-robotic-actuator and …/product/ak10-9-v3-0-kv60-robotic-actuator.html [EM] verdict {BT}authentication_required{BT}. Evidence instead from search-indexed manufacturer page text (same URLs; AKH70-48, AK80-64, AK60-39, AK10-9 tables consistent across EN/CN/RU/FR/ES/KR locales) and manufacturer catalog/driver PDFs (img.cubemars.com, cubemars.com/images/file/20260205/cubemars-product-catalog.pdf, driver-board product page).
- https://www.kollmorgen.com/sites/default/files/Kollmorgen_TBM_Frameless_Motor_Selection_Guide.pdf [EM] verdict {BT}content_too_large{BT}. Evidence from manufacturer PDF text via search extraction (129-frame weights/inertias §6/G9).
- https://harmonicdrive.de/fileadmin/Downloads/Produkte/Projektierungsanleitungen/ED_FHA_C_E_1018853_11_2019_V03.pdf [EM] verdict {BT}content_too_large{BT}. Evidence from the same PDF + harmonicdrive.de FHA-C product page via search extraction (§4.1 ranges).
- https://www.harmonicdrive.net/products/gear-units/gear-units/csf-2uh-lw/csf-32-50-2uh-lw [EM] verdict {BT}not_found{BT} (HTTP 404 on direct fetch). Evidence from search-indexed manufacturer product-page text (same URL: rated/average/repeated/momentary torques + mass 2.2 kg) and the CSG-40-50-2UH-LW manufacturer page (mass 3.5 kg).
- https://spinea.com/en/products/twinspin/t-series [EM] verdict {BT}success{BT} (direct fetch). https://spinea.com/en/products/drivespin/standard/ds110 [EM] verdict {BT}blocked{BT} (challenge marker); evidence from search-indexed manufacturer page/catalog text (same URLs).
- https://www.nidec-dtc.com/product/eh-series-type-n/ [EM] verdict {BT}blocked{BT} (challenge marker). Evidence limited to search-indexed manufacturer catalog/page text (§3.4); no numeric frame row captured.
- https://www.unitree.com/g1 [EM] verdict {BT}success{BT} (direct fetch; whole-robot page, rejected as actuator evidence per §2.7). GO-M8010-6 evidence from manufacturer product/support pages via search extraction.
- https://damiaokeji.com/?c=show&id=107 [EM] verdict {BT}success{BT} (direct fetch; rated/peak torque, dual encoders, integrated driver in text; parameter table is an image → speed/mass gap as stated in §2.6).
- https://img.cubemars.com/products/cubemars-product-parameter/AK60-39-V3.0-datasheets.pdf [EM] verdict {BT}route_coverage_incomplete{BT}; product-page table used instead (consistent across locales).

Successful manufacturer fetches relied on: CubeMars AKH70-48/AK80-64/AK60-39/AK10-9 product tables + catalog + driver-board page; RobStride RS04 product page + manual PDF (robstride.com/assets); Damiao manufacturer page + official manual PDF; Unitree GO-M8010-6 manufacturer/support pages; SPINEA TwinSpin T-series page (direct) + DriveSpin DS110/DS140 manufacturer tables; Harmonic Drive FHA-C page + Engineering Data tables, CSF/CSG LW product pages (search-indexed), B1-fetched CSF/CSG catalog ratings; Kollmorgen TBM selection guide (search-extracted); Sumitomo Cyclo 6000 catalog scope (search-extracted); Nidec KINEX catalog definition text (search-extracted).

## Appendix B [EM] Arithmetic conventions (as B1 Appendix B)

- Complete integrated actuators (CubeMars AK/AKH, RobStride RS, Damiao DM-J, Unitree GO): manufacturer-stated rated/peak torque **is** output torque (internal gearing included) [EM] no ratio×efficiency multiplication applied.
- Gearhead-only candidates: no output-torque computation completed (efficiency unfetched, §4.2); only required input speed = output rpm × ratio checked against manufacturer rated/max/average input-speed limits, and housed mass checked under R4.
- Speed: {BT}rpm = rad/s × 60/(2π){BT}; waist 4 rad/s = 38.2 rpm, 12 rad/s = 114.6 rpm. Rated output speed of geared actuators computed as rated input speed ÷ ratio where the manufacturer states input speed (DriveSpin).
- Mass %: candidate mass ÷ child-link {BT}mass_kg{BT} (B1 §1). Endpoint power: {BT}torque_max × velocity_max{BT} (screen only, §1/§4.2).
- All conversions, percentages, input-speed products, and power cross-checks were computed by script this session and cross-checked against manufacturer-listed powers where available (AKH70-48 217 W exact; AK60-39 176 W exact; RS04 700 W exact; AK80-64 listed 220 W vs computed 241 W at the 48 V point [EM] discrepancy recorded in §2.2).
