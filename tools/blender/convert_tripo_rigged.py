# Tripo でリグを入れた GLB（unreal 仕様の骨）を、身長をそろえて UE 用の FBX（スケルタルメッシュ）にする
#
# 使い方:
#   blender.exe -b --python tools/blender/convert_tripo_rigged.py -- <in.glb|in.fbx> <out.fbx> <身長(m)> [向き(度)]
#   FBX（Tripo の Smart Mesh に骨を入れたもの、2026-12-02〜）は、テクスチャを tripo_tex.py で Color / NormalGL / ORM にする
#
# - アーマチュアとその子のメッシュだけを残す（Tripo が付けてくる余分な球などは消す）
# - アーマチュアごと拡大して、足元を原点にする
# - アーマチュアのオブジェクト名は "Armature" のままにする（UE は余分なルート骨を作らない）

import bpy
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, height = argv[0], argv[1], float(argv[2])
# 正面の向きを UE のマネキンに合わせるための回転（Z 軸まわり、度）。docs/人型の動き.md を参照
yaw = float(argv[3]) if len(argv) > 3 else 0.0

bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith(".fbx"):
    bpy.ops.import_scene.fbx(filepath=src)
else:
    bpy.ops.import_scene.gltf(filepath=src)

arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
keep = {arm} | {o for o in bpy.context.scene.objects if o.parent == arm}
for o in list(bpy.context.scene.objects):
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)
meshes = [o for o in keep if o.type == "MESH"]


def bounds():
    pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


if yaw:
    import math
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
# UE の骨は cm 単位にしたい。シーンを cm 基準（scale_length=0.01）にして、全体を 100 倍してから焼き込む。
# こうしないと、骨のルートに 100 倍の拡大が入り、子の骨の移動量がメートルのまま残る（アニメで体がつぶれる）
bpy.context.scene.unit_settings.scale_length = 0.01
arm.scale = (100.0, 100.0, 100.0)
bpy.context.view_layer.update()
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
arm.name = "Armature"
for m in meshes:
    m.name = os.path.splitext(os.path.basename(dst))[0]

os.makedirs(os.path.dirname(dst), exist_ok=True)
name = os.path.splitext(os.path.basename(dst))[0]
texdir = os.path.join(os.path.dirname(dst), name + "_tex")
os.makedirs(texdir, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tripo_tex
import mesh_cleanup  # noqa: E402
for _m in meshes:
    print(mesh_cleanup.clean(_m))   # AI メッシュの掃除（blender-asset-qa の点検で見つかったもの）
tripo_tex.write_pbr(meshes, texdir, name)
for img in bpy.data.images:
    if img.packed_file:
        safe = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in img.name.split(".")[0])
        data = bytes(img.packed_file.data)
        ext = ".png" if data[1:4] == b"PNG" else ".jpg"
        fn = os.path.join(texdir, "%s_%s%s" % (name, safe.split("_")[0], ext))
        with open(fn, "wb") as fh:
            fh.write(data)
        img.unpack(method="REMOVE")
        img.filepath = fn
        img.reload()
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, object_types={"ARMATURE", "MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                         primary_bone_axis="Y", secondary_bone_axis="X",
                         path_mode="RELATIVE", embed_textures=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(src)[0] + ".blend")
mn, mx = bounds()
print("CONVERTED_RIG", os.path.basename(dst), "size_m", tuple(round(v, 3) for v in (mx - mn)), "bones", len(arm.data.bones))
