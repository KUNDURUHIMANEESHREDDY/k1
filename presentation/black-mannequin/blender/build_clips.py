# build_clips.py — record of keyframing chunks executed via Blender MCP
# (R8 Task 2: idle/wave/walk clips on MannequinArmature + CSV/GLB export).
# Safe mode: bpy (+ mathutils) only per chunk; no os/subprocess/eval/open.
#
# Sign conventions (verified by test displacement, +20 deg local X per bone,
# child-head delta printed; model faces Blender -Y so forward = -Y):
#   shoulder_pitch (L/R): +deg -> elbow +Y (backward)  => forward raise = NEGATIVE X
#   elbow_pitch    (L/R): +deg -> wrist +Y (backward)  => flexion       = NEGATIVE X
#   hip_pitch      (L/R): +deg -> knee  +Y (backward)  => forward swing = NEGATIVE X
#   knee_pitch     (L/R): +deg -> ankle +Y (backward)  => flexion       = POSITIVE X
#   ankle_pitch    (L/R): +deg -> toe down/back        => toe-up        = NEGATIVE X
#   neck_pitch:           +deg -> head top -Y/z down   => nod forward   = POSITIVE X
#   waist_yaw / neck_yaw / wrist_roll: rotation about local Y (bone axis);
#   positive yaw turns face toward +X (figure left).
#
# Loop handling (walk): keys every frame 1..24, phase=(f-1)/24*2pi, so the
# frame-24 key equals frame-1 values exactly; playback loops 1->24->1.
# Idle keys at frames 1/25/49/73/96 (frame-1 indexing of a 96-frame sine,
# phase=(f-1)/96*2pi); CSV time_s = (frame-1)/24 for all clips.
# Actions are stored as NLA strips (one track per clip) after sampling.
# joint_dump.csv was assembled with file tools from MCP print batches
# (header + per-clip lines collected live; no background blender script).

# ----------------------------------------------------------------------
# CHUNK 1: setup — read fps (set 24 if needed), reset pose to rest
# ----------------------------------------------------------------------
import bpy

sc = bpy.context.scene
print("fps_before=", sc.render.fps, "fps_base=", sc.render.fps_base)
try:
    sc.render.fps = 24
    print("fps_set=", sc.render.fps)
except TypeError as e:
    print("fps_set_TypeError=", e)
arm = bpy.data.objects["MannequinArmature"]
if arm.animation_data is None:
    arm.animation_data_create()
print("armature=", arm.name, "bones=", len(arm.data.bones))

# ----------------------------------------------------------------------
# CHUNK 2 (helper, repeated per clip chunk): reset pose, then keyframes.
# set_rot(bone, axis, deg): rotation_quaternion = Quaternion(axis, rad),
# keyframe_insert rotation_quaternion at frame.
# key_pelvis_z(frame, z): pelvis location (0,0,z) keyframed.
# ----------------------------------------------------------------------
import bpy
import math
from mathutils import Quaternion

def reset_pose(arm):
    ident = Quaternion((1.0, 0.0, 0.0), 0.0)
    for pb in arm.pose.bones:
        pb.rotation_quaternion = ident
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

def set_rot(pb, axis, deg, frame):
    pb.rotation_quaternion = Quaternion(axis, math.radians(deg))
    pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)

def make_action(arm, name):
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    try:
        slots = act.slots
        print(name, "slots_before=", len(slots))
        if len(slots) == 0:
            slot = slots.new(id_type='OBJECT', name=arm.name)
            arm.animation_data.action_slot = slot
            print(name, "slot_created=", slot.name)
    except Exception as e:
        print(name, "slot_check_error=", e)
    return act

# -- Anim_Idle (frames 1..96 @24fps; keys 1/25/49/73/96) --
arm = bpy.data.objects["MannequinArmature"]
bpy.context.view_layer.objects.active = arm
reset_pose(arm)
act = make_action(arm, "Anim_Idle")
pb = arm.pose.bones
for f in (1, 25, 49, 73, 96):
    ph = 2.0 * math.pi * (float(f - 1) / 96.0)
    set_rot(pb["neck_pitch"], (1, 0, 0), 2.0 * math.sin(ph), f)
    set_rot(pb["waist_yaw"], (0, 1, 0), 1.5 * math.sin(ph + 0.8), f)
    set_rot(pb["left_shoulder_pitch"], (1, 0, 0), -1.5 * math.sin(ph), f)
    set_rot(pb["right_shoulder_pitch"], (1, 0, 0),
            -1.5 * math.sin(ph + math.pi / 2.0), f)
    pelvis = pb["pelvis"]
    pelvis.location = (0.0, 0.0, 0.003 * math.sin(ph))
    pelvis.keyframe_insert(data_path="location", frame=f)
print("Anim_Idle keyed; action=", act.name)

# ----------------------------------------------------------------------
# CHUNK 3: Anim_Wave (frames 1..72)
# right shoulder_pitch raise forward 70deg by f12, hold to f60, rest f72
# (forward = negative X); elbow flexion 20..50deg 3 cycles f12..60;
# wrist_roll +-25deg same span; neck_yaw -10deg (toward raised right hand).
# ----------------------------------------------------------------------
import bpy
import math
from mathutils import Quaternion

arm = bpy.data.objects["MannequinArmature"]
bpy.context.view_layer.objects.active = arm
reset_pose(arm)
act = make_action(arm, "Anim_Wave")
pb = arm.pose.bones
# shoulder raise (negative X = forward)
for f, deg in ((1, 0.0), (12, -70.0), (60, -70.0), (72, 0.0)):
    set_rot(pb["right_shoulder_pitch"], (1, 0, 0), deg, f)
# neck yaw toward raised (right, -X) hand: negative about local Y
for f, deg in ((1, 0.0), (12, -10.0), (60, -10.0), (72, 0.0)):
    set_rot(pb["neck_yaw"], (0, 1, 0), deg, f)
# elbow oscillation 12..60 every 4 frames, 3 cycles, bend 20..50 (negative = flexion)
for f in range(12, 61, 4):
    ph = 2.0 * math.pi * 3.0 * float(f - 12) / 48.0
    bend = 35.0 - 15.0 * math.cos(ph)
    set_rot(pb["right_elbow_pitch"], (1, 0, 0), -bend, f)
set_rot(pb["right_elbow_pitch"], (1, 0, 0), 0.0, 1)
set_rot(pb["right_elbow_pitch"], (1, 0, 0), 0.0, 72)
# wrist roll +-25deg same span (local Y)
for f in range(12, 61, 4):
    ph = 2.0 * math.pi * 3.0 * float(f - 12) / 48.0
    set_rot(pb["right_wrist_roll"], (0, 1, 0), 25.0 * math.sin(ph), f)
set_rot(pb["right_wrist_roll"], (0, 1, 0), 0.0, 1)
set_rot(pb["right_wrist_roll"], (0, 1, 0), 0.0, 72)
print("Anim_Wave keyed; action=", act.name)

# ----------------------------------------------------------------------
# CHUNK 4: Anim_Walk (frames 1..24 loop, keyed every frame, in place)
# Iteration 2 (foot-clearance proof failed in v1: both ankles z~0.137 at
# f6/f18 and f24 != f1). th = 2pi*(f-1)/24; psi = th - 82.5deg so that
# sin(psi) at f1 equals f24 exactly (loop point), left hip crosses zero
# (mid-swing) at f6 and f18. Magnitudes (deg): hip forward = 18*sin(psi)
# left, opposite right; knee flexion = 35*max(0,(cos(th-75deg)-0.3)/0.7)
# left (peaks f6, zero at f1/f24 loop point), opposite right; ankle toe-up
# = -10*sin(psi) per leg (compensate); shoulder counter-swing forward
# = -14*sin(psi) left; elbow trailing flexion = 10 - 3*sin(psi) left
# (opposite right); waist yaw = 4*sin(psi); pelvis z = 0.015*sin(2th-75deg)
# (twice per cycle, also f1=f24). Quat signs per header conventions:
# forward swing/raise/flexion(elbow)/toe-up = negative X; knee flexion = +X.
# ----------------------------------------------------------------------
import bpy
import math
from mathutils import Quaternion

arm = bpy.data.objects["MannequinArmature"]
bpy.context.view_layer.objects.active = arm
reset_pose(arm)
act = make_action(arm, "Anim_Walk")
pb = arm.pose.bones
for f in range(1, 25):
    th = 2.0 * math.pi * float(f - 1) / 24.0
    psi = th - math.radians(82.5)
    s = math.sin(psi)
    s_r = math.sin(psi + math.pi)
    # hips: forward magnitude -> negative X
    set_rot(pb["left_hip_pitch"], (1, 0, 0), -18.0 * s, f)
    set_rot(pb["right_hip_pitch"], (1, 0, 0), -18.0 * s_r, f)
    # knees: flexion peaks at f6 (left) / f18 (right), zero at loop point
    knee_l = 35.0 * max(0.0, (math.cos(th - math.radians(75.0)) - 0.3) / 0.7)
    knee_r = 35.0 * max(0.0, (-math.cos(th - math.radians(75.0)) - 0.3) / 0.7)
    set_rot(pb["left_knee_pitch"], (1, 0, 0), knee_l, f)
    set_rot(pb["right_knee_pitch"], (1, 0, 0), knee_r, f)
    # ankles: toe-up magnitude = -10*sin(leg phase) -> negative X for toe-up
    set_rot(pb["left_ankle_pitch"], (1, 0, 0), 10.0 * s, f)
    set_rot(pb["right_ankle_pitch"], (1, 0, 0), 10.0 * s_r, f)
    # shoulders counter-swing: forward magnitude left = -14*s
    set_rot(pb["left_shoulder_pitch"], (1, 0, 0), 14.0 * s, f)
    set_rot(pb["right_shoulder_pitch"], (1, 0, 0), 14.0 * s_r, f)
    # elbows trailing flexion magnitude -> negative X
    set_rot(pb["left_elbow_pitch"], (1, 0, 0), -(10.0 - 3.0 * s), f)
    set_rot(pb["right_elbow_pitch"], (1, 0, 0), -(10.0 + 3.0 * s), f)
    # waist yaw about local Y
    set_rot(pb["waist_yaw"], (0, 1, 0), 4.0 * s, f)
    # pelvis bob twice per cycle (f1 == f24)
    pelvis = pb["pelvis"]
    pelvis.location = (0.0, 0.0, 0.015 * math.sin(2.0 * th - math.radians(75.0)))
    pelvis.keyframe_insert(data_path="location", frame=f)
print("Anim_Walk keyed; action=", act.name)

# ----------------------------------------------------------------------
# CHUNK 5: proof prints — walk frames 6 and 18 ankle (foot) heights
# ----------------------------------------------------------------------
import bpy

arm = bpy.data.objects["MannequinArmature"]
sc = bpy.context.scene
arm.animation_data.action = bpy.data.actions["Anim_Walk"]
for f in (6, 18):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    zl = arm.pose.bones["left_ankle_roll"].matrix.translation.z
    zr = arm.pose.bones["right_ankle_roll"].matrix.translation.z
    print("WALKPROOF frame=", f, "left_ankle_roll_z=", round(zl, 4),
          "right_ankle_roll_z=", round(zr, 4),
          "pelvis_loc_z=", round(arm.pose.bones["pelvis"].location.z, 4))

# ----------------------------------------------------------------------
# CHUNK 6: CSV sampling prints (per clip; frames evaluated with that
# clip as active action; pb.location + pb.rotation_quaternion printed).
# Bone order: pelvis + the 25 atlas bones in build_rig.py order.
# Idle frames 1,9,17,...,89,96 | Wave 1,4,...,70,72 | Walk 1..24.
# Batches below are the executed calls (6 frames per batch in execution;
# helper identical, only FRAME_LIST range differs per batch).
# ----------------------------------------------------------------------
import bpy
from mathutils import Quaternion

def reset_pose(arm):
    ident = Quaternion((1.0, 0.0, 0.0), 0.0)
    for pb in arm.pose.bones:
        pb.rotation_quaternion = ident
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

BONE_ORDER = [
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
CLIP = "Anim_Idle"            # <-- per batch
FRAME_LIST = [1, 9, 17, 25, 33, 41]   # <-- per batch
arm = bpy.data.objects["MannequinArmature"]
sc = bpy.context.scene
arm.animation_data.action = bpy.data.actions[CLIP]
reset_pose(arm)  # unkeyed bones must evaluate from identity, not prior clip residue
for f in FRAME_LIST:
    sc.frame_set(f)
    bpy.context.view_layer.update()
    t = float(f - 1) / 24.0
    for bn in BONE_ORDER:
        pb = arm.pose.bones[bn]
        q = pb.rotation_quaternion
        loc = pb.location
        print("{},{},{:.4f},{},{:.5f},{:.5f},{:.5f},{:.5f},{:.5f},{:.5f},{:.5f}".format(
            CLIP, f, t, bn, loc.x, loc.y, loc.z, q.w, q.x, q.y, q.z))

# ----------------------------------------------------------------------
# CHUNK 7: push actions to NLA strips (one track per clip), clear active
# ----------------------------------------------------------------------
import bpy

arm = bpy.data.objects["MannequinArmature"]
ad = arm.animation_data
for actname, fstart, fend in (("Anim_Idle", 1, 96), ("Anim_Wave", 1, 72),
                              ("Anim_Walk", 1, 24)):
    track = ad.nla_tracks.new()
    track.name = actname + "_Track"
    strip = track.strips.new(actname, fstart, bpy.data.actions[actname])
    try:
        strip.frame_start = fstart
        strip.frame_end = fend
    except TypeError as e:
        print(actname, "strip_range_TypeError=", e)
    print("NLA", track.name, "strip", strip.name,
          "range=", strip.frame_start, strip.frame_end,
          "action=", strip.action.name)
ad.action = None
print("active_action_cleared; tracks=", len(ad.nla_tracks))

# ----------------------------------------------------------------------
# CHUNK 8: GLB export — rna properties inspected first in execution;
# kwargs set only for properties that exist (printed in execution log).
# ----------------------------------------------------------------------
import bpy

props = bpy.ops.export_scene.gltf.get_rna_type().properties
for p in props:
    print("GLTF_PROP", p.identifier)
sc = bpy.context.scene
sc.frame_set(1)
r = bpy.ops.export_scene.gltf(
    filepath="C:/Users/himan/Downloads/robs/presentation/black-mannequin/exports/mannequin_animated.glb",
    export_format='GLB',
    export_animations=True,
    export_nla_strips=True,
    export_animation_mode='NLA_TRACKS',
    export_apply=False)
print("export_result=", r)

# ----------------------------------------------------------------------
# CHUNK 9: rest frame 1 + save animated blend + verify actions
# ----------------------------------------------------------------------
import bpy
from mathutils import Quaternion

arm = bpy.data.objects["MannequinArmature"]
sc = bpy.context.scene
ad = arm.animation_data
ident = Quaternion((1.0, 0.0, 0.0), 0.0)
for pb in arm.pose.bones:
    pb.rotation_quaternion = ident
    pb.location = (0.0, 0.0, 0.0)
    pb.scale = (1.0, 1.0, 1.0)
for t in ad.nla_tracks:
    t.mute = True   # so frame-1 evaluated pose is true rest, not walk f1
ad.action = None
sc.frame_set(1)
bpy.context.view_layer.update()
for a in bpy.data.actions:
    if a.name.startswith("Anim_"):
        print("ACTION", a.name, "range=", list(a.frame_range))
r = bpy.ops.wm.save_as_mainfile(
    filepath="C:/Users/himan/Downloads/robs/presentation/black-mannequin/blender/mannequin_animated.blend")
print("save_result=", r)
print("blend_filepath=", bpy.data.filepath)
print("fps=", sc.render.fps)
