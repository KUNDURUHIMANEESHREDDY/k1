# ATLAS-01 foundational checks (Day 1)

- config sha256: `83f65fb7d012471302a371a3c87c430097e3841f09377923d25882c0ff88f6e8`
- MuJoCo 4.2.0, Python 3.11.9
- result: **17/17 passed**
- status: PROVISIONAL digital prototype. No physical validation. No stability or walking claim.

| Check | Result | Detail |
| --- | --- | --- |
| config: structural validation passes | PASS | 16/16 checks passed |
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
| simulation: zero-control unpowered step probe stays numerically finite | PASS | 500 steps at dt=0.002s; pelvis z 0.900 -> 0.719 m; actuators in model=25 (expected 25, control held at zero; collapse expected) |
| cad: one solid per visual primitive | PASS | solids=26, expected=26 |
| cad: specified solid layout spans the target height | PASS | z from 0.0000 to 1.7000 m (height 1.7000 m) |
| cad: FreeCAD assembly holds one solid per spec entry with spec placements | PASS | FreeCAD 26.3.0: solids=26/26, link groups=26, placement max error 4.857e-17, volume max error 6.939e-18 |
| cad: FreeCAD assembly stands on z=0 and reaches the target height | PASS | bbox z 0.0 to 1.7 m, height 1.7 m, xy bbox [-0.12, -0.255] to [0.14, 0.255] |
| cad: STEP export carries the same volume as the FCStd | PASS | step volume 0.077045978 m3 vs fcstd 0.077045978 m3, step z [0.0, 1.7] |

## Passive step probe

```json
{
  "duration_s": 1.0,
  "steps": 500,
  "timestep_s": 0.002,
  "actuators": 25,
  "control_abs_max": 0.0,
  "finite_state": true,
  "pelvis_height_start_m": 0.9,
  "pelvis_height_end_m": 0.7190414197646832,
  "contacts_at_end": 22,
  "interpretation": "Zero-control unpowered probe: the model carries one torque motor per hinge joint, all held at zero control, and no controller. Motion after release is unconstrained collapse under gravity and is expected. This probe only shows the physics steps without numerical failure. It is NOT a stability, balance or walking result."
}
```

