# 結晶の大木 SM_Ruins_CrystalTree を、横に突き出た細い針の枝なしで作り直す（r17b、楓さん「リアリティないから消そ」）
#   build_ruins_kit.py の大木から、枝（spike 9 本）を外した形: 根元の台、太い幹（先は尖らせる）、根、足もとの小さな群れ
#   スロット: RCrystalDeep / RCrystal（UE の MI はそのまま）、CrystalDialDisc（中の文字盤、M_CrystalDial）
#   2 つ目の UV「CrystalGrad」= 根元 0〜先 1（発光の勾配）
# 使い方: blender -b --factory-startup --python tools/blender/build_crystal_tree_trunk.py
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "CrystalSet"))
SLOTS = ["RCrystalDeep", "RCrystal", "CrystalDialDisc"]
H = 14.0
rng = random.Random(31)
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")
grad = bm.loops.layers.uv.new("CrystalGrad")


def setuv(f, slot):
    f.material_index = slot
    for lp in f.loops:
        w = lp.vert.co
        lp[uv].uv = ((w.x + w.y) * 0.25, w.z * 0.25)
        lp[grad].uv = (max(0.0, min(1.0, w.z / H)), 0.0)


def ring(z, r, segs, twist=0.0):
    return [bm.verts.new((r * math.cos(2 * math.pi * i / segs + twist), r * math.sin(2 * math.pi * i / segs + twist), z)) for i in range(segs)]


def loft(rings, slot):
    for a, b in zip(rings, rings[1:]):
        n = len(a)
        for i in range(n):
            setuv(bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])), slot)


# 根元の台（濃い色）
r0 = ring(0.0, 1.4, 10)
r1 = ring(1.0, 1.1, 10)
loft([r0, r1], 0)
setuv(bm.faces.new(list(reversed(r0))), 0)
setuv(bm.faces.new(r1), 0)
# 幹（8 角、少しねじれて細り、先は尖る）
t0 = ring(1.0, 1.05, 8)
t1 = ring(7.0, 0.82, 8, 0.12)
t2 = ring(12.0, 0.58, 8, 0.22)
apex = bm.verts.new((0.15, -0.1, H))
loft([t0, t1, t2], 1)
for i in range(8):
    setuv(bm.faces.new((t2[i], t2[(i + 1) % 8], apex)), 1)
setuv(bm.faces.new(list(reversed(t0))), 1)
# 根（地面を這う太い結晶。横に細く突き出る枝は作らない）
for i in range(6):
    ang = i / 6 * math.tau + rng.uniform(-0.15, 0.15)
    m = bmesh.ops.create_cube(bm, size=1.0)
    R = Matrix.Rotation(ang, 3, "Z")
    for v in m["verts"]:
        v.co = Vector((1.6 * math.cos(ang), 1.6 * math.sin(ang), 0.2)) + R @ Vector((v.co.x * 2.4, v.co.y * 0.45, v.co.z * 0.4))
    for f in {f for v in m["verts"] for f in v.link_faces}:
        setuv(f, 0)
# 足もとの小さな群れ（太く短い柱、上向き）
for i in range(6):
    ang = rng.uniform(0, math.tau)
    d = rng.uniform(1.6, 2.4)
    base = Vector((d * math.cos(ang), d * math.sin(ang), 0))
    axis = Vector((0.35 * math.cos(ang), 0.35 * math.sin(ang), 1)).normalized()
    r = rng.uniform(0.18, 0.32)
    h = r * rng.uniform(3.5, 5)
    q = axis.to_track_quat("Z", "Y").to_matrix()
    a = [bm.verts.new(base + q @ Vector((r * math.cos(k * math.pi / 3), r * math.sin(k * math.pi / 3), 0))) for k in range(6)]
    b = [bm.verts.new(base + q @ Vector((r * 0.85 * math.cos(k * math.pi / 3), r * 0.85 * math.sin(k * math.pi / 3), h * 0.75))) for k in range(6)]
    tip = bm.verts.new(base + q @ Vector((0, 0, h)))
    for k in range(6):
        setuv(bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k])), 1)
        setuv(bm.faces.new((b[k], b[(k + 1) % 6], tip)), 1)
# 中の文字盤（幹の 4 割の高さ、幹の中心を通る板）
w = 0.7
quad = [bm.verts.new((sx * w, 0.0, 5.6 + sz * w)) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
fd = bm.faces.new(quad)
fd.material_index = 2
for lp, uvv in zip(fd.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
    lp[uv].uv = uvv

bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f is not fd])
me = bpy.data.meshes.new("SM_Ruins_CrystalTree")
bm.to_mesh(me)
bm.free()
for s in SLOTS:
    me.materials.append(bpy.data.materials.new(s))
ob = bpy.data.objects.new(me.name, me)
bpy.context.scene.collection.objects.link(ob)
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "SM_Ruins_CrystalTree.fbx"), use_selection=True, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
print("TREE", len(me.polygons), tuple(round(d, 1) for d in ob.dimensions))
