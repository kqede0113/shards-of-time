# Tripo のリターゲットで作ったアニメ（骨だけの GLB）を、UE のスケルタルメッシュと同じ骨・同じ大きさ・同じ向きの FBX にする
#
# 使い方（開いている Blender には触らない）:
#   blender.exe -b --factory-startup --python tools/blender/convert_tripo_anim.py -- <リグ入りモデル.glb> <アニメ.glb> <out.fbx> <身長(m)> <向き(度)>
#   例: ... -- Art/Tripo/guardian_future_rigged.glb Art/Tripo/anims/guardian_slash.glb Art/Export/TripoAnim/A_Guardian_Slash.fbx 1.75 -90
#
# convert_tripo_rigged.py と同じ手順（向きを回す → 身長をそろえる → 足元を原点 → cm にして焼き込む）を、
# アニメを付けたまま行う。拡大を焼き込むと骨の移動のキーは古い単位のまま残るので、移動のキーだけ同じ倍率を掛ける。
# 回転は骨の向きごと回るので、キーはそのままでよい。
import bpy
import math
import os
import sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
rig_src, anim_src, dst, height, yaw = argv[0], argv[1], argv[2], float(argv[3]), float(argv[4])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=anim_src)
clip_objs = list(bpy.context.scene.objects)
act = bpy.data.actions[0]
act.name = os.path.splitext(os.path.basename(dst))[0]
act.use_fake_user = True
for o in clip_objs:
    bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.import_scene.gltf(filepath=rig_src)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
keep = {arm} | {o for o in bpy.context.scene.objects if o.parent == arm}
for o in list(bpy.context.scene.objects):
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in keep if o.type == "MESH"]
for a in list(bpy.data.actions):
    if a != act:
        bpy.data.actions.remove(a)
arm.animation_data_create()
arm.animation_data.action = act
if hasattr(arm.animation_data, "action_slot") and act.slots:
    arm.animation_data.action_slot = act.slots[0]

# 大きさは静止姿勢で測る（convert_tripo_rigged.py と同じ値になるように）
for pb in arm.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.scale = (1, 1, 1)
arm.data.pose_position = "REST"
bpy.context.view_layer.update()


def bounds():
    pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


if yaw:
    arm.rotation_mode = "XYZ"
    arm.rotation_euler = (arm.rotation_euler[0], arm.rotation_euler[1], arm.rotation_euler[2] + math.radians(yaw))
    bpy.context.view_layer.update()
mn, mx = bounds()
s = height / (mx.z - mn.z)
arm.scale = (arm.scale[0] * s, arm.scale[1] * s, arm.scale[2] * s)
bpy.context.view_layer.update()
mn, mx = bounds()
arm.location = (arm.location[0] - (mn.x + mx.x) / 2, arm.location[1] - (mn.y + mx.y) / 2, arm.location[2] - mn.z)
bpy.context.view_layer.update()
bpy.ops.object.select_all(action="DESELECT")
for o in keep:
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.context.scene.unit_settings.scale_length = 0.01
arm.scale = (100.0, 100.0, 100.0)
bpy.context.view_layer.update()
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
k = s * 100.0


def fcurves(action):
    if hasattr(action, "layers") and action.layers:
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    yield from cb.fcurves
    else:
        yield from action.fcurves


n = 0
for fc in fcurves(act):
    if fc.data_path.endswith(".location"):
        for kp in fc.keyframe_points:
            kp.co[1] *= k
            kp.handle_left[1] *= k
            kp.handle_right[1] *= k
        n += 1
arm.data.pose_position = "POSE"
arm.name = "Armature"
fr = act.frame_range

# 6つ目の引数が lock なら、腰の向きと水平の位置を最初のコマにそろえる（文章から作ったモーションは途中で横を向いたり
# 横へずれたりするため。動きそのものは BP の LaunchCharacter で出す）
if len(argv) > 5 and argv[5] == "lock":
    from mathutils import Matrix
    sc = bpy.context.scene
    pel = arm.pose.bones["pelvis"]

    def hips_yaw():
        d = arm.pose.bones["thigh_r"].head - arm.pose.bones["thigh_l"].head
        return math.atan2(d.y, d.x)

    frames = range(int(fr[0]), int(math.ceil(fr[1])) + 1)
    sc.frame_set(frames[0])
    yaw0 = hips_yaw()
    p0 = pel.matrix.translation.copy()
    target = {}
    for f in frames:
        sc.frame_set(f)
        m = pel.matrix.copy()
        r = Matrix.Rotation(-(hips_yaw() - yaw0), 4, "Z")
        nm = r @ Matrix.Translation(-m.translation) @ m
        nm.translation = Vector((p0.x, p0.y, m.translation.z))
        target[f] = nm
    for f in frames:
        sc.frame_set(f)
        pel.matrix = target[f]
        bpy.context.view_layer.update()
        pel.keyframe_insert("location", frame=f)
        pel.keyframe_insert("rotation_quaternion", frame=f)
    print("LOCKED pelvis heading over", len(frames), "frames")

# 7つ目の引数が hold_legs:<終わり秒>:<戻す秒> なら、その秒までは腰と脚を最初のコマの姿勢のままにし、
# そのあと <戻す秒> かけて元の動きへ戻す（ため（予告中）に片足を上げる・つま先立ちになるのを止める。2026-12-01）
if len(argv) > 6 and argv[6].startswith("hold_legs:"):
    _, end_s, blend_s = argv[6].split(":")
    end_s, blend_s = float(end_s), float(blend_s)
    sc = bpy.context.scene
    fps = sc.render.fps / sc.render.fps_base
    pel = arm.pose.bones["pelvis"]
    legs = [pb for pb in arm.pose.bones if pb.name.split("_")[0] in ("thigh", "calf", "foot", "ball")]
    frames = range(int(fr[0]), int(math.ceil(fr[1])) + 1)
    sc.frame_set(frames[0])
    # 腰は体の根元（root）が回っても動かないよう、アーマチュアの座標で最初のコマにそろえる。脚は腰に対する姿勢のまま
    base_pel = pel.matrix.copy()
    base = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in legs}
    anim = {}
    for f in frames:
        sc.frame_set(f)
        anim[f] = (pel.matrix.copy(), {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy()) for pb in legs})
    n = 0
    for f in frames:
        t = (f - frames[0]) / fps
        w = 0.0 if t <= end_s else min(1.0, (t - end_s) / blend_s)   # 0 = 最初のコマのまま、1 = 元の動き
        if w >= 1.0:
            continue
        sc.frame_set(f)
        am, al = anim[f]
        l0, q0, _ = base_pel.decompose()
        l1, q1, _ = am.decompose()
        pel.matrix = Matrix.Translation(l0.lerp(l1, w)) @ q0.slerp(q1, w).to_matrix().to_4x4()
        bpy.context.view_layer.update()
        pel.keyframe_insert("location", frame=f)
        pel.keyframe_insert("rotation_quaternion", frame=f)
        for pb in legs:
            lb, qb = base[pb.name]
            la, qa = al[pb.name]
            pb.location = lb.lerp(la, w)
            pb.rotation_quaternion = qb.slerp(qa, w)
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
        n += 1
    print("HELD pelvis and legs", len(legs) + 1, "bones, frames", n)
bpy.context.scene.frame_start, bpy.context.scene.frame_end = int(fr[0]), int(fr[1])
os.makedirs(os.path.dirname(dst), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, object_types={"ARMATURE", "MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=True,
                         bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                         bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0,
                         primary_bone_axis="Y", secondary_bone_axis="X", path_mode="STRIP")
print("CONVERTED_ANIM", os.path.basename(dst), "frames", tuple(fr), "fps", bpy.context.scene.render.fps,
      "scale", round(k, 3), "location_curves", n)
