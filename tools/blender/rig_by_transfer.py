# Tripo で骨を入れられなかった人型（クレジット切れ）に、骨入りの別の人（同じ Tripo の unreal 仕様 80 本の骨）から
# 骨と重みを写して骨を入れる（r16）。体つきの近い人を元にする
#   1. 元（骨入り）と対象（骨なし）を読み込み、対象を元の体の大きさ（高さ・幅・奥行き）に合わせる
#   2. 元の体のメッシュから、対象へ頂点の重み（Data Transfer、近い面から補間）を写す
#   3. 対象を元の骨に付け、元の体を消して、FBX に書き出す（テクスチャは埋め込み）→ convert_tripo_rigged.py へ
# 使い方: blender -b --factory-startup --python tools/blender/rig_by_transfer.py -- <対象.fbx> <元の骨入り.fbx> <出力.fbx>
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
target_path, ref_path, out_path = argv[0], argv[1], argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)


def imported(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


ref = imported(ref_path)
arm = next(o for o in ref if o.type == "ARMATURE")
ref_meshes = [o for o in ref if o.type == "MESH" and o.parent == arm]
for o in ref:
    if o is not arm and o not in ref_meshes:
        bpy.data.objects.remove(o, do_unlink=True)
tgt = imported(target_path)
tmesh = [o for o in tgt if o.type == "MESH"]
for o in tgt:
    if o not in tmesh:
        bpy.data.objects.remove(o, do_unlink=True)
# 対象のメッシュを 1 つにまとめる
bpy.ops.object.select_all(action="DESELECT")
for o in tmesh:
    o.select_set(True)
bpy.context.view_layer.objects.active = tmesh[0]
if len(tmesh) > 1:
    bpy.ops.object.join()
T = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# 元の体も 1 つに（重みの写し元）
bpy.ops.object.select_all(action="DESELECT")
for o in ref_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = ref_meshes[0]
if len(ref_meshes) > 1:
    bpy.ops.object.join()
R = bpy.context.view_layer.objects.active

# 1. 大きさを合わせる（足もとの中心をそろえ、軸ごとの比で拡大）。上下の軸は z
rmn, rmx = bbox([R])
tmn, tmx = bbox([T])
rs, ts = rmx - rmn, tmx - tmn
s = Vector((rs.x / ts.x, rs.y / ts.y, rs.z / ts.z))
rc = Vector(((rmn.x + rmx.x) / 2, (rmn.y + rmx.y) / 2, rmn.z))
tc = Vector(((tmn.x + tmx.x) / 2, (tmn.y + tmx.y) / 2, tmn.z))
M = Matrix.Translation(rc) @ Matrix.Diagonal((s.x, s.y, s.z, 1.0)) @ Matrix.Translation(-tc)
T.matrix_world = M @ T.matrix_world
bpy.ops.object.select_all(action="DESELECT")
T.select_set(True)
bpy.context.view_layer.objects.active = T
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
print("FIT scale", tuple(round(v, 3) for v in s))

# 2. 重みを写す
for g in list(T.vertex_groups):
    T.vertex_groups.remove(g)
mod = T.modifiers.new("WeightXfer", "DATA_TRANSFER")
mod.object = R
mod.use_vert_data = True
mod.data_types_verts = {"VGROUP_WEIGHTS"}
mod.vert_mapping = "POLYINTERP_NEAREST"
mod.layers_vgroup_select_src = "ALL"
mod.layers_vgroup_select_dst = "NAME"
bpy.ops.object.datalayout_transfer(modifier=mod.name)
bpy.ops.object.modifier_apply(modifier=mod.name)
print("GROUPS", len(T.vertex_groups))

# 3. 元の骨に付ける
T.parent = arm
T.matrix_parent_inverse = arm.matrix_world.inverted()
am = T.modifiers.new("Armature", "ARMATURE")
am.object = arm
bpy.data.objects.remove(R, do_unlink=True)
for img in bpy.data.images:   # テクスチャを FBX に埋め込めるように
    if img.source == "FILE" and not img.packed_file:
        try:
            img.pack()
        except Exception:
            pass
bpy.ops.export_scene.fbx(filepath=out_path, use_selection=False, add_leaf_bones=False, bake_anim=False,
                         path_mode="COPY", embed_textures=True)
print("RIGGED", out_path, "verts", len(T.data.vertices))
