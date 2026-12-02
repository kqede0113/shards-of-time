# 区画 C〜F の建物を、時代ごとに作る（2026-12-02、docs/map_craft_plan_20261202.png）
#   tools/blender/build_world.py から呼ぶ。区画ごと・時代ごとに 1 つのメッシュ SM_Dist_<区画>_<時代>（原点は区画の中心の地面）
#   C 南 = 鐘楼と駅、D 西 = 水車と川、E 北 = 書庫と高校、F 東 = 石の環と公園（木やベンチは UE 側で置く: tools/unreal/import_cc0_props.py）
#   同じ土地・同じ配置で、時代ごとに形と質感が変わる: 過去 = 石と木、現代 = 地方の街のコンクリートと鉄、未来 = ガラスと光、廃墟 = 崩れと結晶と蔦
#   座標は UE の m（x = 北、y = 東）で考え、最後に y を反転する（build_world.py と同じ決まり）
#   UV は箱の投影で 1 = 2m（M_SurfaceMaster の Tiling の前提）
#   区画の真ん中を道が通る（C・E は x 方向、D・F は y 方向）ので、建物は道から 10m 以上離す
import math

import bmesh
from mathutils import Euler, Vector

# マテリアルのスロット名（UE 側の tools/unreal/import_world.py の LAND_MATS で MI に対応させる）
#   過去: Stone Wood RoofRed Plaster Cobble Brass GlassDark WaterPast
#   現代: PConcrete PGlass Steel SteelGray White Brass Asphalt WaterPresent
#   未来: MetalDark Metal FConcrete Glass NeonCyan WindowCool GlowWhite WaterFuture
#   廃墟: RustDark Moss CrystalBlue RConcrete Ivy RWood RStoneDark Dirt


# r14-3: Tripo（Smart Mesh P2.0）で作り直した目立つ建物。ここでは作らず、UE で Tripo のモデルを同じ場所に置く
TRIPO_LANDMARKS = {("C", "Present"), ("D", "Past"), ("E", "Past"), ("E", "Present")}


def h01(i, j=0):
    v = math.sin(i * 127.1 + j * 311.7) * 43758.5453
    return v - math.floor(v)


class Kit:
    def __init__(self):
        self.bm = bmesh.new()
        self.slots = []
        self.crystal_faces = []
        self.crystal_h = {}
        self.uv_over = {}   # 頂点 → UV（畑のうねを畑の向きにそろえる。r14-2）

    def idx(self, s):
        if s not in self.slots:
            self.slots.append(s)
        return self.slots.index(s)

    def _mat(self, verts, slot):
        i = self.idx(slot)
        for f in {f for v in verts for f in v.link_faces}:
            f.material_index = i

    def box(self, slot, c, s, rot=(0.0, 0.0, 0.0)):
        """c = 中心 (x, y, z)、s = 大きさ、rot = 度 (X, Y, Z)"""
        m = bmesh.ops.create_cube(self.bm, size=1.0)
        R = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
        for v in m["verts"]:
            p = R @ Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
            v.co = Vector((c[0] + p.x, -(c[1] + p.y), c[2] + p.z))
        self._mat(m["verts"], slot)

    def blk(self, slot, x, y, z0, sx, sy, sz, yaw=0.0):
        """底面の高さ z0 から上に伸びる箱"""
        self.box(slot, (x, y, z0 + sz / 2), (sx, sy, sz), (0, 0, yaw))

    def crystal(self, slot, c, r, h, rot=(0.0, 0.0, 0.0)):
        """水晶ひとつ（r14-4）: 5〜7 角の柱 + 尖った先。角ごとに太さを不揃いにし、先を少しずらす。
        2 つ目の UV（CrystalGrad）の u に根元 0〜先 1 を書く（M_Crystal の発光のグラデーションとひびに使う）"""
        import random as _r
        rng = _r.Random(int(c[0] * 131 + c[1] * 71 + c[2] * 17 + h * 7))
        n = rng.choice((5, 6, 6, 7))
        body = h * rng.uniform(0.55, 0.75)
        tip = Vector((rng.uniform(-0.15, 0.15) * r, rng.uniform(-0.15, 0.15) * r, h))
        R = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
        def W(p):
            q = R @ Vector(p)
            return Vector((c[0] + q.x, -(c[1] + q.y), c[2] + q.z))
        rings = []
        for z, sc in ((0.0, 1.0), (body, rng.uniform(0.85, 1.0))):
            ring = []
            for i in range(n):
                a = 2 * math.pi * i / n + rng.uniform(-0.12, 0.12)
                rr = r * sc * rng.uniform(0.8, 1.15)
                ring.append(self.bm.verts.new(W((math.cos(a) * rr, math.sin(a) * rr, z))))
            rings.append(ring)
        vt = self.bm.verts.new(W(tip))
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.append(self.bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i])))
            faces.append(self.bm.faces.new((rings[1][i], rings[1][j], vt)))
        faces.append(self.bm.faces.new(list(reversed(rings[0]))))
        idx = self.idx(slot)
        for f in faces:
            f.material_index = idx
        self.crystal_faces.extend(faces)
        self.crystal_h[vt] = 1.0
        for v in rings[1]:
            self.crystal_h[v] = body / h
        for v in rings[0]:
            self.crystal_h[v] = 0.0

    def cyl(self, slot, c, r1, r2, h, segs=16, rot=(0.0, 0.0, 0.0)):
        """c = 底の中心。rot で軸を傾ける。水晶（slot が Crystal で始まり、先が細い）は crystal() で作る"""
        if slot.startswith("Crystal") and r2 < r1 * 0.5:
            return self.crystal(slot, c, r1, h, rot)
        m = bmesh.ops.create_cone(self.bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=h)
        R = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
        for v in m["verts"]:
            p = R @ Vector((v.co.x, v.co.y, v.co.z + h / 2))
            v.co = Vector((c[0] + p.x, -(c[1] + p.y), c[2] + p.z))
        self._mat(m["verts"], slot)

    def roof(self, slot, c, sx, sy, h, yaw=0.0, over=0.6):
        """切妻の屋根（棟はローカルの x 方向）。c = 軒の高さの中心"""
        sx += over * 2
        sy += over * 2
        pts = [(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0), (-sx / 2, 0, h), (sx / 2, 0, h)]
        R = Euler((0, 0, math.radians(yaw))).to_matrix()
        vs = []
        for p in pts:
            q = R @ Vector(p)
            vs.append(self.bm.verts.new((c[0] + q.x, -(c[1] + q.y), c[2] + q.z)))
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
            self.bm.faces.new([vs[i] for i in f])
        self._mat(vs, slot)

    def finish(self):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uvl = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = f.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            if self.uv_over and all(lp.vert in self.uv_over for lp in f.loops):
                for lp in f.loops:
                    lp[uvl].uv = self.uv_over[lp.vert]
                continue
            for lp in f.loops:
                c = lp.vert.co
                u, v = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[ax]
                lp[uvl].uv = (u / 2.0, v / 2.0)
        if self.crystal_faces:   # 2 つ目の UV: 水晶の根元 0〜先 1（ほかの面は 0）
            uv2 = bm.loops.layers.uv.new("CrystalGrad")
            for f in self.crystal_faces:
                if f.is_valid:
                    for lp in f.loops:
                        lp[uv2].uv = (self.crystal_h.get(lp.vert, 0.0), 0.0)
        return bm, self.slots


def L(x, y, yaw, lx, ly):
    """(x, y) を中心に yaw 度回したローカルの点 (lx, ly) の位置"""
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x + lx * c - ly * s, y + lx * s + ly * c


def windows(k, slot, x, y, yaw, w, d, z0, floors, fh, n, ww=1.3, wh=1.5, sides=(1, -1), skip=()):
    for f in range(floors):
        z = z0 + f * fh + fh * 0.5
        for side in sides:
            for i in range(n):
                if (f, i) in skip:
                    continue
                px, py = L(x, y, yaw, -w / 2 + w * (i + 0.5) / n, side * (d / 2 + 0.06))
                k.box(slot, (px, py, z), (ww, 0.16, wh), (0, 0, yaw))


def wheel(k, rim, pad, x, y, z, yaw, R, width, n=12, missing=0, tilt=0.0):
    """水車（軸はローカルの y）。missing 枚の羽根と輪を欠く。tilt 度で倒す（廃墟）"""
    for i in range(n):
        a = 360.0 * i / n
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for side in (-1, 1):   # 両側の輪と輻
            if i >= missing:
                q = L(x, y, yaw, R * ca, side * width / 2)
                k.box(rim, (q[0], q[1], z + R * sa), (2 * math.pi * R / n + 0.1, 0.3, 0.3), (tilt, -(a + 90), yaw))
            if i % 2 == 0:
                q = L(x, y, yaw, R / 2 * ca, side * width / 2)
                k.box(rim, (q[0], q[1], z + R / 2 * sa), (R, 0.22, 0.22), (tilt, -a, yaw))
        if i >= missing:       # 羽根
            q = L(x, y, yaw, (R + 0.5) * ca, 0)
            k.box(pad, (q[0], q[1], z + (R + 0.5) * sa), (1.3, width + 0.2, 0.18), (tilt, -a, yaw))
    q = L(x, y, yaw, 0, 0)
    k.box(rim, (q[0], q[1], z), (0.6, width + 1.6, 0.6), (tilt, 0, yaw))   # 軸


# ------------------------------------------------------------------ C 南 = 鐘楼と駅（中心 -300, 0。道は x 方向）
def dist_C(era, H):
    k = Kit()
    # 鐘楼: 道の西（-y）、駅: 道の東（+y）。線路は駅の東を x 方向に
    bx, by = -8.0, -26.0
    sx0, sy0 = 4.0, 25.0
    zb = H(bx, by, 5)
    if era == "Past":
        k.blk("Stone", bx, by, zb, 6.5, 6.5, 20)
        k.blk("Stone", bx, by, zb, 8, 8, 2.5)
        for cx, cy in ((-2.8, -2.8), (2.8, -2.8), (-2.8, 2.8), (2.8, 2.8)):
            k.blk("Stone", bx + cx, by + cy, zb + 20, 1.0, 1.0, 5)
        k.blk("Stone", bx, by, zb + 25, 7, 7, 0.8)
        k.cyl("RoofRed", (bx, by, zb + 25.8), 5.6, 0.2, 7, 4, (0, 0, 45))
        k.cyl("Brass", (bx, by, zb + 21.2), 0.5, 1.4, 1.9, 16)
        k.box("Wood", (bx, by, zb + 23.4), (6, 0.4, 0.4))
        windows(k, "GlassDark", bx, by, 0, 6.5, 6.5, zb + 4, 3, 5, 1, 0.8, 2.0)
        windows(k, "GlassDark", bx, by, 90, 6.5, 6.5, zb + 4, 3, 5, 1, 0.8, 2.0)
        # 駅のかわりに、宿場の駅舎（馬車の停まる宿）: 漆喰と木組み、赤い屋根、厩
        k.blk("Stone", sx0, sy0, H(sx0, sy0, 18), 34, 13, 1.2)
        z = H(sx0, sy0, 18) + 1.2
        k.blk("Plaster", sx0, sy0, z, 32, 12, 7.5)
        for i in range(9):
            k.blk("Wood", sx0 - 16 + i * 4, sy0 - 6.05, z, 0.4, 0.3, 7.5)
        for zz in (0.0, 3.6, 7.2):
            k.blk("Wood", sx0, sy0 - 6.05, z + zz, 32.4, 0.32, 0.4)
        windows(k, "GlassDark", sx0, sy0, 0, 32, 12, z + 0.6, 2, 3.6, 7, 1.2, 1.5)
        k.roof("RoofRed", (sx0, sy0, z + 7.5), 32, 12, 5.0)
        k.blk("Wood", sx0 + 22, sy0 + 2, z - 1.2, 10, 9, 4.5)
        k.roof("Wood", (sx0 + 22, sy0 + 2, z + 3.3), 10, 9, 2.0, 90)
        for i in range(6):   # 馬つなぎの柵
            k.blk("Wood", sx0 - 12 + i * 4, sy0 - 10, z - 1.2, 0.25, 0.25, 1.2)
        k.blk("Wood", sx0 - 2, sy0 - 10, z - 0.2, 20.5, 0.2, 0.2)
        k.blk("Wood", sx0 + 10, sy0 - 9, z - 1.2, 2.6, 0.9, 0.8)   # 水桶
    elif era == "Present":
        # 火の見櫓（鉄骨と半鐘）
        for cx, cy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            k.blk("Steel", bx + cx, by + cy, zb, 0.35, 0.35, 19)
        for i in range(4):
            zz = zb + 1 + i * 4.5
            k.blk("SteelGray", bx, by - 2, zz, 4.3, 0.15, 0.15)
            k.blk("SteelGray", bx, by + 2, zz, 4.3, 0.15, 0.15)
            k.blk("SteelGray", bx - 2, by, zz, 0.15, 4.3, 0.15)
            k.blk("SteelGray", bx + 2, by, zz, 0.15, 4.3, 0.15)
            for s in (-1, 1):
                k.box("SteelGray", (bx, by + s * 2, zz + 2.25), (6.0, 0.12, 0.12), (0, -48.4 * s, 0))
                k.box("SteelGray", (bx + s * 2, by, zz + 2.25), (0.12, 6.0, 0.12), (48.4 * s, 0, 0))
        k.blk("SteelGray", bx, by, zb + 19, 5.6, 5.6, 0.25)
        for cx, cy in ((-2.7, 0), (2.7, 0), (0, -2.7), (0, 2.7)):
            k.blk("Steel", bx + cx, by + cy, zb + 19.25, 0.1 if cx else 5.5, 5.5 if cx else 0.1, 1.0)
        k.cyl("Steel", (bx, by, zb + 22.5), 3.2, 0.2, 2.2, 6)
        for cx, cy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            k.blk("Steel", bx + cx, by + cy, zb + 19.25, 0.15, 0.15, 3.3)
        k.cyl("Brass", (bx, by, zb + 20.6), 0.35, 0.8, 1.2, 14)
        # 地方の駅: 平屋の駅舎（ガラスの入口）、ホームと上屋、線路 2 本
        z = H(sx0, sy0, 18)
        if ("C", "Present") not in TRIPO_LANDMARKS:   # Tripo の建物に置き換える（tools/unreal/import_tripo_r14.py）
            k.blk("PConcrete", sx0, sy0, z, 30, 11, 5.0)
            k.blk("White", sx0, sy0, z + 5.0, 31, 12, 0.5)
            k.blk("PGlass", sx0 - 4, sy0 - 5.55, z + 0.1, 8, 0.2, 3.6)
            windows(k, "PGlass", sx0, sy0, 0, 30, 11, z + 0.8, 1, 3.4, 6, 2.2, 1.6, (-1,), skip={(0, 1), (0, 2)})
            k.blk("Steel", sx0 - 4, sy0 - 6.5, z + 3.9, 7, 1.6, 0.8)   # 駅名の看板
        station_life(k, sx0, sy0, z)                                # r16: 駅前の人の気配と小物
        k.blk("PConcrete", sx0, sy0 + 9, z, 70, 4.5, 1.0)          # ホーム
        k.blk("White", sx0, sy0 + 10.9, z + 1.0, 70, 0.2, 0.06)    # 白線
        for i in range(6):
            k.blk("SteelGray", sx0 - 20 + i * 8, sy0 + 9, z + 1.0, 0.3, 0.3, 3.4)
        k.blk("SteelGray", sx0, sy0 + 9, z + 4.4, 44, 4.0, 0.25)   # 上屋
        for ry in (13.5, 15.0, 18.0, 19.5):                         # レール
            k.blk("SteelGray", sx0, sy0 + ry, z, 110, 0.12, 0.25)
        for i in range(0, 110, 3):                                   # 枕木
            k.blk("Asphalt", sx0 - 55 + i, sy0 + 16.5, z - 0.05, 0.3, 9, 0.12)
        for i in range(4):                                           # 架線の柱
            k.blk("SteelGray", sx0 - 45 + i * 30, sy0 + 22, z, 0.35, 0.35, 7)
            k.blk("SteelGray", sx0 - 45 + i * 30, sy0 + 17, z + 6.6, 0.25, 10, 0.25)
    elif era == "Future":
        # 光の環をまとった細い塔（鐘は浮かぶガラス）
        k.cyl("MetalDark", (bx, by, zb), 3.4, 1.6, 30, 8)
        k.cyl("Metal", (bx, by, zb), 5, 4.2, 1.2, 8)
        for i, zz in enumerate((10, 18, 25)):
            r = 4.2 - i * 0.7
            for j in range(16):
                a = 360.0 * j / 16
                px, py = L(bx, by, a, r, 0)
                k.box("NeonCyan", (px, py, zb + zz), (2 * math.pi * r / 16 + 0.05, 0.18, 0.18), (0, 0, a + 90))
        k.cyl("Glass", (bx, by, zb + 31.5), 0.6, 1.5, 2.2, 16)
        k.cyl("GlowWhite", (bx, by, zb + 30), 0.3, 0.3, 1.5, 8)
        # 浮いた線路の駅: ガラスと金属の箱を段にずらし、高架の軌道
        z = H(sx0, sy0, 18)
        k.blk("FConcrete", sx0, sy0, z, 32, 12, 0.6)
        k.blk("Glass", sx0, sy0, z + 0.6, 30, 10, 6)
        k.blk("Metal", sx0, sy0, z + 6.6, 33, 13, 0.6)
        k.blk("Glass", sx0 + 4, sy0 + 2, z + 7.2, 18, 8, 4)
        k.blk("MetalDark", sx0 + 4, sy0 + 2, z + 11.2, 20, 9, 0.5)
        for zz in (0.65, 6.65, 11.25):
            k.blk("NeonCyan", sx0, sy0 - 6.1 if zz < 7 else sy0 - 2.6, z + zz, 30 if zz < 7 else 18, 0.12, 0.12)
        windows(k, "WindowCool", sx0, sy0, 0, 30, 10, z + 1.0, 1, 4.6, 5, 4.0, 3.2, (-1,))
        for i in range(5):
            k.blk("MetalDark", sx0 - 48 + i * 24, sy0 + 17, z, 1.2, 1.2, 7)
        k.blk("MetalDark", sx0, sy0 + 17, z + 7, 120, 3.2, 1.0)
        k.blk("NeonCyan", sx0, sy0 + 15.35, z + 7.4, 120, 0.1, 0.15)
        k.blk("NeonCyan", sx0, sy0 + 18.65, z + 7.4, 120, 0.1, 0.15)
        k.blk("Metal", sx0, sy0 + 10, z + 6.6, 50, 3, 0.4)   # 高架のホーム
        for i in range(3):
            k.blk("Metal", sx0 - 18 + i * 18, sy0 + 10, z + 0.6, 0.8, 0.8, 6.0)
    else:
        # 崩れた鐘楼（上が欠けて、鐘は根元に落ちている）と、結晶に食われた駅
        k.blk("RStoneDark", bx, by, zb, 6.5, 6.5, 11)
        k.blk("RStoneDark", bx - 1.8, by - 1.5, zb + 11, 2.9, 3.5, 4.5)
        k.blk("RStoneDark", bx + 2.0, by + 2.2, zb + 11, 2.5, 2.1, 2.2)
        k.box("RStoneDark", (bx + 6, by + 3, zb + 0.8), (3, 2, 1.6), (8, 14, 30))
        k.cyl("RustDark", (bx + 5.5, by - 4, zb), 1.4, 0.5, 1.9, 14, (24, 70, 0))
        k.box("Ivy", (bx - 3.3, by, zb + 6), (0.2, 5.5, 10), (0, 0, 0))
        for i, (dx, dy, h, r) in enumerate(((3.6, 3.0, 7, 1.4), (4.2, 1.2, 4.5, 1.0), (-4.0, 3.8, 5.5, 1.1))):
            k.cyl("CrystalBlue", (bx + dx, by + dy, zb), r, 0.15, h, 6, (10 * (i - 1), 8, 0))
        z = H(sx0, sy0, 18)
        k.blk("RConcrete", sx0, sy0, z, 30, 0.6, 4.2)
        k.blk("RConcrete", sx0 - 14.7, sy0 + 5.5, z, 0.6, 11, 3.0)
        k.blk("RConcrete", sx0 + 14.7, sy0 + 3, z, 0.6, 6, 5.0)
        k.blk("RConcrete", sx0 + 6, sy0 - 5.5, z, 12, 0.6, 2.4)
        k.box("RConcrete", (sx0 - 6, sy0 + 4, z + 2.0), (16, 10, 0.4), (0, 14, 0))   # 落ちた屋根
        k.blk("Moss", sx0, sy0 + 9, z, 70, 4.5, 1.0)
        k.box("RustDark", (sx0 + 8, sy0 + 9, z + 2.4), (40, 4.0, 0.25), (0, -6, 0))      # 傾いた上屋
        for ry in (13.5, 15.0, 18.0, 19.5):
            k.blk("RustDark", sx0, sy0 + ry, z, 110, 0.12, 0.25)
        for i, (dx, dy, h, r) in enumerate(((-10, 2, 9, 1.8), (-7, 4, 6, 1.3), (12, 16, 11, 2.0), (15, 14, 7, 1.4), (-30, 17, 8, 1.6))):
            k.cyl("CrystalBlue", (sx0 + dx, sy0 + dy, z), r, 0.2, h, 6, (8 * math.sin(i), 10 * math.cos(i), 0))
        k.box("Ivy", (sx0, sy0 - 0.4, z + 2.4), (22, 0.2, 3.6))
    return k


# ------------------------------------------------------------------ D 西 = 水車と川（中心 0, -215。道は y 方向、川は南の y ≈ -340）
def dist_D(era, H):
    k = Kit()
    mx, my = -32.0, -88.0          # 水車小屋（川の土手の上）
    wx, wy = -32.0, -97.5          # 水車（小屋の川側）
    zm = H(mx, my, 6)
    zw = zm + 0.2
    gx = 34.0                       # 水門（川をまたぐ。区画の中心から北東へ）
    if era == "Past":
        if ("D", "Past") not in TRIPO_LANDMARKS:   # Tripo の建物に置き換える（tools/unreal/import_tripo_r14.py）
            k.blk("Stone", mx, my, zm - 1.5, 12, 10, 5.5)
            k.blk("Wood", mx, my, zm + 4.0, 12, 10, 4.5)
            for i in range(5):
                k.blk("Wood", mx - 6 + i * 3, my + 5.05, zm + 4.0, 0.35, 0.3, 4.5)
            windows(k, "GlassDark", mx, my, 0, 12, 10, zm + 0.5, 2, 4, 3, 1.0, 1.3, (1,))
            k.roof("RoofRed", (mx, my, zm + 8.5), 12, 10, 4.5)
            k.blk("Stone", mx + 5, my + 2, zm + 8.5, 1.4, 1.4, 6)   # 煙突
            wheel(k, "Wood", "Wood", wx, wy, zw + 4.0, 0, 4.6, 2.2, 14)
            for s in (-1, 1):
                k.blk("Stone", wx + s * 5.4, wy, zw - 1.5, 0.9, 3.0, 5.0)
            for i in range(6):          # 樋（上流から水車の上へ）
                k.blk("Wood", wx - 7 - i * 2.4, wy, zw + 8.6 - 0.15 * i, 2.5, 1.2, 0.3)
            k.blk("Wood", wx - 7 - i * 2.4, wy, zw - 1.5, 0.3, 0.3, 10.1 - 0.15 * i)
        for i in range(8):          # 川べりの木の桟橋
            k.blk("Wood", 12 + i * 1.2, -104, H(14, -104, 3) - 0.3, 1.0, 5, 0.25)
        k.blk("Wood", 16.5, -101.5, H(16, -100, 3) - 1.5, 0.3, 0.3, 2)
        # 粉の倉: 石と木の小さな倉
        k.blk("Stone", 22, -30, H(22, -30, 6), 10, 7, 4.5)
        k.roof("RoofRed", (22, -30, H(22, -30, 6) + 4.5), 10, 7, 3.0)
        for s in (-1, 1):
            k.blk("Stone", gx + s * 1.5, -118, H(gx, -110, 4) - 2, 2.2, 2.2, 7)
        k.blk("Wood", gx, -118, H(gx, -110, 4) + 4.6, 5, 2.2, 0.6)
    elif era == "Present":
        # 残された水車小屋（白壁と鉄の屋根の資料館）と、川の水門
        k.blk("PConcrete", mx, my, zm - 1.5, 12, 10, 10)
        windows(k, "PGlass", mx, my, 0, 12, 10, zm + 0.5, 2, 4, 3, 1.4, 1.5, (1,))
        k.roof("SteelGray", (mx, my, zm + 8.5), 12, 10, 3.5)
        wheel(k, "SteelGray", "Wood", wx, wy, zw + 4.0, 0, 4.4, 2.0, 14)
        for s in (-1, 1):
            k.blk("PConcrete", wx + s * 5.4, wy, zw - 1.5, 0.9, 3.0, 5.0)
        for i in range(10):         # 柵
            k.blk("SteelGray", mx - 9 + i * 2, my - 13, zw - 1.5, 0.1, 0.1, 1.6)
        k.blk("SteelGray", mx, my - 13, zw, 18.2, 0.08, 0.08)
        k.blk("White", mx + 8, my + 7, zm, 1.6, 0.15, 1.2)   # 案内の板
        zg = H(gx, -110, 4) - 2.5
        for s in (-1, 0, 1):
            k.blk("PConcrete", gx + s * 9, -128, zg, 2.0, 3.0, 9)
        k.blk("PConcrete", gx, -128, zg + 9, 22, 3.6, 1.0)
        for s in (-1, 1):
            k.blk("SteelGray", gx + s * 4.5, -128, zg + 1.0, 7.0, 0.4, 5)
        k.blk("Steel", gx, -128, zg + 10, 22, 0.1, 1.0)
        k.blk("PConcrete", 22, -30, H(22, -30, 6), 9, 6, 3.2)   # ポンプ小屋
        k.blk("White", 22, -30, H(22, -30, 6) + 3.2, 9.6, 6.6, 0.3)
    elif era == "Future":
        # 発電の館: ガラスの箱、羽根は光の輪
        k.blk("FConcrete", mx, my, zm - 1.5, 14, 11, 1.5)
        k.blk("Glass", mx, my, zm, 12, 10, 9)
        k.blk("Metal", mx, my, zm + 9, 13, 11, 0.5)
        k.blk("NeonCyan", mx, my - 5.06, zm + 9.0, 12, 0.08, 0.12)
        windows(k, "WindowCool", mx, my, 0, 12, 10, zm + 0.5, 2, 4.2, 3, 2.6, 3.0, (1,))
        for j in range(32):
            a = 360.0 * j / 32
            for s in (-1, 1):
                k.box("NeonCyan", (wx + 4.6 * math.cos(math.radians(a)), wy + s * 1.0, zw + 4.0 + 4.6 * math.sin(math.radians(a))),
                      (0.95, 0.15, 0.15), (0, -(a + 90), 0))
        wheel(k, "MetalDark", "Metal", wx, wy, zw + 4.0, 0, 3.6, 1.8, 10)
        zg = H(gx, -110, 4) - 2.5
        for s in (-1, 0, 1):
            k.cyl("MetalDark", (gx + s * 9, -128, zg), 1.0, 0.7, 11, 8)
            k.cyl("GlowWhite", (gx + s * 9, -128, zg + 11), 0.5, 0.5, 0.6, 8)
        k.blk("NeonCyan", gx, -128, zg + 9, 18, 0.1, 0.1)
        k.blk("NeonCyan", gx, -128, zg + 6, 18, 0.1, 0.1)
        k.cyl("Metal", (22, -30, H(22, -30, 6)), 4, 3.4, 5, 8)
        k.cyl("NeonCyan", (22, -30, H(22, -30, 6) + 5), 3.5, 3.5, 0.2, 24)
    else:
        # 崩れた水車小屋、倒れて半分欠けた水車、干上がった川に結晶
        k.blk("RStoneDark", mx, my, zm - 1.5, 12, 0.8, 5.5)
        k.blk("RStoneDark", mx - 5.6, my, zm - 1.5, 0.8, 10, 3.5)
        k.blk("RStoneDark", mx + 5.6, my + 2, zm - 1.5, 0.8, 6, 6.5)
        k.blk("RWood", mx + 2, my + 4.6, zm + 4.0, 7, 0.4, 2.5)
        k.box("RWood", (mx - 1, my + 1, zm + 1.5), (11, 6, 0.3), (0, -18, 10))
        wheel(k, "RWood", "RWood", wx + 1, wy - 1.5, zw + 2.4, 18, 4.4, 2.0, 14, missing=6, tilt=28)
        k.box("Ivy", (mx, my + 0.45, zm + 1.5), (10, 0.15, 4))
        for i, (dx, dy, h, r) in enumerate(((-26, -105, 8, 1.6), (-22, -110, 5, 1.0), (10, -112, 10, 2.0), (14, -108, 6, 1.2), (gx, -125, 9, 1.8))):
            k.cyl("CrystalBlue", (dx, dy, H(dx, dy, 2) - 0.5), r, 0.2, h, 6, (12 * math.sin(i * 2), 10 * math.cos(i), 0))
        zg = H(gx, -110, 4) - 2.5
        k.blk("RConcrete", gx - 9, -128, zg, 2.0, 3.0, 9)
        k.blk("RConcrete", gx, -128, zg, 2.0, 3.0, 5)
        k.box("RustDark", (gx - 4, -128, zg + 2), (7, 0.4, 4.5), (0, 20, 0))
        k.blk("RConcrete", 22, -30, H(22, -30, 6), 9, 0.5, 2.0)
    return k


# ------------------------------------------------------------------ E 北 = 書庫と高校（中心 235, 0。道は x 方向）
def dist_E(era, H):
    k = Kit()
    lx, ly = 0.0, -27.0     # 書庫（道の西）
    sx, sy = 2.0, 30.0      # 高校（道の東）
    zl = H(lx, ly, 14)
    zs = H(sx, sy, 22)
    if era == "Past":
        # 石の書庫: 控え壁と細長い窓、急な屋根
        if ("E", "Past") not in TRIPO_LANDMARKS:   # Tripo の建物に置き換える（tools/unreal/import_tripo_r14.py）
            k.blk("Stone", lx, ly, zl, 26, 15, 11)
            for i in range(6):
                for s in (-1, 1):
                    k.box("Stone", (lx - 11 + i * 4.4, ly + s * 8.1, zl + 4), (1.2, 1.6, 8), (s * 8, 0, 0))
            windows(k, "GlassDark", lx, ly, 0, 26, 15, zl + 2.0, 1, 7, 5, 1.0, 4.5)
            k.roof("RoofRed", (lx, ly, zl + 11), 26, 15, 7.5)
            k.blk("Stone", lx + 13.5, ly, zl, 3, 15, 15)   # 正面の切妻の壁
            k.blk("Wood", lx + 15.05, ly, zl, 0.2, 3, 4.5)  # 扉
        # 学び舎: 漆喰と木の長い校舎、小さな鐘の屋根
        k.blk("Stone", sx, sy, zs, 44, 12, 0.8)
        k.blk("Plaster", sx, sy, zs + 0.8, 42, 11, 7)
        for i in range(12):
            k.blk("Wood", sx - 21 + i * 3.8, sy - 5.55, zs + 0.8, 0.35, 0.3, 7)
        k.blk("Wood", sx, sy - 5.55, zs + 4.1, 42.2, 0.3, 0.35)
        windows(k, "GlassDark", sx, sy, 0, 42, 11, zs + 1.0, 2, 3.4, 10, 1.4, 1.5, (-1, 1))
        k.roof("RoofRed", (sx, sy, zs + 7.8), 42, 11, 4.5)
        for cx, cy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            k.blk("Wood", sx + cx, sy + cy, zs + 11.0, 0.3, 0.3, 2.6)
        k.roof("RoofRed", (sx, sy, zs + 13.6), 2.4, 2.4, 1.4)
        k.cyl("Brass", (sx, sy, zs + 11.6), 0.25, 0.6, 0.8, 12)
        for i in range(12):          # 木の塀
            k.blk("Wood", sx - 22 + i * 4, sy + 9, zs, 0.25, 0.25, 1.4)
        k.blk("Wood", sx, sy + 9, zs + 1.1, 44, 0.12, 0.2)
    elif era == "Present":
        # 市立図書館（コンクリートとガラスの壁）
        k.blk("PConcrete", lx, ly, zl, 28, 17, 9)
        k.blk("PGlass", lx + 14.05, ly, zl + 0.2, 0.2, 14, 7.8)
        k.blk("White", lx, ly, zl + 9, 29, 18, 0.5)
        windows(k, "PGlass", lx, ly, 0, 28, 17, zl + 1.0, 2, 4.0, 6, 3.0, 1.4, (1, -1))
        # 高校: 3 階建ての校舎、真ん中に時計、階段の塔、体育館の屋根
        if ("E", "Present") not in TRIPO_LANDMARKS:   # Tripo の建物に置き換える（tools/unreal/import_tripo_r14.py）
            k.blk("PConcrete", sx, sy, zs, 56, 12, 12)
            k.blk("White", sx, sy, zs + 12, 57, 13, 0.4)
            windows(k, "PGlass", sx, sy, 0, 56, 12, zs + 0.6, 3, 4.0, 14, 2.8, 1.6, (-1, 1))
            for f in range(3):
                k.blk("White", sx, sy - 6.1, zs + 1.4 + f * 4.0, 56, 0.3, 0.12)
            k.blk("PConcrete", sx + 6, sy - 6.6, zs, 6, 2, 15)
            k.cyl("White", (sx + 6, sy - 7.6, zs + 12.2), 1.6, 1.6, 0.25, 24, (90, 0, 0))
            k.blk("Steel", sx + 6, sy - 7.9, zs + 13.1, 0.12, 0.1, 1.2)
            k.blk("Steel", sx + 6.4, sy - 7.9, zs + 13.7, 0.9, 0.1, 0.12)
        k.blk("PConcrete", sx - 18, sy + 18, zs, 24, 16, 8)
        k.cyl("SteelGray", (sx - 18, sy + 18, zs + 8), 12, 12, 2.0, 24, (0, 90, 0))
        for i in range(15):          # 金網の柵の柱
            k.blk("SteelGray", sx - 28 + i * 4, sy - 13, zs, 0.12, 0.12, 2.2)
        k.blk("SteelGray", sx, sy - 13, zs + 2.1, 56, 0.06, 0.06)
    elif era == "Future":
        # 光の書庫（ガラスの立方体と浮かぶ輪）、段々の学舎
        k.blk("MetalDark", lx, ly, zl, 22, 22, 1.0)
        k.blk("Glass", lx, ly, zl + 1, 20, 20, 20)
        for cz in (1.0, 21.0):
            for s in (-1, 1):
                k.blk("NeonCyan", lx, ly + s * 10, zl + cz, 20, 0.15, 0.15)
                k.blk("NeonCyan", lx + s * 10, ly, zl + cz, 0.15, 20, 0.15)
        for j in range(24):
            a = 360.0 * j / 24
            px, py = L(lx, ly, a, 15, 0)
            k.box("NeonCyan", (px, py, zl + 12), (4.0, 0.2, 0.2), (0, 0, a + 90))
        k.blk("GlowWhite", lx, ly, zl + 1, 2, 2, 20)
        for i, (w, d, h) in enumerate(((50, 14, 5), (40, 11, 4.5), (28, 8, 4))):
            z = zs + sum((5, 4.5, 4)[:i])
            k.blk("Glass", sx + i * 2, sy + i * 1.5, z, w, d, h)
            k.blk("Metal", sx + i * 2, sy + i * 1.5, z + h - 0.3, w + 0.6, d + 0.6, 0.3)
            k.blk("NeonCyan", sx + i * 2, sy + i * 1.5 - d / 2 - 0.35, z + h - 0.2, w, 0.1, 0.12)
            windows(k, "WindowCool", sx + i * 2, sy + i * 1.5, 0, w, d, z + 0.3, 1, h - 0.6, int(w / 5), 3.6, h - 1.4, (-1,))
    else:
        # 屋根の落ちた書庫（本棚の列が見える）、角の崩れた校舎、蔦と結晶
        k.blk("RStoneDark", lx, ly - 7.2, zl, 26, 0.8, 8)
        k.blk("RStoneDark", lx - 12.6, ly, zl, 0.8, 15, 6)
        k.blk("RStoneDark", lx + 12.6, ly + 3, zl, 0.8, 9, 11)
        k.blk("RStoneDark", lx + 2, ly + 7.2, zl, 14, 0.8, 4)
        for i in range(5):
            k.blk("RWood", lx - 9 + i * 4, ly, zl, 0.6, 9, 3.2 - (i % 2) * 1.2)
        k.box("RWood", (lx + 4, ly + 2, zl + 2.5), (12, 0.4, 0.4), (0, 0, 30))
        k.box("Ivy", (lx, ly - 7.65, zl + 3.5), (20, 0.15, 6))
        k.blk("RConcrete", sx + 4, sy, zs, 48, 12, 7.5)
        k.blk("RConcrete", sx + 10, sy, zs + 7.5, 34, 12, 4)
        k.blk("RConcrete", sx - 22, sy - 4, zs, 8, 4, 3)
        k.box("RConcrete", (sx - 22, sy + 3, zs + 2), (10, 9, 0.5), (14, -10, 0))
        windows(k, "RStoneDark", sx + 4, sy, 0, 48, 12, zs + 0.6, 2, 4.0, 11, 2.6, 1.6, (-1,))
        k.box("Ivy", (sx + 8, sy - 6.1, zs + 5), (26, 0.15, 9))
        for i, (dx, dy, h, r) in enumerate(((-6, -22, 10, 2.0), (-3, -24, 6, 1.2), (-18, 34, 12, 2.2), (-14, 30, 7, 1.4), (20, -10, 6, 1.2))):
            k.cyl("CrystalBlue", (dx, dy, H(dx, dy, 2)), r, 0.2, h, 6, (10 * math.sin(i), 12 * math.cos(i * 3), 0))
    return k


# ------------------------------------------------------------------ F 東 = 石の環と公園（中心 0, 228。道は y 方向）
def dist_F(era, H):
    k = Kit()
    rx, ry = 34.0, 0.0       # 石の環（道の北）
    px, py = -36.0, 6.0      # 公園の池と東屋（道の南。木とベンチは UE で置く）
    zr = H(rx, ry, 14)
    n = 11
    for i in range(n):
        a = 360.0 * i / n
        sx_, sy_ = L(rx, ry, a, 12, 0)
        hgt = 3.6 + 1.2 * h01(i)
        if era == "Present" and i in (3, 8):
            k.blk("Stone", sx_, sy_, zr, 1.4, 1.0, 0.6, a)      # 抜けた石の跡
            continue
        if era == "Ruins":
            if i % 3 == 1:
                k.box("RStoneDark", (sx_, sy_, zr + 0.5), (1.6, 1.0, hgt * 0.5), (35 * (h01(i, 2) - 0.5), 40 * (h01(i, 3) - 0.5), a))
                k.cyl("CrystalBlue", (sx_, sy_, zr), 0.7, 0.1, 2.5 + 2 * h01(i, 5), 6, (15, 0, a))
            else:
                k.box("RStoneDark", (sx_, sy_, zr + hgt / 2 - 0.3), (1.6, 1.0, hgt), (12 * (h01(i, 2) - 0.5), 14 * (h01(i, 3) - 0.5), a + 90))
            continue
        k.box("Stone" if era != "Future" else "FConcrete", (sx_, sy_, zr + hgt / 2), (1.6, 1.0, hgt), (0, 0, a + 90))
        if era == "Future":
            k.box("NeonCyan", (sx_, sy_, zr + hgt * 0.7), (1.75, 1.15, 0.12), (0, 0, a + 90))
        if era == "Past" and i % 2 == 0 and i + 1 < n:     # まぐさ石
            b = 360.0 * (i + 0.5) / n
            mx_, my_ = L(rx, ry, b, 12, 0)
            k.box("Stone", (mx_, my_, zr + 4.4), (7.4, 1.0, 0.7), (0, 0, b + 90))
    if era == "Ruins":
        k.cyl("CrystalBlue", (rx, ry, zr), 1.6, 0.2, 9, 6)
        k.cyl("CrystalBlue", (rx + 1.5, ry - 1, zr), 0.9, 0.1, 5, 6, (14, -10, 0))
    elif era == "Future":
        k.cyl("Glass", (rx, ry, zr), 1.4, 1.4, 26, 16)
        k.cyl("GlowWhite", (rx, ry, zr), 0.4, 0.4, 26, 8)
        k.cyl("MetalDark", (rx, ry, zr), 3.0, 2.6, 0.6, 16)
    else:
        k.blk("Stone", rx, ry, zr, 3.4, 2.0, 0.8, 20)      # 真ん中の平たい石
    if era == "Present":                                      # 低い鉄の柵と案内の板
        for i in range(20):
            a = 360.0 * i / 20
            qx, qy = L(rx, ry, a, 16, 0)
            k.blk("SteelGray", qx, qy, zr, 0.1, 0.1, 1.0)
            q2 = L(rx, ry, a + 9, 16, 0)
            k.box("SteelGray", (q2[0], q2[1], zr + 0.9), (5.1, 0.06, 0.06), (0, 0, a + 99))
        k.blk("SteelGray", rx - 17, ry + 4, zr, 0.12, 0.12, 1.2)
        k.box("White", (rx - 17, ry + 4, zr + 1.5), (0.1, 1.6, 1.0), (0, -15, 0))
    # 公園: 池（廃墟は干上がった窪み）と東屋
    zp = H(px, py, 12)
    water = {"Past": "WaterPast", "Present": "WaterPresent", "Future": "WaterFuture"}.get(era)
    k.cyl("Stone" if era == "Past" else "PConcrete" if era == "Present" else "Metal" if era == "Future" else "RStoneDark",
          (px, py, zp - 0.2), 10, 10, 0.6, 32)
    k.cyl(water or "Dirt", (px, py, zp + 0.25 if water else zp + 0.2), 9.3, 9.3, 0.2, 32)
    gx, gy = px + 2, py + 18
    zg = H(gx, gy, 5)
    roof_slot = {"Past": "RoofRed", "Present": "SteelGray", "Future": "Glass", "Ruins": "RWood"}[era]
    post = {"Past": "Wood", "Present": "SteelGray", "Future": "MetalDark", "Ruins": "RWood"}[era]
    floor = {"Past": "Stone", "Present": "PConcrete", "Future": "Metal", "Ruins": "Moss"}[era]
    k.blk(floor, gx, gy, zg, 7, 7, 0.4)
    for i, (cx, cy) in enumerate(((-3, -3), (3, -3), (-3, 3), (3, 3))):
        if era == "Ruins" and i == 3:
            k.box(post, (gx + 4, gy + 4.5, zg + 0.3), (0.3, 3.0, 0.3), (0, 0, 40))
            continue
        k.blk(post, gx + cx, gy + cy, zg + 0.4, 0.3, 0.3, 3.0)
    if era == "Ruins":
        k.box(roof_slot, (gx - 0.5, gy - 0.5, zg + 2.6), (7.5, 7.5, 0.3), (12, -10, 0))
    else:
        k.cyl(roof_slot, (gx, gy, zg + 3.4), 5.3, 0.2, 2.2, 4, (0, 0, 45))
    if era == "Future":
        k.blk("NeonCyan", gx, gy, zg + 3.3, 7.2, 0.1, 0.1)
        k.blk("NeonCyan", gx, gy, zg + 3.3, 0.1, 7.2, 0.1)
    return k


def station_life(k, sx0, sy0, z):
    """駅前（現代、駅舎の正面 = -y 側）の人の気配: ベンチと置いた鞄、自販機 2 台、自転車置き場と自転車、バス停、
    植え込みと花、掲示板のポスター、ごみ箱と傘立て、スーツケース、新聞の台（r16。先生の感想「駅は撮れたが寂しい」）"""
    fy = sy0 - 7.0                       # 駅舎の正面の少し前
    k.blk("PTile", sx0, fy - 7.0, z, 34, 14, 0.06)                 # 駅前の敷石
    for bx in (-8.0, 8.0):                                          # ベンチ（背もたれ付き）
        k.blk("Wood", sx0 + bx, fy - 4.0, z + 0.42, 2.0, 0.5, 0.08)
        k.blk("Wood", sx0 + bx, fy - 3.78, z + 0.5, 2.0, 0.06, 0.45)
        for lx in (-0.8, 0.8):
            k.blk("SteelGray", sx0 + bx + lx, fy - 4.0, z, 0.08, 0.45, 0.42)
    k.blk("ClothBlue", sx0 - 8.6, fy - 4.0, z + 0.5, 0.45, 0.25, 0.32)      # ベンチに置いた鞄
    k.blk("ClothCream", sx0 + 7.4, fy - 4.05, z + 0.5, 0.35, 0.2, 0.22)     # 紙袋
    for i, col in enumerate(("ClothRed", "White")):                 # 自販機 2 台（駅舎の壁ぎわ）
        vx = sx0 + 6.0 + i * 1.1
        k.blk(col, vx, fy + 0.2, z, 1.0, 0.8, 1.85)
        k.blk("PGlass", vx, fy - 0.21, z + 0.95, 0.85, 0.02, 0.75)
        k.blk("SteelGray", vx + 0.3, fy - 0.22, z + 0.35, 0.2, 0.02, 0.3)
    k.cyl("SteelGray", (sx0 + 7.8, fy - 0.5, z), 0.28, 0.28, 0.8, 10)     # ごみ箱
    k.cyl("SteelGray", (sx0 - 3.2, fy - 0.4, z), 0.22, 0.22, 0.6, 8)     # 傘立て
    for j in range(3):
        k.cyl(("ClothBlue", "ClothRed", "ClothCream")[j], (sx0 - 3.25 + j * 0.06, fy - 0.4, z + 0.5), 0.02, 0.02, 0.4, 5)
    for i in range(7):                                              # 自転車置き場
        bx = sx0 - 16.0 + i * 0.75
        k.blk("SteelGray", bx, fy - 2.0, z, 0.05, 1.2, 0.35)
        if i % 3 != 2:                                              # 自転車（輪 2 つと車体）
            for wy in (-0.5, 0.5):
                k.cyl("Asphalt", (bx + 0.12, fy - 2.0 + wy, z + 0.33), 0.33, 0.33, 0.05, 12, (0, 90, 0))
            k.box(("ClothBlue", "White", "ClothRed")[i % 3], (bx + 0.12, fy - 2.0, z + 0.55), (0.04, 0.9, 0.05), (20, 0, 0))
            k.blk("Asphalt", bx + 0.12, fy - 2.35, z + 0.75, 0.15, 0.25, 0.05)   # サドル
    k.blk("SteelGray", sx0 + 15.0, fy - 12.0, z, 0.1, 0.1, 2.6)     # バス停
    k.cyl("SignWhite", (sx0 + 15.0, fy - 12.0, z + 2.3), 0.35, 0.35, 0.06, 16, (90, 0, 0))
    k.blk("SignWhite", sx0 + 15.0, fy - 11.95, z + 1.3, 0.5, 0.04, 0.7)    # 時刻表
    k.blk("Wood", sx0 + 13.2, fy - 12.0, z + 0.42, 1.8, 0.45, 0.08)
    for lx in (-0.7, 0.7):
        k.blk("SteelGray", sx0 + 13.2 + lx, fy - 12.0, z, 0.08, 0.4, 0.42)
    for px in (-12.0, 12.0):                                        # 植え込みと花
        k.blk("PConcrete", sx0 + px, fy - 7.5, z, 3.0, 1.2, 0.5)
        k.blk("Dirt", sx0 + px, fy - 7.5, z + 0.45, 2.8, 1.0, 0.08)
        for j in range(5):
            k.cyl("ClothGreen", (sx0 + px - 1.1 + j * 0.55, fy - 7.5, z + 0.5), 0.25, 0.08, 0.45, 6)
            k.cyl(("ClothRed", "ClothCream")[j % 2], (sx0 + px - 1.1 + j * 0.55, fy - 7.5, z + 0.9), 0.12, 0.12, 0.1, 6)
    k.blk("SteelGray", sx0 - 6.0, fy + 0.1, z + 0.9, 2.4, 0.06, 1.2)      # 掲示板とポスター
    for j, col in enumerate(("ClothRed", "SignWhite", "ClothBlue")):
        k.blk(col, sx0 - 6.8 + j * 0.8, fy + 0.06, z + 1.05, 0.6, 0.02, 0.85)
    k.blk("ClothRed", sx0 - 1.5, fy - 2.6, z, 0.45, 0.3, 0.65)     # スーツケース（取っ手が伸びたまま）
    k.blk("SteelGray", sx0 - 1.5, fy - 2.55, z + 0.65, 0.3, 0.03, 0.45)
    k.blk("SteelGray", sx0 + 2.6, fy - 0.6, z, 0.8, 0.5, 1.0)      # 新聞の台
    k.blk("SignWhite", sx0 + 2.6, fy - 0.86, z + 0.7, 0.7, 0.02, 0.25)


BUILDERS = {"C": dist_C, "D": dist_D, "E": dist_E, "F": dist_F}


# ------------------------------------------------------------------ 現代の時計台の 2 階の部屋（2026-12-02）
#   見た目の塔は Tripo（SM_TP_Present_ClockTower、当たり判定なし）。その胴（高さ 4〜15m で x -4.36〜4.06m、y -4.10〜4.19m）の
#   内側に収まる部屋を作り、当たり判定と「大木から 2 階の窓へ入り、奥の止まった時計（5時59分）を見る」流れに使う
#   窓は西（UE -Y）の壁、x -1.6〜1.6m、高さ 5.2〜8.2m（大木の橋の枝の上面 5.2m に合わせる）
def present_tower_room():
    k = Kit()
    hw, t, H = 3.95, 0.3, 14.0
    k.blk("Brick", hw - t / 2, 0, 0, t, 2 * hw, H)
    k.blk("Brick", -hw + t / 2, 0, 0, t, 2 * hw, H)
    k.blk("Brick", 0, hw - t / 2, 0, 2 * hw, t, H)
    wy = -hw + t / 2
    k.blk("Brick", 0, wy, 0, 2 * hw, t, 5.2)
    k.blk("Brick", 0, wy, 8.2, 2 * hw, t, H - 8.2)
    for s in (-1, 1):
        k.blk("Brick", s * (1.6 + (hw - 1.6) / 2), wy, 5.2, hw - 1.6, t, 3.0)
    k.blk("Wood", 0, wy - 0.25, 5.0, 3.6, 0.6, 0.2)          # 窓台
    k.blk("Wood", 0, -5.15, 5.0, 1.4, 2.5, 0.2)              # 大木の橋の枝の先（y -6m 前後）から窓台へ渡した板（塔の外へ少し出る）
    k.blk("Wood", 0, 0, 4.8, 2 * hw - 0.1, 2 * hw - 0.1, 0.3)  # 2 階の床
    k.blk("Wood", 0, 0, H, 2 * hw, 2 * hw, 0.3)                # 天井
    # 奥の壁（+Y）の止まった時計（5時59分）
    cy = hw - t - 0.06
    k.cyl("Brass", (0, cy + 0.02, 7.0), 1.15, 1.15, 0.08, 32, (90, 0, 0))
    k.cyl("ClockFace", (0, cy - 0.04, 7.0), 1.05, 1.05, 0.06, 32, (90, 0, 0))
    for hand, ang, ln, wdt in (("hour", 6 * 30 - 0.5, 0.55, 0.08), ("minute", 59 * 6, 0.85, 0.05)):
        a = math.radians(ang)
        k.box("ClockHand", (math.sin(a) * ln / 2, cy - 0.1, 7.0 + math.cos(a) * ln / 2), (wdt, 0.03, ln), (0, math.degrees(a), 0))
    # 作業台と歯車（時計の部屋らしく）
    k.blk("Wood", 2.3, 2.6, 5.1, 2.2, 1.0, 0.9)
    k.cyl("Brass", (-2.2, cy - 0.05, 6.3), 0.8, 0.8, 0.12, 12, (90, 0, 0))
    k.cyl("Brass", (-1.1, cy - 0.05, 7.6), 0.5, 0.5, 0.12, 10, (90, 0, 0))
    return k
