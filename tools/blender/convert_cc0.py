# CC0 の素材集（Poly Haven など）の glTF を、UE 用の FBX と 3 枚のテクスチャ（Color / NormalGL / ORM）にする
#   Poly Haven の arm テクスチャは R = AO、G = ラフネス、B = メタリックで、M_TripoMaster の ORM と同じ並び
#   大きさは素材の実寸のまま（Poly Haven はメートルの実寸）。原点は接地面の中心
#
# 使い方:
#   blender.exe -b --python tools/blender/convert_cc0.py -- <in.gltf> <out.fbx> <テクスチャ名の頭> [向き(度)] [拡大]
#   テクスチャ名の頭: 例 "covered_car" → textures/covered_car_diff_2k.jpg などを探す
# 出典とライセンスは docs/クレジット.md に書く
import bpy
import math
import os
import shutil
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, stem = argv[0], argv[1], argv[2]
yaw = float(argv[3]) if len(argv) > 3 else 0.0
scale = float(argv[4]) if len(argv) > 4 else 1.0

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
for o in list(bpy.context.scene.objects):
    if o != ob:
        bpy.data.objects.remove(o, do_unlink=True)
ob.rotation_mode = "XYZ"
ob.rotation_euler = (ob.rotation_euler[0], ob.rotation_euler[1], ob.rotation_euler[2] + math.radians(yaw))
ob.scale = (ob.scale[0] * scale, ob.scale[1] * scale, ob.scale[2] * scale)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
ob.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
bpy.ops.object.transform_apply(location=True)
name = os.path.splitext(os.path.basename(dst))[0]
ob.name = name
# マテリアルは1つにまとめる（UE 側で MI を付ける）
for i in range(len(ob.data.materials) - 1, 0, -1):
    ob.data.materials.pop(index=i)
for p in ob.data.polygons:
    p.material_index = 0

os.makedirs(os.path.dirname(dst), exist_ok=True)
texsrc = os.path.join(os.path.dirname(src), "textures")
texdir = os.path.join(os.path.dirname(dst), name + "_tex")
os.makedirs(texdir, exist_ok=True)
for key, out in (("diff", "Color"), ("nor_gl", "NormalGL"), ("arm", "ORM")):
    cand = [f for f in os.listdir(texsrc) if f.startswith(stem + "_" + key + "_")]
    if cand:
        shutil.copyfile(os.path.join(texsrc, cand[0]), os.path.join(texdir, "%s_%s.jpg" % (name, out)))
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP", embed_textures=False)
pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
size = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 2) for i in range(3)]
print("CONVERTED", name, "size_m", size, "tris~", sum(len(p.vertices) - 2 for p in ob.data.polygons))
