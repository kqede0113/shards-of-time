# Tripo のメッシュに焼き込まれた水晶（色テクスチャの青い所）を、別のマテリアルスロット CrystalBlue に分ける（r14-4）
#   UE では CrystalBlue に M_Crystal の MI（MI_RCrystal）を付ける → 屈折・フレネルのふち・中のカケラと文字盤・発光の勾配・根元のひびが出る
#   2 つ目の UV「CrystalGrad」: 水晶のかたまりごとに、根元 0〜先 1（M_Crystal の発光の勾配に使う）
# 使い方: blender -b --factory-startup --python tools/blender/split_tripo_crystal.py -- <in.fbx> <色テクスチャ> <out.fbx>
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, tex, dst = argv[0], argv[1], argv[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
ob = next(o for o in bpy.context.scene.objects if o.type == "MESH")
img = bpy.data.images.load(tex)
W, H = img.size
px = list(img.pixels)   # RGBA の並び（左下から）


def sample(u, v):
    x = min(W - 1, max(0, int((u % 1.0) * W)))
    y = min(H - 1, max(0, int((v % 1.0) * H)))
    i = (y * W + x) * 4
    return px[i], px[i + 1], px[i + 2]


def is_crystal(c):
    r, g, b = c
    return b > 0.42 and b > r + 0.14 and g > r + 0.05


me = ob.data
bm = bmesh.new()
bm.from_mesh(me)
uvl = bm.loops.layers.uv.active
bm.faces.ensure_lookup_table()
flag = {}
for f in bm.faces:
    hits = 0
    pts = [lp[uvl].uv for lp in f.loops]
    cu = sum(p.x for p in pts) / len(pts)
    cv = sum(p.y for p in pts) / len(pts)
    for p in pts + [type(pts[0])((cu, cv))]:
        if is_crystal(sample(p.x * 0.7 + cu * 0.3, p.y * 0.7 + cv * 0.3)):
            hits += 1
    flag[f.index] = hits >= (len(pts) + 1) / 2
# ならし: まわりの多数に合わせる（ちらばった 1 枚を消し、穴を埋める）
for _ in range(2):
    new = {}
    for f in bm.faces:
        nb = {g.index for e in f.edges for g in e.link_faces if g is not f}
        if not nb:
            new[f.index] = flag[f.index]
            continue
        k = sum(flag[i] for i in nb) / len(nb)
        new[f.index] = True if k > 0.65 else False if k < 0.35 else flag[f.index]
    flag = new
# スロット
if "CrystalBlue" not in [m.name for m in me.materials if m]:
    me.materials.append(bpy.data.materials.get("CrystalBlue") or bpy.data.materials.new("CrystalBlue"))
ci = [m.name for m in me.materials].index("CrystalBlue")
# かたまりごとの根元 0〜先 1
grad = bm.loops.layers.uv.new("CrystalGrad")
seen = set()
islands = 0
for f in bm.faces:
    if not flag[f.index] or f.index in seen:
        continue
    stack, isl = [f], []
    seen.add(f.index)
    while stack:
        g = stack.pop()
        isl.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if flag[h.index] and h.index not in seen:
                    seen.add(h.index)
                    stack.append(h)
    zs = [v.co.z for g in isl for v in g.verts]
    z0, z1 = min(zs), max(zs)
    for g in isl:
        g.material_index = ci
        for lp in g.loops:
            lp[grad].uv = ((lp.vert.co.z - z0) / max(z1 - z0, 1e-4), 0.0)
    islands += 1
bm.to_mesh(me)
bm.free()
n = sum(flag.values())
dims = tuple(round(d, 2) for d in ob.dimensions)
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                         add_leaf_bones=False, bake_anim=False, path_mode="RELATIVE", embed_textures=False)
print("SPLIT", ob.name, "crystal faces", n, "of", len(me.polygons), "islands", islands, "dims", dims)
