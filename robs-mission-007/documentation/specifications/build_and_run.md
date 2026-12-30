# ATLAS-01 Build and Run Instructions

Status: v0.1-alpha digital prototype. Nothing in this tree has been manufactured or physically
tested. Everything below was run on the build machine (Windows 10, Python 3.11.9, MuJoCo 4.2.0,
numpy 2.4.6, pytest 9.2.0, FreeCAD 26.3.0).

## 1. Prerequisites

| Tool | Version used | Required for | Present on build machine |
| --- | --- | --- | --- |
| Python | 3.11.9 | every script and the test suite | yes |
| MuJoCo (`mujoco`) | 4.2.0 | model load, FK cross-check, step probe, standing simulation | yes |
| numpy | 2.4.6 | geometry and inertia maths | yes |
| pytest | 9.2.0 | `tests/` | yes |
| matplotlib | 3.11.2 | standing evidence plot (PNG) | yes |
| FreeCAD | 26.3.0 | `mechanical/cad/atlas01_assembly.FCMacro` and `verify_assembly.py` | yes, installed per user at `%LOCALAPPDATA%\Programs\FreeCAD 26.3\bin\freecadcmd.exe` |
| git | 2.56.1 | history | yes |

Install Python dependencies:

```bash
python -m pip install -r requirements.txt pytest
```

`opencv-python-headless` is listed in `requirements.txt` for the earlier `robs/` prototype; no
ATLAS-01 script imports it.

## 2. The one command that proves the tree is consistent

```bash
python scripts/validate_config.py
```

Expected: `16/16 checks passed`. It reads only `requirements/atlas01_config.json`.

## 3. Regenerate the derived models

```bash
python scripts/generate_models.py            # writes URDF, MJCF and the CAD spec
python scripts/generate_models.py --check    # exits 1 if anything on disk drifted from the config
```

Outputs (all carry the sha256 of the config they were generated from):

| File | Shape |
| --- | --- |
| `robot-description/urdf/atlas01.urdf` | 26 links + virtual `world`, 25 revolute joints + 1 floating joint |
| `simulation/mujoco/atlas01.xml` | 25 hinge joints, 1 free joint, 53 geoms, sensor sites and cameras, 25 torque motors with joint damping and armature from the config, floor-only robot collision |
| `mechanical/cad/atlas01_cad_spec.json` | 26 solids with 4x4 world matrices at the zero pose, ground at z = 0 |

After editing the config, run `generate_models.py` again. Never hand-edit a generated file: the
test suite regenerates and compares bytes, so a hand edit fails the build.

## 4. Run the test suite

```bash
python -m pytest -q
```

Expected: `65 passed` (39 baseline tests plus 6 actuation tests, 20 standing tests and the updated
coverage below). Coverage:

| File | Tests | What it pins |
| --- | --- | --- |
| `tests/test_config.py` | 11 | all structural checks, 25-DoF allocation, tree shape, mirror rule, camera clearance, torque floor, no-validation-claim wording |
| `tests/test_kinematics.py` | 7 | height 1.7000 m, derived root height 0.900 m, joint chain landmarks, left/right geometry mirror, COM inside the foot support, upright zero pose |
| `tests/test_models.py` | 15 | regeneration drift, URDF link/joint/limit/effort/velocity fidelity, positive-definite inertias, no `<mesh>`, MuJoCo compile of both files to the same 25-DoF mechanism, FK parity at 1e-9, camera look direction and 70 mm baseline, sensor presence in MJCF only, zero-control stepping |
| `tests/test_cad_spec.py` | 6 | one solid per visual primitive, rigid placements, ground plane at z = 0 and height 1.70 m, macro and FreeCAD verifier are valid Python, macro keeps its verified-status note, verifier emits a machine-readable verdict |
| `tests/test_actuation.py` | 6 | `actuation` block covers every joint with assumed labels, MJCF compiles with one motor per joint in config order, actuators map one-to-one to hinge joints, gear and limits come from the config, joint damping and armature come from the config, validator rejects missing or unknown actuation entries |
| `tests/test_standing.py` | 20 | 25 actuators and floor-only collision filter, zero-pose contacts, controller mapping, limit/torque/velocity handling, pre-registered criteria thresholds, nominal run criteria and log consistency, 5-run repeatability, explicit failure on zero gains, Mission 002 evidence freshness and consistency |

`pytest.ini` sets `testpaths = tests` so the suite does not collect the earlier `robs/` code.

## 5. Produce simulation evidence

```bash
python scripts/run_foundational_checks.py
```

Expected: `17/17 checks passed, 0 blocker(s)`. It writes
`simulation/results/foundational_checks.json` and `.md`. Checks include:

- config validation and artefact drift
- MJCF and URDF both compile to `nq=32, nv=31, 25 hinge + 1 free, 27 bodies`
- MuJoCo forward kinematics equals the independent FK in `scripts/atlas_core.py` (worst link error
  recorded; 5.6e-17 m on the last run)
- hinge ranges and link masses equal the config (max error 0)
- 500 zero-control steps at dt = 0.002 s with 25 generated actuators held at zero stay numerically
  finite (collapse under gravity is expected; this is not a stability result)
- the CAD spec spans z 0.0000 to 1.7000 m
- when FreeCAD is found: `verify_assembly.py` runs inside `freecadcmd` and confirms the FCStd holds
  26 solids with spec placements, spans z 0.000 to 1.700 m, and its STEP export carries the same
  volume (FreeCAD 26.3.0: placement error 4.9e-17, volume error 6.9e-18 m3)

If FreeCAD cannot be found, the script reports it as a blocker instead of skipping silently. It
searches `ATLAS01_FREECAD_CMD`, then `PATH`, then `%LOCALAPPDATA%\Programs\FreeCAD*\bin`,
`C:/Program Files/FreeCAD*\bin` and `C:/Program Files (x86)/FreeCAD*\bin`.

## 6. Run the Mission 002 standing simulation

```bash
python scripts/run_mission002_standing.py
```

Expected: every criterion prints `[PASS]`, repeatability prints `PASS (repeats=5,
max_metric_diff=0)`, `overall: PASS`, and the script exits 0. It writes:

- `simulation/results/mission_002_standing.json`
- `simulation/results/mission_002_standing.md`
- `simulation/results/mission_002_standing_log.csv`
- `simulation/results/mission_002_standing.png`

The run is a 10.0 s nominal standing hold at 0.002 s timestep from the zero pose, evaluated over
2.0 to 10.0 s with the 18 pre-registered thresholds in `control/standing.py`. The controller is
`control/standing.py`: joint-space PD gains from the config `actuation` block, zero-pose target
clamped to `limit_rad`, target rate-limited by `velocity_max_rad_s`, torque clipped to
`torque_max_nm`, and a velocity-limit torque guard. The 25 MJCF torque motors use gear 1.0 and
ranges of +/- `torque_max_nm`. Robot collision geoms collide with the floor only; self-collision
is disabled (R-08). The result is simulated nominal standing only: not physical validation, and no
balance-recovery, disturbance or walking claim. See `documentation/validation/mission_002_report.md`.

## 7. Look at the model in MuJoCo

```bash
python -m mujoco.viewer --mjcf=simulation/mujoco/atlas01.xml
```

The model has 25 torque motors from the config `actuation` block, but the MuJoCo viewer runs no
controller. With zero control on play the robot collapses under gravity. That is the correct
behaviour of the model without a controller and is **not** a test result about balancing. To run
the standing controller, use `scripts/run_mission002_standing.py` (section 6).

To load the URDF instead (both are equivalent; this is what the FK parity check proves):

```bash
python -m mujoco.viewer --mjcf=robot-description/urdf/atlas01.urdf
```

The URDF attaches `pelvis` to a `world` link through a URDF `floating` joint, which MuJoCo imports
as a free joint. MuJoCo does not apply the standing height for you in the URDF path; the body
sits at z = 0 until the simulator places it.

## 8. Run and verify the CAD macro (verified on FreeCAD 26.3.0)

FreeCAD 26.3 was installed on the build machine with `winget install -e --id FreeCAD.FreeCAD`
(per user, no admin). Run the macro and the verifier:

```bash
freecadcmd mechanical/cad/atlas01_assembly.FCMacro   # writes FCStd + STEP
freecadcmd mechanical/cad/verify_assembly.py          # prints ATLAS_CAD_VERIFY {...}, exit 0/1
```

The macro reads `atlas01_cad_spec.json` from its own directory (or from `$ATLAS01_CAD_SPEC`), builds
one `Part::Feature` per primitive grouped by link, and writes beside the spec:

- `atlas01_assembly.FCStd` (20.9 KB)
- `atlas01_assembly.step` (69.4 KB, 1775 entities)

Result on FreeCAD 26.3.0: 26 solids in 26 link groups, placement error 4.9e-17 against the spec
matrices, volume error 6.9e-18 m3 against the exact primitive formulas, bounding box x -0.120 to
0.140, y -0.255 to 0.255, z 0.000 to 1.700 m, STEP volume identical to the FCStd. `scripts/run_foundational_checks.py`
re-runs the verifier every time it is invoked.

Two FreeCAD 26.3 details worth remembering: `obj.Shape.BoundBox` is already global (the Shape
carries the Placement, so transforming it again doubles the offset), and FreeCADCmd exits on
`SystemExit` before Python flushes stdout, so the verdict line uses `flush=True`.

The CAD is still a layout only: see-through gaps and interpenetration at the joints are expected
because the solids are unlinked primitives, not a fused assembly.

## 9. Changing a number

1. Edit `requirements/atlas01_config.json` only.
2. `python scripts/validate_config.py` - if the change breaks a rule the run fails and reports why.
3. `python scripts/generate_models.py`
4. `python -m pytest -q`
5. `python scripts/run_foundational_checks.py`
6. `python scripts/run_mission002_standing.py` if the change touches actuation, limits, masses or
   geometry that affects standing.

If a target value itself is wrong, change it in `design_targets` or `validation_rules` in the
config, not in the script that enforces it.

## 10. Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `Unexpected UTF-8 BOM` on JSON load | Windows PowerShell 5.1 writes a BOM with `Set-Content -Encoding utf8`. Rewrite the file with `[IO.File]::WriteAllText(path, text, [Text.UTF8Encoding]::new($false))` |
| `stale (regenerate)` from `--check` | The config changed and the generated files did not. Run `generate_models.py` |
| `URDF load is welded to world` / `nq=25` | The virtual `world` link or the floating joint was removed from the URDF. Restore both |
| MuJoCo XML parse error on the URDF | An XML comment gained a `--` inside it, or a tag was left unclosed. Regenerate rather than patch |
| `ATLAS_CAD_VERIFY` line missing from FreeCAD output | stdout was not flushed before `sys.exit`. Use `flush=True` on the print |
| FreeCAD not found by the check run | Install via winget or set `ATLAS01_FREECAD_CMD` to `freecadcmd.exe` |
| `pytest` collects `robs/` tests | `pytest.ini` was deleted. Restore `testpaths = tests` |
| `ModuleNotFoundError: atlas_core` | Run pytest from the repo root; `tests/conftest.py` adds `scripts/` to the path |

## 11. Not in this release

No physical validation, no walking, balance-recovery or manipulation behaviour, no disturbance
testing, no ROS 2 packages, no learned policies, no manufacturing drawings, no supplier data.
Actuators and a simulated nominal standing controller exist for Mission 002 with assumed
control-design parameters (`actuation` block in the config, `control/standing.py`). `control/` holds
the standing controller; `ros2/` and `presentation/` exist and are empty on purpose. Robot
self-collision is disabled (floor-only collision, R-08).