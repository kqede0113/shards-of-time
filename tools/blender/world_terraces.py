# 段々の街（2026-12-02、r13。楓さんの参考 Art/Reference/map/kaede_ref_terraced_town.jpg と map_overview.png）
#   時計台を最上段に置き、まわりを段々に下げる。段の間は擁壁（崖）で、階段・橋・路地・屋根伝いでつなぐ。
#   最上段の水路が段ごとに滝で落ちて、西の川へ流れる。建物は路地をはさんでぎゅっと詰め、一軒ずつ違う（world_town.place）。
#   - 最上段（高さ 0）: 塔と広場（半径 66m まで）と、時計塔の通り B の尾根（x -180〜0m、|y| 22m まで）。試作の仕掛けはすべてここ（高さは変えない）
#   - 段 1（-12m）: 半径 66〜104m、段 2（-24m）: 104〜142m、段 3（-36m、環状の道）、その外の盆地。区画は E と C -24、F -30、D -36、川の谷 -42（r21。前は 7m ずつ）
#   - 地形の格子（5m）では崖の線が斜めに崩れるので、地形の段の境目は擁壁より 6m 内側にし、上の段の縁 12m を板（縁の敷石）で覆う
#   座標は UE の m（x = 北、y = 東）。build_world.py の height() がここの level() を使う
import math
import random

from world_districts import Kit, L
from world_town import place, crystal_cluster, ivy_strands

TIERS = [(66.0, 0.0), (104.0, -12.0), (142.0, -24.0)]   # (外の縁の半径, その内側の高さ)。r21: 段を 7m → 12m に（楓さん「町を高い丘に」）
OUTER = -36.0   # r21: 段 3（環状の道）と盆地の目安（前は -21）
RIDGE = (-180.0, 22.0)    # 通り B の尾根: x の南端、半幅
SHIFT = 6.0               # 地形の段の境目を擁壁より内側へ
PADS = {"E": (235.0, 0.0, 55.0, -24.0), "F": (0.0, 228.0, 65.0, -30.0), "C": (-300.0, 0.0, 60.0, -24.0), "D": (0.0, -215.0, 55.0, -36.0)}   # r21: 町より低く（C は尾根の坂の下なので -24 で坂 16 度）
RIVER_LEVEL = -42.0   # r21
STREAM_X = 30.0           # 滝の水路は x = 30m の線を南（-y）へ
STAIRS = [20.0, 80.0, 140.0, 230.0, 330.0]
RIDGE_STAIRS = (-95.0, -135.0)   # 尾根（通り B）の両脇から段へ下りる階段の x（通りの家並みはここを空ける）   # 段をつなぐ階段の向き（度。B の尾根 180 度と水路 297 度をさける）
PAVE = {"Past": "Cobble", "Present": "PTile", "Future": "FConcrete", "Ruins": "Moss"}
WALL = {"Past": "Stone", "Present": "PConcrete", "Future": "MetalDark", "Ruins": "RStoneDark"}
RAIL = {"Past": "Wood", "Present": "SteelGray", "Future": "NeonCyan", "Ruins": "RustDark"}
WATER = {"Past": "WaterPast", "Present": "WaterPresent", "Future": "WaterFuture", "Ruins": "Dirt"}


def smooth(e0, e1, v):
    t = max(0.0, min(1.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def on_ridge(x, y, shrink=0.0):
    return RIDGE[0] <= x <= 0.0 and abs(y) <= RIDGE[1] - shrink


def core_level(x, y, shift=0.0):
    """街の芯（半径 142m まで）の段の高さ。範囲の外は None。shift だけ境目を内側にずらす（地形用）"""
    r = math.hypot(x, y)
    if r < TIERS[0][0] - shift or on_ridge(x, y, shift):
        return 0.0
    for b, lv in TIERS[1:]:
        if r < b - shift:
            return lv
    return None


def outer_level(x, y, river_y):
    """芯の外: なだらかな斜面。区画の平地と川の谷に寄せる。尾根の南端からは坂で下る"""
    lv, wbest = OUTER, 0.0
    for cx, cy, rr, plv in PADS.values():
        w = 1.0 - smooth(rr, rr + 45.0, math.hypot(x - cx, y - cy))
        if w > wbest:
            wbest, lv = w, OUTER + (plv - OUTER) * w
    wv = 1.0 - smooth(30.0, 130.0, abs(y - river_y(x)))
    if wv > wbest:
        lv = OUTER + (RIVER_LEVEL - OUTER) * wv
    # 尾根の南端（x -180m）から南の道へ下る坂
    if x < RIDGE[0] + 2 and abs(y) < 40:
        wr = (1.0 - smooth(RIDGE[1], RIDGE[1] + 18.0, abs(y))) * (1.0 - smooth(RIDGE[0], RIDGE[0] - 85.0, x))
        lv = lv + (0.0 - lv) * wr
    return lv


def level(x, y, river_y, shift=SHIFT):
    c = core_level(x, y, shift)
    if c is not None:
        return c
    lo = outer_level(x, y, river_y)
    # 段 2 の外の縁（142m）から外へ、なだらかにつなぐ（芯の外の最初の 10m は -21m に寄せる）
    r = math.hypot(x, y)
    t = smooth(142.0 - shift, 160.0, r)
    return OUTER + (lo - OUTER) * t


# ------------------------------------------------------------------ 置いてはいけない所
def blocked(x, y, margin=0.0):
    if x < -36.0 and abs(y) < RIDGE[1] + 2.0 + margin and x > RIDGE[0] - 5:
        return True                       # 尾根（通り B）
    if abs(x - STREAM_X) < 6.0 + margin and -150.0 < y < -30.0:
        return True                       # 滝の水路
    for cx, cy, rr, _lv in PADS.values():   # 区画の平地（区画の建物と家並みがある）
        if math.hypot(x - cx, y - cy) < rr + 6.0 + margin:
            return True
    r = math.hypot(x, y)
    a = math.degrees(math.atan2(y, x)) % 360.0
    for s in STAIRS:
        da = abs((a - s + 180) % 360 - 180)
        if r > 1 and math.radians(da) * r < 4.0 + margin:
            return True                   # 階段と、その上下の通り道
    return False


def lot_blocked(cx, cy, yaw, w, d):
    for lx, ly in ((0, d / 2), (-w / 2, 0), (w / 2, 0), (-w / 2, d), (w / 2, d), (0, 0)):
        if blocked(*L(cx, cy, yaw, lx, ly)):
            return True
    return False


COUNT = {}


def row_ring(k, era, r, front_in, z, r_, rng, h_bias=0.0):
    """半径 r の円に沿って家を並べる。front_in: 正面を中心（内側の路地）へ向けるか。家は r から外（内向きなら外へ奥行き）"""
    a = rng.uniform(0, 10)
    while a < 360.0:
        w = rng.uniform(6.0, 10.5)
        d = rng.uniform(7.5, 8.5)
        da = math.degrees(w / r)
        mid = a + da / 2
        x, y = L(0, 0, mid, r, 0)
        if front_in:
            yaw = mid - 90          # ローカルの +y（奥）が外向き
        else:
            yaw = mid + 90          # 正面が外、奥が内
        if not lot_blocked(x, y, yaw, w - 0.2, d):
            f_z = z
            place_z(k, era, x, y, yaw, w - 0.15, d, rng, f_z, h_bias)
        a += da


def place_z(k, era, x, y, yaw, w, d, rng, z, h_bias=0.0):
    """z の高さに家を建てる（world_town.place は z = 0 前提なので、作ったあとに頂点を z だけ上げ下げする）"""
    n0 = len(k.bm.verts)
    place(k, era, x, y, yaw, w, d, rng, shop=rng.random() < 0.45)
    k.bm.verts.ensure_lookup_table()
    dz = z + h_bias * 0
    if dz:
        for v in k.bm.verts[n0:]:
            v.co.z += dz
    COUNT[era] = COUNT.get(era, 0) + 1


# ------------------------------------------------------------------ 段（擁壁・縁の板・手すり・階段）
def cliff_ring(k, era, b, hi, lo_fn, seg=4.0):
    """半径 b の擁壁（上は hi、下は地形の高さ lo_fn(x, y)）と、上の段の縁の板（b-12〜b）、手すり"""
    n = int(2 * math.pi * b / seg)
    for i in range(n):
        a = 360.0 * (i + 0.5) / n
        x, y = L(0, 0, a, b, 0)
        if on_ridge(x, y, -1.0):
            continue
        if abs(x - STREAM_X) < 2.6 and y < 0:   # 滝の落ち口は擁壁を切る
            continue
        xo, yo = L(0, 0, a, b + 1.5, 0)
        lo = min(lo_fn(xo, yo), hi - 2.0)
        ln = 2 * math.pi * b / n + 0.15
        stair = any(abs((a - s + 180) % 360 - 180) * math.pi / 180 * b < 2.0 for s in STAIRS)
        wx, wy = L(0, 0, a, b + 0.5, 0)
        k.box(WALL[era], (wx, wy, (hi + lo) / 2 - 0.5), (ln, 1.2, hi - lo + 1.0), (0, 0, a + 90))
        sx, sy = L(0, 0, a, b - 6.0, 0)
        k.box(PAVE[era], (sx, sy, hi - 0.25), (2 * math.pi * (b - 6) / n + 0.3, 12.0, 0.6), (0, 0, a + 90))
        if not stair:   # 手すり（階段の口は空ける）
            rx, ry = L(0, 0, a, b - 0.2, 0)
            if era == "Ruins" and i % 5 == 2:
                continue
            k.box(RAIL[era], (rx, ry, hi + 1.0), (ln, 0.12, 0.12), (0, 0, a + 90))
            if i % 2 == 0:
                k.box(RAIL[era], (rx, ry, hi + 0.5), (0.12, 0.12, 1.0), (0, 0, a + 90))


def ridge_walls(k, era, lo_fn):
    for side in (1, -1):
        x = -60.0
        while x > RIDGE[0]:
            y = side * (RIDGE[1] + 0.5)
            lo = min(lo_fn(x, side * (RIDGE[1] + 2.0)), -2.0)
            k.box(WALL[era], (x - 2.0, y, lo / 2 - 0.5), (4.15, 1.2, -lo + 1.0))
            k.box(PAVE[era], (x - 2.0, side * (RIDGE[1] - 6.0), -0.25), (4.15, 12.0, 0.6))
            if (era != "Ruins" or int(x) % 3) and min(abs(x - 2.0 - sx) for sx in RIDGE_STAIRS) > 2.2:
                k.box(RAIL[era], (x - 2.0, side * (RIDGE[1] - 0.2), 1.0), (4.15, 0.12, 0.12))
            x -= 4.0


def stairs(k, era, a, b, hi, lo, width=3.2):
    """半径 b の擁壁を、角度 a の向きに外へ下る階段（踏面 0.35m、蹴上げ 0.25m）。両側に低い壁"""
    drop = hi - lo
    n = max(1, int(round(drop / 0.25)))
    rise = drop / n
    for i in range(n):
        r = b + 1.3 + i * 0.35   # r21: 擁壁（b-0.1〜b+1.1）の外から始める。前は最初の 2 段が壁に埋まり、上りに 0.75m の段差が残って上がれなかった
        x, y = L(0, 0, a, r, 0)
        top = hi - (i + 1) * rise
        k.box(WALL[era] if era != "Past" else "Stone", (x, y, (top + lo) / 2 - 0.25), (0.36, width, top - lo + 0.5), (0, 0, a))
    for s in (-1, 1):
        x0, y0 = L(0, 0, a, b + 1.3 + n * 0.35 / 2, s * (width / 2 + 0.2))
        k.box(WALL[era], (x0, y0, (hi + lo) / 2), (n * 0.35, 0.3, hi - lo), (0, -math.degrees(math.atan2(drop, n * 0.35)) * 0, a))
    return b + 1.3 + n * 0.35


# ------------------------------------------------------------------ 滝の水路と橋
def stream(k, era, river_y, lvl):
    water = WATER[era]
    y = -36.0
    prev = None
    pts = []
    while y > river_y(STREAM_X) + 8:
        z = lvl(STREAM_X, y) + (0.35 if era != "Ruins" else 0.05)
        pts.append((y, z))
        y -= 2.0
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        # 水面（段の境目では縦の滝になる）
        k.box(water, (STREAM_X, (y0 + y1) / 2, min(z0, z1) + (abs(z0 - z1)) / 2 - 0.05 if abs(z0 - z1) > 1.5 else (z0 + z1) / 2),
              (3.4, 2.05, max(0.1, abs(z0 - z1))) if abs(z0 - z1) > 1.5 else (3.4, 2.05, 0.1),
              (0, 0, 0) if abs(z0 - z1) > 1.5 else (math.degrees(math.atan2(z0 - z1, 2.0)) * 0, 0, 0))
        for s in (-1, 1):   # 縁石
            k.box(WALL[era], (STREAM_X + s * 2.1, (y0 + y1) / 2, min(z0, z1) + 0.1), (0.5, 2.05, 0.6 + (abs(z0 - z1) if abs(z0 - z1) > 1.5 else 0)))
        if abs(z0 - z1) > 1.5:   # 滝つぼ
            k.cyl(water, (STREAM_X, y1 - 2.5, min(z0, z1) - 0.1), 3.6, 3.6, 0.15, 16)
            k.cyl(WALL[era], (STREAM_X, y1 - 2.5, min(z0, z1) - 0.4), 4.1, 4.1, 0.4, 16)
            if era == "Ruins":
                crystal_cluster(_F(k, STREAM_X, y1 - 2.5), 0, 0, min(z0, z1), random.Random(int(y1)), 1.2, out=0)
    # 段の上の路地が水路を渡る橋（段 1・2 の内側の路地と、最上段の縁の小道）
    for r in (63.0, 68.0, 106.0, 128.0):
        yb = -math.sqrt(max(r * r - STREAM_X * STREAM_X, 0.0))
        z = lvl(STREAM_X, yb)
        deck = {"Past": "Wood", "Present": "PConcrete", "Future": "Glass", "Ruins": "RWood"}[era]
        k.box(deck, (STREAM_X, yb, z + 0.6), (6.0, 3.2, 0.3))
        k.box(deck, (STREAM_X, yb, z + 0.25), (6.0, 1.0, 0.5))
        for s in (-1, 1):
            k.box(RAIL[era], (STREAM_X, yb + s * 1.5, z + 1.6), (6.0, 0.1, 0.1))


def _F(k, x, y):
    from world_town import Frame
    return Frame(k, x, y, 0)


# ------------------------------------------------------------------ 隠れた場所（祠・灯り・木箱）と、広場の見どころ
def shrine(k, era, x, y, z, yaw):
    from world_town import Frame
    f = Frame(k, x, y, yaw)
    if era == "Future":
        f.blk("MetalDark", 0, 0.6, z, 1.6, 1.2, 0.5)
        f.blk("Glass", 0, 0.6, z + 0.5, 0.9, 0.7, 1.3)
        f.blk("NeonAmber", 0, 0.24, z + 0.9, 0.5, 0.04, 0.5)
        return
    base = "Stone" if era != "Ruins" else "RStoneDark"
    f.blk(base, 0, 0.6, z, 1.6, 1.2, 0.5)
    f.blk("Wood" if era != "Ruins" else "RWood", 0, 0.6, z + 0.5, 1.0, 0.8, 1.0)
    f.roof("RoofRed" if era == "Past" else ("RoofTile" if era == "Present" else "RWood"), 0, 0.6, z + 1.5, 1.2, 1.0, 0.5, over=0.15)
    f.blk(base, -1.3, 0.3, z, 0.4, 0.4, 1.2)       # 石灯籠
    f.blk("Brass" if era != "Ruins" else "CrystalBlue", -1.3, 0.3, z + 1.2, 0.5, 0.5, 0.4)
    if era == "Ruins":
        f.cyl("CrystalBlue", 0.9, 0.5, z, 0.3, 0.05, 1.4, 6)


def plaza_dress(k, era, rng):
    """広場の植え込み（木は UE で置く: 22.5 度ごと、半径 30m と 38m を交互）、過去の屋台の環、未来の光の線、廃墟の割れた敷石"""
    from world_town import stall_past
    for j in range(16):
        a = 22.5 * j + (11.25 if j % 2 else 0)
        rr = 30.0 if j % 2 == 0 else 38.0
        x, y = L(0, 0, a, rr, 0)
        if abs(x - STREAM_X) < 5 and y < -25 or (x < -20 and abs(y) < 12):
            continue
        if era == "Present":
            k.box("PConcrete", (x, y, 0.25), (4.6, 4.6, 0.5), (0, 0, a))
            k.box("Dirt", (x, y, 0.45), (4.0, 4.0, 0.2), (0, 0, a))
        elif era == "Future":
            k.box("MetalDark", (x, y, 0.3), (4.8, 4.8, 0.6), (0, 0, a))
            k.box("NeonCyan", (x, y, 0.62), (4.9, 0.1, 0.05), (0, 0, a))
        elif era == "Past":
            k.cyl("Stone", (x, y, 0), 2.4, 2.4, 0.45, 16)
            k.cyl("Dirt", (x, y, 0.3), 2.1, 2.1, 0.2, 16)
    if era == "Past":
        for j in range(12):
            a = 30.0 * j + 15
            x, y = L(0, 0, a, 20.0, 0)
            if x < -10 and abs(y) < 12 or any(math.hypot(x - px, y - py) < 6 for px, py in ((-13, 11.5), (18, 0), (0, -13))):
                continue   # 通り B の口、リン、井戸、苗の所はあける
            stall_past(k, x, y, a + 90, rng)
    if era == "Future":
        for rr in (20, 34, 44):
            for j in range(40):
                a = 9.0 * j
                x, y = L(0, 0, a, rr, 0)
                k.box("NeonCyan", (x, y, 0.05), (2 * math.pi * rr / 40 + 0.05, 0.14, 0.04), (0, 0, a + 90))
    if era == "Ruins":
        for i in range(50):
            a, rr = rng.uniform(0, 360), rng.uniform(14, 44)
            x, y = L(0, 0, a, rr, 0)
            sz = rng.uniform(1.0, 3.0)
            k.box(rng.choice(("RStoneDark", "RConcrete", "Dirt")), (x, y, 0.02), (sz, sz * 0.7, 0.25), (rng.uniform(-6, 6), rng.uniform(-6, 6), rng.uniform(0, 90)))


def plaza_features(k, era):
    """広場の見どころ: 北東に噴水、南東に記念の台（時代ごとに）"""
    fx, fy = 26.0, 24.0
    ring = {"Past": "Stone", "Present": "PConcrete", "Future": "Metal", "Ruins": "RStoneDark"}[era]
    k.cyl(ring, (fx, fy, 0), 6.0, 6.0, 0.7, 24)
    k.cyl(WATER[era], (fx, fy, 0.5), 5.5, 5.5, 0.25, 24)
    k.cyl(ring, (fx, fy, 0), 1.0, 0.7, 2.6, 12)
    k.cyl(ring, (fx, fy, 2.6), 2.0, 2.0, 0.3, 16)
    if era == "Future":
        for zz in (3.4, 4.4, 5.4):
            for j in range(16):
                aa = 22.5 * j
                px, py = L(fx, fy, aa, 2.2 - (zz - 3.4) * 0.4, 0)
                k.box("NeonCyan", (px, py, zz), (0.85, 0.08, 0.08), (0, 0, aa + 90))
    elif era == "Ruins":
        crystal_cluster(_F(k, fx, fy), 0, 0, 0.6, random.Random(3), 1.4, out=0)
    mx, my = 26.0, -22.0
    k.blk(ring, mx, my, 0, 4.0, 4.0, 1.2)
    k.blk(ring, mx, my, 1.2, 2.6, 2.6, 0.5)
    if era == "Past":
        k.cyl("Brass", (mx, my, 1.7), 0.15, 0.15, 3.2, 8)
        k.box("Brass", (mx, my, 3.4), (2.4, 0.1, 0.1), (0, 0, 35))      # 日時計の指針
        k.cyl("Stone", (mx, my, 1.7), 1.2, 1.2, 0.12, 24)
    elif era == "Present":
        k.blk("SteelGray", mx, my, 1.7, 0.3, 0.3, 3.4)
        k.box("White", (mx, my, 5.3), (0.4, 1.4, 1.4))                    # 街頭の時計
        k.cyl("PConcrete", (mx + 3, my + 2, 0), 1.2, 1.2, 0.6, 16)        # 植え込み
    elif era == "Future":
        k.cyl("Glass", (mx, my, 1.7), 0.8, 0.8, 4.0, 12)
        k.cyl("GlowWhite", (mx, my, 1.7), 0.25, 0.25, 4.0, 8)
    else:
        k.box(ring, (mx + 0.5, my, 2.2), (0.8, 0.8, 2.6), (14, 9, 0))


def plaza_center(k, era, rng):
    """広場の中央（r15）: 塔のまわりの敷石の環と、半径 20m の 4 つの島（植え込み・ベンチ・時代の小さな見どころ）。
    リン(-13, 11.5)・井戸(18, 0)・苗(0, -13)・噴水・記念の台・通り B の口はあける"""
    from world_town import Frame
    ring = {"Past": "Stone", "Present": "PConcrete", "Future": "MetalDark", "Ruins": "RStoneDark"}[era]
    for j in range(24):   # 塔のまわりの環（文字盤の目盛りのように 24 枚、12 枚ごとに太く）
        a = 15.0 * j
        x, y = L(0, 0, a, 15.5, 0)
        if math.hypot(x + 13, y - 11.5) < 3 or math.hypot(x, y + 13) < 3 or (x < -10 and abs(y) < 8):
            continue
        k.box("Brass" if era == "Past" else ("NeonCyan" if era == "Future" else ring), (x, y, 0.03),
              (2.4 if j % 6 == 0 else 1.2, 0.35, 0.06), (0, 0, a))
    plaza_dial(k, era, rng)
    for a in (70.0, 110.0, 250.0, 290.0):
        x, y = L(0, 0, a, 20.5, 0)
        f = Frame(k, x, y, a + 90)
        if era == "Past":
            f.cyl("Stone", 0, 0, 0, 3.2, 3.2, 0.55, 20)
            f.cyl("Dirt", 0, 0, 0.4, 2.9, 2.9, 0.2, 20)
            f.cyl("ClothGreen", 0, 0, 0.6, 1.6, 0.4, 1.4, 10)          # 低い植え込み
            for s_ in (-1, 1):
                f.blk("Wood", s_ * 4.4, 0, 0.4, 2.2, 0.6, 0.12)
                f.blk("Stone", s_ * 4.4 - 0.8, 0, 0, 0.35, 0.5, 0.4)
                f.blk("Stone", s_ * 4.4 + 0.8, 0, 0, 0.35, 0.5, 0.4)
            f.blk("Stone", 0, -3.8, 0, 0.5, 0.5, 2.6)                   # 灯籠の柱
            f.blk("Brass", 0, -3.8, 2.6, 0.7, 0.7, 0.6)
        elif era == "Present":
            f.blk("PConcrete", 0, 0, 0, 6.0, 3.4, 0.5)
            f.blk("Dirt", 0, 0, 0.45, 5.4, 2.8, 0.1)
            f.cyl("ClothGreen", -1.4, 0, 0.55, 1.0, 0.5, 0.9, 10)
            f.cyl("ClothGreen", 1.4, 0, 0.55, 1.0, 0.5, 0.9, 10)
            f.blk("Wood", 0, 2.2, 0.45, 4.6, 0.55, 0.1)
            f.blk("SteelGray", -2, 2.2, 0, 0.12, 0.5, 0.45)
            f.blk("SteelGray", 2, 2.2, 0, 0.12, 0.5, 0.45)
            f.blk("SteelGray", 3.8, -2.6, 0, 0.12, 0.12, 2.1)           # 案内板
            f.blk("SignWhite", 3.8, -2.6, 1.0, 1.2, 0.08, 0.9)
            for i in range(4):                                          # 自転車置き場の輪
                f.box("SteelGray", -2.5 + i * 0.9, -2.6, 0.4, 0.06, 0.7, 0.8)
        elif era == "Future":
            f.cyl("MetalDark", 0, 0, 0, 3.4, 3.4, 0.45, 6)
            f.cyl("NeonCyan", 0, 0, 0.45, 3.45, 3.45, 0.04, 6)
            f.cyl("Glass", 0, 0, 0.45, 0.6, 0.6, 3.6, 12)               # 光の案内柱
            f.cyl("GlowWhite", 0, 0, 0.45, 0.2, 0.2, 3.6, 8)
            f.cyl("ClothGreen", 2.0, 0, 0.45, 0.9, 0.3, 0.8, 8)
            f.cyl("ClothGreen", -2.0, 0, 0.45, 0.9, 0.3, 0.8, 8)
        else:
            for i in range(6):
                sz = rng.uniform(0.8, 1.8)
                f.box(rng.choice(("RStoneDark", "RConcrete")), rng.uniform(-2.5, 2.5), rng.uniform(-2, 2), sz * 0.3,
                      sz, sz * 0.8, sz * 0.6, rng.uniform(-15, 15), rng.uniform(-15, 15), rng.uniform(0, 90))
            crystal_cluster(_F(k, x, y), 0, 0, 0.2, rng, rng.uniform(0.9, 1.3), out=0)
            f.box("RustDark", 3.2, -1.5, 0.3, 0.15, 0.15, 4.0, 80, 0, 20)  # 倒れた街灯



def plaza_dial(k, era, rng):
    """r22: 広場の中心の目印。塔のまわり（半径 13m）に、文字盤の 12 の時の柱の環（XII は +x、通り B から塔を見ると正面）。
    時計回り（上から見て）は角度が増える向き。VI（通り B の口）と IX（苗）とリン・井戸の近くは空ける。
    過去 = 真鍮の冠の石の柱、現代 = 花時計（低い柱と花の箱）、未来 = 光の柱、廃墟 = 折れた柱と結晶。
    未来と廃墟だけ、地面に 5 時 59 分で止まった大きな針（FS_001 の補強。説明の文字は置かない）"""
    R = 13.0
    for h in range(12):
        a = 30.0 * h
        x, y = L(0, 0, a, R, 0)
        # r22: 空けるのは通り B の真正面（VI）と、リン・井戸・苗の近くだけ（通りの口の幅 16m を空けていたら、通りから見て手前の柱がなかった）
        if (x < -10 and abs(y) < 3) or any(math.hypot(x - px, y - py) < 3.0 for px, py in ((-13, 11.5), (18, 0), (0, -13))):
            continue
        big = h == 0
        # r22（楓さん）: 花壇の高さでは広場の中心の環に読めなかったので、すべて人の背丈より高い柱に（2.6〜4.6m）
        if era == "Past":   # 石の柱（真鍮の帯と冠）
            w_, h_ = (0.9, 4.2) if big else (0.7, 3.0)
            k.blk("Stone", x, y, 0, w_ + 0.5, w_ + 0.5, 0.4, a)
            k.blk("Stone", x, y, 0.4, w_, w_, h_ - 0.4, a)
            k.blk("Brass", x, y, h_ * 0.6, w_ + 0.08, w_ + 0.08, 0.14, a)
            k.blk("Stone", x, y, h_, w_ + 0.3, w_ + 0.3, 0.25, a)
            k.blk("Brass", x, y, h_ + 0.25, w_ * 0.6, w_ * 0.6, 0.18, a)
            if big:
                k.cyl("Brass", (x, y, h_ + 0.43), 0.35, 0.05, 0.9, 8)
        elif era == "Present":   # 時計柱（r22b: 細くて標識に見えたので、太い柱と石の台座、柱頭の箱に両面の文字盤）
            hh = 4.0 if big else 3.0
            fr = 0.6 if big else 0.48
            k.blk("PConcrete", x, y, 0, 1.3, 1.3, 0.35, a)                                   # 台座（2 段）
            k.blk("PConcrete", x, y, 0.35, 0.95, 0.95, 0.45, a)
            k.cyl("SteelGray", (x, y, 0.8), 0.24, 0.2, hh - 0.8, 12)                           # 柱（太め、上へすぼまる）
            k.cyl("SteelGray", (x, y, 0.8), 0.34, 0.34, 0.25, 12)                              # 柱の根の帯
            k.blk("SteelGray", x, y, hh, 0.5, 2 * fr + 0.3, 2 * fr + 0.3, a)                  # 柱頭の箱（文字盤をはさむ）
            for sgn in (-1, 1):   # 両面の文字盤（塔の向きと反対の向き）
                fx, fy = x + math.cos(math.radians(a)) * sgn * 0.26, y + math.sin(math.radians(a)) * sgn * 0.26
                k.cyl("White", (fx, fy, hh + fr + 0.15), fr, fr, 0.04, 20, (0, 90, a))
                k.box("SteelGray", (fx + math.cos(math.radians(a)) * sgn * 0.03, fy + math.sin(math.radians(a)) * sgn * 0.03, hh + fr + 0.3), (0.03, 0.05, fr * 0.55), (0, 0, a))
            k.blk("SteelGray", x, y, hh + 2 * fr + 0.3, 0.6, 2 * fr + 0.45, 0.12, a)          # 箱のふた
            k.cyl("SteelGray", (x, y, hh + 2 * fr + 0.42), 0.1, 0.03, 0.4, 8)
        elif era == "Future":   # 光る柱
            hh = 4.6 if big else 3.6
            k.cyl("MetalDark", (x, y, 0), 0.6, 0.6, 0.3, 12)
            k.cyl("Glass", (x, y, 0.3), 0.38, 0.38, hh, 12)
            k.cyl("GlowWhite", (x, y, 0.3), 0.16, 0.16, hh, 8)
            k.cyl("NeonCyan", (x, y, hh * 0.55), 0.42, 0.42, 0.08, 16)
            k.cyl("NeonCyan", (x, y, hh + 0.3), 0.46, 0.46, 0.1, 16)
        else:   # 折れた柱と結晶
            hh = rng.uniform(3.2, 4.2) * (1.15 if big else 1.0)   # 既存の大きな結晶の群れに埋もれないよう、太く高く
            k.blk("RStoneDark", x, y, 0, 1.3, 1.3, 0.4, a)
            k.box("RStoneDark", (x, y, hh / 2 + 0.35), (0.95, 0.95, hh), (rng.uniform(-5, 5), rng.uniform(-5, 5), a))
            crystal_cluster(_F(k, x, y), 0, 0, hh + 0.1, random.Random(h + 31), 0.55, out=0)   # 折れた頂から伸びる結晶
            k.box("RStoneDark", (x + rng.uniform(-1.6, 1.6), y + rng.uniform(-1.6, 1.6), 0.3), (0.65, 0.65, rng.uniform(1.0, 1.6)), (82, 0, rng.uniform(0, 180)))   # 折れて落ちた先
            if big or h % 2 == 0:
                crystal_cluster(_F(k, x, y), 0, 0, 0.3, random.Random(h + 7), 1.1 if big else 0.8, out=0)
    # 柱の足もとを結ぶ低い縁石の環（地上目線で円に読めるように。高さ 12cm、歩いて越えられる）
    ring = {"Past": "Stone", "Present": "PConcrete", "Future": "NeonCyan", "Ruins": "RStoneDark"}[era]
    nseg = 72
    for i in range(nseg):
        aa = 360.0 * (i + 0.5) / nseg
        x, y = L(0, 0, aa, R, 0)
        if (x < -10 and abs(y) < 3) or (era == "Ruins" and i % 4 == 1):
            continue
        k.box(ring, (x, y, 0.06), (2 * math.pi * R / nseg + 0.05, 0.5 if era != "Future" else 0.2, 0.12), (0, 0, aa + 90))
    if era in ("Future", "Ruins"):
        # 5 時 59 分: 短い針は VI の少し手前（179.5 度）、長い針は XII の少し手前（354 度）。地面から 12cm（歩いて越えられる）
        for ang, r0, r1, wd in ((179.5, 7.0, 16.0, 0.8), (354.0, 7.0, 19.0, 0.55)):
            if era == "Future":
                cx_, cy_ = L(0, 0, ang, (r0 + r1) / 2, 0)
                k.box("MetalDark", (cx_, cy_, 0.06), (r1 - r0, wd, 0.12), (0, 0, ang))
                k.box("NeonCyan", (cx_, cy_, 0.125), (r1 - r0 - 0.4, wd * 0.3, 0.02), (0, 0, ang))
            else:
                segs = ((r0, r0 + (r1 - r0) * 0.42), (r0 + (r1 - r0) * 0.5, r0 + (r1 - r0) * 0.78), (r0 + (r1 - r0) * 0.84, r1))
                for i, (a0, a1) in enumerate(segs):   # 割れて 3 つに
                    cx_, cy_ = L(0, 0, ang + (i - 1) * 0.8, (a0 + a1) / 2, 0)
                    k.box("RustDark", (cx_, cy_, 0.07), (a1 - a0, wd, 0.12), (rng.uniform(-3, 3), rng.uniform(-4, 4), ang + (i - 1) * 2.5))

def street_breaks(k, era):
    """通り B の見通しを切る（r15）: x -62m と -118m に通りをまたぐ門、通りの端（x -172m）に大きな門。
    階段（RIDGE_STAIRS の x -95 / -135）はさける。柱は歩道の外寄り（|y| 8.6m）"""
    for gx, big in ((-62.0, False), (-118.0, False), (-172.0, True)):
        hw = 8.6
        h = 9.0 if big else 6.2
        if era == "Past":
            for s_ in (-1, 1):
                k.blk("Wood", gx, s_ * hw, 0, 0.5, 0.5, h)
                k.blk("Stone", gx, s_ * hw, 0, 0.9, 0.9, 0.6)
            k.blk("Wood", gx, 0, h - 0.9, 0.5, 2 * hw + 2.0, 0.45)
            k.blk("Wood", gx, 0, h - 0.1, 0.7, 2 * hw + 3.0, 0.35)
            if big:
                k.roof("RoofRed", (gx, 0, h + 0.25), 2.0, 2 * hw + 3.0, 1.2, 90, 0.3)
            for i in range(7):   # 提灯
                yy = -hw + 1.6 + i * (2 * hw - 3.2) / 6
                k.cyl("Wood", (gx, yy, h - 1.6), 0.03, 0.03, 0.7, 4)
                k.cyl("ClothRed", (gx, yy, h - 2.3), 0.32, 0.32, 0.6, 10)
            for s_ in (-1, 1):   # 布の垂れ幕
                k.box("ClothCream", (gx, s_ * (hw - 1.4), h - 2.6), (0.05, 1.0, 2.6))
        elif era == "Present":
            for s_ in (-1, 1):
                k.blk("SteelGray", gx, s_ * hw, 0, 0.35, 0.35, h)
            k.blk("SteelGray", gx, 0, h - 0.4, 0.3, 2 * hw + 0.4, 0.4)
            for s_ in (-1, 1):   # r22: 商店街の看板は柱寄りに 2 枚（真ん中を空けて、奥の塔が見えるように）
                k.blk("SignWhite", gx, s_ * (hw - 2.6), h - 2.2, 0.25, 4.2, 1.6)
                k.blk("ClothRed", gx + 0.15, s_ * (hw - 2.6), h - 2.0, 0.04, 3.8, 0.25)
            for i in range(9):   # 吊り旗
                yy = -hw + 1.0 + i * (2 * hw - 2.0) / 8
                k.box(("ClothRed", "ClothBlue", "ClothCream")[i % 3], (gx + 1.5, yy, h - 3.2), (0.03, 0.6, 1.1))
            if big:
                k.blk("SteelGray", gx - 1.0, 0, h - 0.4, 0.3, 2 * hw + 0.4, 0.4)
                k.blk("PConcrete", gx - 0.5, 0, h, 2.4, 2 * hw + 1.0, 0.8)
        elif era == "Future":
            for s_ in (-1, 1):
                k.blk("MetalDark", gx, s_ * hw, 0, 0.6, 0.6, h)
                k.blk("NeonCyan", gx - 0.31, s_ * hw, 0.4, 0.04, 0.12, h - 0.8)
            k.blk("MetalDark", gx, 0, h - 0.6, 0.6, 2 * hw + 0.6, 0.6)
            for s_ in (-1, 1):   # r22: 光の幕は両脇だけ（真ん中を空けて、奥の塔が見えるように）
                k.blk("Glass", gx, s_ * (hw - 2.4), h - 3.0, 0.1, 3.6, 2.0)
                k.blk("NeonCyan", gx - 0.06, s_ * (hw - 2.4), h - 3.05, 0.04, 3.6, 0.06)
            k.blk("NeonAmber", gx - 0.06, 0, h - 1.0, 0.04, 2 * hw - 2.0, 0.06)
            if big:
                k.blk("MetalDark", gx - 1.5, 0, h, 3.6, 2 * hw + 1.5, 1.2)
                k.blk("NeonCyan", gx - 3.31, 0, h + 0.5, 0.04, 2 * hw, 0.1)
        else:
            k.blk("RConcrete", gx, -hw, 0, 0.8, 0.8, h * 0.8)
            k.blk("RConcrete", gx, hw, 0, 0.8, 0.8, h * 0.45)
            k.box("RConcrete", (gx, 0, h * 0.62), (0.7, 2 * hw + 1.5, 0.7), (16, 0, 0))     # 片側が落ちた梁
            k.box("RustDark", (gx + 0.6, 2.0, h * 0.5), (0.05, 0.05, h * 0.6), (0, 30, 0))     # 垂れたケーブル
            k.box("RustDark", (gx + 0.6, -3.0, h * 0.55), (0.05, 0.05, h * 0.5), (0, -25, 0))
            crystal_cluster(_F(k, gx, hw - 1.0), 0, 0, 0.0, random.Random(int(-gx)), 1.1 if not big else 1.6, out=0)
            if big:
                k.box("RConcrete", (gx - 2.0, -3.0, 1.2), (4.0, 3.0, 2.4), (0, 8, 25))


# ------------------------------------------------------------------ 組み立て
def build(era, river_y, roads_fn, seed=71):
    """戻り値: {名前: Kit}。T0 最上段（広場・環の家・噴水）、T1、T2、T3（環状の道の外と放射の道沿い）、Cliff（擁壁・階段・水路・祠）"""
    rng = random.Random(seed * 31 + sum(map(ord, era)))
    lvl = lambda x, y: level(x, y, river_y)     # 地形（境目を内側へ）
    lvl0 = lambda x, y: level(x, y, river_y, 0.0)
    out = {}
    COUNT[era] = 0
    # 最上段: 丸い広場（半径 45m）と、それを囲む家の環（正面を広場へ）
    k = Kit()
    k.cyl(PAVE[era], (0, 0, -0.08), 45.0, 45.0, 0.12, 64)
    plaza_features(k, era)
    plaza_dress(k, era, rng)
    plaza_center(k, era, rng)
    street_breaks(k, era)
    row_ring(k, era, 46.5, True, 0.0, None, rng)
    lane_life(k, era, 58.0, 0.0, rng)
    out["T0"] = k
    # 段 1・2: 内側の路地（擁壁の下）、内向きの列、外向きの列、外の路地、内向きの列
    for name, (b_in, z, b_out) in (("T1", (TIERS[0][0], TIERS[1][1], TIERS[1][0])), ("T2", (TIERS[1][0], TIERS[2][1], TIERS[2][0]))):
        k = Kit()
        k.cyl(PAVE[era], (0, 0, z - 0.1), b_out - 6.0, b_out - 6.0, 0.15, 96)   # 段の路地の敷石（家の下も覆う）
        row_ring(k, era, b_in + 4.0, True, z, None, rng)
        row_ring(k, era, b_in + 21.5, False, z, None, rng)
        row_ring(k, era, b_in + 25.5, True, z, None, rng)
        lane_life(k, era, b_in + 2.0, z, rng)
        lane_life(k, era, b_in + 23.5, z, rng)
        out[name] = k
    # 段 3: 環状の道（半径 150m）の外に内向きの列、その外に路地と外向きの列。放射の道沿いの家並み
    k = Kit()
    for r, inward in ((154.5, True), (172.0, False)):
        a = rng.uniform(0, 5)
        while a < 360:
            w, d = rng.uniform(6.5, 11.0), rng.uniform(8.0, 10.0)
            da = math.degrees(w / r)
            mid = a + da / 2
            x, y = L(0, 0, mid, r, 0)
            yaw = mid - 90 if inward else mid + 90
            ok = not lot_blocked(x, y, yaw, w, d)
            # 放射の道（N 0 / E 90 / W 270 / S 180）の口は空ける
            ok = ok and all(abs((mid - g + 180) % 360 - 180) * math.pi / 180 * r > 7.0 for g in (0.0, 90.0, 180.0, 270.0))
            if ok:
                zz = min(lvl(*L(x, y, yaw, lx, ly)) for lx, ly in ((0, 1), (-w / 2, d), (w / 2, d), (-w / 2, 1), (w / 2, 1)))
                k.blk(WALL[era], *L(x, y, yaw, 0, d / 2), zz - 3.0, w - 0.2, d, 3.0, yaw)   # 斜面の土台
                place_z(k, era, x, y, yaw, w - 0.15, d, rng, zz)
            a += da
    for g, r0, r1 in ((180.0, 188.0, 44.0),):   # 南の道（尾根の坂の下〜C の手前）。北・東・西は区画の平地がすぐ来るので置かない
        # 放射の道（区画の手前まで）の両側。g = 道の向き、r0〜r0+r1 の範囲
        for side in (1, -1):
            s = r0
            while s < r0 + r1:
                w, d = rng.uniform(6.5, 10.5), rng.uniform(8.0, 10.0)
                cx, cy = L(0, 0, g, s + w / 2, side * 8.0)
                yaw = g + (90 if side < 0 else -90) + 180
                yaw = g - 90 if side > 0 else g + 90
                zz = min(lvl(*L(cx, cy, yaw, lx, ly)) for lx, ly in ((0, 1), (-w / 2, d), (w / 2, d)))
                k.blk(WALL[era], *L(cx, cy, yaw, 0, d / 2), zz - 3.0, w - 0.2, d, 3.0, yaw)
                place_z(k, era, cx, cy, yaw, w - 0.15, d, rng, zz)
                s += w + rng.choice((0.0, 0.0, 3.0))
    out["T3"] = k
    # 擁壁・縁・手すり・階段・水路・橋・祠
    k = Kit()
    for b, hi in TIERS:
        cliff_ring(k, era, b, hi, lvl0)
        for a in STAIRS:
            x, y = L(0, 0, a, b + 2.0, 0)
            stairs(k, era, a, b, hi, lvl0(x, y))
    ridge_walls(k, era, lvl0)
    # 尾根から段 1 へ下りる階段（通り B の両脇の家のすき間）
    for side in (1, -1):
        for x in RIDGE_STAIRS:
            lo = lvl0(x, side * (RIDGE[1] + 3.0))
            for i in range(int(-lo / 0.25)):
                # r21: 壁の外から始める（擁壁と同じ段差のずれを直す）
                k.box(WALL[era], (x, side * (RIDGE[1] + 1.3 + i * 0.35), (-(i + 1) * 0.25 + lo) / 2), (3.0, 0.36, -(i + 1) * 0.25 - lo + 0.5))
    stream(k, era, river_y, lvl0)
    # 隠れた場所: 階段の下の踊り場の脇、段の路地の行き止まり、滝つぼの裏
    spots = [(25.0, 110.0, -7.0), (140.0, 108.0, -14.0), (230.0, 70.0, -7.0), (330.0, 146.0, -21.0), (80.0, 147.0, -21.0)]
    for a, r, z in spots:
        x, y = L(0, 0, a + 6.0, r, 0)
        shrine(k, era, x, y, lvl0(x, y), a + 90)
    x, y = STREAM_X + 4.5, -math.sqrt(104.0 ** 2 - STREAM_X ** 2) - 3.0
    shrine(k, era, x, y, lvl0(x, y), 90)
    out["Cliff"] = k
    return out


# ------------------------------------------------------------------ 路地の生活感（r13 の追加）
#   現代 = 電柱と電線、路地をまたぐ電線／過去 = 路地をまたぐ旗の綱とランタン／未来 = 光のアーチ／廃墟 = 傾いた電柱と垂れる蔦
#   どの時代も家の前に鉢植え（鉢と緑のかたまり。廃墟は枯れた鉢）
def lane_life(k, era, r, z, rng, half=2.0):
    n = int(2 * math.pi * r / 11.0)
    poles = []
    for i in range(n):
        a = 360.0 * (i + rng.uniform(-0.2, 0.2)) / n
        x, y = L(0, 0, a, r, 0)
        if blocked(x, y, 1.0):
            poles.append(None)
            continue
        if era == "Present":
            px, py = L(0, 0, a, r - half + 0.3, 0)
            k.cyl("PConcrete", (px, py, z), 0.15, 0.11, 8.5, 8)
            k.box("SteelGray", (px, py, z + 7.8), (0.1, 1.3, 0.1), (0, 0, a))
            poles.append((px, py))
            if i % 3 == 0:   # 路地をまたぐ電線
                qx, qy = L(0, 0, a, r + half + 0.5, 0)
                k.box("SteelGray", ((px + qx) / 2, (py + qy) / 2, z + 6.8), (0.025, half * 2 + 0.8, 0.025), (0, 0, a))
        elif era == "Past" and i % 2 == 0:   # 旗の綱とランタン
            for j in range(5):
                fx, fy = L(0, 0, a, r - half + j * half / 2, 0)
                k.box(rng.choice(("ClothRed", "ClothCream", "ClothGreen", "ClothBlue")), (fx, fy, z + 4.9 - abs(j - 2) * 0.12), (0.03, 0.45, 0.5), (0, 0, a))
            mx, my = L(0, 0, a, r, 0)
            k.box("Wood", (mx, my, z + 5.2), (0.03, half * 2 + 1.0, 0.03), (0, 0, a))
            k.cyl("Brass", (mx, my, z + 4.4), 0.18, 0.18, 0.5, 8)
        elif era == "Future" and i % 3 == 0:   # 光のアーチ
            for s in (-1, 1):
                px, py = L(0, 0, a, r + s * (half - 0.2), 0)
                k.box("MetalDark", (px, py, z + 2.5), (0.15, 0.15, 5.0))
            mx, my = L(0, 0, a, r, 0)
            k.box("NeonCyan" if i % 2 else "NeonAmber", (mx, my, z + 5.0), (0.12, half * 2, 0.12), (0, 0, a))
        elif era == "Ruins" and i % 3 == 0:   # 傾いた電柱と垂れる蔦
            px, py = L(0, 0, a, r - half + 0.3, 0)
            k.box("RustDark", (px, py, z + 3.5), (0.22, 0.22, 7.0), (rng.uniform(-14, 14), rng.uniform(-14, 14), a))
            k.box("Ivy", (px, py, z + 4.0), (0.3, 0.06, 3.0), (0, 0, a))
        # 鉢植え（家の前）
        if rng.random() < 0.45:
            side = rng.choice((-1, 1))
            px, py = L(0, 0, a + rng.uniform(-8, 8) / r * 57.3, r + side * (half - 0.4), 0)
            pot = {"Past": "Stone", "Present": "PConcrete", "Future": "MetalDark", "Ruins": "RStoneDark"}[era]
            k.cyl(pot, (px, py, z), 0.32, 0.4, 0.55, 8)
            if era == "Ruins":
                k.cyl("RWood", (px, py, z + 0.5), 0.05, 0.02, 0.8, 4)
            else:
                k.cyl("Ivy", (px, py, z + 0.5), 0.45, 0.1, 0.9, 7)
    if era == "Present":   # 電柱どうしの電線
        for p0, p1 in zip(poles, poles[1:]):
            if p0 and p1:
                mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
                ln = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
                for dz in (7.75, 7.25):
                    k.box("SteelGray", (mx, my, z + dz), (ln, 0.025, 0.025), (0, 0, ang))
