# mechanical/cad

| File | Role |
| --- | --- |
| `atlas01_cad_spec.json` | Generated. One solid per visual primitive: shape, dimensions, link, 4x4 world matrix at the zero pose. Ground plane at z = 0. |
| `atlas01_assembly.FCMacro` | FreeCAD macro. Consumes the spec, builds one `Part::Feature` per primitive grouped by link, saves `atlas01_assembly.FCStd`, exports STEP. |
| `verify_assembly.py` | Runs inside FreeCAD. Opens the FCStd and STEP, compares them against the spec, prints one `ATLAS_CAD_VERIFY {json}` line, exits non-zero on mismatch. |
| `atlas01_assembly.FCStd` | Output of the macro, FreeCAD 26.3.0. 26 solids, 26 link groups. |
| `atlas01_assembly.step` | Output of the macro: same 26 solids, volume 0.077046 m3. |

## Status: VERIFIED on FreeCAD 26.3.0

`atlas01_assembly.FCMacro` ran to completion under `freecadcmd` (FreeCAD 26.3.0, 2026-12-26) and
wrote both outputs. `verify_assembly.py` then reopened them and reported:

| Check | Result |
| --- | --- |
| solids in FCStd | 26 of 26 spec entries, names match |
| link groups | 26 (`link_<link name>`, one per robot link) |
| placement error vs spec matrices | 4.9e-17 |
| solid volume error vs exact primitive formula | 6.9e-18 m3 |
| bounding box | x -0.120 to 0.140, y -0.255 to 0.255, z 0.000 to 1.700 m |
| height | 1.700 m |
| STEP export | present, volume identical to FCStd, z 0.000 to 1.700 m |

`scripts/run_foundational_checks.py` runs this verifier on every invocation and records the verdict
in `simulation/results/foundational_checks.json`, so a regression in the macro now fails the check
run.

One FreeCAD 26.3 detail, recorded in `verify_assembly.py`: `obj.Shape.BoundBox` is already in global
coordinates because the Shape carries the Placement. Transforming it by the Placement again
double-counts the offset (it reported z 0.03 to 3.28 on the first attempt). The verifier reads
`Shape.BoundBox` directly, and `flush=True` on the verdict line because FreeCADCmd exits before
Python flushes buffered stdout.

## Run

```bash
freecadcmd mechanical/cad/atlas01_assembly.FCMacro   # builds FCStd + STEP
freecadcmd mechanical/cad/verify_assembly.py          # checks them against the spec
```

The macro looks for `atlas01_cad_spec.json` beside itself, or at `$ATLAS01_CAD_SPEC`. Re-run both
after any config change.

## What this CAD is not

A layout model. Primitives at the zero pose with no fillets, no mounting patterns, no bearings, no
fasteners, no tolerances and no drawing sheets. Links interpenetrate at the joints by design, and no
clearance or fit has been checked. It is not manufacturing-ready and contains no manufacturing
information. `../drawings/` is empty on purpose.