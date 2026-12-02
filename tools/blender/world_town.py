# 塔の広場（A）と時計塔の通り（B）の町並みを、時代ごとに一軒ずつ違う建物で作る（2026-12-02）
#   目標の見た目: Art/Reference/map/（map_overview・era_*_A_plaza・era_*_B_street・era_*_overview）
#   - A: 塔を中心に、半径 30〜72m の丸い広場（石畳・敷石・光の線・崩れた敷石）と、半径 72m から外へ建物の環（広場に正面を向ける）
#        環は 4 方向に入口を空ける（南は通り B のため広く）
#   - B: 通りの両側（x -36〜-172m、正面は |y| = 11.5m）に、隙間なく違う建物を並べる。Tripo の家は種類ごとに一軒だけ残し（UE 側で）、ほかを埋める
#   - 建物は乱数の種で、幅・奥行き・階数・屋根の向き・窓・店先・飾りを毎回変える（同じ家を繰り返さない）
#   過去 = 木組みの漆喰と石、張り出した上の階、赤や黒の屋根、煙突、吊り看板、屋台／現代 = 2〜4 階の地方の街の店と家、日除け、室外機、ベランダ、雨どい
#   未来 = ガラスと金属の段々の建物、光の線／廃墟 = 上の欠けた殻、窓の穴、蔦、壁から生える結晶、足もとの瓦礫
#   tools/blender/build_world.py から呼ぶ。メッシュ SM_Town_A_<時代> / SM_Town_B_<時代>（原点は塔の真下）
import math
import random

from world_districts import Kit, L

RING_R = 72.0
STREET_X = (-172.0, -36.0)
FRONT_Y = 10.0   # 道を細く（2026-12-02 r13。前は 11.5）
GAPS = ((0.0, 6.0), (90.0, 6.0), (270.0, 6.0), (180.0, 22.0))   # 環の入口（角度, 半分の幅）
# 未来・廃墟の通りに置く Tripo の建物（tools/unreal/import_tripo_r12.py が置く）: (メッシュ, 側, x の中心 m, 幅 m, 奥行き m)。生成の建物はここを空ける
FEATURES = {"Future": [("SM_TP_Future_Bldg_A", 1, -58.0, 12.0, 11.8), ("SM_TP_Future_Bldg_B", -1, -96.0, 13.9, 13.8)],
            "Ruins": [("SM_TP_Ruins_Bldg_A", 1, -82.0, 12.0, 11.4), ("SM_TP_Ruins_Bldg_B", -1, -124.0, 10.0, 10.5)]}

# マテリアルのスロット名（UE 側は tools/unreal/import_world.py の LAND_MATS）
PAST_WALL = ["Plaster", "PlasterOchre", "PlasterRose"]
PAST_ROOF = ["RoofRed", "RoofRed", "RoofSlate"]
CLOTH = ["ClothRed", "ClothCream", "ClothGreen", "ClothBlue"]
PRES_WALL = ["WallBeige", "WallGrey", "WallBrown", "WallPink", "PConcrete"]
AWN = ["AwnGreen", "AwnGreen", "AwnRed", "AwnBlue", "AwnCream"]


class Frame:
    """建物ひとつのローカルの座標: x = 正面の幅の向き、y = 奥（正面は y = 0、外が -y）、z = 上"""

    def __init__(self, k, ox, oy, yaw):
        self.k, self.ox, self.oy, self.yaw = k, ox, oy, yaw

    def p(self, lx, ly):
        return L(self.ox, self.oy, self.yaw, lx, ly)

    def box(self, slot, lx, ly, z, sx, sy, sz, rx=0.0, ry=0.0, rz=0.0):
        """(lx, ly, z) は中心"""
        x, y = self.p(lx, ly)
        self.k.box(slot, (x, y, z), (sx, sy, sz), (rx, ry, self.yaw + rz))

    def blk(self, slot, lx, ly, z0, sx, sy, sz, rz=0.0):
        self.box(slot, lx, ly, z0 + sz / 2, sx, sy, sz, rz=rz)

    def roof(self, slot, lx, ly, z, sx, sy, h, along_front=True, over=0.5):
        x, y = self.p(lx, ly)
        if along_front:
            self.k.roof(slot, (x, y, z), sx, sy, h, self.yaw, over)
        else:
            self.k.roof(slot, (x, y, z), sy, sx, h, self.yaw + 90, over)

    def cyl(self, slot, lx, ly, z, r1, r2, h, segs=12, rx=0.0, ry=0.0):
        x, y = self.p(lx, ly)
        self.k.cyl(slot, (x, y, z), r1, r2, h, segs, (rx, ry, self.yaw))


def win_row(f, slot, frame_slot, w, z, n, ww, wh, ly=-0.06, shut=None):
    for i in range(n):
        lx = -w / 2 + w * (i + 0.5) / n
        f.box(slot, lx, ly + 0.04, z, ww, 0.12, wh)
        if frame_slot:
            f.box(frame_slot, lx, ly - 0.02, z - wh / 2 - 0.06, ww + 0.3, 0.2, 0.12)   # 窓台
            f.box(frame_slot, lx, ly - 0.02, z + wh / 2 + 0.06, ww + 0.2, 0.14, 0.12)
        if shut:
            for s in (-1, 1):
                f.box(shut, lx + s * (ww / 2 + 0.3), ly - 0.03, z, 0.5, 0.08, wh)


# ------------------------------------------------------------------ 過去: 木組みの家
def house_past(f, w, d, r, shop=False):
    floors = r.choice((2, 2, 3))
    wall = r.choice(PAST_WALL)
    roof = r.choice(PAST_ROOF)
    g_h, u_h = 3.2, 2.9
    jet = r.choice((0.0, 0.45, 0.6))
    stone_ground = r.random() < 0.6
    f.blk("Stone", 0, d / 2, 0, w, d, 0.5)
    f.blk("Stone" if stone_ground else wall, 0, d / 2, 0.5, w, d, g_h)
    # 1 階: 扉と窓、店なら広い間口と日除け
    door_x = r.uniform(-w / 2 + 1.2, w / 2 - 1.2)
    f.blk("WoodDark", door_x, -0.05, 0.5, 1.1, 0.14, 2.2)
    f.box("Wood", door_x, -0.1, 2.8, 1.5, 0.2, 0.2)
    if shop:
        sx = -door_x * 0.4
        f.blk("GlassDark", sx, -0.04, 1.0, min(3.2, w - 3), 0.1, 1.6)
        f.blk("Wood", sx, -0.4, 0.5, min(3.4, w - 2.8), 0.7, 0.9)   # 店先の台
        cl = r.choice(CLOTH)
        f.box(cl, sx, -1.0, 3.25, min(3.8, w - 2), 1.9, 0.08, rx=-18)
        for s in (-1, 1):
            f.blk("Wood", sx + s * min(1.8, w / 2 - 1.1), -1.85, 0.5, 0.12, 0.12, 2.45)
    else:
        win_row(f, "GlassDark", "Wood", w, 2.1, max(1, int(w / 3.2)), 0.9, 1.1, shut="WoodDark" if r.random() < 0.5 else None)
    # 上の階: 張り出し、木組み（柱・梁・筋かい）、窓
    z = 0.5 + g_h
    for fl in range(floors - 1):
        jj = jet * (fl + 1)
        f.blk(wall, 0, d / 2 - jj / 2, z, w, d + jj, u_h)
        fy = -jj - 0.07
        n_post = max(3, int(w / 1.7) + 1)
        for i in range(n_post):
            f.box("Wood", -w / 2 + w * i / (n_post - 1), fy, z + u_h / 2, 0.24, 0.14, u_h)
        for zz in (z + 0.12, z + u_h - 0.12, z + 1.0):
            f.box("Wood", 0, fy, zz, w + 0.1, 0.15, 0.2)
        for i in range(n_post - 1):
            if (i + fl) % 2 == 0 and r.random() < 0.7:
                a = math.degrees(math.atan2(0.85, w / (n_post - 1)))
                f.box("Wood", -w / 2 + w * (i + 0.5) / (n_post - 1), fy, z + 0.55, math.hypot(0.85, w / (n_post - 1)), 0.12, 0.16, ry=a if i % 2 else -a)
        win_row(f, "GlassDark", "Wood", w, z + 1.75, max(1, int(w / 2.6)), 0.85, 1.05, ly=-jj - 0.06,
                shut="WoodDark" if r.random() < 0.4 else None)
        if jj:
            for i in range(int(w / 1.5) + 1):   # 張り出しを支える腕木
                f.box("WoodDark", -w / 2 + 0.3 + i * 1.5, -jj / 2, z - 0.2, 0.2, jj + 0.2, 0.25)
        z += u_h
    jj = jet * (floors - 1)
    gable = r.random() < 0.55
    span = w if gable else d + jj
    f.roof(roof, 0, d / 2 - jj / 2, z, w, d + jj, span * r.uniform(0.5, 0.7), along_front=not gable, over=0.55)
    if gable:   # 妻壁の三角の木組み
        f.box("Wood", 0, -jj - 0.08, z + 0.6, 0.2, 0.14, 1.2)
    if r.random() < 0.75:
        f.blk("Stone", r.uniform(-w / 2 + 1, w / 2 - 1), d * r.uniform(0.4, 0.7), z, 0.9, 0.9, span * 0.6 + 1.6)
    if not gable and r.random() < 0.5:   # 屋根窓
        dx = r.uniform(-w / 4, w / 4)
        f.blk(wall, dx, d * 0.3, z, 1.6, 1.4, 1.3)
        f.box("GlassDark", dx, d * 0.3 - 0.72, z + 0.65, 0.8, 0.1, 0.8)
        f.roof(roof, dx, d * 0.3, z + 1.3, 1.6, 1.4, 0.8, along_front=False, over=0.2)
    if r.random() < 0.45:   # 吊り看板
        sx = w / 2 - 0.5
        f.box("SteelGray", sx, -0.6, z - 0.8 if floors > 1 else 3.3, 0.06, 1.2, 0.06)
        f.box("Wood", sx, -1.0, z - 1.3 if floors > 1 else 2.8, 0.08, 0.7, 0.55)
    if r.random() < 0.3:    # 壁の蔦
        ivy_strands(f, r.choice((-1, 1)) * (w / 2 - 0.8), 4.0, r, 1.2)


def stall_past(k, x, y, yaw, r):
    f = Frame(k, x, y, yaw)
    w, d = r.uniform(2.6, 3.6), r.uniform(1.8, 2.4)
    for sx in (-1, 1):
        for sy in (0, 1):
            f.blk("Wood", sx * w / 2, sy * d, 0, 0.14, 0.14, 2.3 + 0.3 * sy)
    f.blk("Wood", 0, 0.25, 0, w, 0.8, 0.9)
    f.box(r.choice(CLOTH), 0, d / 2, 2.55, w + 0.5, d + 0.7, 0.06, rx=-8)


# ------------------------------------------------------------------ 現代: 地方の街の店と家
def bldg_present(f, w, d, r):
    if r.random() < 0.25:   # 2 階建ての瓦屋根の家
        wall = r.choice(PRES_WALL)
        f.blk(wall, 0, d / 2, 0, w, d, 5.8)
        win_row(f, "PGlass", "White", w, 1.6, max(1, int(w / 3)), 1.5, 1.2)
        win_row(f, "PGlass", "White", w, 4.4, max(1, int(w / 2.6)), 1.3, 1.1)
        f.blk("WoodDark", -w / 2 + 1.3, -0.05, 0, 1.0, 0.12, 2.1)
        f.box("RoofTile", 0, -0.45, 3.0, w + 0.4, 1.0, 0.1, rx=-15)   # 1 階の庇
        f.roof("RoofTile", 0, d / 2, 5.8, w, d, d * 0.35, along_front=True, over=0.6)
        if r.random() < 0.6:
            f.blk("White", w / 2 - 0.8, -0.25, 3.3, 0.8, 0.35, 0.6)   # 室外機
        return
    floors = r.choice((2, 3, 3, 4))
    wall = r.choice(PRES_WALL)
    fh = 3.1
    h = floors * fh
    f.blk(wall, 0, d / 2, 0, w, d, h)
    # 1 階の店: ガラスとシャッター、日除け、看板
    gl = w - 1.6
    shut = r.random() < 0.35
    f.blk("SteelGray" if shut else "PGlass", 0, -0.04, 0.05, gl, 0.1, 2.5)
    f.blk("White", 0, -0.05, 2.55, gl + 0.2, 0.14, 0.12)
    if r.random() < 0.8:
        f.box(r.choice(AWN), 0, -0.75, 3.0, gl + 0.3, 1.6, 0.06, rx=-22)
        f.box("SteelGray", 0, -1.5, 2.72, gl + 0.3, 0.05, 0.05)
    f.blk(r.choice(("SignWhite", "AwnRed", "AwnBlue", "SignWhite")), 0, -0.12, 3.3, gl * r.uniform(0.5, 0.9), 0.15, 0.7)
    # 上の階: 窓、ベランダ、室外機
    for fl in range(1, floors):
        z = fl * fh
        n = max(1, int(w / 3.2))
        bal = r.random() < 0.45
        win_row(f, "PGlass", "White", w, z + 1.55, n, 1.6, 1.4)
        if bal:
            f.blk("PConcrete", 0, -0.6, z, w - 0.6, 1.2, 0.15)
            f.blk("SteelGray", 0, -1.18, z + 0.15, w - 0.6, 0.05, 1.0)
            for i in range(int(w / 1.2)):
                f.blk("SteelGray", -w / 2 + 0.6 + i * 1.2, -1.18, z + 0.15, 0.05, 0.05, 1.0)
        for i in range(n):
            if r.random() < 0.55:
                ax = -w / 2 + w * (i + 0.5) / n + 1.15
                if abs(ax) < w / 2 - 0.4:
                    f.blk("White", ax, -0.3 - (0.9 if bal else 0), z + (0.15 if bal else 0.35), 0.8, 0.3, 0.6)
                    f.box("SteelGray", ax, -0.47 - (0.9 if bal else 0), z + (0.45 if bal else 0.65), 0.45, 0.04, 0.45)
    f.blk("SteelGray", w / 2 - 0.15, -0.1, 0, 0.12, 0.12, h)   # 雨どい
    f.blk(wall, 0, -0.05, h, w, 0.3, 0.6)                        # 手すり壁
    f.blk(wall, 0, d - 0.15, h, w, 0.3, 0.6)
    if r.random() < 0.4:
        f.cyl("SteelGray", r.uniform(-w / 4, w / 4), d * 0.6, h, 0.8, 0.8, 1.6)    # 屋上の水槽
        for s in (-1, 1):
            f.blk("SteelGray", s * 0.5, d * 0.6, h, 0.1, 0.1, 0.2)
    if r.random() < 0.35:
        f.blk("SignWhite", w / 2 - 0.3, -0.5, fh + 0.6, 0.15, 0.7, min(4.5, h - fh - 0.8))   # 縦の看板


# ------------------------------------------------------------------ 未来: ガラスと光
def bldg_future(f, w, d, r):
    tiers = r.choice((1, 2, 2, 3))
    z = 0.0
    ww, dd = w, d
    neon = r.choice(("NeonCyan", "NeonCyan", "NeonAmber"))
    for t in range(tiers):
        h = r.uniform(5, 11) if t == 0 else r.uniform(4, 8)
        sl = d / 2 + (d - dd) / 2
        f.blk("Glass", 0, sl, z, ww, dd, h)
        f.blk("MetalDark", 0, sl, z + h - 0.3, ww + 0.4, dd + 0.4, 0.4)
        f.blk(neon, 0, sl - dd / 2 - 0.22, z + h - 0.15, ww, 0.06, 0.1)
        for i in range(int(ww / 2.2) + 1):    # 縦のひれ
            f.blk("Metal", -ww / 2 + i * ww / int(ww / 2.2), sl - dd / 2 - 0.15, z, 0.18, 0.3, h - 0.3)
        win_row(f, r.choice(("WindowCool", "WindowWarm", "WindowCool")), None, ww, z + h / 2, max(1, int(ww / 4)), 1.5, h * 0.3,
                ly=sl - dd / 2 - 0.06 - d / 2 + d / 2)
        z += h
        ww *= r.uniform(0.6, 0.85)
        dd *= r.uniform(0.6, 0.85)
    f.blk("GlowWhite", 0, -0.08, 0, w * 0.5, 0.1, 2.6)   # 入口の光
    if r.random() < 0.5:
        f.cyl("MetalDark", 0, d / 2, z, 0.15, 0.05, r.uniform(3, 7), 6)


# ------------------------------------------------------------------ 廃墟: 崩れた殻と結晶と蔦
def crystal_cluster(f, lx, ly, z, r, size=1.0, out=-1):
    for i in range(r.randint(3, 6)):
        h = r.uniform(1.5, 3.8) * size
        # r17b: 壁から横に突き出る細い針に見えないよう、傾きを 10〜35 度に（前は 40〜80 度）
        f.cyl("CrystalBlue", lx + r.uniform(-0.6, 0.6), ly, z + r.uniform(-0.3, 0.3), 0.35 * size + r.uniform(0, 0.25), 0.04, h, 6,
              rx=out * r.uniform(10, 35), ry=r.uniform(-20, 20))


def ivy_strands(f, lx, ztop, r, width=2.0):
    for j in range(r.randint(7, 13)):
        ln = r.uniform(1.2, min(5.5, ztop))
        f.box("Ivy", lx + r.uniform(-width / 2, width / 2), -0.1 - r.uniform(0, 0.12), ztop - ln / 2, r.uniform(0.12, 0.35), 0.06, ln,
              ry=r.uniform(-6, 6))


def bldg_ruins(f, w, d, r):
    floors = r.choice((2, 3, 3, 4))
    fh = 3.1
    wall = r.choice(("RConcrete", "RConcrete", "RStoneDark"))
    # 正面の壁を縦の帯に分け、上を不揃いに欠く
    n = max(2, int(w / 2.5))
    for i in range(n):
        top = floors * fh * r.uniform(0.45, 1.0)
        if r.random() < 0.12:
            top *= 0.3
        lx = -w / 2 + w * (i + 0.5) / n
        f.blk(wall, lx, 0.25, 0, w / n + 0.02, 0.5, top)
        for fl in range(floors):
            zc = fl * fh + 1.6
            if zc + 0.8 < top:
                f.box("RStoneDark" if wall == "RConcrete" else "Dirt", lx, -0.03, zc, w / n * 0.5, 0.12, 1.4)   # 窓の穴
    for s in (-1, 1):   # 横の壁（低く崩れる）
        f.blk(wall, s * (w / 2 - 0.25), d / 2, 0, 0.5, d, floors * fh * r.uniform(0.3, 0.8))
    f.blk(wall, 0, d - 0.25, 0, w, 0.5, floors * fh * r.uniform(0.2, 0.6))
    if r.random() < 0.5:   # 落ちた床
        f.box(wall, r.uniform(-w / 4, w / 4), d / 2, fh * 0.6, w * 0.7, d * 0.6, 0.3, rx=r.uniform(-12, 12), ry=r.uniform(-18, 18))
    for i in range(r.randint(1, 3)):   # 蔦: 上から垂れる細い筋の束（一枚の板だと緑の板に見えたため）
        ivy_strands(f, r.uniform(-w / 2 + 1, w / 2 - 1), r.uniform(4, floors * fh * 0.8), r)
    if r.random() < 0.7:   # 壁から生える結晶
        crystal_cluster(f, r.uniform(-w / 3, w / 3), -0.2, r.uniform(3, floors * fh * 0.6), r, r.uniform(0.7, 1.5))
    for i in range(r.randint(2, 6)):   # 瓦礫
        s = r.uniform(0.4, 1.4)
        f.box(r.choice((wall, "RStoneDark", "Moss")), r.uniform(-w / 2, w / 2), r.uniform(-2.5, -0.4), s * 0.3, s * r.uniform(1, 2), s, s * 0.7,
              rx=r.uniform(-25, 25), ry=r.uniform(-25, 25), rz=r.uniform(0, 90))
    if r.random() < 0.3:
        crystal_cluster(f, r.uniform(-w / 3, w / 3), -1.5, 0.0, r, 0.8, out=0)


BUILD = {"Past": house_past, "Present": bldg_present, "Future": bldg_future, "Ruins": bldg_ruins}


PLACED = {}   # 時代ごとに建てた家の数（build_world.py が最後に書く）


def place(k, era, ox, oy, yaw, w, d, r, shop=False):
    PLACED[era] = PLACED.get(era, 0) + 1
    f = Frame(k, ox, oy, yaw)
    if era == "Past":
        house_past(f, w, d, r, shop)
    else:
        BUILD[era](f, w, d, r)


def in_gap(deg, margin):
    for g, half in GAPS:
        dd = (deg - g + 180) % 360 - 180
        if abs(dd) < half + margin:
            return True
    return False


# ------------------------------------------------------------------ A: 広場と建物の環
def town_A(era, seed=11):
    r = random.Random(seed * 7 + sum(map(ord, era)))
    k = Kit()
    # 広場の地面（中心の 60m 角の地面の下に、半径 72m の円）
    ground = {"Past": "Cobble", "Present": "PTile", "Future": "FConcrete", "Ruins": "Moss"}[era]
    k.cyl(ground, (0, 0, -0.08), RING_R + 1, RING_R + 1, 0.12, 64)
    if era == "Future":   # 光の線: 同心円と放射
        for rr in (34, 52, 70):
            for j in range(48):
                a = 360.0 * j / 48
                x, y = L(0, 0, a, rr, 0)
                k.box("NeonCyan", (x, y, 0.05), (2 * math.pi * rr / 48 + 0.05, 0.14, 0.04), (0, 0, a + 90))
        for j in range(8):
            a = 22.5 + 45 * j
            x, y = L(0, 0, a, 51, 0)
            k.box("NeonCyan", (x, y, 0.05), (38, 0.14, 0.04), (0, 0, a))
    if era == "Ruins":    # 割れて沈んだ敷石と瓦礫
        for i in range(70):
            a, rr = r.uniform(0, 360), r.uniform(32, 70)
            x, y = L(0, 0, a, rr, 0)
            s = r.uniform(1.0, 3.5)
            k.box(r.choice(("RStoneDark", "RConcrete", "Dirt")), (x, y, 0.02), (s, s * r.uniform(0.5, 1), 0.25), (r.uniform(-6, 6), r.uniform(-6, 6), r.uniform(0, 90)))
    # 植え込み（現代・未来は縁石の枠。木は UE で置く: 角度 0,45,...、半径 48 と 62）
    for j in range(16):
        a = 22.5 * j + (11.25 if j % 2 else 0)
        rr = 48 if j % 2 == 0 else 62
        if in_gap(a, 4):
            continue
        x, y = L(0, 0, a, rr, 0)
        if era == "Present":
            k.box("PConcrete", (x, y, 0.25), (5.4, 5.4, 0.5), (0, 0, a))
            k.box("Dirt", (x, y, 0.45), (4.8, 4.8, 0.2), (0, 0, a))
        elif era == "Future":
            k.box("MetalDark", (x, y, 0.3), (5.6, 5.6, 0.6), (0, 0, a))
            k.box("NeonCyan", (x, y, 0.62), (5.7, 0.1, 0.05), (0, 0, a))
            k.box("Dirt", (x, y, 0.55), (5.0, 5.0, 0.2), (0, 0, a))
        elif era == "Past":
            k.cyl("Stone", (x, y, 0), 2.8, 2.8, 0.45, 16)
            k.cyl("Dirt", (x, y, 0.3), 2.5, 2.5, 0.2, 16)
    # 過去: 塔のまわりの屋台の環（半径 38m）
    if era == "Past":
        for j in range(14):
            a = 360.0 * j / 14 + 8
            if in_gap(a, 3):
                continue
            x, y = L(0, 0, a, 38, 0)
            stall_past(k, x, y, a - 90 + 180, r)
    # 建物の環: 正面を広場（中心）に向ける
    a = 0.0
    while a < 360.0:
        w = r.uniform(7.5, 12.5)
        da = math.degrees(w / RING_R)
        mid = a + da / 2
        if in_gap(mid, da / 2):
            a += 1.0
            continue
        d = r.uniform(9, 12)
        x, y = L(0, 0, mid, RING_R, 0)
        place(k, era, x, y, mid - 90, w - 0.15, d, r, shop=r.random() < 0.4)
        a += da
    return k


# ------------------------------------------------------------------ B: 通りの両側
def town_B(era, keep, seed=23):
    """keep = 残す Tripo の家の [(side, x0, x1)]（m）。その間を一軒ずつ違う建物で埋める"""
    r = random.Random(seed * 7 + sum(map(ord, era)))
    k = Kit()
    # 歩道（通りの地面の外側、正面まで）
    walk = {"Past": "Cobble", "Present": "PTile", "Future": "FConcrete", "Ruins": "RConcrete"}[era]
    for s in (-1, 1):
        k.box(walk, ((STREET_X[0] + STREET_X[1]) / 2, s * (FRONT_Y - 0.9), 0.04), (STREET_X[1] - STREET_X[0], 1.8, 0.1))
    if era == "Present":   # 電柱と電線（参照 era_present_B_street）
        for s in (-1, 1):
            xs = [x for x in range(-44 if s > 0 else -50, -172, -14)]
            for i, x in enumerate(xs):
                k.cyl("PConcrete", (x, s * 9.4, 0), 0.17, 0.12, 9.5, 10)
                k.box("SteelGray", (x, s * 9.4, 8.6), (0.12, 1.6, 0.12))
                if i % 3 == 1:
                    k.cyl("SteelGray", (x, s * 9.1, 6.4), 0.35, 0.35, 0.9, 10)   # 変圧器
                if i + 1 < len(xs):
                    for dy in (-0.7, 0.0, 0.7):
                        k.box("SteelGray", ((x + xs[i + 1]) / 2, s * 9.4 + dy, 8.45), (14.0, 0.03, 0.03))
    for s in (-1, 1):
        busy = sorted((x0, x1) for ss, x0, x1 in keep if ss == s)
        x = STREET_X[0]
        spans = []
        for x0, x1 in busy + [(STREET_X[1], STREET_X[1])]:
            if x0 - x > 0.5:
                spans.append((x, x0))
            x = max(x, x1)
        for x0, x1 in spans:
            x = x0
            while x1 - x > 3.5:
                w = r.uniform(6.0, 10.0)
                if x1 - x - w < 5.0:
                    w = x1 - x
                # r22: 正面の線を通りに沿ってゆるく波打たせる（下がり 0〜4.8m）。まっすぐな壁にせず、奥へ行くほど曲がって見えるように。
                #   下がった所は歩道と同じ敷石の前庭にする。奥行きは尾根（|y| 22m まで）に収める
                back = max(0.0, 2.4 + 2.4 * math.sin((x + w / 2) / 16.0 + (0.0 if s > 0 else 2.2)) + r.uniform(-0.5, 0.5))
                back = min(back, 4.8)   # r22: 1 回目の写真で弱かったので 3m → 4.8m
                d = min(r.uniform(8, 11), 21.5 - FRONT_Y - back)
                if back > 0.2:
                    k.box(walk, (x + w / 2, s * (FRONT_Y + back / 2), 0.04), (w, back, 0.1))
                # ローカルの -y が通り。+y 側の家は yaw 0（-y が通り）、-y 側は yaw 180
                place(k, era, x + w / 2, s * (FRONT_Y + back), 0 if s > 0 else 180, w - 0.1, d, r, shop=r.random() < 0.55)
                x += w
    return k


# ------------------------------------------------------------------ 区画 C〜F のまわりの町並み・前庭・小道（2026-12-02。参照 map_overview.png / era_*_overview.png）
#   区画の中心からのローカルの m（tools/blender/world_districts.py と同じ）。道は C・E が x 方向、D・F が y 方向に区画の真ん中を通る
#   鐘楼・駅・水車小屋・書庫・高校・石の環・池と、区画の木（tools/unreal/import_cc0_props.py の DTREES）を避けて置く
PAVE = {"Past": "Cobble", "Present": "PTile", "Future": "FConcrete", "Ruins": "Moss"}
# 道沿いの家並み: (道の向き "x" | "y", 側 +1/-1, 始まり, 終わり)。正面は道から 11m
ROWS = {"C": [("x", -1, -56, -19), ("x", -1, 5, 52), ("x", 1, -56, -18), ("x", 1, 25, 54)],
        "D": [("y", -1, -52, -18), ("y", -1, 12, 46), ("y", 1, 4, 46)],
        "E": [("x", -1, -56, -18), ("x", -1, 17, 54), ("x", 1, 27, 55), ("x", 1, -56, -30)],
        "F": [("y", 1, -62, -22), ("y", 1, 22, 58)]}
# 前庭と小道（敷石の長方形）: (中心 x, 中心 y, 幅 x, 幅 y)
PLAZAS = {"C": [(3, 13.5, 36, 9), (-8, -16.5, 4, 11), (-8, -26, 13, 13)],
          "D": [(-16, -88, 30, 3.5), (-32, -79, 14, 4), (11, -30, 4, 3)],
          "E": [(0, -15.5, 10, 9), (2, 17, 12, 10), (-16, 37, 4, 8)],
          "F": [(16, 0, 10, 3.5), (-14, 6, 18, 3.5), (-34, 18, 3, 8)]}


def district_town(dk, era, seed=41):
    r = random.Random(seed * 13 + sum(map(ord, dk + era)))
    k = Kit()
    for cx, cy, sx, sy in PLAZAS[dk]:
        k.box(PAVE[era], (cx, cy, 0.03), (sx, sy, 0.12))
    if dk == "F":   # 石の環を巡る小道
        for j in range(36):
            a = 10.0 * j
            x, y = L(34, 0, a, 18.5, 0)
            k.box(PAVE[era], (x, y, 0.03), (3.4, 2.6, 0.12), (0, 0, a + 90))
    for axis, side, a0, a1 in ROWS[dk]:
        p = a0
        while a1 - p > 4.0:
            w = r.uniform(6.5, 10.5)
            if a1 - p - w < 4.5:
                w = a1 - p
            d = r.uniform(8.5, 11)
            mid = p + w / 2
            if axis == "x":
                place(k, era, mid, side * 11.0, 0 if side > 0 else 180, w - 0.2, d, r, shop=r.random() < 0.5)
            else:
                place(k, era, side * 11.0, mid, -90 if side > 0 else 90, w - 0.2, d, r, shop=r.random() < 0.5)
            p += w
    # 道沿いの歩道
    for axis, side, a0, a1 in ROWS[dk]:
        c = (a0 + a1) / 2
        if axis == "x":
            k.box(PAVE[era], (c, side * 10.1, 0.03), (a1 - a0, 1.8, 0.1))
        else:
            k.box(PAVE[era], (side * 10.1, c, 0.03), (1.8, a1 - a0, 0.1))
    return k
