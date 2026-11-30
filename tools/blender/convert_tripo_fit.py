# Tripo の GLB を、決めた箱（幅・奥行き・高さ）に収まるように等倍で縮めて、UE 用の FBX にする
# 建物や街灯など、Blender のキットの寸法と入れ替えるとき用
#
# 使い方:
#   blender.exe -b --python tools/blender/convert_tripo_fit.py -- <in.glb> <out.fbx> <幅X(m)> <奥行きY(m)> <高さZ(m)> [向き(度)] [幅の最大伸ばし倍率]
#   向き: Z 軸まわりに回す角度。Tripo の正面は Blender の -Y を向いているので、
#         キットと同じく正面を +Y（UE では -Y）にしたいときは 180、-X に向けたいときは -90
#
# 原点は接地面の中心。テクスチャは <名前>_tex/ に書き出して相対パスで参照する。

import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
W, D, H = float(argv[2]), float(argv[3]), float(argv[4])
yaw = float(argv[5]) if len(argv) > 5 else 0.0
stretch = float(argv[6]) if len(argv) > 6 else 1.0  # 幅（X）だけ、この倍率まで伸ばして区画を埋める

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o != ob:
        bpy.data.objects.remove(o, do_unlink=True)


def bounds(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


ob.rotation_mode = "XYZ"  # glTF はクォータニオンで読み込まれるので、オイラーに直してから回す
ob.rotation_euler = (0, 0, math.radians(yaw))
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
mn, mx = bounds(ob)
ext = mx - mn
s = min(W / ext.x, D / ext.y, H / ext.z)
sx = s * min(stretch, max(1.0, W / (ext.x * s)))
ob.scale = (sx, s, s)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mn, mx = bounds(ob)
ob.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
ob.name = os.path.splitext(os.path.basename(dst))[0]

os.makedirs(os.path.dirname(dst), exist_ok=True)
texdir = os.path.join(os.path.dirname(dst), ob.name + "_tex")
os.makedirs(texdir, exist_ok=True)
for img in bpy.data.images:
    if img.packed_file:
        safe = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in img.name.split(".")[0])
        data = bytes(img.packed_file.data)
        ext_ = ".png" if data[1:4] == b"PNG" else ".jpg"
        fn = os.path.join(texdir, "%s_%s%s" % (ob.name, safe.split("_")[0], ext_))
        with open(fn, "wb") as fh:
            fh.write(data)
        img.unpack(method="REMOVE")
        img.filepath = fn
        img.reload()
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                         add_leaf_bones=False, bake_anim=False, path_mode="RELATIVE", embed_textures=False)
mn, mx = bounds(ob)
print("CONVERTED", ob.name, "size_m", tuple(round(v, 2) for v in (mx - mn)), "tris~", sum(len(p.vertices) - 2 for p in ob.data.polygons))
