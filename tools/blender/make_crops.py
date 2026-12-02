# r22: 田畑の作物の列（5m）を、株ごとに背丈・傾き・色を変えて作る（平板に見えないように。自作なので許諾の心配なし）
#   稲（Rice）・麦（Wheat）・葉物（Veg）・枯れた茎（Dry、廃墟）・水耕の葉物（Hydro、未来）。それぞれ A / B の 2 通り
#   色は頂点の色（UE の M_CropVC が頂点の色をそのまま使う。両面）。列は x 方向に -2.5〜+2.5m、原点は地面
#   UE で畑のます目ごとに HISM で並べる（tools/unreal/place_crops.py）
# 使い方: blender -b --factory-startup --python tools/blender/make_crops.py
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "Crops")
os.makedirs(OUT, exist_ok=True)


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


class M:
    def __init__(self):
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.color.new("Col")

    def tri(self, ps, cs):
        vs = [self.bm.verts.new(p) for p in ps]
        f = self.bm.faces.new(vs)
        for lp, c in zip(f.loops, cs):
            lp[self.col] = (c[0], c[1], c[2], 1.0)
        return f

    def quad(self, ps, cs):
        vs = [self.bm.verts.new(p) for p in ps]
        f = self.bm.faces.new(vs)
        for lp, c in zip(f.loops, cs):
            lp[self.col] = (c[0], c[1], c[2], 1.0)

    def blade(self, base, ang, lean, h, w, c0, c1, bend=0.35):
        """細い葉（3 枚の三角）。base から ang の向きへ lean だけ倒れ、先は少し垂れる"""
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy * w / 2, dx * w / 2
        bx, by, bz = base
        mid = (bx + dx * lean * 0.45, by + dy * lean * 0.45, bz + h * 0.55)
        tip = (bx + dx * lean * (1.0 + bend), by + dy * lean * (1.0 + bend), bz + h * (1.0 - bend * 0.25))
        cm = lerp(c0, c1, 0.5)
        a, b = (bx + px, by + py, bz), (bx - px, by - py, bz)
        c, d = (mid[0] + px * 0.7, mid[1] + py * 0.7, mid[2]), (mid[0] - px * 0.7, mid[1] - py * 0.7, mid[2])
        self.tri((a, b, d), (c0, c0, cm))
        self.tri((a, d, c), (c0, cm, cm))
        self.tri((c, d, tip), (cm, cm, c1))

    def ball(self, ctr, rx, rz, c0, c1, seg=7, rings=4):
        """つぶれた球（葉物の玉）。下ほど濃く"""
        cx, cy, cz = ctr
        pts = []
        for i in range(rings + 1):
            t = i / rings
            phi = math.pi * (0.5 - t * 0.95)   # 上から、下は少し空ける
            row = []
            for j in range(seg):
                th = 2 * math.pi * j / seg
                row.append((cx + rx * math.cos(phi) * math.cos(th), cy + rx * math.cos(phi) * math.sin(th), cz + rz * math.sin(phi)))
            pts.append(row)
        for i in range(rings):
            ca, cb = lerp(c1, c0, i / rings), lerp(c1, c0, (i + 1) / rings)
            for j in range(seg):
                j2 = (j + 1) % seg
                self.quad((pts[i][j], pts[i + 1][j], pts[i + 1][j2], pts[i][j2]), (ca, cb, cb, ca))

    def save(self, name):
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        mat = bpy.data.materials.get("Crop") or bpy.data.materials.new("Crop")
        me.materials.append(mat)
        # UV は使わないが、取り込みで警告が出ないように 1 枚
        me.uv_layers.new(name="UV")
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"},
                                 apply_unit_scale=True, mesh_smooth_type="FACE", colors_type="SRGB", add_leaf_bones=False)
        bpy.data.objects.remove(ob)
        print("CROP", name, len(me.polygons))


GREEN_D, GREEN_L = (0.06, 0.16, 0.03), (0.32, 0.48, 0.10)
GOLD_D, GOLD_L = (0.46, 0.38, 0.16), (0.88, 0.74, 0.36)   # r22: 逆光で黒く見えたので明るく
DRY_D, DRY_L = (0.28, 0.22, 0.15), (0.58, 0.52, 0.42)


def rice(seed):
    r = random.Random(seed)
    m = M()
    x = -2.5 + 0.15
    while x < 2.5 - 0.1:
        h = r.uniform(0.42, 0.72) * (0.75 if r.random() < 0.12 else 1.0)   # ところどころ背の低い株
        tint = r.uniform(-0.04, 0.05)
        c0 = (GREEN_D[0], GREEN_D[1] + tint, GREEN_D[2])
        c1 = (GREEN_L[0] + tint, GREEN_L[1] + tint, GREEN_L[2])
        y = r.uniform(-0.04, 0.04)
        for k in range(r.randint(6, 9)):
            a = r.uniform(0, 2 * math.pi)
            m.blade((x + r.uniform(-0.02, 0.02), y + r.uniform(-0.02, 0.02), 0.0), a, r.uniform(0.06, 0.18) * h / 0.6, h * r.uniform(0.8, 1.05), 0.018, c0, c1)
        x += r.uniform(0.24, 0.32)
    return m


def wheat(seed):
    r = random.Random(seed)
    m = M()
    x = -2.5 + 0.1
    while x < 2.5 - 0.05:
        for k in range(r.randint(5, 8)):
            h = r.uniform(0.72, 1.05)
            bx, by = x + r.uniform(-0.06, 0.06), r.uniform(-0.09, 0.09)
            a = r.uniform(0, 2 * math.pi)
            lean = r.uniform(0.0, 0.12)
            tx, ty = bx + math.cos(a) * lean, by + math.sin(a) * lean
            stem_c = lerp(GOLD_D, GOLD_L, r.uniform(0.3, 0.6))
            w = 0.01
            m.tri(((bx - w, by, 0), (bx + w, by, 0), (tx, ty, h - 0.1)), (GOLD_D, GOLD_D, stem_c))
            # 穂（細長い菱形 4 面）
            ec = lerp(GOLD_L, (0.85, 0.72, 0.35), r.uniform(0, 1))
            top = (tx + math.cos(a) * 0.04, ty + math.sin(a) * 0.04, h + 0.02)
            for j in range(4):
                th0, th1 = j * math.pi / 2, (j + 1) * math.pi / 2
                p0 = (tx + 0.018 * math.cos(th0), ty + 0.018 * math.sin(th0), h - 0.04)
                p1 = (tx + 0.018 * math.cos(th1), ty + 0.018 * math.sin(th1), h - 0.04)
                m.tri(((tx, ty, h - 0.12), p0, p1), (stem_c, ec, ec))
                m.tri((p0, top, p1), (ec, ec, ec))
        x += r.uniform(0.18, 0.26)
    return m


def veg(seed, hydro=False):
    r = random.Random(seed)
    m = M()
    x = -2.5 + 0.25
    step = (0.3, 0.38) if hydro else (0.4, 0.52)
    while x < 2.5 - 0.2:
        s = r.uniform(0.7, 1.15) * (0.6 if hydro else 1.0)
        if r.random() < (0.04 if hydro else 0.08):   # 抜けた株
            x += r.uniform(*step)
            continue
        tint = r.uniform(-0.05, 0.05)
        c0 = (0.05, 0.14 + tint, 0.05) if not hydro else (0.10, 0.26, 0.06)
        c1 = (0.30 + tint, 0.50, 0.24) if not hydro else (0.48, 0.70, 0.22)
        y = r.uniform(-0.04, 0.04)
        m.ball((x, y, 0.12 * s), 0.15 * s, 0.13 * s, c0, c1)
        for k in range(r.randint(5, 7)):   # まわりの外葉（反った葉）
            a = r.uniform(0, 2 * math.pi)
            m.blade((x + math.cos(a) * 0.05 * s, y + math.sin(a) * 0.05 * s, 0.02), a, 0.22 * s, 0.22 * s, 0.13 * s, c0, c1, bend=0.6)
        x += r.uniform(*step)
    return m


def dry(seed):
    r = random.Random(seed)
    m = M()
    x = -2.5 + 0.1
    while x < 2.5 - 0.05:
        if r.random() < 0.35:   # 抜けて土だけの所
            x += r.uniform(0.2, 0.5)
            continue
        for k in range(r.randint(2, 5)):
            h = r.uniform(0.15, 0.7)
            a = r.uniform(0, 2 * math.pi)
            fallen = r.random() < 0.3
            lean = h * (r.uniform(0.7, 1.2) if fallen else r.uniform(0.0, 0.3))
            hh = h * (0.15 if fallen else 1.0)
            c = lerp(DRY_D, DRY_L, r.uniform(0.2, 1.0))
            m.blade((x + r.uniform(-0.05, 0.05), r.uniform(-0.08, 0.08), 0.0), a, lean, hh, 0.016, DRY_D, c, bend=0.15)
        x += r.uniform(0.15, 0.3)
    return m


def tuft(seed, kind):
    """r22: 草地の株（1 株、原点が根もと）。grass = 青い草、flower = 草に小さな花、dry = 枯れ草（廃墟）"""
    r = random.Random(seed)
    m = M()
    if kind == "dry":
        c0, c1 = (0.30, 0.24, 0.14), (0.66, 0.58, 0.40)
    else:
        c0, c1 = (0.10, 0.22, 0.05), (0.42, 0.58, 0.18)
    for k in range(r.randint(14, 22)):
        a = r.uniform(0, 2 * math.pi)
        h = r.uniform(0.22, 0.55)
        t = r.uniform(-0.05, 0.05)
        m.blade((r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0.0), a, r.uniform(0.05, 0.2), h, 0.02,
                c0, (c1[0] + t, c1[1] + t, c1[2]), bend=0.4)
    if kind == "flower":
        cols = [(0.95, 0.92, 0.85), (0.95, 0.80, 0.20), (0.75, 0.45, 0.85), (0.95, 0.55, 0.60)]
        col = r.choice(cols)
        for k in range(r.randint(4, 8)):
            x, y = r.uniform(-0.15, 0.15), r.uniform(-0.15, 0.15)
            h = r.uniform(0.35, 0.6)
            m.tri(((x - 0.006, y, 0), (x + 0.006, y, 0), (x, y, h)), (c0, c0, c1))
            m.ball((x, y, h), 0.03, 0.015, col, col, seg=5, rings=2)
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
for v, sd in (("A", 1), ("B", 2)):
    tuft(60 + sd, "grass").save("SM_Tuft_Grass" + v)
    tuft(70 + sd, "flower").save("SM_Tuft_Flower" + v)
    tuft(80 + sd, "dry").save("SM_Tuft_Dry" + v)
for v, sd in (("A", 1), ("B", 2)):
    rice(10 + sd).save("SM_Crop_Rice" + v)
    wheat(20 + sd).save("SM_Crop_Wheat" + v)
    veg(30 + sd).save("SM_Crop_Veg" + v)
    dry(40 + sd).save("SM_Crop_Dry" + v)
    veg(50 + sd, hydro=True).save("SM_Crop_Hydro" + v)
