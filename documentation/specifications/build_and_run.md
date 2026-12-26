# ATLAS-01 Build and Run Instructions

Status: v0.1-alpha digital prototype. Nothing in this tree has been manufactured or physically
tested. Everything below was run on the build machine (Windows 10, Python 3.11.9, MuJoCo 4.2.0,
numpy 2.4.6, pytest 9.2.0); the one exception is the FreeCAD macro, marked UNVERIFIED.

## 1. Prerequisites

| Tool | Version used | Required for | Present on build machine |
| --- | --- | --- | --- |
| Python | 3.11.9 | every script and the test suite | yes |
| MuJoCo (`mujoco`) | 4.2.0 | model load, FK cross-check, passive step probe | yes |
| numpy | 2.4.6 | geometry and inertia maths | yes |
| pytest | 9.2.0 | `tests/` | yes |
| FreeCAD | any 0.20+ | running `mechanical/cad/atlas01_assembly.FCMacro` | **no** |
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

Expected: `15/15 checks passed`. It reads only `requirements/atlas01_config.json`.

## 3. Regenerate the derived models

```bash
python scripts/generate_models.py            # writes URDF, MJCF and the CAD spec
python scripts/generate_models.py --check    # exits 1 if anything on disk drifted from the config
```

Outputs (all carry the sha256 of the config they were generated from):

| File | Shape |
| --- | --- |
| `robot-description/urdf/atlas01.urdf` | 26 links + virtual `world`, 25 revolute joints + 1 floating joint |
| `simulation/mujoco/atlas01.xml` | 25 hinge joints, 1 free joint, 53 geoms, sensor sites and cameras, no actuators |
| `mechanical/cad/atlas01_cad_spec.json` | 26 solids with 4x4 world matrices at the zero pose, ground at z = 0 |

After editing the config, run `generate_models.py` again. Never hand-edit a generated file: the
test suite regenerates and compares bytes, so a hand edit fails the build.

## 4. Run the test suite

```bash
python -m pytest -q
```

Expected: `38 passed`. Coverage:

| File | What it pins |
| --- | --- |
| `tests/test_config.py` | all structural checks, 25-DoF allocation, tree shape, mirror rule, camera clearance, torque floor, no-validation-claim wording |
| `tests/test_kinematics.py` | height 1.7000 m, derived root height 0.900 m, joint chain landmarks, left/right geometry mirror, COM inside the foot support, upright zero pose |
| `tests/test_models.py` | regeneration drift, URDF link/joint/limit/effort/velocity fidelity, positive-definite inertias, no `<mesh>`, MuJoCo compile of both files to the same 25-DoF mechanism, FK parity at 1e-9, camera look direction and 70 mm baseline, sensor presence in MJCF only, passive stepping |
| `tests/test_cad_spec.py` | one solid per visual primitive, rigid placements, ground plane at z = 0 and height 1.70 m, macro is valid Python, macro keeps its UNVERIFIED note |

`pytest.ini` sets `testpaths = tests` so the suite does not collect the earlier `robs/` code.

## 5. Produce simulation evidence

```bash
python scripts/run_foundational_checks.py
```

Expected: `14/14 checks passed, 1 blocker(s)`. It writes
`simulation/results/foundational_checks.json` and `.md`. Checks include:

- config validation and artefact drift
- MJCF and URDF both compile to `nq=32, nv=31, 25 hinge + 1 free, 27 bodies`
- MuJoCo forward kinematics equals the independent FK in `scripts/atlas_core.py` (worst link error
  recorded; 5.6e-17 m on the last run)
- hinge ranges and link masses equal the config (max error 0)
- 500 passive steps at dt = 0.002 s stay numerically finite
- the CAD spec spans z 0.0000 to 1.7000 m

The blocker is the FreeCAD step below. It is reported, not hidden.

## 6. Look at the model in MuJoCo

```bash
python -m mujoco.viewer --mjcf=simulation/mujoco/atlas01.xml
```

There are no actuators and no controller. On play the robot collapses under gravity. That is the
correct behaviour of an unactuated mechanism and is **not** a test result about balancing.

To load the URDF instead (both are equivalent; this is what the FK parity check proves):

```bash
python -m mujoco.viewer --mjcf=robot-description/urdf/atlas01.urdf
```

The URDF attaches `pelvis` to a `world` link through a URDF `floating` joint, which MuJoCo imports
as a free joint. MuJoCo does not apply the standing height for you in the URDF path; the body
sits at z = 0 until the simulator places it.

## 7. Run the CAD macro (UNVERIFIED on the build machine)

FreeCAD was not installed when this release was produced, so the macro has only been syntax-checked
(`ast.parse`) and its input spec has been validated against the FK. To verify it on a machine with
FreeCAD:

```bash
freecadcmd mechanical/cad/atlas01_assembly.FCMacro
```

or open the macro in the FreeCAD macro editor and run it. It reads `atlas01_cad_spec.json` from its
own directory (or from `$ATLAS01_CAD_SPEC`), builds one `Part::Feature` per primitive grouped by
link, then writes beside the spec:

- `atlas01_assembly.FCStd`
- `atlas01_assembly.step` (optional; a failed export prints a warning and does not fail the run)

Verify when it runs: 26 solids, bounding box z 0.000 to 1.700 m, and see-through gaps between links
expected (the layout is unlinked primitives, not a fused assembly). Then change the macro header
from UNVERIFIED to the FreeCAD version used.

## 8. Changing a number

1. Edit `requirements/atlas01_config.json` only.
2. `python scripts/validate_config.py` - if the change breaks a rule the run fails and reports why.
3. `python scripts/generate_models.py`
4. `python -m pytest -q`
5. `python scripts/run_foundational_checks.py`

If a target value itself is wrong, change it in `design_targets` or `validation_rules` in the
config, not in the script that enforces it.

## 9. Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `Unexpected UTF-8 BOM` on JSON load | Windows PowerShell 5.1 writes a BOM with `Set-Content -Encoding utf8`. Rewrite the file with `[IO.File]::WriteAllText(path, text, [Text.UTF8Encoding]::new($false))` |
| `stale (regenerate)` from `--check` | The config changed and the generated files did not. Run `generate_models.py` |
| `URDF load is welded to world` / `nq=25` | The virtual `world` link or the floating joint was removed from the URDF. Restore both |
| MuJoCo XML parse error on the URDF | An XML comment gained a `--` inside it, or a tag was left unclosed. Regenerate rather than patch |
| `pytest` collects `robs/` tests | `pytest.ini` was deleted. Restore `testpaths = tests` |
| `ModuleNotFoundError: atlas_core` | Run pytest from the repo root; `tests/conftest.py` adds `scripts/` to the path |

## 10. Not in this release

No actuators, no controller, no standing or walking behaviour, no ROS 2 packages, no learned
policies, no manufacturing drawings, no supplier data. `control/`, `ros2/` and `presentation/`
exist and are empty on purpose.