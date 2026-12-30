"""Build the pick-and-place scene: humanoid, block, and shelf.

Reads robs/models/humanoid.xml, appends a floor block and a raised shelf
to <worldbody> (inserted before </worldbody>, where the humanoid, the floor
plane, and the overhead light already live), then loads the combined MJCF
string.

Returns the (model, data) tuple without launching a viewer.
"""

import os

import mujoco

HUMANOID_XML = os.path.join(os.path.dirname(__file__), "models", "humanoid.xml")

# Small box at arm-reachable height, 0.3 m in front of the humanoid's start:
# close to the base (x = 0) so the block is within arm reach without walking,
# and at arm-reachable height (z = 0.72 m, bottom at z = 0.66 m, within the
# arm's ~0.66 m minimum hand height). Dynamic (free joint) so it can be
# lifted; while grasped its position is followed kinematically by the hand.
_BLOCK = """
    <body name="block" pos="0.3 0 0.72">
      <joint name="block_root" type="free"/>
      <geom name="block_geom" type="box" size="0.06 0.06 0.06" mass="0.25"
            rgba="0.2 0.9 0.2 1" material="body" friction="1 0.5 0.1" solref="0.008 2"/>
    </body>
"""

# Raised table-like shelf: top at z = 0.83 m (within arm reach, 0.6-1.0 m),
# four legs down to the floor. Placed at x = 0, directly left of the block at
# x = 0.3, within arm reach; top narrowed to x in [-0.2, 0.2] so the head
# camera's ray to the block is not occluded. Static (no joints).
_SHELF = """
    <body name="shelf" pos="0.0 0 0">
      <geom name="shelf_top" type="box" size="0.2 0.3 0.02" pos="0 0 0.81"
            mass="5.0" material="body" friction="1 0.5 0.1" solref="0.008 2"/>
      <geom name="shelf_leg_fl" type="cylinder" size="0.02 0.4"
            pos="0.35 0.25 0.405" mass="0.8" material="body"/>
      <geom name="shelf_leg_fr" type="cylinder" size="0.02 0.4"
            pos="0.35 -0.25 0.405" mass="0.8" material="body"/>
      <geom name="shelf_leg_bl" type="cylinder" size="0.02 0.4"
            pos="-0.35 0.25 0.405" mass="0.8" material="body"/>
      <geom name="shelf_leg_br" type="cylinder" size="0.02 0.4"
            pos="-0.35 -0.25 0.405" mass="0.8" material="body"/>
    </body>
"""


def build_scene():
    """Build the humanoid + block + shelf scene and load it.

    Inserts the block and shelf bodies into humanoid.xml right before
    </worldbody>, then loads via mujoco.MjModel.from_xml_string.

    Returns:
        (model, data): the loaded MuJoCo model and data.
    """
    with open(HUMANOID_XML, "r", encoding="utf-8") as fh:
        xml = fh.read()
    marker = "</worldbody>"
    idx = xml.index(marker)
    scene_xml = xml[:idx] + _BLOCK + _SHELF + xml[idx:]
    model = mujoco.MjModel.from_xml_string(scene_xml)
    data = mujoco.MjData(model)
    return model, data
