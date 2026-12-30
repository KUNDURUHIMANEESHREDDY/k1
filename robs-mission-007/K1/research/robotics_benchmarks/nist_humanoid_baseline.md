# K1 research record — NIST Humanoid Robot Baseline Performance Benchmark

## Source identification

| Field | Value |
| --- | --- |
| Publisher | National Institute of Standards and Technology (NIST), Engineering Laboratory, Intelligent Systems Division |
| Publication date | Not verifiable from the live source (the NIST page renders Created/Updated dates only; left empty — not invented) |
| Document / version identifier | Not applicable — this is a NIST proposal/web page ("Proposal for a Comprehensive Method to Evaluate Minimum Expected Physical Capabilities for Humanoid Robots"), not a formal standard. No standard identifier, version, or balloted document exists yet. The benchmark is proposed, not established. |
| Original URL | https://www.nist.gov/el/intelligent-systems-division-73500/humanoid-robot-baseline-performance-benchmark |
| Source type | Benchmark proposal (government) |

## Relevant extracted parameters (verbatim from source)

- Background: in 2013-2014, NIST designed the tests for the DARPA Robotics Challenge (DRC) and assisted DARPA in implementing them during the competitions; the DRC was the last time humanoid robot performance was rigorously measured between robots.
- The proposed Baseline Performance Benchmark is a low-footprint set of locomotion and manipulation tasks.
- Tasks are derived mostly from previously standardized NIST test methods with quantifiable performance metrics.
- Intended to represent the minimum capabilities expected of commercially-available humanoid robots (industrial, home, healthcare, or other applications).
- Results will establish a comparable measure of capability between current industry-leading robots, and a common set of tasks for manufacturers and researchers.
- Task options exercise four capability domains:
  1. Domain-agnostic, basic humanoid robot mobility and manipulation/dexterity capabilities.
  2. Coordinated loco-manipulation capabilities combining mobility and manipulation tasks.
  3. Whole-body awareness and control through confined-space manipulation tasks.
  4. Minimal reasoning, task and scene understanding, and decision making.
- Benchmarking process: apparatus design being developed in collaboration with industry and the research community; NIST will fabricate a limited number of apparatuses to be freely distributed to participating U.S. humanoid robot manufacturers and established regional testing facilities; designs and 3D models to be published for use as a physical and/or virtual testbed; test results collected under pre-approved data-sharing agreements between NIST and robot manufacturers; results aggregated to showcase state-of-the-art humanoid robot capabilities.
- Status: proposed benchmark under design (apparatus and task selection still being developed); not yet an established standard; no published benchmark results exist.

## Applicability to ATLAS-01

ATLAS-01 is a bipedal humanoid configuration (per `requirements/atlas01_config.json`), so the benchmark's target capability domains — basic mobility, dexterity/manipulation, coordinated loco-manipulation, confined-space whole-body control, and minimal reasoning/scene understanding — are directionally relevant to ATLAS-01's intended capabilities. However, the benchmark is proposed (not an established standard) with no finalized apparatus, procedures, metrics, or published results, and ATLAS-01 is a digital prototype with no hardware. Applicability is directional only (capability areas to consider); no numeric pass/fail criteria can be derived, and no robot numbers appear in this file.

## Confidence and limitations

- Confidence: high that page content is verbatim from nist.gov (published government source).
- Key limitation: this is a PROPOSAL, not an established standard — it must not be represented as a published benchmark with results. No published NIST humanoid benchmark results exist. Apparatus, procedures, and metrics are still under design. ATLAS-01 has no physical hardware, so physical benchmark execution is not currently possible. Publication date not machine-readable from the fetched page (left empty).
- Evidence tier: published (proposal content as published on NIST.gov); benchmark status = proposed (not established); date field unverifiable and left empty — not promoted to measured.

## Reason for inclusion

Identifies NIST's proposed humanoid baseline benchmark and its four capability domains as a relevant reference for ATLAS-01 humanoid capability assessment, while explicitly flagging that it is proposed (not established) so downstream tasks do not treat it as a published standard with published results.
