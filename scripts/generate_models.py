"""ATLAS-01 model generator.

One canonical config in, three derived artefacts out:
  robot-description/urdf/atlas01.urdf     - plain URDF (no xacro layer)
  simulation/mujoco/atlas01.xml           - MuJoCo MJCF
  mechanical/cad/atlas01_cad_spec.json    - solid placement spec for the FreeCAD macro

Output is deterministic: the same config always produces byte-identical files.
Run with --check to verify the files on disk still match the config.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

import atlas_core as core

URDF_REL = Path("robot-description") / "urdf" / "atlas01.urdf"
MJCF_REL = Path("simulation") / "mujoco" / "atlas01.xml"
CAD_SPEC_REL = Path("mechanical") / "cad" / "atlas01_cad_spec.json"

MATERIAL_COLLISION_GROUP = "3"
MATERIAL_VISUAL_GROUP = "2"


def num(value, digits=6):
    return f"{float(value):.{digits}g}"


def _xml_escape(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------------------ URDF

def _urdf_inertia_block(link, indent):
    inertial = core.link_inertial(link)
    com = " ".join(num(v) for v in inertial["com_m"])
    m = inertial["inertia_kg_m2"]
    attrs = " ".join(
        f"{key}=\"{num(val, 8)}\""
        for key, val in (
            ("ixx", m[0, 0]), ("ixy", m[0, 1]), ("ixz", m[0, 2]),
            ("iyy", m[1, 1]), ("iyz", m[1, 2]), ("izz", m[2, 2]),
        )
    )
    return [
        f"{indent}<inertial>",
        f"{indent}  <origin xyz=\"{com}\" rpy=\"0 0 0\"/>",
        f"{indent}  <mass value=\"{num(inertial['mass_kg'])}\"/>",
        f"{indent}  <inertia {attrs}/>",
        f"{indent}</inertial>",
    ]


def _urdf_geometry_block(prim, tag, indent):
    origin = " ".join(num(v) for v in prim["origin"])
    rpy = " ".join(num(v) for v in prim.get("rpy", [0.0, 0.0, 0.0]))
    if prim["type"] == "box":
        geometry = f"<box size=\"{' '.join(num(v) for v in prim['size'])}\"/>"
    elif prim["type"] == "cylinder":
        geometry = f"<cylinder radius=\"{num(prim['radius'])}\" length=\"{num(prim['length'])}\"/>"
    else:
        geometry = f"<sphere radius=\"{num(prim['radius'])}\"/>"
    return [
        f"{indent}<{tag}>",
        f"{indent}  <origin xyz=\"{origin}\" rpy=\"{rpy}\"/>",
        f"{indent}  <geometry>{geometry}</geometry>",
        f"{indent}</{tag}>",
    ]


def generate_urdf(cfg, sha):
    lines = ['<?xml version="1.0"?>',
             f"<!-- {core.GENERATED_BANNER.format(sha=sha)} -->",
             f"<!-- Zero pose: standing. Units: m, kg, rad. Status: {cfg['meta']['status']}. -->",
             f"<robot name=\"atlas01\">"]
    root_link = cfg["frames"]["root_link"]
    floating = cfg["frames"]["root_joint_type"] == "free"
    if floating:
        lines.append("  <!-- URDF has no floating base. The root link is attached to a virtual world link by a")
        lines.append("       URDF floating joint, which MuJoCo imports as a free joint. The initial pose is set")
        lines.append("       by the simulator, not by this file. -->")
        lines.append("  <link name=\"world\"/>")
    for link in cfg["links"]:
        lines.append(f"  <link name=\"{link['name']}\">")
        lines.extend(_urdf_inertia_block(link, "    "))
        for prim in link["visual"]:
            lines.extend(_urdf_geometry_block(prim, "visual", "    "))
        for prim in link["collision"]:
            lines.extend(_urdf_geometry_block(prim, "collision", "    "))
        lines.append("  </link>")
    if floating:
        lines.append(f"  <joint name=\"{cfg['frames']['root_joint']}\" type=\"floating\">")
        lines.append("    <parent link=\"world\"/>")
        lines.append(f"    <child link=\"{root_link}\"/>")
        lines.append("  </joint>")
    for joint in cfg["joints"]:
        lower, upper = joint["limit_rad"]
        origin = " ".join(num(v) for v in joint["origin_m"])
        rpy = " ".join(num(v) for v in joint.get("rpy_rad", [0.0, 0.0, 0.0]))
        axis = " ".join(num(v) for v in joint["axis"])
        lines.append(f"  <joint name=\"{joint['name']}\" type=\"revolute\">")
        lines.append(f"    <parent link=\"{joint['parent']}\"/>")
        lines.append(f"    <child link=\"{joint['child']}\"/>")
        lines.append(f"    <origin xyz=\"{origin}\" rpy=\"{rpy}\"/>")
        lines.append(f"    <axis xyz=\"{axis}\"/>")
        lines.append(
            f"    <limit lower=\"{num(lower)}\" upper=\"{num(upper)}\" "
            f"effort=\"{num(joint['torque_max_nm'])}\" velocity=\"{num(joint['velocity_max_rad_s'])}\"/>"
        )
        lines.append("  </joint>")
    lines.append("</robot>")
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------------ MJCF

def _mjcf_geom(prim, link_name, role, indent):
    name = f"{link_name}_{role}"
    attrs = [f"name=\"{name}\""]
    if prim["type"] == "box":
        size = " ".join(num(v / 2.0) for v in prim["size"])
        attrs.append(f"type=\"box\" size=\"{size}\"")
    elif prim["type"] == "cylinder":
        attrs.append(f"type=\"cylinder\" size=\"{num(prim['radius'])} {num(prim['length'] / 2.0)}\"")
    else:
        attrs.append(f"type=\"sphere\" size=\"{num(prim['radius'])}\"")
    origin = " ".join(num(v) for v in prim["origin"])
    attrs.append(f"pos=\"{origin}\"")
    rpy = prim.get("rpy", [0.0, 0.0, 0.0])
    if any(abs(float(v)) > 0 for v in rpy):
        quat = core.quat_from_rpy(rpy)
        attrs.append("quat=\"" + " ".join(num(v) for v in quat) + "\"")
    if role == "visual":
        attrs.append(f"group=\"{MATERIAL_VISUAL_GROUP}\" contype=\"0\" conaffinity=\"0\" material=\"atlas_body\"")
    else:
        # Collide with the floor (contype 1) only; robot self-collision stays disabled
        # because adjacent and hanging-arm collision geoms overlap at the zero pose.
        attrs.append(f"group=\"{MATERIAL_COLLISION_GROUP}\" contype=\"2\" conaffinity=\"1\"")
    return f"{indent}<geom {' '.join(attrs)}/>"


def _mjcf_joint(joint, indent):
    """Emit one hinge joint with its config-driven damping and armature."""
    actuation = ACTUATION_GLOBAL["joints"][joint["name"]]
    lower, upper = joint["limit_rad"]
    axis = " ".join(num(v) for v in joint["axis"])
    return (
        f"{indent}<joint name=\"{joint['name']}\" type=\"hinge\" axis=\"{axis}\" "
        f"range=\"{num(lower)} {num(upper)}\" "
        f"damping=\"{num(actuation['damping_nms_per_rad'])}\" "
        f"armature=\"{num(actuation['armature_kg_m2'])}\"/>"
    )


def _mjcf_body(link, children, joints_to_child, indent="    "):
    """Emit a link body together with the joint that produces it and its descendants."""
    name = link["name"]
    inertial = core.link_inertial(link)
    lines = [f"{indent}<body name=\"{name}\">"]
    for joint in joints_to_child.get(name, []):
        lines.append(_mjcf_joint(joint, indent + "  "))
    com = " ".join(num(v) for v in inertial["com_m"])
    m = inertial["inertia_kg_m2"]
    full = " ".join(num(v, 8) for v in (m[0, 0], m[1, 1], m[2, 2], m[0, 1], m[0, 2], m[1, 2]))
    lines.append(f"{indent}  <inertial pos=\"{com}\" mass=\"{num(inertial['mass_kg'])}\" fullinertia=\"{full}\"/>")
    for prim in link["visual"]:
        lines.append(_mjcf_geom(prim, name, "visual", indent + "  "))
    for prim in link["collision"]:
        lines.append(_mjcf_geom(prim, name, "collision", indent + "  "))
    lines.extend(_mjcf_sites(link, indent + "  "))
    for joint in children.get(name, []):
        child = link_map_global[joint["child"]]
        lines.append(
            f"{indent}  <body name=\"{child['name']}\" pos=\"{' '.join(num(v) for v in joint['origin_m'])}\">"
        )
        inner = _mjcf_child_body(child, indent + "    ")
        lines.extend(inner)
        lines.append(f"{indent}  </body>")
    lines.append(f"{indent}</body>")
    return lines


def _mjcf_child_body(link, indent):
    """Body element body: the <body name=...> wrapper is written by the caller."""
    name = link["name"]
    inertial = core.link_inertial(link)
    lines = []
    for joint in joints_to_child_global.get(name, []):
        lines.append(_mjcf_joint(joint, indent))
    com = " ".join(num(v) for v in inertial["com_m"])
    m = inertial["inertia_kg_m2"]
    full = " ".join(num(v, 8) for v in (m[0, 0], m[1, 1], m[2, 2], m[0, 1], m[0, 2], m[1, 2]))
    lines.append(f"{indent}<inertial pos=\"{com}\" mass=\"{num(inertial['mass_kg'])}\" fullinertia=\"{full}\"/>")
    for prim in link["visual"]:
        lines.append(_mjcf_geom(prim, name, "visual", indent))
    for prim in link["collision"]:
        lines.append(_mjcf_geom(prim, name, "collision", indent))
    lines.extend(_mjcf_sites(link, indent))
    for joint in children_global.get(name, []):
        child = link_map_global[joint["child"]]
        lines.append(
            f"{indent}<body name=\"{child['name']}\" pos=\"{' '.join(num(v) for v in joint['origin_m'])}\">"
        )
        lines.extend(_mjcf_child_body(child, indent + "  "))
        lines.append(f"{indent}</body>")
    return lines


def _mjcf_sites(link, indent):
    lines = []
    for sensor in SENSORS_BY_LINK.get(link["name"], []):
        if sensor["type"] == "camera":
            pos = " ".join(num(v) for v in sensor["origin_m"])
            look = np.asarray(sensor["look_axis"], dtype=float)
            look = look / np.linalg.norm(look)
            x_axis = np.array([0.0, -1.0, 0.0])
            y_axis = np.array([0.0, 0.0, 1.0])
            if abs(float(look @ np.array([1.0, 0.0, 0.0])) - 1.0) > 1e-9:
                raise ValueError("only look_axis = +X is implemented for cameras")
            lines.append(
                f"{indent}<camera name=\"{sensor['name']}\" pos=\"{pos}\" "
                f"xyaxes=\"{' '.join(num(v) for v in x_axis)} {' '.join(num(v) for v in y_axis)}\" "
                f"fovy=\"{num(sensor.get('fov_y_deg', 60.0))}\"/>"
            )
        else:
            pos = " ".join(num(v) for v in sensor["origin_m"])
            lines.append(f"{indent}<site name=\"{sensor['name']}_site\" pos=\"{pos}\" size=\"0.01\"/>")
    return lines


link_map_global = {}
children_global = {}
joints_to_child_global = {}
SENSORS_BY_LINK = {}
ACTUATION_GLOBAL = {"gear_ratio": 1.0, "joints": {}}


def generate_mjcf(cfg, sha):
    global link_map_global, children_global, joints_to_child_global, SENSORS_BY_LINK, ACTUATION_GLOBAL
    link_map_global = core.link_map(cfg)
    children_global = core.joints_by_parent(cfg)
    joints_to_child_global = {}
    for joint in cfg["joints"]:
        joints_to_child_global.setdefault(joint["child"], []).append(joint)
    SENSORS_BY_LINK = {}
    for sensor in cfg["sensors"]:
        SENSORS_BY_LINK.setdefault(sensor["link"], []).append(sensor)
    ACTUATION_GLOBAL = cfg["actuation"]

    sim = cfg["simulation_defaults"]
    root_name = cfg["frames"]["root_link"]
    root_height = core.root_height_offset(cfg)
    friction = " ".join(num(v) for v in sim["floor_friction"])

    lines = ['<mujoco model="atlas01">',
             f"  <!-- {core.GENERATED_BANNER.format(sha=sha)} -->",
             f"  <!-- Zero pose standing. Root link pitched in at z={num(root_height)} m (derived from geometry). -->",
             '  <compiler angle="radian" autolimits="true"/>',
             f'  <option timestep="{num(sim["timestep_s"])}" gravity="0 0 -{num(sim["gravity_m_s2"])}" '
             f'integrator="{sim["integrator"]}"/>',
             '  <asset>',
             '    <texture name="grid" type="2d" builtin="checker" rgb1="0.1 0.15 0.2" rgb2="0.2 0.3 0.4" width="100" height="100"/>',
             '    <material name="grid" texture="grid" texrepeat="8 8" texuniform="true"/>',
             '    <material name="atlas_body" rgba="0.72 0.75 0.8 1" specular="0.15" shininess="0.3"/>',
             '  </asset>',
             '  <worldbody>',
             '    <light pos="0 0 3" dir="0 0 -1" diffuse="0.7 0.7 0.7"/>',
             f'    <geom name="floor" type="plane" size="5 5 0.1" material="grid" friction="{friction}" condim="3"/>',
             f'    <body name="{root_name}" pos="0 0 {num(root_height)}">',
             f'      <freejoint name="{cfg["frames"]["root_joint"]}"/>']

    root = link_map_global[root_name]
    inertial = core.link_inertial(root)
    com = " ".join(num(v) for v in inertial["com_m"])
    m = inertial["inertia_kg_m2"]
    full = " ".join(num(v, 8) for v in (m[0, 0], m[1, 1], m[2, 2], m[0, 1], m[0, 2], m[1, 2]))
    lines.append(f'      <inertial pos="{com}" mass="{num(inertial["mass_kg"])}" fullinertia="{full}"/>')
    for prim in root["visual"]:
        lines.append(_mjcf_geom(prim, root_name, "visual", "      "))
    for prim in root["collision"]:
        lines.append(_mjcf_geom(prim, root_name, "collision", "      "))
    lines.extend(_mjcf_sites(root, "      "))
    for joint in children_global.get(root_name, []):
        child = link_map_global[joint["child"]]
        lines.append(
            f"      <body name=\"{child['name']}\" pos=\"{' '.join(num(v) for v in joint['origin_m'])}\">"
        )
        lines.extend(_mjcf_child_body(child, "        "))
        lines.append("      </body>")
    lines.append("    </body>")
    lines.append("  </worldbody>")
    lines.append("  <sensor>")
    for sensor in cfg["sensors"]:
        if sensor["type"] == "imu":
            lines.append(f"    <accelerometer name=\"{sensor['name']}_acc\" site=\"{sensor['name']}_site\"/>")
            lines.append(f"    <gyro name=\"{sensor['name']}_gyro\" site=\"{sensor['name']}_site\"/>")
        elif sensor["type"] == "foot_contact":
            lines.append(f"    <touch name=\"{sensor['name']}\" site=\"{sensor['name']}_site\"/>")
    lines.append("  </sensor>")
    lines.append("  <actuator>")
    gear = num(ACTUATION_GLOBAL["gear_ratio"])
    for joint in cfg["joints"]:
        torque = num(joint["torque_max_nm"])
        lines.append(
            f"    <motor name=\"{joint['name']}_actuator\" joint=\"{joint['name']}\" "
            f"gear=\"{gear}\" ctrlrange=\"-{torque} {torque}\" forcerange=\"-{torque} {torque}\"/>"
        )
    lines.append("  </actuator>")
    lines.append("</mujoco>")
    return "\n".join(lines) + "\n"


# -------------------------------------------------------------------- CAD spec

def generate_cad_spec(cfg, sha):
    transforms = core.zero_pose_transforms(cfg)
    ground = np.eye(4)
    ground[2, 3] = core.root_height_offset(cfg)
    solids = []
    for link in cfg["links"]:
        world = ground @ transforms[link["name"]]
        for index, prim in enumerate(link["visual"]):
            local = np.eye(4)
            local[:3, :3] = core.primitive_rotation(prim)
            local[:3, 3] = prim["origin"]
            matrix = world @ local
            if prim["type"] == "box":
                dims = {"size": [float(v) for v in prim["size"]]}
            elif prim["type"] == "cylinder":
                dims = {"radius": float(prim["radius"]), "length": float(prim["length"])}
            else:
                dims = {"radius": float(prim["radius"])}
            solids.append({
                "name": f"{link['name']}_solid_{index}",
                "link": link["name"],
                "shape": prim["type"],
                "dims": dims,
                "mass_kg": float(link["mass_kg"]),
                "matrix_4x4": [float(v) for v in matrix.reshape(-1)],
            })
    spec = {
        "schema_version": "1.0.0",
        "source": {"config": "requirements/atlas01_config.json", "sha256": sha},
        "status": cfg["meta"]["status"],
        "units": "m",
        "note": "Preliminary parametric solid layout at the zero pose, world coordinates, ground plane at z=0. Primitives only, no mating features, no tolerances.",
        "solids": solids,
    }
    return json.dumps(spec, indent=2) + "\n"


# ----------------------------------------------------------------------- drive

def generate_all(cfg, sha):
    return {
        URDF_REL: generate_urdf(cfg, sha),
        MJCF_REL: generate_mjcf(cfg, sha),
        CAD_SPEC_REL: generate_cad_spec(cfg, sha),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(core.DEFAULT_CONFIG))
    parser.add_argument("--out-dir", default=str(core.REPO_ROOT))
    parser.add_argument("--check", action="store_true", help="verify files on disk match the config; write nothing")
    args = parser.parse_args(argv)

    cfg = core.load_config(args.config)
    sha = core.config_sha256(args.config)
    out_root = Path(args.out_dir)
    outputs = generate_all(cfg, sha)

    if args.check:
        stale = []
        for rel, text in outputs.items():
            path = out_root / rel
            if not path.exists():
                stale.append(f"missing: {rel}")
            elif path.read_text(encoding="utf-8") != text:
                stale.append(f"stale (regenerate): {rel}")
        for item in stale:
            print(item)
        if stale:
            print("generated files do not match the canonical config; run scripts/generate_models.py")
            return 1
        print(f"up to date: {len(outputs)} generated files match config sha256 {sha[:12]}")
        return 0

    for rel, text in outputs.items():
        path = out_root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {rel} ({len(text)} bytes)")
    print(f"source config sha256 {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())