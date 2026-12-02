# 廃墟の通りの「宙で止まった瓦礫」（歪み⑪）の見せ方を作り直す（r16）。SM_Ruins_FloatingRubble2 を書き出す
#   先生の感想「空中の石の箱が四角くて浮いて見える」→ 演出として残し、形と並びを直す:
#   - 箱ではなく、割れた不規則な塊（凸包）と、鉄筋の出たコンクリート板、折れた看板
#   - 通りの片側の建物の崩れた軒（+y 側、高さ 9m）から、通りの上へ弧を描いて落ちる途中で止まった流れ。下ほど小さく、まばら
#   - 細かい破片と埃の粒、ところどころ結晶の糸（止まった時間で縫いとめられている）
#   スロット: RConcrete / RStoneDark / RRust / RCrystal（UE では廃墟の MI）。座標は m、原点は置く場所（通りの中央、地面）
# 使い方: blender -b --factory-startup --python tools/blender/build_floating_rubble.py
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "CrystalSet"))
SLOTS = ["RConcrete", "RStoneDark", "RRust", "RCrystal"]
rng = random.Random(1111)
bm = bmesh.new()
uv = bm.loops.layers.uv.new("UVMap")


def finish_faces(faces, slot):
    for f in faces:
        f.material_index = slot
        for lp in f.loops:
            w = lp.vert.co
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            u, v = ((w.y, w.z), (w.x, w.z), (w.x, w.y))[ax]
            lp[uv].uv = (u * 0.5, v * 0.5)


def chunk(c, s, slot, flat=1.0):
    """割れた塊: 楕円体の上のでこぼこな点の凸包"""
    pts = []
    for _ in range(14):
        a, b = rng.uniform(0, 6.28), rng.uniform(-1, 1)
        r = math.sqrt(1 - b * b)
        pts.append(Vector((r * math.cos(a) * s * rng.uniform(0.6, 1.1), r * math.sin(a) * s * rng.uniform(0.5, 1.0), b * s * flat * rng.uniform(0.5, 0.9))))
    R = (Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z") @ Matrix.Rotation(rng.uniform(-1, 1), 3, "X"))
    vs = [bm.verts.new(Vector(c) + R @ p) for p in pts]
    ret = bmesh.ops.convex_hull(bm, input=vs)
    faces = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMFace)]
    for g in ret.get("geom_interior", []):
        if isinstance(g, bmesh.types.BMVert):
            bm.verts.remove(g)
    bm.normal_update()
    finish_faces(faces, slot)
    return R


def rod(a, b, r, slot):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=r, radius2=r, depth=d.length,
                              matrix=Matrix.Translation((a + b) / 2) @ q)
    bm.normal_update()
    finish_faces({f for v in m["verts"] for f in v.link_faces}, slot)


def slab(c, sx, sy, sz, slot, rot):
    m = bmesh.ops.create_cube(bm, size=1.0)
    R = rot
    for v in m["verts"]:
        v.co = Vector(c) + R @ Vector((v.co.x * sx * rng.uniform(0.85, 1.1), v.co.y * sy * rng.uniform(0.8, 1.1), v.co.z * sz))
    bm.normal_update()
    finish_faces({f for v in m["verts"] for f in v.link_faces}, slot)
    for _ in range(rng.randint(2, 4)):   # 割れた縁から出た鉄筋
        p = Vector(c) + R @ Vector((rng.uniform(-0.5, 0.5) * sx, sy * 0.5, 0))
        rod(p, p + R @ Vector((rng.uniform(-0.2, 0.2), rng.uniform(0.4, 1.1), rng.uniform(-0.3, 0.3))), 0.02, 2)


# 落ちる流れ: 軒（y +8.5、z 9）から、通りの上を -y へ弧を描いて、地面の手前で止まる
n_main = 0
for i in range(70):
    t = rng.random() ** 0.8                     # 0 = 軒の口、1 = 落ちきる手前
    x = rng.uniform(-6.5, 6.5) * (0.5 + 0.7 * t)
    y = 8.5 - 11.0 * t + rng.uniform(-1.2, 1.2)
    z = 9.2 - 6.8 * t * t + rng.uniform(-0.6, 0.6)
    size = (1.25 - 0.85 * t) * rng.uniform(0.6, 1.2)
    k = rng.random()
    if k < 0.18 and size > 0.6:
        slab((x, y, z), size * 2.2, size * 1.4, 0.18, 0, Matrix.Rotation(rng.uniform(-0.8, 0.8), 3, "X") @ Matrix.Rotation(rng.uniform(0, 6.28), 3, "Z"))
    else:
        chunk((x, y, z), size, 0 if k < 0.65 else 1, rng.uniform(0.5, 1.0))
    if rng.random() < 0.22 and z > 2.0:         # 止まった時間の糸（細い結晶）。上の塊から下へ
        rod((x, y, z - size * 0.5), (x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3), z - size * 0.5 - rng.uniform(0.8, 2.2)), 0.025, 3)
    n_main += 1
# 細かい破片と埃の粒（流れのまわり）
for i in range(140):
    t = rng.random()
    chunk((rng.uniform(-7, 7) * (0.5 + 0.7 * t), 8.5 - 11.5 * t + rng.uniform(-2, 2), 9.4 - 7.2 * t * t + rng.uniform(-1, 1)),
          rng.uniform(0.04, 0.16), 1, 1.0)
# 折れた看板（錆びた板が傾いたまま）
slab((1.0, 4.0, 7.4), 2.8, 1.0, 0.08, 2, Matrix.Rotation(0.5, 3, "X") @ Matrix.Rotation(0.35, 3, "Z"))
# 軒の口の崩れた縁（建物の壁から引きちぎられた所）
for i in range(6):
    chunk((rng.uniform(-6, 6), 8.8, 9.6 + rng.uniform(-0.3, 0.3)), rng.uniform(0.5, 0.9), 0, 0.6)

me = bpy.data.meshes.new("SM_Ruins_FloatingRubble2")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me)
bm.free()
for s in SLOTS:
    me.materials.append(bpy.data.materials.new(s))
ob = bpy.data.objects.new(me.name, me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
os.makedirs(OUT, exist_ok=True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, me.name + ".fbx"), use_selection=True, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
print("RUBBLE", me.name, len(me.polygons), tuple(round(d, 1) for d in ob.dimensions), "main", n_main)
