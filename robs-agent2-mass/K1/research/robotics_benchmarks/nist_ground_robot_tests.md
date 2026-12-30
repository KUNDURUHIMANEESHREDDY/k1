# K1 research record — NIST ground-robot test methods

## Source identification

| Field | Value |
| --- | --- |
| Publisher | National Institute of Standards and Technology (NIST), Engineering Laboratory, Intelligent Systems Division |
| Publication date | Not verifiable from the live source (the NIST page renders Created/Updated dates only; left empty — not invented) |
| Document / version identifier | NIST web page "Ground Robot Tests" within the "Standard Test Methods for Response Robots" program. Standards developed via the ASTM International Committee on Homeland Security Applications; Response Robots (E54.09). Published ASTM test methods referenced by the program include ASTM E2829M-20 (Sustained Speed), ASTM E2830M-20 (Tasks with Grasped Sleds), ASTM E3310M-22 (Align Ground Contacts with Parallel Rails), ASTM E2826M-20 (Continuous Pitch/Roll Ramps), ASTM E2827M-20 (Crossing Pitch/Roll Ramps), ASTM E2828M-20 (Symmetric Stepfields), ASTM E2991M-17 (Gravel), ASTM E2992M-17 (Sand), ASTM E3349M-22 (K-Rails), ASTM E2801M-20 (Variable Gap Lengths), ASTM E2802M-21 (Variable Height Hurdles), ASTM E2803M-20 (Variable Incline Planes), ASTM E2804M-20 (Variable Stairs/Landings), ASTM E3311M-22 (Variable Height Rail Obstacles), ASTM E3408M-23 (Linear Inspection), ASTM E2853M-22 (Search Tasks), ASTM E2566M-17 (Visual Acuity), ASTM E3380M-23 (Endurance Using Reproducible Terrains), ASTM E2854M-21 (Line-of-Sight Range), ASTM E2521M-23 (Terminology). Project ongoing since 2000; more than 20 test methods standardized so far, the rest being validated prior to balloting. |
| Original URL | https://www.nist.gov/el/intelligent-systems-division-73500/standard-test-methods-response-robots/ground-robot-tests |
| Source type | Government test method program (NIST); ASTM International standard test methods for response robots |

## Relevant extracted parameters (verbatim from source; units where stated)

- Scope: comprehensive suite of ASTM International Standard Test Methods for Response Robots, more than 50 test methods for remotely operated ground, aerial, and maritime systems.
- Each standard test method defines four elements: Apparatus (prop), Procedure, Metric, Fault Condition.
- Metric examples: completeness of 10 continuous repetitions of a task; distance traversed within an environmental condition; elapsed time; resulting rate in tasks/time or distance/time.
- Reliability objective: typically 80% reliability with 80% confidence (test sponsors can adjust thresholds).
- Trial variables controlled initially then introduced incrementally: lighted environments (>300 lux) versus dark (<0.1 lux); dry apparatuses versus wet apparatuses; static versus dynamic environments with wind or turbulence.
- Task categories of elemental robot tasks: maneuvering, mobility, dexterity, sensing, endurance, communications, logistics.
- Ground robot test methods used to specify more than $60M of robot procurements for military and civilian organizations performing C-IED missions; used by more than 250 civilian and military bomb technicians.
- 20 standard ground robot test methods used as challenge tasks at the 2023 RoboCup Rescue International Championship.

## Applicability to ATLAS-01

ATLAS-01 is a bipedal humanoid configuration (per `requirements/atlas01_config.json`), not a remotely operated ground response robot. The NIST ground-robot test-method framework — apparatus/procedure/metric/fault-condition structure, maneuvering/mobility/dexterity/sensing task categories, controlled environmental variables, and an explicit reliability objective — is methodologically relevant as a reference for structuring repeatable, quantifiable capability tests for ATLAS-01. However, the specific test methods, apparatuses, and metrics target small tracked/wheeled response robots operated from standoff, not bipedal humanoid locomotion or manipulation. No numeric thresholds from these methods can be applied to ATLAS-01; mapping to `atlas01_config.json` values is out of scope for K1, and no robot numbers appear in this file.

## Confidence and limitations

- Confidence: high that page content is verbatim from nist.gov (published government source).
- Limitations: test methods target remotely operated ground response robots, not humanoids; ATLAS-01 is a PROVISIONAL_DIGITAL_PROTOTYPE with no hardware, so physical application of these test methods is not currently possible; specific ASTM standard versions beyond those listed were not individually verified; publication date not machine-readable from the fetched page (left empty).
- Evidence tier: published (content extracted verbatim from NIST.gov); date field unverifiable and left empty — not promoted to measured.

## Reason for inclusion

Establishes the existing NIST/ASTM ground-robot standard test-method infrastructure as a methodological reference for how repeatable, quantifiable robot capability tests are structured and standardized. Relevant to ATLAS-01 test planning as a structural reference only — not as a source of numeric robot parameters.
