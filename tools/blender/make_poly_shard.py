# r23: ポリゴン分解エフェクト（NS_PolyDecompose）の破片 1 枚。薄い三角柱（一辺 10cm、厚さ 0.8cm）、重心が原点、面は +Z 向き
#   Niagara のメッシュレンダラーで、パーティクル 1 つ = 三角形 1 枚として描く。自作なので許諾の心配なし
# 使い方: blender -b --factory-startup --python tools/blender/make_poly_shard.py
import math
import os

import bmesh
import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "FX", "SM_PolyShard.fbx")
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
r = 0.10 / math.sqrt(3)   # 一辺 10cm の正三角形の外接円の半径
t = 0.004
top, bot = [], []
for i in range(3):
    a = math.radians(90 + 120 * i)
    top.append(bm.verts.new((r * math.cos(a), r * math.sin(a), t)))
    bot.append(bm.verts.new((r * math.cos(a), r * math.sin(a), -t)))
bm.faces.new(top)
bm.faces.new(list(reversed(bot)))
for i in range(3):
    j = (i + 1) % 3
    bm.faces.new((bot[i], bot[j], top[j], top[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new("SM_PolyShard")
bm.to_mesh(me)
me.uv_layers.new(name="UV")
ob = bpy.data.objects.new("SM_PolyShard", me)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={"MESH"}, apply_unit_scale=True, mesh_smooth_type="FACE", add_leaf_bones=False)
print("SHARD", OUT)
