# 現代の NPC の体の形を、その人の参照画像（正面）の輪郭に寄せる（r19。Tripo なしで「参照どおりの体」に近づける）
#   未来の同じ人の骨入りの体（convert_tripo_rigged.py が残した .blend）の頂点を、正面から見て参照の輪郭の外にあれば、
#   左右（x）だけ動かして輪郭の内側へ入れる（奥行き y と骨の重みはそのまま）。白衣の裾のように、参照より広い服がすぼまる
#   輪郭は tools/textures/npc_ref_spans.py の JSON（行ごとの前景の区間、外接矩形の中で 0〜1）
# 使い方: blender -b --factory-startup --python tools/blender/npc_reshape.py -- <src.blend> <spans.json> <出力.blend>
import json
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, spans_path, dst = argv[0], argv[1], argv[2]
rows = json.load(open(spans_path))["rows"]
N = len(rows) - 1
bpy.ops.wm.open_mainfile(filepath=src)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent == arm]
pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
mnx, mxx = min(p.x for p in pts), max(p.x for p in pts)
mnz, mxz = min(p.z for p in pts), max(p.z for p in pts)
Wd, Ht = mxx - mnx, mxz - mnz
moved = 0
for m in meshes:
    Mw = m.matrix_world
    Mi = Mw.inverted()
    for v in m.data.vertices:
        w = Mw @ v.co
        tz = (w.z - mnz) / Ht
        r = rows[min(N, max(0, round(tz * N)))]
        if not r:
            continue
        u = (w.x - mnx) / Wd        # 正面が -Y: 正面から見た右（画像の右）は +X
        if any(a - 0.008 <= u <= b + 0.008 for a, b in r):
            continue
        # いちばん近い区間の端（少し内側）へ
        best = min(((abs(u - a), a + 0.004) if u < a else (abs(u - b), b - 0.004) for a, b in r), key=lambda t: t[0])
        if best[0] > 0.18:       # 遠すぎる移動はしない（腕の先など、ポーズの違い）
            continue
        w.x = mnx + best[1] * Wd
        v.co = Mi @ w
        moved += 1
    m.data.update()
bpy.ops.wm.save_as_mainfile(filepath=dst)
print("RESHAPED", dst, "moved", moved, "of", sum(len(m.data.vertices) for m in meshes))
