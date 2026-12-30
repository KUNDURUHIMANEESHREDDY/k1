# robot-description

Generated robot descriptions for ATLAS-01. **Do not hand-edit anything in this folder.** Every
file here comes from `requirements/atlas01_config.json` through `scripts/generate_models.py`.

| Path | Contents |
| --- | --- |
| `urdf/atlas01.urdf` | URDF: 26 links plus a virtual `world` link, 25 revolute joints, 1 floating root joint |
| `xacro/` | empty on purpose, see its README |
| `meshes/` | empty on purpose: there are no mesh assets |

## Why the URDF looks the way it does

- **Procedural primitives only.** Visual and collision geometry are `<box>`, `<cylinder>` and
  `<sphere>` elements. No `<mesh>` tag exists, so there is no external asset and nothing to license.
- **A `world` link and a floating joint.** URDF has no floating base. The generator emits a virtual
  `world` link and attaches `pelvis` with `<joint type="floating">`. MuJoCo imports that as a free
  joint, so the URDF and the MJCF both compile to 26 joints, `nq=32`, `nv=31`. Without the `world`
  link MuJoCo welds the pelvis to the world and the URDF becomes a 25-DoF fixed-base model with the
  wrong mass (`nq=25`, 20 kg) - `tests/test_models.py` guards against exactly that regression.
- **Distinct visual, collision and inertial blocks.** Each link has one `<inertial>`, at least one
  `<visual>` and at least one `<collision>`. Inertia is derived from the collision primitives at
  uniform density; the tensor is positive definite by construction and asserted in the tests.
- **Limits carry the actuator sizing.** `<limit effort velocity>` holds `torque_max_nm` and
  `velocity_max_rad_s` from the config. Those are sizing targets against a stated static load case,
  not selected hardware.
- **No sensors.** URDF has no sensor element. The IMU, head cameras and foot contact sites exist in
  the config and in the generated MJCF only.
- **No xacro.** The config is already the parametric layer. A xacro file would be a second one and
  the two would drift. See `xacro/README.md`.

## Regenerate

```bash
python scripts/generate_models.py
python scripts/generate_models.py --check     # exits 1 on drift
```