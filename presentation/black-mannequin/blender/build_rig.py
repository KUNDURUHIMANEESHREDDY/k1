# build_rig.py — record of the exact code chunks executed via Blender MCP
# (R8 Task 1: armature + skin weights for the imported mannequin).
# Scene: live Blender scene with mannequin Imported (body/shoes/ear/earcap/wristband objects).
# Safe mode: bpy (+ mathutils for pose quaternions) only per chunk; no os/subprocess/eval/open.
#
# Evidence recorded during execution:
# - Side mapping: ear_L/earcap_L/wristband_L x-centres are +X (+0.091/+0.103/+0.443);
#   *_R objects are -X. Atlas left = robot +Y; model faces Blender -Y, so atlas left_* bones
#   are placed at +X (same side as *_L objects). Verified by printing object x-ranges.
# - Landmarks (coordinator values) checked against body mesh nearest-vertex distances:
#   shoulder 0.019 m, elbow 0.032 m, wrist 0.006 m, knee 0.030 m, ankle 0.030 m
#   (surface distances ~ limb radius for interior joint centres); hip/neck/waist are
#   interior points (0.058-0.089 m from surface, expected). No landmark adjusted.

# ----------------------------------------------------------------------
# CHUNK A: create armature + 26 bones (pelvis root + 25 atlas joints)
# Bone table: name, parent, head, tail (Blender coords: x right,
# y back (model faces -Y), z up). Atlas left_* at +X, right_* at -X.
# Co-located ball-joint bones (shoulder pitch/roll/yaw, hip yaw/roll/pitch,
# ankle pitch/roll) share the same head/tail segment.
# ----------------------------------------------------------------------
import bpy

BONES = [
    # name, parent, head, tail
    ("pelvis", None, (0.0, 0.0, 0.90), (0.0, 0.0, 1.02)),
    ("waist_yaw", "pelvis", (0.0, 0.0, 1.02), (0.0, 0.0, 1.42)),
    ("neck_yaw", "waist_yaw", (0.0, 0.0, 1.42), (0.0, 0.0, 1.55)),
    ("neck_pitch", "neck_yaw", (0.0, 0.0, 1.55), (0.0, 0.0, 1.78)),
    # right arm (atlas right = Blender -X)
    ("right_shoulder_pitch", "waist_yaw", (-0.21, 0.0, 1.45), (-0.43, 0.0, 1.13)),
    ("right_shoulder_roll", "right_shoulder_pitch", (-0.21, 0.0, 1.45), (-0.43, 0.0, 1.13)),
    ("right_shoulder_yaw", "right_shoulder_roll", (-0.21, 0.0, 1.45), (-0.43, 0.0, 1.13)),
    ("right_elbow_pitch", "right_shoulder_yaw", (-0.43, 0.0, 1.13), (-0.47, 0.0, 0.97)),
    ("right_wrist_roll", "right_elbow_pitch", (-0.47, 0.0, 0.97), (-0.50, 0.0, 0.80)),
    # left arm (atlas left = Blender +X, same side as *_L objects)
    ("left_shoulder_pitch", "waist_yaw", (0.21, 0.0, 1.45), (0.43, 0.0, 1.13)),
    ("left_shoulder_roll", "left_shoulder_pitch", (0.21, 0.0, 1.45), (0.43, 0.0, 1.13)),
    ("left_shoulder_yaw", "left_shoulder_roll", (0.21, 0.0, 1.45), (0.43, 0.0, 1.13)),
    ("left_elbow_pitch", "left_shoulder_yaw", (0.43, 0.0, 1.13), (0.47, 0.0, 0.97)),
    ("left_wrist_roll", "left_elbow_pitch", (0.47, 0.0, 0.97), (0.50, 0.0, 0.80)),
    # right leg (Blender -X)
    ("right_hip_yaw", "pelvis", (-0.10, 0.0, 0.95), (-0.11, 0.0, 0.51)),
    ("right_hip_roll", "right_hip_yaw", (-0.10, 0.0, 0.95), (-0.11, 0.0, 0.51)),
    ("right_hip_pitch", "right_hip_roll", (-0.10, 0.0, 0.95), (-0.11, 0.0, 0.51)),
    ("right_knee_pitch", "right_hip_pitch", (-0.11, 0.0, 0.51), (-0.11, 0.0, 0.10)),
    ("right_ankle_pitch", "right_knee_pitch", (-0.11, 0.0, 0.10), (-0.11, -0.15, 0.04)),
    ("right_ankle_roll", "right_ankle_pitch", (-0.11, 0.0, 0.10), (-0.11, -0.15, 0.04)),
    # left leg (Blender +X)
    ("left_hip_yaw", "pelvis", (0.10, 0.0, 0.95), (0.11, 0.0, 0.51)),
    ("left_hip_roll", "left_hip_yaw", (0.10, 0.0, 0.95), (0.11, 0.0, 0.51)),
    ("left_hip_pitch", "left_hip_roll", (0.10, 0.0, 0.95), (0.11, 0.0, 0.51)),
    ("left_knee_pitch", "left_hip_pitch", (0.11, 0.0, 0.51), (0.11, 0.0, 0.10)),
    ("left_ankle_pitch", "left_knee_pitch", (0.11, 0.0, 0.10), (0.11, -0.15, 0.04)),
    ("left_ankle_roll", "left_ankle_pitch", (0.11, 0.0, 0.10), (0.11, -0.15, 0.04)),
]

existing = bpy.data.objects.get("MannequinArmature")
if existing:
    bpy.data.objects.remove(existing, do_unlink=True)

arm_data = bpy.data.armatures.new("MannequinArmature")
arm = bpy.data.objects.new("MannequinArmature", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

ebones = {}
for name, parent, head, tail in BONES:
    eb = arm_data.edit_bones.new(name)
    eb.head = head
    eb.tail = tail
    eb.use_deform = True
    ebones[name] = eb
for name, parent, head, tail in BONES:
    if parent:
        ebones[name].parent = ebones[parent]
        ebones[name].use_connect = False

bpy.ops.object.mode_set(mode='OBJECT')
print("armature created bones=", len(arm_data.bones))
for name, parent, head, tail in BONES:
    b = arm_data.bones[name]
    print("BONE", name, "parent=", parent, "head=", [round(v, 3) for v in b.head_local],
          "tail=", [round(v, 3) for v in b.tail_local])

# ----------------------------------------------------------------------
# CHUNK B: vertex groups (all 26 bone names on every skinned object)
# ----------------------------------------------------------------------
import bpy

BONE_NAMES = [
    "pelvis", "waist_yaw", "neck_yaw", "neck_pitch",
    "right_shoulder_pitch", "right_shoulder_roll", "right_shoulder_yaw",
    "right_elbow_pitch", "right_wrist_roll",
    "left_shoulder_pitch", "left_shoulder_roll", "left_shoulder_yaw",
    "left_elbow_pitch", "left_wrist_roll",
    "right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee_pitch",
    "right_ankle_pitch", "right_ankle_roll",
    "left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee_pitch",
    "left_ankle_pitch", "left_ankle_roll",
]
SKINNED = ["body", "shoes", "ear_R", "ear_L", "earcap_R", "earcap_L",
           "wristband_R", "wristband_L"]
for objname in SKINNED:
    o = bpy.data.objects[objname]
    for vg in list(o.vertex_groups):
        o.vertex_groups.remove(vg)
    for bn in BONE_NAMES:
        o.vertex_groups.new(name=bn)
    print(objname, "vertex_groups=", len(o.vertex_groups))

# ----------------------------------------------------------------------
# CHUNK C: body skin weights — inverse-distance^2 to 16 bone segments,
# top-3 segments kept, weights normalised per segment, then each segment's
# weight split among its bones by SHARES (co-located ball-joint groups).
# Iteration 1 (after pose-test screenshot showed armpit shear with equal
# thirds): pitch-dominant shares — shoulder pitch .65/roll .175/yaw .175,
# hip pitch .65/yaw .175/roll .175, ankle pitch .7/roll .3.
# Executed in bounded vertex ranges: 0-8000, 8000-16000, 16000-24000,
# 24000-32000, 32000-40000, 40000-48000, 48000-54997.
# ----------------------------------------------------------------------
import bpy

SEGMENTS = [
    # ax, ay, az, bx, by, bz, bones sharing this segment
    (0.0, 0.0, 0.90, 0.0, 0.0, 1.02, ["pelvis"], [1.0]),
    (0.0, 0.0, 1.02, 0.0, 0.0, 1.42, ["waist_yaw"], [1.0]),
    (0.0, 0.0, 1.42, 0.0, 0.0, 1.55, ["neck_yaw"], [1.0]),
    (0.0, 0.0, 1.55, 0.0, 0.0, 1.78, ["neck_pitch"], [1.0]),
    (-0.21, 0.0, 1.45, -0.43, 0.0, 1.13,
     ["right_shoulder_pitch", "right_shoulder_roll", "right_shoulder_yaw"],
     [0.65, 0.175, 0.175]),
    (-0.43, 0.0, 1.13, -0.47, 0.0, 0.97, ["right_elbow_pitch"], [1.0]),
    (-0.47, 0.0, 0.97, -0.50, 0.0, 0.80, ["right_wrist_roll"], [1.0]),
    (0.21, 0.0, 1.45, 0.43, 0.0, 1.13,
     ["left_shoulder_pitch", "left_shoulder_roll", "left_shoulder_yaw"],
     [0.65, 0.175, 0.175]),
    (0.43, 0.0, 1.13, 0.47, 0.0, 0.97, ["left_elbow_pitch"], [1.0]),
    (0.47, 0.0, 0.97, 0.50, 0.0, 0.80, ["left_wrist_roll"], [1.0]),
    (-0.10, 0.0, 0.95, -0.11, 0.0, 0.51,
     ["right_hip_yaw", "right_hip_roll", "right_hip_pitch"],
     [0.175, 0.175, 0.65]),
    (-0.11, 0.0, 0.51, -0.11, 0.0, 0.10, ["right_knee_pitch"], [1.0]),
    (-0.11, 0.0, 0.10, -0.11, -0.15, 0.04,
     ["right_ankle_pitch", "right_ankle_roll"], [0.7, 0.3]),
    (0.10, 0.0, 0.95, 0.11, 0.0, 0.51,
     ["left_hip_yaw", "left_hip_roll", "left_hip_pitch"],
     [0.175, 0.175, 0.65]),
    (0.11, 0.0, 0.51, 0.11, 0.0, 0.10, ["left_knee_pitch"], [1.0]),
    (0.11, 0.0, 0.10, 0.11, -0.15, 0.04,
     ["left_ankle_pitch", "left_ankle_roll"], [0.7, 0.3]),
]

def seg_d2(px, py, pz, ax, ay, az, bx, by, bz):
    abx = bx - ax; aby = by - ay; abz = bz - az
    apx = px - ax; apy = py - ay; apz = pz - az
    ab2 = abx * abx + aby * aby + abz * abz
    if ab2 <= 0.0:
        t = 0.0
    else:
        t = (apx * abx + apy * aby + apz * abz) / ab2
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
    dx = apx - abx * t; dy = apy - aby * t; dz = apz - abz * t
    return dx * dx + dy * dy + dz * dz

body = bpy.data.objects["body"]
START = 0          # <-- per-chunk range start (0, 8000, 16000, ...)
END = 8000         # <-- per-chunk range end (exclusive; last chunk 54997)
groups = dict((bn, body.vertex_groups[bn]) for bn in
              ["pelvis", "waist_yaw", "neck_yaw", "neck_pitch",
               "right_shoulder_pitch", "right_shoulder_roll", "right_shoulder_yaw",
               "right_elbow_pitch", "right_wrist_roll",
               "left_shoulder_pitch", "left_shoulder_roll", "left_shoulder_yaw",
               "left_elbow_pitch", "left_wrist_roll",
               "right_hip_yaw", "right_hip_roll", "right_hip_pitch", "right_knee_pitch",
               "right_ankle_pitch", "right_ankle_roll",
               "left_hip_yaw", "left_hip_roll", "left_hip_pitch", "left_knee_pitch",
               "left_ankle_pitch", "left_ankle_roll"])
verts = body.data.vertices
for vi in range(START, END):
    v = verts[vi].co
    px = v.x; py = v.y; pz = v.z
    scored = []
    for si, seg in enumerate(SEGMENTS):
        d2 = seg_d2(px, py, pz, seg[0], seg[1], seg[2], seg[3], seg[4], seg[5])
        scored.append((1.0 / (d2 + 1e-6), si))
    scored.sort(reverse=True)
    top = scored[:3]
    total = top[0][0] + top[1][0] + top[2][0]
    for w, si in top:
        sw = w / total
        bones = SEGMENTS[si][6]
        shares = SEGMENTS[si][7]
        for bn, share in zip(bones, shares):
            groups[bn].add([vi], sw * share, 'REPLACE')
print("body weights done range", START, END)

# ----------------------------------------------------------------------
# CHUNK D: small-object weights (exceptions to distance weighting)
# - ear_R/ear_L/earcap_R/earcap_L -> neck_pitch 1.0
# - wristband_R/L -> same-side wrist_roll 1.0
# - shoes -> per-vertex side by x sign (atlas left = +X):
#   ankle_pitch 0.6 + ankle_roll 0.4 of that side
# ----------------------------------------------------------------------
import bpy

def set_all_weight(objname, bonename, weight):
    o = bpy.data.objects[objname]
    vg = o.vertex_groups[bonename]
    idx = [i for i in range(len(o.data.vertices))]
    vg.add(idx, weight, 'REPLACE')
    print(objname, bonename, weight, "verts=", len(idx))

set_all_weight("ear_R", "neck_pitch", 1.0)
set_all_weight("ear_L", "neck_pitch", 1.0)
set_all_weight("earcap_R", "neck_pitch", 1.0)
set_all_weight("earcap_L", "neck_pitch", 1.0)
set_all_weight("wristband_R", "right_wrist_roll", 1.0)
set_all_weight("wristband_L", "left_wrist_roll", 1.0)

shoes = bpy.data.objects["shoes"]
vg_rp = shoes.vertex_groups["right_ankle_pitch"]
vg_rr = shoes.vertex_groups["right_ankle_roll"]
vg_lp = shoes.vertex_groups["left_ankle_pitch"]
vg_lr = shoes.vertex_groups["left_ankle_roll"]
for vi, v in enumerate(shoes.data.vertices):
    if v.co.x >= 0.0:   # Blender +X = atlas left side
        vg_lp.add([vi], 0.6, 'REPLACE')
        vg_lr.add([vi], 0.4, 'REPLACE')
    else:
        vg_rp.add([vi], 0.6, 'REPLACE')
        vg_rr.add([vi], 0.4, 'REPLACE')
print("shoes weights done verts=", len(shoes.data.vertices))

# ----------------------------------------------------------------------
# CHUNK E: Armature modifiers on all 8 skinned objects
# ----------------------------------------------------------------------
import bpy

arm = bpy.data.objects["MannequinArmature"]
for objname in ["body", "shoes", "ear_R", "ear_L", "earcap_R", "earcap_L",
                "wristband_R", "wristband_L"]:
    o = bpy.data.objects[objname]
    for m in list(o.modifiers):
        if m.type == 'ARMATURE':
            o.modifiers.remove(m)
    mod = o.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm
    print(objname, "armature_mod_object=", mod.object.name)

# ----------------------------------------------------------------------
# CHUNK F: pose test — right elbow pitch 40 deg + right shoulder pitch
# 50 deg about the bones' local X-perpendicular bend axis as executed
# (axis/angle adjusted after look screenshots; see execution log).
# Then CHUNK G clears the pose back to rest before saving.
# ----------------------------------------------------------------------
import bpy
from mathutils import Quaternion

arm = bpy.data.objects["MannequinArmature"]
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='POSE')
elbow = arm.pose.bones["right_elbow_pitch"]
shoulder = arm.pose.bones["right_shoulder_pitch"]
print("elbow rot_mode=", elbow.rotation_mode, "shoulder rot_mode=", shoulder.rotation_mode)
elbow.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), -0.698132)    # 40 deg (sign: + bent backward, verified by look)
shoulder.rotation_quaternion = Quaternion((1.0, 0.0, 0.0), -0.872665)  # 50 deg (sign: + swung backward, verified by look)
bpy.context.view_layer.update()
print("posed elbow head world=", [round(v, 3) for v in elbow.matrix.translation])
print("posed wrist head world=", [round(v, 3) for v in arm.pose.bones["right_wrist_roll"].matrix.translation])

# CHUNK G: clear pose to rest
import bpy
from mathutils import Quaternion

arm = bpy.data.objects["MannequinArmature"]
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='POSE')
IDENT = Quaternion((1.0, 0.0, 0.0), 0.0)
for pb in arm.pose.bones:
    pb.rotation_quaternion = IDENT
    pb.location = (0.0, 0.0, 0.0)
    pb.scale = (1.0, 1.0, 1.0)
bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode='OBJECT')
print("pose cleared to rest")

# ----------------------------------------------------------------------
# CHUNK H: save rigged blend
# ----------------------------------------------------------------------
import bpy

r = bpy.ops.wm.save_as_mainfile(
    filepath="C:/Users/himan/Downloads/robs/presentation/black-mannequin/blender/mannequin_rigged.blend")
print("save_result=", r)
print("blend_filepath=", bpy.data.filepath)
