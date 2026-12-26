# mechanical/cad

| File | Role |
| --- | --- |
| `atlas01_cad_spec.json` | Generated. One solid per visual primitive: shape, dimensions, link, 4x4 world matrix at the zero pose. Ground plane at z = 0. |
| `atlas01_assembly.FCMacro` | Hand-written FreeCAD macro. Consumes the spec, builds one `Part::Feature` per primitive grouped by link, saves `atlas01_assembly.FCStd` and exports STEP if possible. |

## Status: the macro is UNVERIFIED

FreeCAD was not installed on the build machine (python 3.11.9, Windows 10), so
`atlas01_assembly.FCMacro` has never been executed. What *has* been verified:

- the macro parses as valid Python (`ast.parse`, `tests/test_cad_spec.py`);
- it reads the generated spec and covers every primitive type the spec uses;
- the spec holds 26 solids, every placement is a rigid transform, and the layout spans z 0.000 to
  1.700 m (`tests/test_cad_spec.py`, `scripts/run_foundational_checks.py`).

What has **not** been verified: that FreeCAD accepts the `App.Matrix` placement, that the solids
land where the matrices say, that `FCStd` saves, and that STEP export works.

## Run (on a machine with FreeCAD)

```bash
freecadcmd mechanical/cad/atlas01_assembly.FCMacro
```

The macro looks for `atlas01_cad_spec.json` beside itself, or at `$ATLAS01_CAD_SPEC`.

## What this CAD is not

A layout model. Primitives at the zero pose with no fillets, no mounting patterns, no bearings, no
fasteners, no tolerances and no drawing sheets. It is not manufacturing-ready and contains no
manufacturing information. `../drawings/` is empty on purpose.