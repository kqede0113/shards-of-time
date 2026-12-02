# NPC の時代違いを、骨入りの同じ体から作る（r18。Tripo のクレジット切れで現代・廃墟を作れないための代わり）
#   hair: 頭（高さの 86% より上）の白〜灰色の面（白髪）を「Hair」スロットに分ける → UE で濃い茶に染める（現代の若い文・咲）
#   echo: 下半身（高さの 4 割より下）と、体のところどころの面を「Crystal」スロットに分ける → UE で結晶（廃墟の残響、体の一部が結晶化）
#   入力は convert_tripo_rigged.py が残した .blend（UE 用に変換済みの状態）。書き出しの設定も同じ
# 使い方: blender -b --factory-startup --python tools/blender/npc_variant.py -- <src.blend> <out.fbx> <hair|echo> [色のテクスチャ]
import math
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, mode = argv[0], argv[1], argv[2]
tex = argv[3] if len(argv) > 3 else None
bpy.ops.wm.open_mainfile(filepath=src)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.parent == arm]
pts = [m.matrix_world @ Vector(c) for m in meshes for c in m.bound_box]
z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
H = z1 - z0
slot_name = "Hair" if mode == "hair" else "Crystal"
px = None
if tex:
    img = bpy.data.images.load(tex)
    W, Hh = img.size
    px = list(img.pixels)


def color_at(u, v):
    x = min(W - 1, max(0, int((u % 1.0) * W)))
    y = min(Hh - 1, max(0, int((v % 1.0) * Hh)))
    i = (y * W + x) * 4
    return px[i], px[i + 1], px[i + 2]


def hnoise(p):
    n = math.sin(p.x * 0.071 + 1.3) * math.sin(p.y * 0.093 + 0.7) * math.sin(p.z * 0.057 + 2.1)
    return n


n_sel = 0
for m in meshes:
    me = m.data
    if slot_name not in [mt.name for mt in me.materials if mt]:
        me.materials.append(bpy.data.materials.new(slot_name))
    si = [mt.name if mt else "" for mt in me.materials].index(slot_name)
    uvl = me.uv_layers.active.data if me.uv_layers.active else None
    Mw = m.matrix_world
    for p in me.polygons:
        c = Mw @ p.center
        t = (c.z - z0) / H
        sel = False
        if mode == "hair":
            if t > 0.86 and px and uvl:   # 首より上（肩の白い服を外す）
                us = [uvl[li].uv for li in p.loop_indices]
                r, g, b = color_at(sum(u.x for u in us) / len(us), sum(u.y for u in us) / len(us))
                mx, mn = max(r, g, b), min(r, g, b)
                sel = mx > 0.45 and (mx - mn) < 0.12        # 白〜灰色（肌は赤みがあるので外れる）
                n = (Mw.to_3x3() @ p.normal).normalized()
                sel = sel or n.y > 0.1   # r19: 後ろ向きの頭（正面は -Y）も髪に。参照の焼き込みで顔の模様が後ろに出るのを隠す
        else:
            sel = t < 0.42 or (t < 0.85 and hnoise(c) > 0.35)
        if sel:
            p.material_index = si
            n_sel += 1
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, object_types={"ARMATURE", "MESH"},
                         apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False,
                         primary_bone_axis="Y", secondary_bone_axis="X",
                         path_mode="RELATIVE", embed_textures=False)
print("VARIANT", mode, dst, "faces", n_sel, "height", round(H, 1))
