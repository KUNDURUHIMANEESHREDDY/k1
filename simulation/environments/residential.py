"""Residential worldbody fragment for ATLAS-01 (Mission 004, Task 9).

Builds a MuJoCo worldbody fragment (floor, walls, doors, corridors, stairs, a
ramp, furniture and obstacles) for a residential apartment of the Indian
apartment typology (ENV-RES-APT-001). Door, corridor, stair and ramp
dimensions trace to K1/world_database/residential/apartment.json; floor
material traces to the world database as well. Floor friction/roughness,
furniture, obstacles, walls and the apartment footprint have no world DB entry
and are labelled synthetic/provisional in RESIDENTIAL_ASSUMPTIONS, each with
an explicit replacement trigger.

All environment values are provisional unless marked world_db, with an
explicit replacement trigger. The MJCF file is never edited: this module only
returns an XML fragment string; modifications to a loaded model happen in
memory only.

No robot numbers (height, foot size, etc.) are read or stored here. The ``cfg``
argument is accepted for interface compatibility only.

``load_residential_environment`` composes the canonical robot MJCF
(``simulation/mujoco/atlas01.xml``, generated from
``requirements/atlas01_config.json``) with this fragment in memory and compiles
the combined model. The MJCF on disk is read-only: nothing is written to disk.

The traced values (apartment typology, ENV-RES-APT-001):
    properties.doors.width        0.9 m   NBC SP 7:2016 Part 3 B-5.1 / B-5.3.2.1
    properties.doors.height       2.0 m   NBC SP 7:2016 Part 4 4.4.2.4.1(b)
    properties.corridors.width    1.5 m   NBC SP 7:2016 Part 3 B-5.2.2
    properties.corridors.turning_clearance  1.5 m  NBC SP 7:2016 Part 3 B-5.2.2
    properties.stairs.rise        0.15 m  NBC SP 7:2016 12.18.1.3 / SP 73:2023
    properties.stairs.tread       0.30 m  NBC SP 7:2016 12.18.1.2 / SP 73:2023
    properties.stairs.width       1.25 m  SP 73:2023 Table 38 (apartments <= 15 m)
    properties.ramps.gradient     1:12    NBC SP 7:2016 Part 3 Table 10 (B-6.2.2)
    properties.floor.material     clay tile (carborundum finish)  MoHUA 2021 Appendix 2

multi_storey.json (ENV-RES-MST-001) records identical floor material, corridor,
ramp, door height and stair rise/tread values, but a wider door (1.0 m) and
wider stairs (1.5 m); this fragment follows the apartment typology.

Public API:
    RESIDENTIAL_ASSUMPTIONS
    build_residential_worldbody
    load_residential_environment
    residential_assumptions
"""

from __future__ import annotations

import copy
import json
import math
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
_WORLD_DB_DIR = _REPO_ROOT / "K1" / "world_database" / "residential"
_APARTMENT_DB_PATH = _WORLD_DB_DIR / "apartment.json"
_MULTI_STOREY_DB_PATH = _WORLD_DB_DIR / "multi_storey.json"
_MJCF_PATH = _REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"

if str(_REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "scripts"))

import atlas_core
import mujoco

_COMPOSITE_MODEL_NAME = "atlas01_residential"


def _load_world_db(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


_APARTMENT_DB = _load_world_db(_APARTMENT_DB_PATH)
_MULTI_STOREY_DB = _load_world_db(_MULTI_STOREY_DB_PATH)


def _value(obj) -> float:
    return float(obj["value"])


# ------------------------------------------------------------------ world DB
# Values traced to K1/world_database/residential/apartment.json (ENV-RES-APT-001,
# Indian residential apartment typology). Sources are cited in the docstring.
_DOOR_WIDTH_M = _value(_APARTMENT_DB["properties"]["doors"]["width"])
_DOOR_HEIGHT_M = _value(_APARTMENT_DB["properties"]["doors"]["height"])
_CORRIDOR_WIDTH_M = _value(_APARTMENT_DB["properties"]["corridors"]["width"])
_CORRIDOR_TURNING_M = _value(
    _APARTMENT_DB["properties"]["corridors"]["turning_clearance"]
)
_STAIR_RISE_M = _value(_APARTMENT_DB["properties"]["stairs"]["rise"])
_STAIR_TREAD_M = _value(_APARTMENT_DB["properties"]["stairs"]["tread"])
_STAIR_WIDTH_M = _value(_APARTMENT_DB["properties"]["stairs"]["width"])
_RAMP_GRADIENT = str(_APARTMENT_DB["properties"]["ramps"]["gradient"]["value"])
_FLOOR_MATERIAL = str(_APARTMENT_DB["properties"]["floor"]["material"]["value"])

# Synthetic / provisional values (no world DB entry). See RESIDENTIAL_ASSUMPTIONS.
_FLOOR_FRICTION_PROVISIONAL = (0.6, 0.3, 0.1)
_WALL_THICKNESS_M = 0.15
_WALL_HEIGHT_M = 2.5
_APARTMENT_FOOTPRINT_M = (8.0, 6.0)
_DOOR_THICKNESS_M = 0.04
_STAIR_COUNT = 3
_RAMP_WIDTH_M = 1.0
_RAMP_HALF_LEN_M = 0.9
_RAMP_HALF_THICK_M = 0.05

_RAMP_NUM, _RAMP_DEN = (float(v) for v in _RAMP_GRADIENT.split(":"))
_RAMP_ANGLE_RAD = math.atan(_RAMP_NUM / _RAMP_DEN)
_RAMP_QUAT = (
    math.cos(_RAMP_ANGLE_RAD / 2.0),
    0.0,
    math.sin(_RAMP_ANGLE_RAD / 2.0),
    0.0,
)
# Placed so the lowest corner of the rotated ramp body rests on the floor (z=0).
_RAMP_POS_Z = _RAMP_HALF_LEN_M * math.sin(
    _RAMP_ANGLE_RAD
) + _RAMP_HALF_THICK_M * math.cos(_RAMP_ANGLE_RAD)


# ----------------------------------------------------------- assumptions dict
RESIDENTIAL_ASSUMPTIONS = {
    "version": "1.0.0",
    "typology": "apartment (ENV-RES-APT-001)",
    "world_db_root": "K1/world_database/residential",
    "world_db_files": {
        "apartment.json": "ENV-RES-APT-001 (canonical typology for this fragment)",
        "multi_storey.json": "ENV-RES-MST-001 (convergent values cross-checked)",
    },
    "assumptions": {
        "floor_material": {
            "value": _FLOOR_MATERIAL,
            "unit": None,
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.floor.material "
                "(MoHUA Harmonised Guidelines 2021, Appendix 2 slip-resistance "
                "table); multi_storey.json ENV-RES-MST-001 identical"
            ),
            "replacement_trigger": (
                "Replace with the measured floor material of the target "
                "residential unit."
            ),
        },
        "floor_friction": {
            "value": list(_FLOOR_FRICTION_PROVISIONAL),
            "unit": "[slide, spin, roll]",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": (
                "no world DB entry: floor.friction is null in apartment.json "
                "and multi_storey.json; placeholder only"
            ),
            "replacement_trigger": (
                "Replace with supplier-measured floor friction once flooring "
                "and footwear are selected."
            ),
        },
        "floor_roughness": {
            "value": None,
            "unit": None,
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": (
                "no world DB entry: floor.roughness is null in apartment.json "
                "and multi_storey.json"
            ),
            "replacement_trigger": (
                "Replace with measured floor roughness once flooring is selected."
            ),
        },
        "door_width": {
            "value": _DOOR_WIDTH_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.doors.width "
                "(NBC SP 7:2016 Part 3 B-5.1 / B-5.3.2.1: minimum clear "
                "opening 900 mm)"
            ),
            "replacement_trigger": (
                "Replace with the measured clear opening of the target unit's doors."
            ),
        },
        "door_height": {
            "value": _DOOR_HEIGHT_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.doors.height "
                "(NBC SP 7:2016 Part 4 4.4.2.4.1(b): exit door >= 2.0 m)"
            ),
            "replacement_trigger": (
                "Replace with the measured clear height of the target unit's doors."
            ),
        },
        "door_thickness": {
            "value": _DOOR_THICKNESS_M,
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": "no world DB entry; placeholder only",
            "replacement_trigger": "Replace with measured door leaf thickness.",
        },
        "corridor_width": {
            "value": _CORRIDOR_WIDTH_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.corridors.width "
                "(NBC SP 7:2016 Part 3 B-5.2.2: minimum unobstructed width "
                "1.5 m)"
            ),
            "replacement_trigger": (
                "Replace with the measured corridor width of the target unit."
            ),
        },
        "corridor_turning_clearance": {
            "value": _CORRIDOR_TURNING_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 "
                "properties.corridors.turning_clearance (NBC SP 7:2016 Part 3 "
                "B-5.2.2: turning circle diameter 1.5 m)"
            ),
            "replacement_trigger": (
                "Replace with the measured turning clearance of the target unit."
            ),
        },
        "stair_rise": {
            "value": _STAIR_RISE_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.stairs.rise "
                "(NBC SP 7:2016 12.18.1.3 / SP 73:2023: maximum riser 150 mm)"
            ),
            "replacement_trigger": (
                "Replace with the measured riser height of the target unit's stairs."
            ),
        },
        "stair_tread": {
            "value": _STAIR_TREAD_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.stairs.tread "
                "(NBC SP 7:2016 12.18.1.2 / SP 73:2023: minimum tread 300 mm)"
            ),
            "replacement_trigger": (
                "Replace with the measured tread depth of the target unit's stairs."
            ),
        },
        "stair_width": {
            "value": _STAIR_WIDTH_M,
            "unit": "m",
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.stairs.width "
                "(SP 73:2023 Table 38: 1.25 m for apartments up to 15 m)"
            ),
            "replacement_trigger": (
                "Replace with the measured clear stair width of the target unit."
            ),
        },
        "stair_count": {
            "value": _STAIR_COUNT,
            "unit": None,
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": "no world DB entry; illustrative flight of three steps",
            "replacement_trigger": (
                "Replace with the measured stair count of the target unit."
            ),
        },
        "ramp_gradient": {
            "value": _RAMP_GRADIENT,
            "unit": None,
            "provenance": "world_db",
            "synthetic": False,
            "source": (
                "apartment.json ENV-RES-APT-001 properties.ramps.gradient "
                "(NBC SP 7:2016 Part 3 Table 10 B-6.2.2: 1:12 for 150-300 mm "
                "level differences)"
            ),
            "replacement_trigger": (
                "Replace with the measured gradient of the target unit's ramps."
            ),
        },
        "ramp_width": {
            "value": _RAMP_WIDTH_M,
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": "no world DB entry; placeholder only",
            "replacement_trigger": "Replace with the measured ramp width of the target unit.",
        },
        "wall_thickness": {
            "value": _WALL_THICKNESS_M,
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": "no world DB entry; placeholder only",
            "replacement_trigger": "Replace with measured wall construction.",
        },
        "wall_height": {
            "value": _WALL_HEIGHT_M,
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": "no world DB entry; placeholder only",
            "replacement_trigger": "Replace with measured storey height.",
        },
        "apartment_footprint": {
            "value": list(_APARTMENT_FOOTPRINT_M),
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": "no world DB entry; illustrative apartment footprint",
            "replacement_trigger": (
                "Replace with the measured footprint of the target unit."
            ),
        },
        "furniture": {
            "value": {
                "table": [0.4, 0.4, 0.4],
                "chair": [0.35, 0.35, 0.5],
                "sofa": [1.2, 0.6, 0.4],
            },
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": (
                "no world DB entry: obstacles/furniture are null in the world "
                "database; illustrative placeholders only"
            ),
            "replacement_trigger": (
                "Replace with measured furniture of the target unit."
            ),
        },
        "obstacles": {
            "value": {
                "box": [0.35, 0.35, 0.5],
                "rug": [0.7, 0.7, 0.005],
            },
            "unit": "m",
            "provenance": "synthetic/provisional",
            "synthetic": True,
            "source": (
                "no world DB entry: obstacles/furniture are null in the world "
                "database; illustrative placeholders only"
            ),
            "replacement_trigger": (
                "Replace with measured obstacles of the target unit."
            ),
        },
    },
}


def residential_assumptions() -> dict:
    """Return a deep copy of RESIDENTIAL_ASSUMPTIONS."""
    return copy.deepcopy(RESIDENTIAL_ASSUMPTIONS)


# ------------------------------------------------------------------- builder
def build_residential_worldbody(cfg=None) -> str:
    """Build the residential worldbody MJCF fragment.

    Returns a string containing ``<asset>`` material definitions followed by a
    ``<worldbody>`` holding the floor, walls, a door, corridors, stairs, a
    ramp, furniture and obstacles. Wrap it in ``<mujoco> ... </mujoco>`` (with
    ``<compiler>`` and ``<option>``) and load with
    ``mujoco.MjModel.from_xml`` / ``from_xml_path``.

    ``cfg`` is accepted for interface compatibility (the robot config from
    ``atlas_core.load_config``). No robot numbers are read from it: residential
    geometry is world-DB traced or synthetic/provisional only.

    All geoms are collision geoms (contype=1, conaffinity=1) so the worldbody
    can be used for collision-aware runs. Dimensions trace to
    K1/world_database/residential/apartment.json (ENV-RES-APT-001) unless
    marked synthetic/provisional in RESIDENTIAL_ASSUMPTIONS.
    """
    if cfg is not None and not isinstance(cfg, dict):
        raise TypeError("cfg must be a dict or None")

    half_door_w = _DOOR_WIDTH_M / 2.0
    half_door_h = _DOOR_HEIGHT_M / 2.0
    half_wall_t = _WALL_THICKNESS_M / 2.0
    half_wall_h = _WALL_HEIGHT_M / 2.0
    footprint_x, footprint_y = _APARTMENT_FOOTPRINT_M
    half_w = footprint_x / 2.0
    half_l = footprint_y / 2.0

    # Door opening is centred on the east wall; door leaf width equals the
    # traced clear width, so the wall gap is the traced width.
    east_north_y = (half_l + half_door_w) / 2.0
    east_north_half_y = (half_l - half_door_w) / 2.0

    asset = (
        '  <material name="res_clay_tile" rgba="0.88 0.64 0.48 1" '
        'specular="0.2" shininess="0.4"/>\n'
        '  <material name="res_wall" rgba="0.92 0.91 0.86 1" '
        'specular="0.1" shininess="0.2"/>\n'
        '  <material name="res_door" rgba="0.58 0.42 0.32 1" '
        'specular="0.3" shininess="0.3"/>\n'
        '  <material name="res_furniture" rgba="0.42 0.32 0.22 1" '
        'specular="0.2" shininess="0.2"/>\n'
        '  <material name="res_obstacle" rgba="0.4 0.4 0.4 1" '
        'specular="0.1" shininess="0.1"/>\n'
    )

    worldbody = [
        '  <light pos="0 0 4" dir="0 0 -1" diffuse="0.8 0.8 0.8"/>',
        # Floor: provided by the canonical robot MJCF (simulation/mujoco/atlas01.xml),
        # geom "floor" (plane, size 5x5, friction 1 0.5 0.1). The residential fragment
        # does not add a duplicate floor plane; it only contributes environment geoms
        # (walls, door, corridor, stairs, ramp, furniture, obstacles) that rest on
        # the canonical floor. The res_clay_tile material is still defined above and
        # used by those environment geoms.
        # Walls: synthetic dimensions (no wall entry in the world DB).
        (
            f'  <geom name="res_wall_west" type="box" size="{half_wall_t} {half_l} {half_wall_h}" '
            f'pos="-{half_w} 0 {half_wall_h}" material="res_wall" contype="1" conaffinity="1"/>'
        ),
        (
            f'  <geom name="res_wall_north" type="box" size="{half_w} {half_wall_t} {half_wall_h}" '
            f'pos="0 {half_l} {half_wall_h}" material="res_wall" contype="1" conaffinity="1"/>'
        ),
        (
            f'  <geom name="res_wall_south" type="box" size="{half_w} {half_wall_t} {half_wall_h}" '
            f'pos="0 -{half_l} {half_wall_h}" material="res_wall" contype="1" conaffinity="1"/>'
        ),
        (
            f'  <geom name="res_wall_east_north" type="box" size="{half_wall_t} {east_north_half_y} {half_wall_h}" '
            f'pos="{half_w} {east_north_y} {half_wall_h}" material="res_wall" contype="1" conaffinity="1"/>'
        ),
        (
            f'  <geom name="res_wall_east_south" type="box" size="{half_wall_t} {east_north_half_y} {half_wall_h}" '
            f'pos="{half_w} -{east_north_y} {half_wall_h}" material="res_wall" contype="1" conaffinity="1"/>'
        ),
        # Door: hinged leaf with traced width/height in the east wall opening.
        (
            f'  <body name="res_door_01" pos="{half_w} {-half_door_w} {half_door_h}">\n'
            f'    <joint name="res_door_01_hinge" type="hinge" axis="0 0 1" range="-1.5708 1.5708"/>\n'
            f'    <geom name="res_door_01_panel" type="box" size="{_DOOR_THICKNESS_M / 2.0} {half_door_w} {half_door_h}" '
            f'pos="0 {half_door_w} 0" material="res_door" contype="1" conaffinity="1"/>\n'
            "  </body>"
        ),
        # Corridor: traced width; turning area with traced 1.5 m diameter.
        (
            f'  <geom name="res_corridor_floor" type="box" size="{_CORRIDOR_WIDTH_M} {_CORRIDOR_WIDTH_M / 2.0} 0.005" '
            f'pos="0 0 0.005" material="res_clay_tile" contype="1" conaffinity="1"/>'
        ),
        (
            f'  <geom name="res_corridor_turning" type="box" size="{_CORRIDOR_TURNING_M / 2.0} {_CORRIDOR_TURNING_M / 2.0} 0.005" '
            f'pos="0 -{_CORRIDOR_TURNING_M / 2.0} 0.005" material="res_clay_tile" contype="1" conaffinity="1"/>'
        ),
        # Stairs: traced rise/tread/width; step count is synthetic.
    ]

    for i in range(_STAIR_COUNT):
        cx = 1.0 + i * _STAIR_TREAD_M + _STAIR_TREAD_M / 2.0
        cz = i * _STAIR_RISE_M + _STAIR_RISE_M / 2.0
        worldbody.append(
            f'  <geom name="res_stair_step_{i}" type="box" size="{_STAIR_TREAD_M / 2.0} {_STAIR_WIDTH_M / 2.0} {_STAIR_RISE_M / 2.0}" '
            f'pos="{cx} -2.0 {cz}" material="res_clay_tile" contype="1" conaffinity="1"/>'
        )

    worldbody += [
        # Ramp: traced 1:12 gradient; width/length synthetic.
        (
            f'  <body name="res_ramp" pos="0 0 {_RAMP_POS_Z}">\n'
            f'    <geom name="res_ramp" type="box" size="{2.0 * _RAMP_HALF_LEN_M} {_RAMP_WIDTH_M} {2.0 * _RAMP_HALF_THICK_M}" '
            f'pos="0 0 0" quat="{_RAMP_QUAT[0]} {_RAMP_QUAT[1]} {_RAMP_QUAT[2]} {_RAMP_QUAT[3]}" '
            f'material="res_clay_tile" contype="1" conaffinity="1"/>\n'
            "  </body>"
        ),
        # Furniture: synthetic/provisional (no world DB entry).
        (
            '  <geom name="res_furniture_table" type="box" size="0.4 0.4 0.4" '
            'pos="2 -1.5 0.4" material="res_furniture" contype="1" conaffinity="1"/>'
        ),
        (
            '  <geom name="res_furniture_chair" type="box" size="0.35 0.35 0.5" '
            'pos="2.4 -1.5 0.25" material="res_furniture" contype="1" conaffinity="1"/>'
        ),
        (
            '  <geom name="res_furniture_sofa" type="box" size="1.2 0.6 0.4" '
            'pos="-2 -2 0.2" material="res_furniture" contype="1" conaffinity="1"/>'
        ),
        # Obstacles: synthetic/provisional (no world DB entry).
        (
            '  <geom name="res_obstacle_box" type="box" size="0.35 0.35 0.5" '
            'pos="-2 2 0.25" material="res_obstacle" contype="1" conaffinity="1"/>'
        ),
        (
            '  <geom name="res_obstacle_rug" type="box" size="0.7 0.7 0.005" '
            'pos="-0.5 1.5 0.005" material="res_clay_tile" contype="1" conaffinity="1"/>'
        ),
    ]

    return (
        "<asset>\n"
        + asset
        + "</asset>\n<worldbody>\n"
        + "\n".join(worldbody)
        + "\n</worldbody>"
    )


# --------------------------------------------------- composite model loading


def _block_tag(xml: str, tag: str) -> str:
    """Return the complete opening tag of ``tag`` from ``xml``."""
    match = re.search(rf"<{tag}\b[^>]*>", xml)
    if match is None:
        raise ValueError(f"<{tag}> tag not found in {_MJCF_PATH}")
    return match.group(0)


def _block_inner(xml: str, tag: str) -> str:
    """Return the inner text of the top-level block ``<tag>...</tag>`` from ``xml``."""
    match = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", xml, re.DOTALL)
    if match is None:
        raise ValueError(f"<{tag}> block not found in {_MJCF_PATH}")
    return match.group(1).strip()


def _composite_xml(cfg) -> str:
    """Compose the canonical robot MJCF and the residential worldbody fragment
    into one MuJoCo XML string, in memory.

    The robot contributes ``<compiler>``, ``<option>``, ``<asset>``,
    ``<worldbody>``, ``<sensor>`` and ``<actuator>`` from the canonical
    ``atlas01.xml`` (never edited on disk); the residential fragment
    contributes its ``<asset>`` materials and ``<worldbody>`` geoms/bodies.
    Nothing is written to disk.
    """
    robot = _MJCF_PATH.read_text(encoding="utf-8")
    fragment = build_residential_worldbody(cfg)
    return (
        f'<mujoco model="{_COMPOSITE_MODEL_NAME}">\n'
        f"  {_block_tag(robot, 'compiler')}\n"
        f"  {_block_tag(robot, 'option')}\n"
        "  <asset>\n"
        f"    {_block_inner(robot, 'asset')}\n"
        f"    {_block_inner(fragment, 'asset')}\n"
        "  </asset>\n"
        "  <worldbody>\n"
        f"    {_block_inner(robot, 'worldbody')}\n"
        f"    {_block_inner(fragment, 'worldbody')}\n"
        "  </worldbody>\n"
        f"  <sensor>\n    {_block_inner(robot, 'sensor')}\n  </sensor>\n"
        f"  <actuator>\n    {_block_inner(robot, 'actuator')}\n  </actuator>\n"
        "</mujoco>\n"
    )


def load_residential_environment(cfg=None):
    """Load the canonical ATLAS-01 robot from ``simulation/mujoco/atlas01.xml``
    with the residential worldbody appended in memory, and compile the
    composite MuJoCo model.

    ``cfg`` is ``atlas_core.load_config()`` or a passed dict; robot geometry,
    joint/actuator counts and all other robot numbers come only from the
    canonical MJCF (generated from ``requirements/atlas01_config.json``).
    No robot numbers are read here.

    The MJCF on disk is read-only: the composite is assembled from text in
    memory and nothing is written to disk, so ``atlas01.xml`` stays
    byte-for-byte identical.

    Robot bodies, geoms, inertials, joints (25 hinge + 1 free), actuators
    (25 motors) and sensors come from the canonical MJCF; robot collision
    geoms retain their existing contype/conaffinity. The residential fragment
    contributes environment geoms, all collision geoms (contype=1,
    conaffinity=1), so robot and environment geometry coexist in one compiled
    model with no name duplication between the two fragments.

    Returns the compiled ``mujoco.MjModel``.
    """
    if cfg is not None and not isinstance(cfg, dict):
        raise TypeError("cfg must be a dict or None")
    if cfg is None:
        cfg = atlas_core.load_config()
    return mujoco.MjModel.from_xml_string(_composite_xml(cfg))


__all__ = [
    "RESIDENTIAL_ASSUMPTIONS",
    "build_residential_worldbody",
    "load_residential_environment",
    "residential_assumptions",
]
