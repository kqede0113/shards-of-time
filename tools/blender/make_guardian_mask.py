# 番人の仮面（2026-12-03 仮決め: 6時を鳴らせなかった時計盤のガラスで作った仮面）を作って FBX に書き出す
#   - 塔の時計のガラスの文字盤を、顔の形に切り出したもの。目の穴はない（ガラス越しに見えている。外からは顔が見えない）
#   - 形: 縦長のたまご形（幅 19cm・高さ 24.5cm、あごに向かって細く）。横に強く、縦にゆるく曲げて顔を包む。厚さ 4mm
#   - UV: 正面からの投影。0.24m 四方の文字盤の範囲を 0〜1 に置く（模様は tools/textures/make_guardian_mask_texture.py）
#   - 正面は Blender の -Y（正面図で見える向き）。原点は仮面の中心
# 必ず別プロセスのバックグラウンドで（開いている Blender には触れない。.blend は開かず保存もしない）:
#   blender.exe -b --factory-startup --python tools/blender/make_guardian_mask.py -- <出力 FBX>
import math
import sys

import bmesh
import bpy

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)

RINGS, SEG = 28, 96
HW, HH = 0.095, 0.1225      # 横・縦の半分（m）


def outline(th):
    """角度 th（0 = 右、反時計回り）の、ふちまでの (x, z)。あごへ向かって細くする"""
    x, z = math.cos(th) * HW, math.sin(th) * HH
    if z < -0.02:
        k = 1.0 - 0.28 * min(1.0, (-z - 0.02) / 0.10)
        x *= k
    return x, z


def depth(x, z):
    """顔を包む曲がり（ふちほど奥 = +Y）"""
    return (x * x) / (2 * 0.085) + (z * z) / (2 * 0.30)


bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
center = bm.verts.new((0.0, depth(0, 0), 0.0))
rings = []
for i in range(1, RINGS + 1):
    r = i / RINGS
    ring = []
    for j in range(SEG):
        th = j / SEG * 2 * math.pi
        ox, oz = outline(th)
        x, z = ox * r, oz * r
        ring.append(bm.verts.new((x, depth(x, z), z)))
    rings.append(ring)
faces = []
for j in range(SEG):
    faces.append(bm.faces.new((center, rings[0][(j + 1) % SEG], rings[0][j])))
for i in range(RINGS - 1):
    a, b = rings[i], rings[i + 1]
    for j in range(SEG):
        faces.append(bm.faces.new((a[j], a[(j + 1) % SEG], b[(j + 1) % SEG], b[j])))
for f in bm.faces:
    for lp in f.loops:
        co = lp.vert.co
        lp[uvl].uv = (co.x / 0.24 + 0.5, co.z / 0.24 + 0.5)
bm.normal_update()
me = bpy.data.meshes.new("SM_Guardian_Mask")
bm.to_mesh(me)
bm.free()
ob = bpy.data.objects.new("SM_Guardian_Mask", me)
bpy.context.scene.collection.objects.link(ob)
# 正面（-Y）を向くように面の向きをそろえる
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
if sum(p.normal.y for p in me.polygons) > 0:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.flip_normals()
    bpy.ops.object.mode_set(mode="OBJECT")
for p in me.polygons:
    p.use_smooth = True
# 厚さ 4mm（奥へ）と、ふちの小さな面取り
sol = ob.modifiers.new("Solidify", "SOLIDIFY")
sol.thickness = 0.004
sol.offset = 1.0
sol.use_even_offset = True
bev = ob.modifiers.new("Bevel", "BEVEL")
bev.width = 0.0008
bev.segments = 2
bev.limit_method = "ANGLE"
bpy.ops.object.modifier_apply(modifier="Solidify")
bpy.ops.object.modifier_apply(modifier="Bevel")
mat = bpy.data.materials.new("M_GuardianMask")
me.materials.append(mat)
print("MASK verts", len(me.vertices), "faces", len(me.polygons), "dims", tuple(round(v, 4) for v in ob.dimensions))
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=out, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", mesh_smooth_type="FACE", use_tspace=True)
print("EXPORTED", out)
