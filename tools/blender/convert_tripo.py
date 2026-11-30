# Tripo の GLB を Blender で読み込み、大きさと原点をそろえて UE 用の FBX に書き出す
#
# 使い方:
#   blender.exe -b --python tools/blender/convert_tripo.py -- <in.glb> <out.fbx> <最長辺の長さ(m)> [up_axis]
#   up_axis: 最長辺を立てる向き。Z（既定、剣や人物）か KEEP（そのまま）
#
# 原点は接地面（最下点）の中心。テクスチャは FBX に埋め込む。.blend も同じ場所に保存する。

import bpy
import os
import sys
from mathutils import Vector, Matrix
import math

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, length = argv[0], argv[1], float(argv[2])
up_axis = argv[3] if len(argv) > 3 else "Z"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
# join into one mesh
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
# drop parents/empties, bake transforms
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

mn, mx = bounds(ob)
ext = mx - mn
if up_axis == "Z":
    longest = max(range(3), key=lambda i: ext[i])
    if longest == 0:
        ob.rotation_euler = (0, math.radians(-90), 0)
    elif longest == 1:
        ob.rotation_euler = (math.radians(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    mn, mx = bounds(ob)
    ext = mx - mn
s = length / max(ext)
ob.scale = (s, s, s)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mn, mx = bounds(ob)
ob.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
ob.name = os.path.splitext(os.path.basename(dst))[0]

os.makedirs(os.path.dirname(dst), exist_ok=True)
# テクスチャを拡張子付きの PNG として FBX の隣（<名前>_tex/）に保存し、相対パスで参照させる
texdir = os.path.join(os.path.dirname(dst), ob.name + "_tex")
os.makedirs(texdir, exist_ok=True)
for img in bpy.data.images:
    if img.packed_file:
        safe = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in img.name.split(".")[0])
        data = bytes(img.packed_file.data)
        ext = ".png" if data[1:4] == b"PNG" else ".jpg"
        fn = os.path.join(texdir, "%s_%s%s" % (ob.name, safe.split("_")[0], ext))
        with open(fn, "wb") as fh:
            fh.write(data)
        img.unpack(method="REMOVE")
        img.filepath = fn
        img.reload()
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                         add_leaf_bones=False, bake_anim=False, path_mode="RELATIVE", embed_textures=False)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(src)[0] + ".blend")
mn, mx = bounds(ob)
print("CONVERTED", ob.name, "size_m", tuple(round(v, 3) for v in (mx - mn)), "tris~", sum(len(p.vertices) - 2 for p in ob.data.polygons))
