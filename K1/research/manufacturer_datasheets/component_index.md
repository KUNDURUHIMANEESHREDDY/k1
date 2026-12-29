# K1 research record — Manufacturer engineering datasheets (component index)

## Scope and conventions

This index records manufacturer-published datasheet values for the ATLAS-01 component classes (actuators/motors, gearboxes/bearings, batteries/power, IMUs/encoders, cameras/depth sensors, structural materials). It fills the "Manufacturer engineering datasheets" row (row 3) of `K1/research/coverage_report.md`, left empty in K1-T02 and untouched in K1-T03. Consumer: K1-T05 (coverage consolidation) and K1-M3 (engineering constraints database).

- Source discipline: manufacturer engineering datasheets only. Every value below is taken verbatim from a publisher-published datasheet with a cited document/version identifier and original URL. No AI-generated estimates, no measured values of ATLAS-01 hardware (ATLAS-01 has no hardware), and no derived values presented as observations.
- Evidence tier: all records below are tier "published" (value taken verbatim from an authoritative published source with a cited document/version identifier and original URL), per the legend in `K1/research/coverage_report.md`. Where a datasheet states min/typical/maximum or ±, that spread is the manufacturer-stated uncertainty; where no tolerance is stated, it is recorded as "not stated".
- Part numbers and model names are datasheet identifiers only. No supplier or part number is selected for ATLAS-01, and no conformance to any datasheet is claimed. Records document applicability only.
- Robot numbers: none. All ATLAS-01 robot numbers (dimensions, masses, limits, torques, inertias) live in `requirements/atlas01_config.json`; no such values appear in this file.
- Where a publication date could not be verified from the live source, it is left empty and not invented.

---

## 1. Actuators / motors

### 1.1 Maxon EC 45 flat brushless DC motor — example part 200142

| Field | Value |
| --- | --- |
| Publisher / manufacturer | maxon motor (maxon group), Sachseln, Switzerland |
| Publication date | not verifiable from the live source — left empty (not invented). Related maxon catalog pages carry "March 2021 edition / subject to change". |
| Document / version identifier | maxon catalog page EN-21-295, EC 45 flat series (Ø42.9 mm, brushless, 30 W); part number 200142 (12 V winding, with Hall sensors) |
| Original URL | https://www.maxongroup.com/maxon/view/product/200142 |
| Source type | Manufacturer engineering datasheet (manufacturer online product datasheet / catalog page) |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Nominal voltage: 12 V
- No-load speed: 4390 rpm; no-load current: 164 mA
- Nominal speed: 3050 rpm
- Nominal torque (max. continuous torque): 57.1 mNm
- Nominal current (max. continuous current): 2.16 A
- Stall torque: 263 mNm; stall current: 10.4 A
- Max. efficiency: 77%
- Terminal resistance (phase to phase): 1.16 Ω; terminal inductance: 0.403 mH
- Torque constant: 25.4 mNm/A; speed constant: 375 rpm/V
- Speed/torque gradient: 17.1 rpm/mNm
- Mechanical time constant: 16.6 ms
- Rotor inertia: 92.5 gcm²
- Weight: 75 g
- Pole pairs: 8; phases: 3
- Ambient temperature: −40…+100 °C; max. winding temperature: +125 °C; max. speed: 10000 rpm

**Uncertainty / tolerance:** all values are manufacturer datasheet ratings and characteristics; the fetched datasheet excerpt states no tolerance band for nominal torque, speed, current, efficiency, or other motor data. Values are typical/rated manufacturer characteristics under stated conditions, not measured values.

**Applicability to ATLAS-01:** representative of the brushless flat DC motor class (~Ø43 mm, ~30 W) used as a specification reference for joint-drive actuation. ATLAS-01 is a bipedal humanoid digital prototype with no hardware (per `requirements/atlas01_config.json`); this record documents the specification class and its applicability only. No supplier or part is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** high confidence that the values above are verbatim from the maxon product page; limitation: maxon online data is marked "subject to change" and may be revised, and the full PDF datasheet was not fetched in this session. ATLAS-01 has no hardware, so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published actuator specification baseline for the motor class as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

---

## 2. Gearboxes / bearings

### 2.1 Maxon GP 42 C planetary gearhead — example part 203118 (reduction 21:1)

| Field | Value |
| --- | --- |
| Publisher / manufacturer | maxon motor (maxon group), Sachseln, Switzerland |
| Publication date | catalog version 2025 (GP-42-C.pdf); exact publication date not verifiable from the live source — left empty (not invented) |
| Document / version identifier | maxon GP 42 C Ø42 mm, 3–15 Nm, Ceramic version; catalog page GP-42-C.pdf (Version 2025); example part number 203118 (reduction 21:1, absolute reduction 21/1, 2 stages) |
| Original URL | https://www.maxongroup.com/maxon/view/product/gear/planetary/gp42/203118 (catalog PDF: https://www.maxongroup.com/medias/sys_master/root/9406824972318/GP-42-C.pdf) |
| Source type | Manufacturer engineering datasheet (manufacturer gearhead catalog page and catalog PDF) |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Reduction: 21:1 (absolute reduction 21/1); number of stages: 2
- Max. motor shaft diameter: 10 mm
- Max. continuous torque: 7.5 Nm
- Max. intermittent torque (at gear output): 11.3 Nm
- Max. efficiency: 81%
- Average backlash (no load): 0.8°
- Mass inertia: 14 gcm²
- Gearhead length L1: 55.5 mm
- Max. transmittable power: 300 W continuous / 450 W intermittent
- Output bearing: ball bearing; radial play max. 0.06 mm (12 mm from flange); axial play max. 0.3 mm
- Max. radial load: 150 N (12 mm from flange); max. axial load (dynamic): 150 N; max. force for press fits: 300 N
- Max. continuous input speed: 8000 rpm; max. intermittent input speed: 8000 rpm
- Recommended temperature range: −40…+100 °C
- Weight: 360 g

**Uncertainty / tolerance:** all values are manufacturer datasheet ratings; the fetched excerpt states no tolerance band for continuous/intermittent torque, efficiency, or backlash. Values are manufacturer characteristics under stated conditions, not measured values.

**Applicability to ATLAS-01:** representative of the planetary gearhead class with integrated output ball bearing used as a specification reference for joint reduction. ATLAS-01 is a bipedal humanoid digital prototype with no hardware (per `requirements/atlas01_config.json`); this record documents the specification class and its applicability only. No supplier or part is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** high confidence that the values above are verbatim from the maxon product page/catalog; limitation: catalog data is versioned (Version 2025) and may be revised. ATLAS-01 has no hardware, so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published gearbox/output-bearing specification baseline as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

---

## 3. Batteries / power

### 3.1 Panasonic 18650 high-capacity cylindrical Li-ion cell

| Field | Value |
| --- | --- |
| Publisher / manufacturer | Panasonic Corporation / Sanyo |
| Publication date | issue date not verifiable from the live source — left empty (not invented) |
| Document / version identifier | Panasonic/Sanyo "Lithium Ion Battery Specification (Cylindrical Type)" for the 18650 high-capacity cylindrical cell; model name printed in the document (revision (a)); the specific alphanumeric cell-type identifier is masked in the fetched source and is not invented here |
| Original URL | https://www.18650batterystore.com/products/panasonic-ncr18650ga-ga6 (distributor page reproducing the Panasonic/Sanyo specification [1] with section-level citations, e.g. §5.2 capacity, §5.9 discharge current; Panasonic manufacturer original not directly accessible in this session). Cross-reference: Panasonic industrial battery catalog https://energy.panasonic.com/dam/master/pdf/en/catalog/Catalog_EN.pdf lists the cell (3450 mAh typical, 18.24 mm × 65.10 mm, 48.5 g). |
| Source type | Manufacturer engineering datasheet (cell specification), accessed via distributor reproduction |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Capacity: 3350 mAh minimum (0.67 A discharge at 25 °C); 3450 mAh typical ("Reference only"); 3300 mAh rated (0.67 A discharge at 20 °C)
- Nominal voltage: 3.6 V
- Charge voltage: 4.20 ± 0.03 V (charger must not exceed 4.23 V/cell); discharge end voltage: 2.5 V
- Standard charge: 1.675 A max., +10…+45 °C, 4.0 h
- Max. continuous discharge current: 10 A (0…+40 °C); 8 A when cycle life is considered
- AC impedance: < 38 mΩ at 1 kHz
- Weight: < 49.5 g (with tube)
- Dimensions: Ø 18.35 × 65.05 mm nominal (±0.15 mm diameter / ±0.25 mm height with shrink tube)
- Temperature: discharge −20…+60 °C; charge +10…+45 °C
- Energy: 12 Wh (UN38.3 watt-hour rating)

**Uncertainty / tolerance:** the datasheet states a capacity spread (3350 mAh minimum / 3300 mAh rated / 3450 mAh typical), charge voltage 4.20 ± 0.03 V, dimensional tolerances ±0.15 mm / ±0.25 mm, weight as a maximum (< 49.5 g), and impedance as a maximum (< 38 mΩ). No further tolerance bands are stated.

**Applicability to ATLAS-01:** representative of the 18650 cylindrical Li-ion cell class used as a specification reference for battery/power sizing. ATLAS-01 is a bipedal humanoid digital prototype with no hardware and no battery selected (per `requirements/atlas01_config.json`); this record documents the specification class and its applicability only. No supplier or part is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** values are quoted from the Panasonic/Sanyo cell specification [1] as reproduced with section-level citations; limitation: the manufacturer original on panasonic.com was not directly accessible in this session, and the accessed reproduction is a distributor page. Ratings are manufacturer specifications under stated conditions, not measured values; ATLAS-01 has no hardware, so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published battery cell specification baseline as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

---

## 4. IMUs / encoders

### 4.1 Bosch BNO055 9-axis absolute orientation sensor (IMU)

| Field | Value |
| --- | --- |
| Publisher / manufacturer | Bosch Sensortec GmbH, Reutlingen, Germany |
| Publication date | document release October 2021; document revision 1.8 |
| Document / version identifier | BST-BNO055-DS000-18, "BNO055 — Intelligent 9-axis absolute orientation sensor"; sales part number 0 273 141 209 |
| Original URL | https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bno055-ds000.pdf |
| Source type | Manufacturer engineering datasheet (PDF) |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Architecture: system-in-package integrating a triaxial 14-bit accelerometer, a triaxial 16-bit gyroscope with ±2000 °/s full-scale range, a triaxial geomagnetic sensor, and a 32-bit Cortex M0+ running Bosch BSX3.0 FusionLib
- Package: LGA-28, footprint 3.8 × 5.2 mm², height 1.13 mm (5.2 × 3.8 × 1.1 mm)
- Operating modes: CONFIGMODE, ACCONLY, MAGONLY, GYROONLY, ACCMAG, ACCGYRO, MAGGYRO, AMG, IMU, COMPASS, M4G, NDOF_FMC_OFF, NDOF
- Fused outputs: quaternion, Euler angles, rotation vector, linear acceleration, gravity, robust heading
- Standby current: 40 µA; acceleration measurement range (max.): ±16 g (per distributor specification summary)

**Uncertainty / tolerance:** full-scale ranges (±2000 °/s gyroscope, ±16 g accelerometer max.) are datasheet ranges; per-axis zero-rate offset, noise density, and accuracy values are not stated in the fetched excerpt.

**Applicability to ATLAS-01:** representative of the 9-axis IMU class used as a specification reference for torso/head orientation sensing (`requirements/atlas01_config.json` lists an IMU sensor class without hardware selection). ATLAS-01 is a bipedal humanoid digital prototype with no hardware (per `requirements/atlas01_config.json`); this record documents the specification class and its applicability only. No supplier or part is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** high confidence that the values above are verbatim from the Bosch Sensortec datasheet (BST-BNO055-DS000-18, rev 1.8, October 2021); limitation: the datasheet excerpt does not state per-axis accuracy/offset figures, and ATLAS-01 has no hardware so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published IMU specification baseline as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

### 4.2 Same Sky (formerly CUI Devices) AMT23 modular absolute encoder

| Field | Value |
| --- | --- |
| Publisher / manufacturer | Same Sky (formerly CUI Devices), USA |
| Publication date | not verifiable from the live source — left empty (not invented) |
| Document / version identifier | AMT23 series datasheet (amt23.pdf) — modular absolute encoder, 28 mm, 12/14-bit single-turn, SSI interface |
| Original URL | https://www.sameskydevices.com/product/resource/amt23.pdf |
| Source type | Manufacturer engineering datasheet (PDF) |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Resolution: 12-bit (4096 positions) or 14-bit (16384 positions), absolute, single-turn
- Accuracy: 0.2°
- Absolute position update rate: 25 µs (12-bit) / 100 µs (14-bit)
- Supply voltage: 3.8–5.5 V (typical 5 V); current consumption 16 mA with unloaded output
- Motor shaft length: 9 mm; motor shaft tolerance: NOM +0/−0.015 mm
- Weight: 15.7 g; axial play: ±0.3 mm
- Max. rotational speed: 8000 RPM (12-bit position resolution) / 4000 RPM (14-bit position resolution)
- Operating temperature: −40…+105 °C; interface: single-ended 3-wire Synchronous Serial Interface (SSI) with checksum bits

**Uncertainty / tolerance:** accuracy 0.2° stated; axial play ±0.3 mm stated; shaft tolerance +0/−0.015 mm stated.

**Applicability to ATLAS-01:** representative of the modular absolute encoder class used as a specification reference for motor/joint shaft position feedback. ATLAS-01 is a bipedal humanoid digital prototype with no hardware (per `requirements/atlas01_config.json`); this record documents the specification class and its applicability only. No supplier or part is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** high confidence that the values above are verbatim from the Same Sky AMT23 datasheet; limitation: publication date not verifiable and left empty; ATLAS-01 has no hardware so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published encoder specification baseline as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

---

## 5. Cameras / depth sensors

### 5.1 Intel RealSense Depth Camera D435i

| Field | Value |
| --- | --- |
| Publisher / manufacturer | Intel Corporation |
| Publication date | not verifiable from the live source — left empty (not invented) |
| Document / version identifier | Intel RealSense Depth Camera D435i product specifications; D435i variant includes an IMU; Intel RealSense D400 series family |
| Original URL | https://www.intel.com/content/www/us/en/products/sku/190004/intel-realsense-depth-camera-d435i/specifications.html (also https://www.intelrealsense.com/depth-camera-d435i) |
| Source type | Manufacturer engineering datasheet / product specifications (manufacturer) |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Depth technology: active IR stereo (stereoscopic)
- Minimum depth distance at max resolution: ~28 cm; ideal range: ~0.3–3 m
- Depth accuracy: <2% at 2 m (measured out of the factory)
- Depth field of view: 87° × 58° (horizontal × vertical); diagonal >90°
- Depth output: up to 1280 × 720 at up to 90 fps
- RGB: 1920 × 1080 at 30 fps, 2 MP, rolling shutter, FOV 69° × 42°
- IMU: included (6DoF); main components: RealSense Module D430 + RGB camera, RealSense Vision Processor D4
- Dimensions: 90 × 25 × 25 mm; connector: USB-C 3.1 Gen 1; mounting: one 1/4-20 UNC thread + two M3 threads
- Use environment: indoor/outdoor

**Uncertainty / tolerance:** depth accuracy <2% at 2 m is stated; field-of-view and minimum-depth tolerances are not stated in the intel.com excerpt.

**Applicability to ATLAS-01:** representative of the depth-camera-with-IMU class used as a specification reference for head-mounted perception sensing (`requirements/atlas01_config.json` lists camera sensors without hardware selection). ATLAS-01 is a bipedal humanoid digital prototype with no hardware (per `requirements/atlas01_config.json`); this record documents the specification class and its applicability only. No supplier or part is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** high confidence that the values above are verbatim from the Intel product specifications page; limitation: publication date not verifiable and left empty; some tolerances not stated in the excerpt; ATLAS-01 has no hardware so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published camera/depth-sensor specification baseline as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

---

## 6. Structural materials

### 6.1 Aluminum alloy 6061-T6

| Field | Value |
| --- | --- |
| Publisher / manufacturer | Alumeco ApS (Denmark), aluminum mill/stockist datasheet; alloy basis per EN / UNS designations (ASTM B209 / B221 by product form per related datasheets) |
| Publication date | not verifiable from the live source — left empty (not invented) |
| Document / version identifier | 6061 sheet/strip/plate datasheet; alloy EN AW-Al Mg1SiCu / 6061 / UNS A96061 / material no. 3.3211; heat-treatable alloy |
| Original URL | https://www.alumeco.nl/media/1p5lryc3/6061_sheet.pdf |
| Source type | Manufacturer/mill engineering datasheet (aluminum alloy datasheet) |

**Relevant extracted parameters (verbatim from source, manufacturer ratings with units)**

- Alloy: EN AW-Al Mg1SiCu / 6061 / UNS A96061 / material no. 3.3211; heat-treatable alloy; main usage: heavy-duty structures
- T6 temper, 0.4 ≤ t < 400 mm: tensile strength Rm min. 260–290 MPa; 0.2% yield strength Rp0.2 min. 220–240 MPa; elongation 6–10%
- Cross-check (typical values, not guaranteed minimums; VTECH technical data sheet TDS-...-B221 Rev A, ASTM B209 / B221, UNS A96061): ultimate tensile strength approx. 310 MPa; 0.2% yield strength approx. 276 MPa; elongation approx. 8–12%; hardness approx. 95 HB; density 2.70 g/cm³; elastic modulus 69 GPa; thermal conductivity 167 W/m·K; melting range 582–652 °C

**Uncertainty / tolerance:** strength is given as a minimum range by thickness (Rm min. 260–290 MPa; Rp0.2 min. 220–240 MPa); typical values (cross-check) are explicitly marked reference/typical and do not constitute guaranteed conformance values; certified values require a mill test report per ASTM B209.

**Applicability to ATLAS-01:** representative of the structural aluminum alloy class used as a specification reference for frame/link material. ATLAS-01 CAD material selection is out of scope for K1 and `requirements/atlas01_config.json` defines no structural material; this record documents the specification class and its applicability only. No supplier or material is selected for ATLAS-01; no conformance is claimed; no robot numbers appear in this section.

**Confidence and limitations:** high confidence that the Alumeco datasheet values above are verbatim from the manufacturer/mill datasheet; limitation: publication date not verifiable and left empty; the full physical-properties table (density, solidification range, electrical conductivity) was partially cut off in the fetched excerpt and is supplemented only by the labeled cross-check; ATLAS-01 has no hardware so no physical verification is possible; applicability is directional only.

**Evidence tier:** published

**Reason for inclusion:** establishes the manufacturer-published structural-material specification baseline as a reference input to K1-M3 engineering-constraints modeling; applicability reference only, no supplier selection.

---

## Summary (all six classes)

| # | Component class | Datasource (publisher / document) | Evidence tier |
| --- | --- | --- | --- |
| 1 | Actuators / motors | maxon — EC 45 flat catalog page EN-21-295, part 200142 | published |
| 2 | Gearboxes / bearings | maxon — GP 42 C catalog GP-42-C.pdf (Version 2025), part 203118 | published |
| 3 | Batteries / power | Panasonic / Sanyo — Li-ion cell specification, 18650 high-capacity cell (revision (a)) | published |
| 4a | IMUs | Bosch Sensortec — BST-BNO055-DS000-18, rev 1.8, October 2021 | published |
| 4b | Encoders | Same Sky (CUI Devices) — AMT23 series datasheet amt23.pdf | published |
| 5 | Cameras / depth sensors | Intel — RealSense Depth Camera D435i product specifications | published |
| 6 | Structural materials | Alumeco — 6061 sheet/strip/plate datasheet (EN AW-Al Mg1SiCu / UNS A96061) | published |
