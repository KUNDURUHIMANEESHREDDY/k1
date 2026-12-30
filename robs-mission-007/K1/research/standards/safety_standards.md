# K1 research record — Applicable machinery / robot safety standards

## Scope and method note

This record documents applicable machinery and robot-safety standards relevant to ATLAS-01 test design. Every standard ID, title, publisher, publication date, and URL below was verified against a live authoritative source (ISO catalogue, IEC webstore, BIS standards portal, Gazette of India) before inclusion. No standard ID, clause reference, date, URL, or parameter has been guessed or fabricated.

Where a full standard text is paywalled or not directly accessible, that is stated; extracted parameters come only from publicly visible catalogue entries, abstracts, scope text, and BIS/Gazette listings — no claim is made of having read the full document text.

These are research records documenting applicability only. They are not compliance evidence, and no ATLAS-01 conformance to any standard is claimed.

Conventions applied:
- `requirements/atlas01_config.json` is the single source of truth for robot numbers; no robot numbers appear in this file.
- A simulation is not physical validation.
- No fabricated hardware measurements; every parameter is classified by its source basis.

Evidence tier: all entries are published standards (identity, title, date, and scope verified from public catalogue entries); none are measured or derived.

## 1. Machinery risk assessment — ISO 12100:2010

### Source identification

| Field | Value |
| --- | --- |
| Standard name | Safety of machinery — General principles for design — Risk assessment and risk reduction |
| Document / version identifier | ISO 12100:2010 (Edition 1) |
| Publisher | International Organization for Standardization (ISO) |
| Publication date | 2010-11 |
| Original URL | https://www.iso.org/standard/51528.html |
| Source type | International standard; Type A (basic) machinery safety standard; ISO/TC 199; ICS 13.110 |

### Relevant extracted parameters (verbatim from public ISO catalogue scope)

- "specifies basic terminology, principles and a methodology for achieving safety in the design of machinery"
- "principles of risk assessment and risk reduction ... procedures ... for identifying hazards and estimating and evaluating risks during relevant phases of the machine life cycle ... documentation and verification of the risk assessment and risk reduction process"
- "intended to be used as a basis for the preparation of type-B or type-C safety standards"
- "does not deal with risk and/or damage to domestic animals, property or the environment"
- Catalogue status: Published; last reviewed and confirmed in 2022; stage 90.92 "International Standard to be revised" (revision under way).

### Applicability to ATLAS-01

ATLAS-01 is a bipedal humanoid configuration (per `requirements/atlas01_config.json`) and a digital prototype with no hardware. As a machine that performs physical tasks, ATLAS-01's design would be framed by machinery risk assessment under the Type-A methodology of ISO 12100:2010. Applicability is methodological: the hazard-identification → risk-estimation → risk-evaluation → risk-reduction process, and the three-step risk-reduction order (inherently safe design → safeguarding/complementary protective measures → information for use), structure how ATLAS-01 hazard analysis and safety test design should proceed. No numeric thresholds are extracted or applied; no robot numbers appear in this record.

### Confidence and limitations

- Confidence: ID, title, publisher, date (2010-11), and scope verified from the public ISO catalogue entry (iso.org/standard/51528.html).
- Limitations: full document text is paywalled on iso.org (preview/abstract only); no clause-level content is claimed. Type-A standard gives methodology, not product-specific safety requirements or numeric limits. ATLAS-01 has no hardware, so risk reduction cannot be physically verified against this standard.
- Evidence tier: published.

### Reason for inclusion

Task-listed machinery risk-assessment family; establishes the foundational risk-assessment methodology referenced by ATLAS-01 hazard analysis and safety test design.

## 2. Industrial robot safety — ISO 10218-1:2025 and ISO 10218-2:2025

### Source identification

| Field | Value |
| --- | --- |
| Standard name | Robotics — Safety requirements — Part 1: Industrial robots (ISO 10218-1:2025, Edition 3); Robotics — Safety requirements — Part 2: Industrial robot applications and robot cells (ISO 10218-2:2025, Edition 2) |
| Document / version identifier | ISO 10218-1:2025; ISO 10218-2:2025 |
| Publisher | International Organization for Standardization (ISO) |
| Publication date | 2025-02 (both parts) |
| Original URL | https://www.iso.org/standard/73933.html (Part 1); https://www.iso.org/standard/73934.html (Part 2) |
| Source type | International standard; Type C robot safety standard; ISO/TC 299 |

### Relevant extracted parameters (from public ISO catalogue / summary entries)

- Part 1 addresses the robot as (partly completed) machinery; safety requirements for inherently safe design, risk reduction measures, and information for use (type-C, manufacturer-facing; robot supplied to integrator).
- Part 2 specifies requirements for integration of industrial robot applications and industrial robot cells: design, integration, commissioning, operation, maintenance, decommissioning, and disposal; integration of machines and components; information for use (integrator-facing).
- Part 1 not applicable to: underwater, law enforcement, military (defence) uses (per scope summary).
- The 2025 editions replace ISO 10218-1:2011 and ISO 10218-2:2011; US adoption: ANSI/A3 R15.06-2025; EU: EN ISO 10218-1:2025 / EN ISO 10218-2:2025.

### Applicability to ATLAS-01

ATLAS-01 is a bipedal humanoid, not an industrial robot installed in a fenced cell; ISO 10218 explicitly scopes industrial-robot manufacture and industrial application/cell integration. Applicability is reference/directional only: the standard's structure (inherently safe design, risk reduction, information for use) informs how ATLAS-01 safety requirements could be organized, and it becomes directly relevant only if ATLAS-01 is deployed in an industrial setting. No numeric thresholds extracted; no robot numbers in this record.

### Confidence and limitations

- Confidence: IDs, titles, dates (2025-02), and URLs verified from the public ISO catalogue entries (iso.org/standard/73933.html, /73934.html).
- Limitations: full document texts are paywalled (preview/abstract only); scope notes taken from catalogue summaries, not full text. Type C standard addresses industrial-robot contexts; ATLAS-01's humanoid/service orientation falls outside its primary scope.
- Evidence tier: published.

### Reason for inclusion

Task-listed industrial robot safety family (Part 1 / Part 2 pattern); documents the dominant international industrial-robot safety requirements as a structural reference.

## 3. Safety-related control systems — ISO 13849-1:2023 and IEC 62061:2021+A1:2024+A2:2026

### Source identification

| Field | Value |
| --- | --- |
| Standard name | Safety of machinery — Safety-related parts of control systems — Part 1: General principles for design (ISO 13849-1:2023); Safety of machinery — Functional safety of safety-related electrical, electronic and programmable electronic control systems (IEC 62061:2021 + AMD1:2024 + AMD2:2026) |
| Document / version identifier | ISO 13849-1:2023 (Edition 2, supersedes :2015); IEC 62061:2021+AMD1:2024+AMD2:2026 (Edition 1 consolidated) |
| Publisher | ISO (ISO 13849-1); IEC (IEC 62061) |
| Publication date | ISO 13849-1:2023: 2023-04; IEC 62061:2021: 2021 (Edition 1); amendments AMD1:2024, AMD2:2026 per IEC webstore |
| Original URL | https://www.iso.org/standard/73481.html (ISO 13849-1:2023); https://webstore.iec.ch/en/publication/112847 (IEC 62061 consolidated) |
| Source type | International standards (ISO/IEC); machinery-sector functional-safety standards |

### Relevant extracted parameters (verbatim from public catalogue / webstore abstracts)

- ISO 13849-1:2023: "specifies a methodology and provides related requirements, recommendations and guidance for the design and integration of safety-related parts of control systems (SRP/CS) that perform safety functions, including the design of software"; "applies to SRP/CS for high demand and continuous modes of operation ... This document does not apply to low demand mode of operation"; "does not specify the safety functions or required performance levels (PLr) that are to be used in particular applications".
- IEC 62061:2021+A1+A2: "specifies requirements and makes recommendations for the design, integration and validation of safety-related control systems (SCS) for machines"; "a machinery sector specific standard within the framework of IEC 61508 (all parts)"; concerned with functional safety requirements intended to reduce the risk of hazardous situations; assigns required safety integrity for each safety function and enables design of the SCS appropriate to the assigned safety function(s).

### Applicability to ATLAS-01

If ATLAS-01 implements safety functions (e.g., protective stop, emergency stop, enabling-device behavior), the safety-related parts of its control system would be designed/assessed under this methodology: PL (ISO 13849-1) or SIL (IEC 62061) assignment per safety function, high/continuous demand mode. Applicable to control-system safety design only; ATLAS-01 has no hardware, so no SIL/PL claims or verification are possible at this stage. No robot numbers in this record.

### Confidence and limitations

- Confidence: IDs, titles, publishers, dates, and URLs verified from public ISO catalogue (iso.org/standard/73481.html) and IEC webstore (publication 112847).
- Limitations: full document texts are paywalled/not directly accessible; abstract content only. IEC 62061 covers high/continuous demand (not low demand — see IEC 61508 family); no application-specific PLr/SIL values are extracted.
- Evidence tier: published.

### Reason for inclusion

Task-listed safety-related control-systems family; documents the two principal international functional-safety methodologies for machine control systems relevant to ATLAS-01 safety-function design.

## 4. Personal care robot safety — ISO 13482:2014

### Source identification

| Field | Value |
| --- | --- |
| Standard name | Robots and robotic devices — Safety requirements for personal care robots |
| Document / version identifier | ISO 13482:2014 (Edition 1; last reviewed and confirmed in 2020; expected to be replaced by ISO 13482 Edition 2, under publication) |
| Publisher | International Organization for Standardization (ISO) |
| Publication date | 2014-02 |
| Original URL | https://www.iso.org/standard/53820.html |
| Source type | International standard; Type C robot safety standard; ISO/TC 299 |

### Relevant extracted parameters (verbatim from public ISO catalogue scope)

- "specifies requirements and guidelines for the inherently safe design, protective measures, and information for use of personal care robots"
- Three robot types covered: mobile servant robot; physical assistant robot; person carrier robot
- "covers human-robot physical contact applications"
- "limited to earthbound robots"
- Does not apply to: robots travelling faster than 20 km/h; robot toys; water-borne robots and flying robots; industrial robots (covered by ISO 10218); robots as medical devices; military or public force application robots

### Applicability to ATLAS-01

ATLAS-01 is a bipedal humanoid; if intended for personal/service use in physical proximity or contact with people, ISO 13482:2014's hazard categories (forces applied to the body, continuous contact, cooperative contact), protective-stop concepts, and environmental considerations (snow, dust, water, slopes, steps, uneven ground, temperature/humidity changes) are directionally relevant. Applicability is conditional on intended use; ATLAS-01 is not asserted to be a personal care robot. No numeric thresholds extracted; no robot numbers in this record.

### Confidence and limitations

- Confidence: ID, title, publisher, date (2014-02), and scope verified from the public ISO catalogue entry (iso.org/standard/53820.html); edition-2 replacement status noted from same catalogue entry.
- Limitations: full document text is paywalled (preview only); scope exclusions taken from catalogue abstract. Edition 2 under publication may change content; this record is based on the current confirmed Edition 1.
- Evidence tier: published.

### Reason for inclusion

Task-listed personal care robot safety family (where applicable); documents safety requirements for robots in physical contact with people, the closest international Type C standard to a humanoid such as ATLAS-01.

## 5. Safety testing methods — ISO/TR 23482-1:2020

### Source identification

| Field | Value |
| --- | --- |
| Standard name | Robotics — Application of ISO 13482 — Part 1: Safety-related test methods |
| Document / version identifier | ISO/TR 23482-1:2020 |
| Publisher | International Organization for Standardization (ISO) |
| Publication date | 2020-02-28 |
| Original URL | https://www.iso.org/standard/71564.html |
| Source type | International standard (technical report); ISO/TC 299 |

### Relevant extracted parameters (verbatim from public ISO catalogue scope)

- "describes methods that can be used to test personal care robots in terms of safety requirements defined in ISO 13482"; target robots identical to those of ISO 13482
- "The manufacturer determines the required tests and appropriate testing parameters based on a risk assessment of the robot's design and usage"
- "Not all test methods are applicable to all robot types. Test methods labelled 'universal' are applicable to all personal care robots"
- Test structure per method: test conditions, selection of test samples, test report
- Covered areas: physical hazard characteristics, endurance characteristics, static stability, and reliability of autonomous decisions and actions

### Applicability to ATLAS-01

ISO/TR 23482-1:2020 is a methodological reference for structuring ATLAS-01 safety tests: risk-assessment-driven test selection, universal vs. robot-type-specific tests, and standardized test reports. It is applicable only derivatively (through ISO 13482's target robot classes); ATLAS-01 is a humanoid digital prototype with no hardware, so no test execution or pass/fail criteria are claimed. No robot numbers in this record.

### Confidence and limitations

- Confidence: ID, title, publisher, date (2020-02-28), and scope verified from the public ISO catalogue entry (iso.org/standard/71564.html).
- Limitations: full document text is paywalled (preview only); this is a technical report (guidance), not a normative test standard with fixed pass/fail limits.
- Evidence tier: published.

### Reason for inclusion

Task-listed safety testing methods family; documents ISO safety-related robot test methods as a reference for ATLAS-01 safety test design.

## 6. Indian standards and environmental conditions (BIS)

ATLAS-01 applicability of Indian standards is conditional on deployment/operation in India. Entries below were verified against the Bureau of Indian Standards standards portal (standards.bis.gov.in) and Gazette of India notifications.

### 6.1 IS 10218 (Part 1):2025 — Robotics safety requirements: Part 1 Industrial robots

| Field | Value |
| --- | --- |
| Document / version identifier | IS 10218 (Part 1):2025 (adopts ISO 10218-1:2025) |
| Publisher | Bureau of Indian Standards (BIS); Technical Committee PGD 18 — Industrial Automation Systems And Robotics |
| Publication date | 2025 (Gazette of India notification HQ-PUB013/1/2020-PUB-BIS, 2025) |
| Original URL | https://standards.bis.gov.in/ ; https://egazette.gov.in/WriteReadData/2025/265603.pdf |
| Source type | National standard (India); identical adoption under single numbering |

- Relevant extracted parameters: title/scope per BIS listing — robotics safety requirements, Part 1 industrial robots (no parameter values extracted from paywalled full text)
- Applicability to ATLAS-01: applies to ATLAS-01 only if deployed/operated in India as an industrial robot; otherwise reference only
- Confidence and limitations: IS number and title verified via Gazette of India notification and BIS portal; full text not directly accessible
- Evidence tier: published
- Reason for inclusion: national adoption of the task-listed industrial robot safety standard

### 6.2 IS 10218 (Part 2):2025 — Robotics safety requirements: Part 2 Industrial robot applications and robot cells

| Field | Value |
| --- | --- |
| Document / version identifier | IS 10218 (Part 2):2025 (adopts ISO 10218-2:2025) |
| Publisher | BIS; Technical Committee PGD 18 — Industrial Automation Systems And Robotics |
| Publication date | 2025 (Gazette of India notification HQ-PUB013/1/2020-PUB-BIS, 2025) |
| Original URL | https://standards.bis.gov.in/ ; https://egazette.gov.in/WriteReadData/2025/265293.pdf |
| Source type | National standard (India) |

- Relevant extracted parameters: per BIS listing — robotics safety requirements, Part 2 industrial robot applications and robot cells
- Applicability to ATLAS-01: integration/cell-level reference if ATLAS-01 deployed in India in an industrial setting
- Confidence and limitations: verified via Gazette and BIS portal; full text not directly accessible
- Evidence tier: published
- Reason for inclusion: national adoption of ISO 10218-2:2025

### 6.3 IS 196:2024 — Atmospheric conditions for testing

| Field | Value |
| --- | --- |
| Document / version identifier | IS 196:2024 |
| Publisher | BIS; Department PGD — Production And General Engineering Department; Technical Committee PGD 01 — Basic Standards |
| Publication date | 2024 (reviewed in 2024 per BIS portal) |
| Original URL | https://standards.bis.gov.in/ ; https://law.resource.org/pub/in/bis/S01/is.196.1966.pdf (historical edition text; current edition IS 196:2024 per BIS portal) |
| Source type | National standard (India) |

- Relevant extracted parameters (from IS 196 text): standard test atmosphere — temperature 27 °C, relative humidity 65 percent, air pressure 1013 mbar (760 mmHg); ambient range for testing — temperature 15 to 35 °C, relative humidity 45 to 75 percent, air pressure 860 to 1060 mbar; special cases up to 10 to 40 °C; tolerance classes normal (±2 °C / ±2 percent RH) and close (±1 °C / ±2 percent RH)
- Applicability to ATLAS-01: environmental test-condition reference if ATLAS-01 testing is performed in India under Indian standard atmospheric conditions; directional reference for test-environment control in ATLAS-01 test design
- Confidence and limitations: IS number/date verified via BIS portal ("IS 196:2024, Reviewed In: 2024"); parameter values extracted from the IS 196 text fetched from law.resource.org (the fetched text is the 1966 edition; current edition per BIS is 2024 — parameter values assumed stable but not verified against the 2024 edition directly)
- Evidence tier: published
- Reason for inclusion: Indian standard for atmospheric/environmental test conditions

### 6.4 IS 13736 (Part 1):2018 — Classification of environmental conditions: Part 1 environmental parameters and their severities

| Field | Value |
| --- | --- |
| Document / version identifier | IS 13736 (Part 1):2018 (First Revision; per BIS listing equivalence to IEC 60721-1:2002) |
| Publisher | BIS; Department LITD — Electronics And Information Technology Department; Technical Committee LITD 01 — Dependability And Environment Tests Of Components And Systems |
| Publication date | 2018 (reaffirmed Nov 2024 per BIS Programme of Work) |
| Original URL | https://standards.bis.gov.in/ |
| Source type | National standard (India); identical under dual numbering per BIS listing |

- Relevant extracted parameters: classifies environmental parameters and their severities (temperature, humidity, and related severities) per BIS listing; no numeric severity values extracted from paywalled text
- Applicability to ATLAS-01: environmental-condition severity classification reference if ATLAS-01 is tested/deployed in India
- Confidence and limitations: title, IS number, and BIS listing verified via BIS Programme of Work and standards portal; IEC equivalence year per BIS listing; full text not directly accessible
- Evidence tier: published
- Reason for inclusion: Indian standard classifying environmental conditions and severities

### 6.5 Environmental test methods via BIS portal (IEC 60068 adoptions)

| Field | Value |
| --- | --- |
| Document / version identifier | IEC 60068-2-6:2007 — Test Fc: Vibration (sinusoidal); IEC 60068-2-78:2012 — Test Cab: Damp heat, steady state (both listed on BIS portal as Environmental Testing adoptions, TC LITD 01) |
| Publisher | BIS adoptions of IEC standards; Technical Committee LITD 01 — Dependability And Environment Tests Of Components And Systems |
| Publication date | 2007 (vibration); 2012 (damp heat) per IEC/BIS listing |
| Original URL | https://standards.bis.gov.in/ |
| Source type | National standard (India); identical under dual numbering per BIS listing |

- Relevant extracted parameters: test identification only (Test Fc sinusoidal vibration; Test Cab steady-state damp heat); no severity values extracted (paywalled)
- Applicability to ATLAS-01: environmental test-method references for ATLAS-01 test design only if Indian test conditions apply
- Confidence and limitations: IEC IDs verified (iec.ch / BSI catalogue); BIS adoption listings verified on standards.bis.gov.in; IS numbers not independently confirmed beyond BIS portal listing text
- Evidence tier: published
- Reason for inclusion: Indian-adopted environmental test methods relevant to environmental test conditions

## Summary of evidence tiers

All standards above: tier = published (identity, title, date, and scope verified from public catalogue/portal entries; full texts paywalled/not directly accessible). None measured or derived.
