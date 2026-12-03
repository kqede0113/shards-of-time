# 1.4km のマップ全体を、中心から外へ密度を下げながら埋める（2026-12-02 r14-2）
#   郊外の家（環状の道の外〜330m）、330〜560m の畑・田んぼと農家、川沿いの集落、街道沿いの家並み、東の丘の上の村、
#   外周の山の向こうの遠い山並みと遠景の村。4 時代それぞれの姿（家は world_town.place の時代ごとの作り）
#   畑: 過去 = 麦畑と田んぼ／現代 = 田んぼとビニールハウス／未来 = 水耕のドームと太陽光の畑／廃墟 = 荒れた畑と結晶
#   build_world.py から呼ぶ。地形の高さなどは関数で受け取る（ctx）。座標は UE の m
import math

from mathutils import Vector
import random

from world_districts import Kit, L
from world_town import place, crystal_cluster, Frame

# 時代ごとの作付け（重み）。区画ごとに選んで、田畑の模様を変える（テクスチャは tools/textures/make_field_textures.py）
CROPS = {"Past": (("FieldWheat", 35), ("FieldPaddy", 35), ("FieldVeg", 15), ("FieldSoil", 15)),
         "Present": (("FieldPaddy", 50), ("FieldVeg", 20), ("FieldSoil", 15), ("FieldWheat", 15)),
         "Future": (("SolarPanel", 45), ("FieldHydro", 40), ("FieldVeg", 15)),
         "Ruins": (("FieldDead", 70), ("FieldSoil", 30))}
DIKE = {"Past": "Dirt", "Present": "Dirt", "Future": "Metal", "Ruins": "Dirt"}


def free(ctx, x, y, r=6.0):
    """家や畑を置いてよい所か（道・川・区画・街の芯・山・ほかの物から離れている）"""
    if math.hypot(x, y) < 188:
        return False
    if ctx["road_dist"](x, y) < 6.0 + r or ctx["river_dist"](x, y) < 16.0 + r:
        return False
    if ctx["district_dist"](x, y) < 8.0 + r:
        return False
    if ctx["edge"](x, y) < 190.0 + r:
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
    names, weights = zip(*CROPS[era])
    slot = rng.choices(names, weights)[0]
    paddy = slot == "FieldPaddy"
    n, m = max(2, int(sx / 5)), max(2, int(sy / 5))
    bm = k.bm
    idx = k.idx(slot)
    didx = k.idx(DIKE[era])
    off = 0.12 if paddy else 0.18
    # r20: ゆるい棚田。畑を 5m 四方のます目に分け、ます目ごとに平ら（四隅の地面のいちばん高い所 + 少し）にして、
    #   ます目の縁から地面まで土の段を立てる（段は傾き × 5m 以下。帯で分けると横の傾きで浮いた板に見えたので、ます目に）
    ey = L(0.0, 0.0, ang, 0.0, 1.0)
    ex = L(0.0, 0.0, ang, 1.0, 0.0)
    lxs = [-sx / 2 + sx * ii / n for ii in range(n + 1)]
    lys = [-sy / 2 + sy * jj / m for jj in range(m + 1)]
    hc = {}
    for ii in range(n):
        for jj in range(m):
            zs = [ctx["height"](*L(cx, cy, ang, lx, ly)) for lx in (lxs[ii], lxs[ii + 1]) for ly in (lys[jj], lys[jj + 1])]
            hc[ii, jj] = math.ceil((max(zs) + off) / 1.0) * 1.0 + off   # r21: 1m 刻みにそろえて、畦ごとの段差を目で分かるように
    hj = [max(hc[ii, jj] for ii in range(n)) for jj in range(m)]   # 帯ごとの高さ（麦の箱など）

    def H(x, y):
        """畑の中の点の高さ（その点のあるます目の平らな面）"""
        lx = (x - cx) * ex[0] + (y - cy) * ex[1]
        ly = (x - cx) * ey[0] + (y - cy) * ey[1]
        ii = min(n - 1, max(0, int((lx + sx / 2) / sx * n)))
        jj = min(m - 1, max(0, int((ly + sy / 2) / sy * m)))
        return hc[ii, jj] - off

    def V(lx, ly, z):
        x, y = L(cx, cy, ang, lx, ly)
        return bm.verts.new((x, -y, z))

    for ii in range(n):
        for jj in range(m):
            z = hc[ii, jj]
            c = [(lxs[ii], lys[jj]), (lxs[ii + 1], lys[jj]), (lxs[ii + 1], lys[jj + 1]), (lxs[ii], lys[jj + 1])]
            top = [V(lx, ly, z) for lx, ly in c]
            for v, (lx, ly) in zip(top, c):
                k.uv_over[v] = (lx / 2.0, ly / 2.0)
            f = bm.faces.new(top)
            f.material_index = idx
            out_dir = ((0.0, -1.0), (1.0, 0.0), (0.0, 1.0), (-1.0, 0.0))   # 辺 a の外向き（畑のローカル）
            los = []
            for a in range(4):   # 縁の土の段（畑岸）。r21: 垂直の壁ではなく外へ寝かせた斜面にして、歩いて上り下りできるように（44.77 度未満）
                (lx0, ly0), (lx1, ly1) = c[a], c[(a + 1) % 4]
                ox, oy = out_dir[a]
                lo = []
                for lx, ly in ((lx0, ly0), (lx1, ly1)):
                    g0 = ctx["height"](*L(cx, cy, ang, lx, ly))
                    drop = max(0.3, z - (g0 + off * 0.5))
                    run = max(1.5, drop * 1.25)   # 傾きは atan(1/1.25) = 38.7 度まで
                    # r22: 斜面の下端は、外側と縁の地面の低い方より 30cm 下まで（地面がくぼんだ所で斜面が浮いてひさしになり、
                    #   キャラがその下に入り込んで動けなくなった）。下げた分だけ外へも伸ばして、傾きを保つ
                    for _ in range(2):
                        px_, py_ = lx + ox * run, ly + oy * run
                        g = ctx["height"](*L(cx, cy, ang, px_, py_))
                        lo_z = min(g, g0, z - 0.25) - 0.3
                        run = max(1.5, (z - lo_z) * 1.25)
                    px_, py_ = lx + ox * run, ly + oy * run
                    lo.append(V(px_, py_, lo_z))
                # r22: 四隅の高さがそろわない四角形は、三角形に割ると片方が下を向くことがあった（当たり判定をすり抜けて畑の縁の下に挟まった）。
                #   三角形 2 枚で作り、1 枚ずつ表を上に（r21: 裏返しだと当たり判定が天井になり、上れなかった）
                # 表の向きは「外向きかつ上向き」で決める（壁に近い面は上向きだけでは決まらず、内側を向いた面を外からすり抜けた）
                owx, owy = L(0.0, 0.0, ang, ox, oy)
                expect = Vector((owx, -owy, 0.8))
                for tri in ((top[a], top[(a + 1) % 4], lo[1]), (top[a], lo[1], lo[0])):
                    w = bm.faces.new(tri)
                    w.normal_update()
                    if w.normal.dot(expect) < 0:
                        w.normal_flip()
                    w.material_index = didx
                los.append((lo, expect))
            for a in range(4):   # r22: 角のすき間（隣り合う 2 辺の斜面のあいだ）をふさぐ。キャラが落ち込んで動けなくなった
                # 三角 1 枚だと斜めの向きの傾きが 48.5 度になって上れなかったので、角から斜め外へ点を足して 2 枚に（斜めも 38.7 度）
                b_ = (a + 1) % 4
                tc = top[b_]
                pa, pb = los[a][0][1], los[b_][0][0]
                (lxc, lyc) = c[b_]
                oxa, oya = out_dir[a]
                oxb, oyb = out_dir[b_]
                dx_, dy_ = (oxa + oxb) / math.sqrt(2), (oya + oyb) / math.sqrt(2)
                lz = min(pa.co.z, pb.co.z)
                run_ = (tc.co.z - lz) * 1.25
                pd = V(lxc + dx_ * run_, lyc + dy_ * run_, lz)
                exp_c = los[a][1] + los[b_][1]
                for tri in ((tc, pa, pd), (tc, pd, pb)):
                    w = bm.faces.new(tri)
                    w.normal_update()
                    if w.normal.dot(exp_c) < 0:
                        w.normal_flip()
                    w.material_index = didx
    # r22: 作物そのもの（稲の株・麦の穂・葉物の玉・枯れた茎・水耕の葉）は UE で HISM で並べる（tools/unreal/place_crops.py）。
    #   そのために畑の場所・向き・ます目の高さ（地面の面、cm）・種類を placements.json の "fields" に書く
    ctx.setdefault("fields_out", []).append({"era": era, "slot": slot, "c": [round(cx * 100), round(cy * 100)], "s": [round(sx * 100), round(sy * 100)],
                                             "ang": round(ang, 2), "n": n, "m": m,
                                             "z": [[round(hc[ii, jj] * 100) for jj in range(m)] for ii in range(n)]})
    # r16 / r20: 立体のうね・作物。棚田のます目ごとに、そのます目の高さで置く（長い箱を ます目の幅に切る）
    cw = sx / n

    def row_boxes(slot_, ly, dz, sy_, sz_, rot=(0.0, 0.0, 0.0)):
        jj = min(m - 1, max(0, int((ly + sy / 2) / sy * m)))
        for ii in range(n):
            x, y = L(cx, cy, ang, (lxs[ii] + lxs[ii + 1]) / 2, ly)
            k.box(slot_, (x, y, hc[ii, jj] - off + dz), (cw - 0.3, sy_, sz_), (rot[0], rot[1], ang + rot[2]))

    if slot in ("FieldVeg", "FieldSoil", "FieldHydro"):
        step = 0.9 if slot != "FieldHydro" else 1.6
        hh = 0.22 if slot != "FieldHydro" else 0.5
        for i in range(int((sy - 1.2) / step)):
            ly = -sy / 2 + 0.6 + (i + 0.5) * step
            # うね（土の盛り上がり）。r22: 葉物の畑のうねも土の色にして、葉は UE の葉物の列（HISM）で立体に
            row_boxes("FieldSoil" if slot != "FieldHydro" else "Metal", ly, off + hh / 2, step * 0.45, hh)
    # r22: 麦の 80cm の板と、稲の列の箱はやめた（平板に見えた）。株は UE の HISM（place_crops.py）
    elif slot == "SolarPanel":   # 傾いたパネルの列
        for i in range(int((sy - 2) / 4.0)):
            row_boxes("SolarPanel", -sy / 2 + 2.0 + i * 4.0, 1.1, 2.4, 0.08, (25.0, 0.0, 0.0))
    # あぜ: ます目の縁の土の段がそのままあぜになる（r20）
    if era == "Present" and slot in ("FieldVeg", "FieldSoil") and rng.random() < 0.5:   # ビニールハウス
        for i in range(int(sy / 9)):
            x, y = L(cx, cy, ang, 0, -sy / 2 + 5 + i * 9)
            k.cyl("PGlass", (x, y, H(x, y)), 3.2, 3.2, sx * 0.8, 10, (0, 90, ang))
    if era == "Future" and rng.random() < 0.4:   # 水耕のドーム
        x, y = L(cx, cy, ang, 0, 0)
        k.cyl("Glass", (x, y, H(x, y)), min(sx, sy) * 0.35, 1.0, min(sx, sy) * 0.3, 16)
        k.cyl("NeonCyan", (x, y, H(x, y) + 0.1), min(sx, sy) * 0.36, min(sx, sy) * 0.36, 0.15, 24)
    if era == "Future" and slot == "SolarPanel":   # 太陽光の架台
        for i in range(int(sx / 6)):
            x, y = L(cx, cy, ang, -sx / 2 + 3 + i * 6, 0)
            k.box("MetalDark", (x, y, H(x, y) + 0.6), (0.2, sy * 0.9, 0.2), (0, 0, ang))
    if era == "Ruins" and rng.random() < 0.5:
        x, y = L(cx, cy, ang, rng.uniform(-sx / 3, sx / 3), rng.uniform(-sy / 3, sy / 3))
        crystal_cluster(Frame(k, x, y, 0), 0, 0, H(x, y), rng, rng.uniform(0.8, 1.6), out=0)
    if era == "Past" and paddy is False and rng.random() < 0.4:   # 案山子
        x, y = L(cx, cy, ang, rng.uniform(-sx / 3, sx / 3), 0)
        zz = H(x, y)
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
    for gx in range(-680, 480, 44):
        for gy in range(-660, 680, 36):
            x, y = gx + rng.uniform(-5, 5), gy + rng.uniform(-5, 5)
            r = math.hypot(x, y)
            if not (280 < r < 680) or rng.random() < 0.1:
                continue
            sx, sy = rng.uniform(32, 44), rng.uniform(24, 34)
            ang = rng.uniform(-12, 12) + rng.choice((0, 90))
            if free(ctx, x, y, max(sx, sy) * 0.55):
                hz = [ctx["height"](*L(x, y, ang, lx, ly)) for lx, ly in ((-sx / 2, -sy / 2), (sx / 2, sy / 2), (sx / 2, -sy / 2), (-sx / 2, sy / 2))]
                if max(hz) - min(hz) > 14.0:   # r20: 棚田にするので、少し急な所まで
                    continue
                field(k, era, ctx, x, y, sx, sy, ang, rng)
                fields += 1
                exclude.append((x, y, max(sx, sy) * 0.6))
                if rng.random() < 0.18:
                    fx, fy = L(x, y, ang, sx / 2 + 8, 0)
                    if free(ctx, fx, fy, 6.0) and house(k, era, ctx, fx, fy, ang + 90, rng.uniform(8, 11), rng.uniform(7, 9), rng):
                        houses += 1
                        exclude.append((fx, fy, 10.0))
    trees = forest_points(era, ctx, rng)
    return k, houses, fields, exclude, trees


FOREST_DENS = {"Past": 1.0, "Present": 0.85, "Future": 0.45, "Ruins": 0.7}


def _hash_noise(x, y, s, seed):
    """なめらかな値ノイズ（森の塊の形）"""
    def h(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 1274126177) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    fx, fy = x / s, y / s
    i, j = math.floor(fx), math.floor(fy)
    tx, ty = fx - i, fy - j
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    a = h(i, j) * (1 - tx) + h(i + 1, j) * tx
    b = h(i, j + 1) * (1 - tx) + h(i + 1, j + 1) * tx
    return a * (1 - ty) + b * ty


def forest_points(era, ctx, rng, step=6.5):
    """森: 山すそと外周（街の中心から 400m より外、縁の山の中腹まで）に、ノイズで塊にした木の位置
    戻り値 [(x, y, z, 大きさ, 向き)]（m）。UE では PCG で木を置く（setup_world_pcg.py）"""
    pts = []
    dens = FOREST_DENS[era]
    x = -900.0
    while x < 500.0:
        y = -700.0
        while y < 700.0:
            px, py = x + rng.uniform(-2.5, 2.5), y + rng.uniform(-2.5, 2.5)
            y += step
            e = ctx["edge"](px, py)
            r = math.hypot(px, py)
            if e < 25.0 or (r < 330.0 and e > 260.0):   # r16: 森を増やす（郊外の外 330m から）
                continue
            near_edge = max(0.0, 1.0 - max(e - 60.0, 0.0) / 240.0)     # 山すそほど濃く
            n = 0.65 * _hash_noise(px, py, 70.0, 3) + 0.35 * _hash_noise(px, py, 23.0, 4)
            h0 = ctx["height"](px, py)
            slope = (abs(ctx["height"](px + 6.0, py) - h0) + abs(ctx["height"](px, py + 6.0) - h0)) / 12.0
            # r20: 斜面ほど森を濃く（うねりの斜面に森が沿う）
            if n < 0.56 - 0.30 * near_edge - 0.12 * (dens - 0.5) - 0.12 * min(1.0, slope / 0.25):
                continue
            if rng.random() > dens:
                continue
            if ctx["road_dist"](px, py) < 9.0 or ctx["river_dist"](px, py) < 14.0 or ctx["district_dist"](px, py) < 10.0:
                continue
            if any(math.hypot(px - ox, py - oy) < orr + 3.0 for ox, oy, orr in ctx["taken"]):
                continue
            z = ctx["height"](px, py)
            if abs(ctx["height"](px + 4.0, py) - z) > 3.2 or abs(ctx["height"](px, py + 4.0) - z) > 3.2:
                continue   # 崖には生やさない
            pts.append((px, py, z, rng.uniform(0.75, 1.25), rng.uniform(0, 360)))
        x += step
    return pts


def far_land(era, X0, X1, Y0, Y1, rng_seed=5, edge_h=None):
    """外周の山の向こう（r14-2 改）: 縁の山より低い丘から、1〜3km 先で 400〜700m の山並みへ上がる。世界の端を見せない
    スロット: 低い所 Ground<時代>、草地 Meadow<時代>、高い所と急な所 Rock<時代>"""
    rng = random.Random(rng_seed + sum(map(ord, era)))
    k = Kit()
    span = 3600.0
    step = 50.0   # r16: 地形の縁とつながるよう細かく
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    verts = {}
    hgt = {}
    n = int(2 * span / step)
    for i in range(n + 1):
        for j in range(n + 1):
            x, y = cx - span + i * step, cy - span + j * step
            inside = X0 < x < X1 and Y0 < y < Y1   # 地形の外だけに面を張る。内側の頂点は下げて、縁の山（地形の端で 99m 以上）の下に隠す
            edge = max(X0 - x, x - X1, Y0 - y, y - Y1, 0.0)
            ridge = 0.55 * _hash_noise(x, y, 900.0, 21) + 0.3 * _hash_noise(x, y, 380.0, 22) + 0.15 * _hash_noise(x, y, 150.0, 23)
            # r19: 近くの丘に起伏を足す（のっぺりして見えた）。大きなうねり + 中くらいの丘 + 小さな凹凸
            roll = 26.0 * math.sin(x / 330.0) * math.cos(y / 410.0) + 22.0 * (_hash_noise(x, y, 180.0, 31) - 0.5) + 8.0 * (_hash_noise(x, y, 60.0, 32) - 0.5) + 3.0 * rng.random()
            if edge_h is not None and not inside:
                # r16: 地形の縁の山の高さから始めて、外へ 300〜550m かけてなだらかに下りる（四角い盆地に見せない）
                hb = edge_h(min(max(x, X0), X1), min(max(y, Y0), Y1)) + 1.0   # r17: 縁より少し上で重ねる
                w = 300.0 + 250.0 * _hash_noise(x, y, 420.0, 25)
                s_ = min(1.0, edge / w)
                s_ = s_ * s_ * (3 - 2 * s_)
                near = hb * (1 - s_) + (12.0 + roll) * s_
            else:
                near = max(-10.0, 88.0 - edge * 0.07) + roll
            t = min(1.0, max(0.0, (edge - 700.0) / 1500.0))
            t = t * t * (3 - 2 * t)
            far = 120.0 + 620.0 * ridge ** 1.3
            if inside:
                h = -300.0
            else:
                h = near * (1 - t) + far * t
            hgt[i, j] = h
            verts[i, j] = k.bm.verts.new((x, -y, h))
    slots = [k.idx("Ground" + era), k.idx("Meadow" + era), k.idx("Rock" + era)]
    for i in range(n):
        for j in range(n):
            x, y = cx - span + (i + 0.5) * step, cy - span + (j + 0.5) * step
            if X0 < x < X1 and Y0 < y < Y1:
                continue
            if edge_h is not None and X0 - step < x < X1 + step and Y0 - step < y < Y1 + step:
                continue   # r17: 縁のすぐ外の 1 列は、下の「つなぎの帯」で張る
            f = k.bm.faces.new((verts[i, j], verts[i, j + 1], verts[i + 1, j + 1], verts[i + 1, j]))
            zs = (hgt[i, j], hgt[i, j + 1], hgt[i + 1, j + 1], hgt[i + 1, j])
            slope = (max(zs) - min(zs)) / step
            f.material_index = slots[0]   # 面ごとの岩の塗り分けは遠くで市松に見えたので、草だけ（山の陰影で見せる）
    if edge_h is not None:
        collar(k, slots[0], hgt, cx - span, cy - span, step, X0, X1, Y0, Y1, edge_h)
    return k


def collar(k, slot, hgt, gx0, gy0, step, X0, X1, Y0, Y1, edge_h, res=5.0):
    """r17: 地形の縁（5m ごとの稜線の高さちょうど）と、遠景の 1 列外の格子（step 外）を、5m ごとの帯でつなぐ。
    50m の格子だけだと、縁のくぼみで遠景の端と稜線のあいだに窓が開き、鳥瞰で白い筋に見えた"""
    def grid_h(x, y):
        fi, fj = (x - gx0) / step, (y - gy0) / step
        i0, j0 = int(math.floor(fi)), int(math.floor(fj))
        ti, tj = fi - i0, fj - j0
        a = hgt[i0, j0] * (1 - ti) + hgt[i0 + 1, j0] * ti
        b = hgt[i0, j0 + 1] * (1 - ti) + hgt[i0 + 1, j0 + 1] * ti
        return a * (1 - tj) + b * tj

    def strip(pts_in, pts_out):
        vi = [k.bm.verts.new((x, -y, z)) for x, y, z in pts_in]
        vo = [k.bm.verts.new((x, -y, z)) for x, y, z in pts_out]
        for a in range(len(vi) - 1):
            f = k.bm.faces.new((vi[a], vi[a + 1], vo[a + 1], vo[a]))
            f.material_index = slot
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()

    sides = []
    n = int(round((Y1 - Y0) / res))
    ys = [Y0 + i * res for i in range(n + 1)]
    sides.append(([(X0, y, edge_h(X0 + 0.05, y) - 0.3) for y in ys], [(X0 - step, y, grid_h(X0 - step, y)) for y in ys]))
    sides.append(([(X1, y, edge_h(X1 - 0.05, y) - 0.3) for y in ys], [(X1 + step, y, grid_h(X1 + step, y)) for y in ys]))
    n = int(round((X1 - X0) / res))
    xs = [X0 + i * res for i in range(n + 1)]
    sides.append(([(x, Y0, edge_h(x, Y0 + 0.05) - 0.3) for x in xs], [(x, Y0 - step, grid_h(x, Y0 - step)) for x in xs]))
    sides.append(([(x, Y1, edge_h(x, Y1 - 0.05) - 0.3) for x in xs], [(x, Y1 + step, grid_h(x, Y1 + step)) for x in xs]))
    for a, b in sides:
        strip(a, b)
    # 角の 4 つ（縁の角と、格子の 3 点）
    for (xc, yc, sx, sy) in ((X0, Y0, -1, -1), (X0, Y1, -1, 1), (X1, Y0, 1, -1), (X1, Y1, 1, 1)):
        p = [(xc, yc, edge_h(xc - sx * 0.05, yc - sy * 0.05) - 0.3), (xc + sx * step, yc, grid_h(xc + sx * step, yc)),
             (xc + sx * step, yc + sy * step, grid_h(xc + sx * step, yc + sy * step)), (xc, yc + sy * step, grid_h(xc, yc + sy * step))]
        vs = [k.bm.verts.new((x, -y, z)) for x, y, z in p]
        f = k.bm.faces.new(vs)
        f.material_index = slot
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()


def add_skirt(ob, depth=-60.0):
    """地形の外周の辺を下へ伸ばして、縁の山の外側に壁（スカート）を付ける（r15: 遠景の地面とのすき間から空が見えていた）
    ob はメッシュのオブジェクト（座標は m）。外側の壁は外を向く"""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    edges = [e for e in bm.edges if e.is_boundary]
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    ret = bmesh.ops.extrude_edge_only(bm, edges=edges)
    for v in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z = depth
        # r17: 壁を外へ 40m 広げて斜めにする（遠景の地面とのつなぎ目の後ろに必ず岩が来るように。白い隙間が見えていた）
        if abs(v.co.x - x0) < 0.5:
            v.co.x -= 40.0
        elif abs(v.co.x - x1) < 0.5:
            v.co.x += 40.0
        if abs(v.co.y - y0) < 0.5:
            v.co.y -= 40.0
        elif abs(v.co.y - y1) < 0.5:
            v.co.y += 40.0
    bm.normal_update()
    for f in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMFace)]:
        c = f.calc_center_median()
        if f.normal.x * c.x + f.normal.y * c.y < 0:   # 外（中心から離れる向き）を向かせる。中心は原点の近く
            f.normal_flip()
        f.material_index = 1   # 岩
        f.smooth = False       # r17: なめらかにすると上の日なたの面と法線が混ざり、壁が白く光って隙間に見えた
        uvl = bm.loops.layers.uv.active
        if uvl:   # 縦に伸びた縞にならないよう、横（x+y）と高さで UV を張り直す（地形と同じ 8m で 1）
            for lp in f.loops:
                lp[uvl].uv = ((lp.vert.co.x + lp.vert.co.y) / 8.0, lp.vert.co.z / 8.0)
    bm.to_mesh(ob.data)
    bm.free()
    return len(edges)
