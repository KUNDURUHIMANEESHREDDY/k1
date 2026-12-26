# ATLAS-01 foundational checks (Day 1)

- config sha256: `ac331e568f0fa810a45ea75f245b14f6f23b745fc20fbd792e83e252e7317cd5`
- MuJoCo 4.2.0, Python 3.11.9
- result: **14/14 passed**
- status: PROVISIONAL digital prototype. No physical validation. No stability or walking claim.

| Check | Result | Detail |
| --- | --- | --- |
| config: structural validation passes | PASS | 15/15 checks passed |
| generated artefacts are in sync with the canonical config | PASS | 3 artefacts up to date |
| mjcf: compiles in MuJoCo with the expected topology | PASS | hinges=25, free=1, nq=32, nv=31, nbody=27, ngeom=53 |
| urdf: compiles in MuJoCo with the expected topology | PASS | hinges=25, free=1, nq=32, nv=31, nbody=27, ngeom=26 |
| mjcf and urdf describe the same mechanism | PASS | mjcf=(32, 31, 26, 27) urdf=(32, 31, 26, 27) |
| mjcf: forward kinematics matches atlas_core at the zero pose | PASS | max position error 5.551e-17 m (worst link: right_ankle_link) |
| urdf: forward kinematics matches atlas_core at the zero pose | PASS | max position error 0.000e+00 m (worst link: ) |
| mjcf: hinge ranges match the config | PASS | missing=[], max range error 0.000e+00 rad (worst joint: ) |
| urdf: hinge ranges match the config | PASS | missing=[], max range error 0.000e+00 rad (worst joint: ) |
| mjcf: link masses match the config | PASS | total 47.3000 kg (config 47.3000 kg), max link error 0.000e+00 kg () |
| urdf: link masses match the config | PASS | total 47.3000 kg (config 47.3000 kg), max link error 0.000e+00 kg () |
| simulation: passive step probe stays numerically finite | PASS | 500 steps at dt=0.002s; pelvis z 0.900 -> 0.457 m; actuators in model=0 (none expected at this stage) |
| cad: one solid per visual primitive | PASS | solids=26, expected=26 |
| cad: specified solid layout spans the target height | PASS | z from 0.0000 to 1.7000 m (height 1.7000 m) |

## Blockers and unverified items

| Item | Status | Detail |
| --- | --- | --- |
| FreeCAD macro execution | UNVERIFIED | No FreeCAD executable on this machine. mechanical/cad/atlas01_assembly.FCMacro has never been executed. Its input spec is generated and checked; the macro itself is syntax-checked only. |

## Passive step probe

```json
{
  "duration_s": 1.0,
  "steps": 500,
  "timestep_s": 0.002,
  "actuators": 0,
  "finite_state": true,
  "pelvis_height_start_m": 0.9,
  "pelvis_height_end_m": 0.45668666386908263,
  "contacts_at_end": 29,
  "interpretation": "Passive model, no controller, no actuators. Motion after release is unconstrained collapse and is expected. This probe only shows the physics steps without numerical failure. It is NOT a stability, balance or walking result."
}
```

