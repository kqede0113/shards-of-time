# 1.4km のマップ全体を、中心から外へ密度を下げながら埋める（2026-12-02 r14-2）
#   郊外の家（環状の道の外〜330m）、330〜560m の畑・田んぼと農家、川沿いの集落、街道沿いの家並み、東の丘の上の村、
#   外周の山の向こうの遠い山並みと遠景の村。4 時代それぞれの姿（家は world_town.place の時代ごとの作り）
#   畑: 過去 = 麦畑と田んぼ／現代 = 田んぼとビニールハウス／未来 = 水耕のドームと太陽光の畑／廃墟 = 荒れた畑と結晶
#   build_world.py から呼ぶ。地形の高さなどは関数で受け取る（ctx）。座標は UE の m
import math
import random

from world_districts import Kit, L
from world_town import place, crystal_cluster, Frame

FIELD = {"Past": ("FieldWheat", "WaterPast"), "Present": ("FieldGreen", "WaterPresent"),
         "Future": ("SolarPanel", "FieldGreen"), "Ruins": ("FieldDead", "Dirt")}
DIKE = {"Past": "Dirt", "Present": "Dirt", "Future": "Metal", "Ruins": "Dirt"}


def free(ctx, x, y, r=6.0):
    """家や畑を置いてよい所か（道・川・区画・街の芯・山・ほかの物から離れている）"""
    if math.hypot(x, y) < 188:
        return False
    if ctx["road_dist"](x, y) < 6.0 + r or ctx["river_dist"](x, y) < 16.0 + r:
        return False
    if ctx["district_dist"](x, y) < 8.0 + r:
        return False
    if ctx["edge"](x, y) < 215.0 + r:
        return False
    for ox, oy, orr in ctx["taken"]:
        if math.hypot(x - ox, y - oy) < orr + r:
            return False
    return True


def house(k, era, ctx, x, y, yaw, w, d, rng):
    """斜面に家を建てる（足もとの一番低い所に土台）"""
    zs = [ctx["height"](*L(x, y, yaw, lx, ly)) for lx, ly in ((-w / 2, 0), (w / 2, 0), (-w / 2, d), (w / 2, d), (0, d / 2))]
    z = min(zs)
    if max(zs) - z > 6.0:
        return False
    base = {"Past": "Stone", "Present": "PConcrete", "Future": "MetalDark", "Ruins": "RStoneDark"}[era]
    k.blk(base, *L(x, y, yaw, 0, d / 2), z - 2.0, w, d, 2.0 + (max(zs) - z) * 0, yaw)
    n0 = len(k.bm.verts)
    place(k, era, x, y, yaw, w, d, rng, shop=False)
    k.bm.verts.ensure_lookup_table()
    for v in k.bm.verts[n0:]:
        v.co.z += z
    ctx["taken"].append((x + 0, y + 0, max(w, d) * 0.6))
    return True


def field(k, era, ctx, cx, cy, sx, sy, ang, rng):
    """畑ひとつ（地形に沿った 5m 格子の面を、うね・畦・水を時代ごとに）"""
    top, alt = FIELD[era]
    n, m = max(2, int(sx / 5)), max(2, int(sy / 5))
    paddy = rng.random() < 0.45
    slot = alt if paddy and era in ("Past", "Present") else top
    verts = {}
    bm = k.bm
    idx = k.idx(slot)
    for i in range(n + 1):
        for j in range(m + 1):
            lx, ly = -sx / 2 + sx * i / n, -sy / 2 + sy * j / m
            x, y = L(cx, cy, ang, lx, ly)
            verts[i, j] = bm.verts.new((x, -y, ctx["height"](x, y) + (0.12 if paddy else 0.18)))
    for i in range(n):
        for j in range(m):
            f = bm.faces.new((verts[i, j], verts[i, j + 1], verts[i + 1, j + 1], verts[i + 1, j]))
            f.material_index = idx
    # 畦（ふち）とうね
    z = ctx["height"](cx, cy)
    for s in (-1, 1):
        x, y = L(cx, cy, ang, 0, s * sy / 2)
        k.box(DIKE[era], (x, y, ctx["height"](x, y) + 0.2), (sx, 0.6, 0.45), (0, 0, ang))
        x, y = L(cx, cy, ang, s * sx / 2, 0)
        k.box(DIKE[era], (x, y, ctx["height"](x, y) + 0.2), (0.6, sy, 0.45), (0, 0, ang))
    if era == "Present" and not paddy and rng.random() < 0.5:   # ビニールハウス
        for i in range(int(sy / 9)):
            x, y = L(cx, cy, ang, 0, -sy / 2 + 5 + i * 9)
            k.cyl("PGlass", (x, y, ctx["height"](x, y)), 3.2, 3.2, sx * 0.8, 10, (0, 90, ang))
    if era == "Future" and rng.random() < 0.4:   # 水耕のドーム
        x, y = L(cx, cy, ang, 0, 0)
        k.cyl("Glass", (x, y, ctx["height"](x, y)), min(sx, sy) * 0.35, 1.0, min(sx, sy) * 0.3, 16)
        k.cyl("NeonCyan", (x, y, ctx["height"](x, y) + 0.1), min(sx, sy) * 0.36, min(sx, sy) * 0.36, 0.15, 24)
    if era == "Future" and slot == "SolarPanel":   # 太陽光の架台
        for i in range(int(sx / 6)):
            x, y = L(cx, cy, ang, -sx / 2 + 3 + i * 6, 0)
            k.box("MetalDark", (x, y, ctx["height"](x, y) + 0.6), (0.2, sy * 0.9, 0.2), (0, 0, ang))
    if era == "Ruins" and rng.random() < 0.5:
        x, y = L(cx, cy, ang, rng.uniform(-sx / 3, sx / 3), rng.uniform(-sy / 3, sy / 3))
        crystal_cluster(Frame(k, x, y, 0), 0, 0, ctx["height"](x, y), rng, rng.uniform(0.8, 1.6), out=0)
    if era == "Past" and paddy is False and rng.random() < 0.4:   # 案山子
        x, y = L(cx, cy, ang, rng.uniform(-sx / 3, sx / 3), 0)
        zz = ctx["height"](x, y)
        k.box("Wood", (x, y, zz + 0.9), (0.1, 0.1, 1.8))
        k.box("ClothCream", (x, y, zz + 1.5), (0.1, 1.2, 0.5))
    ctx["taken"].append((cx, cy, max(sx, sy) * 0.55))


def build(era, ctx, seed=97):
    rng = random.Random(seed * 17 + sum(map(ord, era)))
    ctx = dict(ctx)
    ctx["taken"] = list(ctx.get("taken0", []))
    k = Kit()
    houses = 0
    exclude = []
    # 1. 街道沿い（放射の道の先、区画の外）: 30m ごとに半々で、道の両側（正面を道へ）
    for pts, wdt in ctx["roads"][1:]:
        for a, b in zip(pts, pts[1:]):
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            dx, dy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
            ang = math.degrees(math.atan2(dy, dx))
            s = 10.0
            while s < ln - 10:
                for side in (1, -1):
                    if rng.random() < 0.55:
                        w, d = rng.uniform(7, 11), rng.uniform(7, 10)
                        x, y = a[0] + dx * s + (-dy) * side * (wdt / 2 + 3.0), a[1] + dy * s + dx * side * (wdt / 2 + 3.0)
                        cx, cy = x + (-dy) * side * d / 2, y + dx * side * d / 2
                        if free(ctx, cx, cy, max(w, d) * 0.5) and ctx["road_dist"](cx, cy) > 3.0:
                            yaw = ang if side > 0 else ang + 180   # 正面（ローカルの -y）を道へ
                            if house(k, era, ctx, x, y, yaw, w, d, rng):
                                houses += 1
                                exclude.append((cx, cy, 10.0))
                s += rng.uniform(16, 30)
    # 2. 郊外（環状の道の外〜330m）: ゆるい格子に庭付きの家
    for gx in range(-400, 300, 24):
        for gy in range(-400, 400, 24):
            x, y = gx + rng.uniform(-6, 6), gy + rng.uniform(-6, 6)
            r = math.hypot(x, y)
            if not (190 < r < 330) or rng.random() < 0.35:
                continue
            w, d = rng.uniform(7, 11), rng.uniform(7, 10)
            yaw = math.degrees(math.atan2(y, x)) - 90   # 正面を街の中心へ
            if free(ctx, x, y, 8.0) and house(k, era, ctx, x, y, yaw + rng.uniform(-10, 10), w, d, rng):
                houses += 1
                exclude.append((x, y, 12.0))
    # 3. 川沿いの集落（3 か所）: 川へ向けて両岸に
    for hx in (-170.0, 60.0, 250.0):
        for i in range(9):
            side = 1 if i % 2 else -1
            x = hx + (i - 4) * 11.0 + rng.uniform(-2, 2)
            ry = ctx["river_y"](x)
            y = ry + side * (24.0 + rng.uniform(0, 14))
            w, d = rng.uniform(7, 10), rng.uniform(7, 9)
            yaw = 0.0 if side > 0 else 180.0   # 正面（ローカルの -y）を川へ
            if free(ctx, x, y + side * d / 2, 6.0) and house(k, era, ctx, x, y, yaw, w, d, rng):
                houses += 1
                exclude.append((x, y, 12.0))
        # 川辺の小さな船着き場
        x = hx
        ry = ctx["river_y"](x)
        z = ctx["height"](x, ry + 12)
        k.box("Wood" if era != "Future" else "Metal", (x, ry + 11.0, z + 0.3), (3.0, 8.0, 0.25))
    # 4. 東の丘の上の村（丘の頂 -40, 520 のまわり。目印の塔の場所はさける）
    for i in range(16):
        a = 360.0 * i / 16 + rng.uniform(-8, 8)
        rr = rng.uniform(18, 46)
        x, y = L(-40.0, 500.0, a, rr, 0)
        if math.hypot(x + 40, y - 560) < 14:
            continue
        w, d = rng.uniform(6, 9), rng.uniform(6, 9)
        if free(ctx, x, y, 5.0) and house(k, era, ctx, x, y, a - 90, w, d, rng):
            houses += 1
            exclude.append((x, y, 10.0))
    # 5. 畑と田んぼ（330〜560m、空いている所）。ところどころに農家
    fields = 0
    for gx in range(-660, 460, 46):
        for gy in range(-640, 660, 40):
            x, y = gx + rng.uniform(-8, 8), gy + rng.uniform(-8, 8)
            r = math.hypot(x, y)
            if not (300 < r < 640) or rng.random() < 0.25:
                continue
            sx, sy = rng.uniform(26, 38), rng.uniform(18, 30)
            ang = rng.uniform(-12, 12) + rng.choice((0, 90))
            if free(ctx, x, y, max(sx, sy) * 0.55):
                hz = [ctx["height"](*L(x, y, ang, lx, ly)) for lx, ly in ((-sx / 2, -sy / 2), (sx / 2, sy / 2), (sx / 2, -sy / 2), (-sx / 2, sy / 2))]
                if max(hz) - min(hz) > 5.0:
                    continue
                field(k, era, ctx, x, y, sx, sy, ang, rng)
                fields += 1
                exclude.append((x, y, max(sx, sy) * 0.6))
                if rng.random() < 0.18:
                    fx, fy = L(x, y, ang, sx / 2 + 8, 0)
                    if free(ctx, fx, fy, 6.0) and house(k, era, ctx, fx, fy, ang + 90, rng.uniform(8, 11), rng.uniform(7, 9), rng):
                        houses += 1
                        exclude.append((fx, fy, 10.0))
    return k, houses, fields, exclude


def far_land(era, X0, X1, Y0, Y1, rng_seed=5):
    """外周の山の向こう: 遠い山並み（地形の外に 3km 四方の低い起伏）と、遠景の村の箱の並び（低い作り）"""
    rng = random.Random(rng_seed + sum(map(ord, era)))
    k = Kit()
    ground = "Ground" + era
    # 地形のまわりに、4 枚の大きな起伏（山の外側）
    span = 1600.0
    step = 80.0
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    verts = {}
    n = int(2 * span / step)
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = cx - span + i * step, cy - span + j * step
            inside = X0 + 60 < x < X1 - 60 and Y0 + 60 < y < Y1 - 60
            edge = max(X0 - x, x - X1, Y0 - y, y - Y1, 0.0)
            h = -300.0 if inside else 40.0 + 120.0 * math.sin(x / 210.0) * math.cos(y / 260.0) + 60.0 * rng.random() - edge * 0.02
            verts[i, j] = k.bm.verts.new((x, -y, h))
    idx = k.idx(ground)
    for i in range(n):
        for j in range(n):
            x, y = cx - span + (i + 0.5) * step, cy - span + (j + 0.5) * step
            if X0 + 60 < x < X1 - 60 and Y0 + 60 < y < Y1 - 60:
                continue
            f = k.bm.faces.new((verts[i, j], verts[i, j + 1], verts[i + 1, j + 1], verts[i + 1, j]))
            f.material_index = idx
    return k
