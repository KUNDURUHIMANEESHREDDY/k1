# xacro/ - intentionally empty

ATLAS-01 does not generate a `.xacro` file. This folder exists so the absence is a recorded
decision rather than an omission.

## Why

`requirements/atlas01_config.json` is already the parametric source of truth. `scripts/generate_models.py`
reads it and writes `../urdf/atlas01.urdf`. The mirror rule, joint limits, masses and geometry
dimensions are all expanded at generation time from that one file.

A xacro file would be a second parametric layer above the config. Two layers means two places to
change a dimension, two definitions of the left/right mirror rule, and a validation step downstream
of both. Nothing in v0.1-alpha needs runtime macro expansion: the config is edited offline, the
validator runs on the config, and the URDF is regenerated.

## If a xacro is ever required

For example, if an external ROS 2 pipeline insists on xacro-style parameters: generate the xacro
from the same config with the same generator and the same sha256 banner, and extend
`tests/test_models.py` with a drift check that regenerates and compares bytes, exactly as the
URDF, MJCF and CAD spec are checked now. Do not introduce a hand-maintained xacro.