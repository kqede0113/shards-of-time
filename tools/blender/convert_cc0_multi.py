# CC0 の素材（Poly Haven の glTF）で、マテリアルが複数あるもの・部品の組み合わせから一つを選ぶものを、UE 用の FBX にする
#   convert_cc0.py はテクスチャ1組だけのもの用。こちらはマテリアルの数だけ Color / NormalGL / ORM を書き出す
#
# 使い方（開いている Blender には触らない）:
#   blender.exe -b --factory-startup --python tools/blender/convert_cc0_multi.py -- <in.gltf> <out.fbx> <残す部品（カンマ区切り。all ですべて）> [向き(度)] [三角形の数の目安] [葉の間引き]
#   葉の間引き "<マテリアル名の一部>:<残す割合>:<大きくする倍率>"（カンマ区切りで複数）: 木の葉の板を、ばらばらの一枚ずつのまま一部だけ残し、残した板を大きくして茂り方を保つ
#     （三角形を減らす Decimate は葉の板を細かい破片にして、遠くで枯れ木に見えたため。2026-12-02）。間引いたあとに三角形の数の目安を超える分は Decimate
#
# 出力: <out>.fbx（マテリアルのスロット名は S0, S1, ...）と <out>_tex/<名前>_S<番号>_Color|NormalGL|ORM.jpg
#   テクスチャの無いスロット（ガラスや電球）は <out>_tex/slots.json に、元のマテリアル名と色を書く（UE 側で既存のマテリアルを当てる）
#   原点は接地面の中心。大きさは実寸（Poly Haven はメートル）
import bpy
import json
import math
import os
import shutil
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, keep = argv[0], argv[1], argv[2]
yaw = float(argv[3]) if len(argv) > 3 else 0.0
target_tris = int(argv[4]) if len(argv) > 4 else 0   # 0 なら減らさない。木や岩など重い素材を、ゲーム用の三角形の数まで減らす
thin = [t.split(":") for t in argv[5].split(",")] if len(argv) > 5 and argv[5] else []   # カンマ区切りで複数

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
want = None if keep == "all" else set(keep.split(","))
# 2026-12-05: 末尾が * の名前は前方一致（例 preset_01_* で、組み上がった電柱の部品をまとめて選ぶ）
pre = {w[:-1] for w in (want or ()) if w.endswith("*")}
want = None if want is None else want - {w + "*" for w in pre}


def wanted(n):
    return want is None or n in want or any(n.startswith(p) for p in pre)


meshes = []
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and wanted(o.name):
        meshes.append(o)
    elif o.type == "MESH":
        bpy.data.objects.remove(o, do_unlink=True)
for p in pre:
    if not any(o.name.startswith(p) for o in meshes):
        raise SystemExit("部品が見つからない: %s*" % p)
if want is not None:
    missing = want - {o.name for o in meshes}
    if missing:
        raise SystemExit("部品が見つからない: %s" % sorted(missing))
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
for o in list(bpy.context.scene.objects):
    if o != ob:
        bpy.data.objects.remove(o, do_unlink=True)
if yaw:
    ob.rotation_euler.z += math.radians(yaw)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
tris_before = sum(len(p.vertices) - 2 for p in ob.data.polygons)
import bmesh
import random
for spec in thin:
    key, keep, grow = spec[0], float(spec[1]), float(spec[2])
    mi = [i for i, sl in enumerate(ob.material_slots) if sl.material and key in sl.material.name]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    seen = set()
    rnd = random.Random(7)
    kill = []
    for f in bm.faces:
        if f.material_index not in mi or f.index in seen:
            continue
        isl, stack = [], [f]   # つながった面のかたまり（葉の板 1 枚）
        seen.add(f.index)
        while stack:
            g = stack.pop()
            isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen and h.material_index == g.material_index:
                        seen.add(h.index)
                        stack.append(h)
        if rnd.random() < keep:
            vs = {v for g in isl for v in g.verts}
            c = sum((v.co for v in vs), Vector()) / len(vs)
            for v in vs:
                v.co = c + (v.co - c) * grow
        else:
            kill.extend(isl)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    print("THIN leaves kept %.0f%% x%.1f, tris %d -> %d" % (keep * 100, grow, tris_before, sum(len(p.vertices) - 2 for p in ob.data.polygons)))
tris_mid = sum(len(p.vertices) - 2 for p in ob.data.polygons)
if target_tris and tris_mid > target_tris:
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.ratio = max(0.01, target_tris / tris_mid)
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
tris_after = sum(len(p.vertices) - 2 for p in ob.data.polygons)
pts = [v.co for v in ob.data.vertices]
mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
off = Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
for v in ob.data.vertices:
    v.co += off

name = os.path.splitext(os.path.basename(dst))[0]
texdir = os.path.join(os.path.dirname(dst), name + "_tex")
if os.path.isdir(texdir):
    shutil.rmtree(texdir)
os.makedirs(texdir, exist_ok=True)
slots = {}


def image_into(node_socket):
    """ソケットにつながる画像ノードを（法線マップや分離ノードを1段さかのぼって）探す"""
    for link in node_socket.links:
        n = link.from_node
        if n.type == "TEX_IMAGE":
            return n.image
        for inp in n.inputs:
            im = image_into(inp)
            if im:
                return im
    return None


for i, slot in enumerate(ob.material_slots):
    mat = slot.material
    rec = {"source": mat.name if mat else None}
    if mat and mat.use_nodes:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            col = bsdf.inputs["Base Color"].default_value
            rec["color"] = [round(c, 3) for c in col[:3]]
            rec["transmission"] = round(bsdf.inputs["Transmission Weight"].default_value, 3) if "Transmission Weight" in bsdf.inputs else 0
            rec["emission"] = round(bsdf.inputs["Emission Strength"].default_value, 3) if "Emission Strength" in bsdf.inputs else 0
            for key, sock in (("Color", "Base Color"), ("NormalGL", "Normal"), ("ORM", "Roughness")):
                im = image_into(bsdf.inputs[sock])
                if im and im.filepath:
                    p = bpy.path.abspath(im.filepath)
                    if os.path.exists(p):
                        shutil.copy(p, os.path.join(texdir, "%s_S%d_%s%s" % (name, i, key, os.path.splitext(p)[1].lower())))
                        rec[key] = True
    slots["S%d" % i] = rec
    if mat:
        mat.name = "S%d" % i
json.dump(slots, open(os.path.join(texdir, "slots.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.makedirs(os.path.dirname(dst), exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
ob.name = name
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
print("CONVERTED_MULTI", name, "tris %d -> %d" % (tris_before, tris_after), "size_m", tuple(round(v, 2) for v in (mx - mn)), "slots", {k: [x for x in v if x in ("Color", "NormalGL", "ORM")] for k, v in slots.items()})
