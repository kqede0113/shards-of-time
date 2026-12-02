# 刻見の街を、歩いて探索できる広さに広げる（オープンワールドの土台。2026-12-02）
#
# 使い方（リポジトリ直下で。開いている Blender には触らない）:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/blender/build_world.py
#
# 出力（Art/Export/World/）:
#   SM_World_Terrain.fbx   地形 1.4km × 1.4km（UE の x -900〜+500m、y -700〜+700m）。マテリアルのスロット: Ground（平地・丘）/ Rock（急な斜面・外周の山）
#   SM_World_Roads.fbx     道（地形に沿わせる）。スロット: Road
#   SM_Land_<場所>_<時代>.fbx  目印の建物（北の丘の塔、南の給水塔、西の門）を時代ごとに。スロットは時代の色の名前
#   placements.json        道の線（UE の cm、高さ付き。UE の PCG が道沿いに建物を置くスプラインになる）、目印の置き場所、
#                          （参考）道沿いの区画の計算（UE では使わない。PCG に置き換えた）
#
# 決まり:
#   - 4つの時代は同じ土地に重なる。地形と道の形は共通で、マテリアルだけ時代ごとに替える（UE 側）
#   - 街の真ん中（塔広場と時計台通り、x -250〜+100m、y -90〜+90m）は平らなまま、今の地面のすぐ下（-5cm）
#   - 丘は道から離れたところだけ盛り上がる（道と区画は平ら）。外周 200m は山になって、歩いて出られない（傾き 45 度より急）
#   - Blender は Z 上・メートル。UE に入ると Y が反転する（UE_y = -Blender_y）。ここでは UE の座標で考えて、最後に y を反転して作る
import bpy
import bmesh
import json
import math
import os
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "Export", "World")
os.makedirs(OUT, exist_ok=True)
X0, X1, Y0, Y1 = -900.0, 500.0, -700.0, 700.0
STEP = 5.0   # 段の崖のため 10m → 5m（r13）

# ------------------------------------------------------------------ 道（UE の座標、m）: (点の列, 幅)
# 配置は docs/map_craft_plan_20261202.png（2026-12-02）に合わせる。図の北 = UE の +X、図の東 = UE の +Y、図の南 = 時計塔の通りの向き（-X）
#   A 塔の広場（中心）、B 時計塔の通り（-X へ）、C 南＝鐘楼と駅（-300, 0）、D 西＝水車と川（0, -215）、E 北＝書庫と高校（235, 0）、F 東＝石の環と公園（0, 228）
#   環状の道は時計塔から半径 150m の円。4本の放射路の先に必ず時計塔のシルエットが見える
RING_R = 150.0
RING = [(RING_R * math.cos(2 * math.pi * k / 32), RING_R * math.sin(2 * math.pi * k / 32)) for k in range(33)]
ROADS = [
    (RING, 7.0),                                                                       # 環状の道（半径 150m）。r13 で道を細く（9 → 7m）
    ([(-190, 0), (-300, 0), (-500, 0), (-860, 0)], 9.0),                               # 南の放射路（時計塔の通りの先、C 鐘楼と駅 → 南の峠）
    ([(RING_R, 0), (235, 0), (300, 0), (440, 30)], 7.0),                               # 北の放射路（E 書庫と高校 → 北の見晴らし）
    ([(0, RING_R), (0, 228), (0, 330), (-40, 520)], 7.0),                              # 東の放射路（F 石の環と公園 → 東の丘）
    ([(0, -RING_R), (0, -215), (0, -420), (-140, -520)], 7.0),                         # 西の放射路（D 水車と川、川を橋で渡る）
]
# 地区の平らな広場（中心 x, y、半径 m）。建物は置きすぎない（外は余白と寄り道）
DISTRICTS = {"C": (-300.0, 0.0, 60.0), "D": (0.0, -215.0, 55.0), "E": (235.0, 0.0, 55.0), "F": (0.0, 228.0, 65.0)}
# 川（西）: x に沿って流れる。幅 18m、底は -3m、水面は -1.2m
RIVER_W = 18.0


def river_y(x):
    return -333.0 + 25.0 * math.sin(x / 80.0)


def river_dist(x, y):
    return abs(y - river_y(x))


def district_dist(x, y):
    return min(math.hypot(x - cx, y - cy) - r for cx, cy, r in DISTRICTS.values())


TOWN = (-250.0, 100.0, -90.0, 90.0)


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def road_dist(x, y):
    d = 1e9
    for pts, w in ROADS:
        for a, b in zip(pts, pts[1:]):
            d = min(d, seg_dist(x, y, a[0], a[1], b[0], b[1]) - w / 2)
    return max(0.0, d)


def town_dist(x, y):
    dx = max(TOWN[0] - x, 0.0, x - TOWN[1])
    dy = max(TOWN[2] - y, 0.0, y - TOWN[3])
    return math.hypot(dx, dy)


def hash2(i, j):
    n = (i * 374761393 + j * 668265263) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(x, y):
    i, j = math.floor(x), math.floor(y)
    fx, fy = x - i, y - j
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b, c, d = hash2(i, j), hash2(i + 1, j), hash2(i, j + 1), hash2(i + 1, j + 1)
    return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy


def smooth(e0, e1, v):
    t = max(0.0, min(1.0, (v - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world_terraces as WTR   # 段々の街（r13）: 最上段 0m、段 -7 / -14m、外は -21m の目安で区画と川の谷へ


def height(x, y):
    c = WTR.core_level(x, y, WTR.SHIFT)
    if c is not None:
        return c - 0.05
    base = WTR.level(x, y, river_y)
    hills = 14.0 * vnoise(x / 140.0, y / 140.0) + 5.0 * vnoise(x / 45.0 + 7, y / 45.0 + 3) - 4.0
    hills = max(0.0, hills)
    amp = smooth(12.0, 70.0, road_dist(x, y)) * smooth(10.0, 80.0, town_dist(x, y)) * smooth(5.0, 50.0, max(0.0, district_dist(x, y)))
    edge = min(x - X0, X1 - x, y - Y0, Y1 - y)
    mountain = 0.0 if edge > 200 else ((200.0 - edge) / 200.0) ** 1.7 * 160.0 * (0.75 + 0.5 * vnoise(x / 90.0, y / 90.0))
    # 東の丘（目印の塔を置く）
    hill_n = 22.0 * math.exp(-((x + 40) ** 2 + (y - 520) ** 2) / (2 * 70.0 ** 2))
    # r20: 盆地の底のうねり（楓さん「もうちょい起伏があっても良さそう」）。大きな波 2 つ（260m・110m）で高さ ±13m、傾き 12 度以内。
    #   町の芯（段々の街）と区画の広場は平らに残し、川のそばは谷になるよう小さく（川は谷の底を流れる）
    roll = 18.0 * (vnoise(x / 260.0 + 3.1, y / 260.0 - 1.7) - 0.5) + 8.0 * (vnoise(x / 110.0 - 5.3, y / 110.0 + 2.9) - 0.5)
    roll_amp = smooth(240.0, 330.0, math.hypot(x, y)) * smooth(30.0, 110.0, town_dist(x, y)) * smooth(10.0, 70.0, max(0.0, district_dist(x, y)))   # 段々の街の家並み（半径 232m まで、WTR.level で建つ）にはかけない * (0.15 + 0.85 * smooth(25.0, 140.0, river_dist(x, y)))
    roll = roll * roll_amp + 6.0 * roll_amp * smooth(25.0, 140.0, river_dist(x, y))   # 川から離れるほど少し高く（谷の形）
    h = base - 0.05 + hills * amp + mountain + hill_n * smooth(6.0, 30.0, road_dist(x, y) + 6) + roll
    # 川を掘る（土手はなだらかに）。山の中は掘らない
    if mountain < 5.0:
        rd = river_dist(x, y)
        if rd < RIVER_W / 2 + 34.0:
            # r20: 川岸は 30m かけてなだらかに川底へ（うねりで岸が高くなった所で、崖のように切れないように）
            bed = base - 3.0 + 3.0 * smooth(RIVER_W / 2, RIVER_W / 2 + 6.0, rd)
            t = smooth(RIVER_W / 2 + 4.0, RIVER_W / 2 + 34.0, rd)
            h = min(h, bed * (1.0 - t) + h * t)
    return h


def road_height(x, y):
    """道の高さ: 川の上は橋（地面が下がっても、道は 0.4m の高さを保つ）"""
    h = height(x, y)
    if river_dist(x, y) < RIVER_W / 2 + 14.0:
        h = max(h, WTR.level(x, y, river_y) + 0.4)
    return h


def new_obj(name, bm, slots):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, ob.name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# ------------------------------------------------------------------ 地形
nx, ny = int((X1 - X0) / STEP), int((Y1 - Y0) / STEP)
bm = bmesh.new()
uv = bm.loops.layers.uv.new()
verts = {}
for i in range(nx + 1):
    for j in range(ny + 1):
        x, y = X0 + i * STEP, Y0 + j * STEP
        verts[i, j] = bm.verts.new((x, -y, height(x, y)))
rock_faces = 0
for i in range(nx):
    for j in range(ny):
        quad = [verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]]
        f = bm.faces.new(quad[::-1])   # y を反転したので、表を上に向けるため逆順
        zs = [v.co.z for v in quad]
        slope = (max(zs) - min(zs)) / STEP
        cx_, cy_ = X0 + (i + 0.5) * STEP, Y0 + (j + 0.5) * STEP
        if slope > 0.55 or min(zs) > 45.0:
            f.material_index = 1
            rock_faces += 1
        else:
            # r14-2: 草 / 乾いた草地 / 土 に塗り分ける（道の路肩・川岸・土の斑・山すその草地）
            dn = vnoise(cx_ / 38.0 + 11, cy_ / 38.0 - 5)
            mn = vnoise(cx_ / 150.0 - 3, cy_ / 150.0 + 9) + 0.25 * vnoise(cx_ / 40.0, cy_ / 40.0)
            if road_dist(cx_, cy_) < 7.0 or river_dist(cx_, cy_) < RIVER_W / 2 + 6.0 or dn > 0.78 or slope > 0.38:
                f.material_index = 2
            elif mn > 0.78 or min(zs) > 25.0:
                f.material_index = 3
        for loop in f.loops:
            loop[uv].uv = (loop.vert.co.x / 8.0, loop.vert.co.y / 8.0)
terrain = new_obj("SM_World_Terrain", bm, ["Ground", "Rock", "Dirt", "Meadow"])
bpy.context.view_layer.objects.active = terrain
bpy.ops.object.shade_smooth()
import world_outskirts as _WO   # noqa: E402
_WO.add_skirt(terrain)   # 外周に下へ伸びる壁（遠景の地面とのすき間を閉じる）
export(terrain)
print("TERRAIN", nx, "x", ny, "quads, rock faces", rock_faces)

# ------------------------------------------------------------------ 道（地形の上 8cm。街の中は今の通りがあるので作らない）
bm = bmesh.new()
uv = bm.loops.layers.uv.new()
for pts, w in ROADS:
    for a, b in zip(pts, pts[1:]):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        L = math.hypot(bx - ax, by - ay)
        n = max(1, int(L / 5.0))
        dx, dy = (bx - ax) / L, (by - ay) / L
        px, py = -dy, dx
        prev = None
        for k in range(n + 1):
            t = k / n
            cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t
            if math.hypot(cx, cy) < 146.0 or WTR.on_ridge(cx, cy, -4.0):   # 段々の芯と尾根の中は作らない
                prev = None
                continue
            l = (cx + px * w / 2, cy + py * w / 2)
            r = (cx - px * w / 2, cy - py * w / 2)
            vl = bm.verts.new((l[0], -l[1], road_height(*l) + 0.08))
            vr = bm.verts.new((r[0], -r[1], road_height(*r) + 0.08))
            if prev:
                f = bm.faces.new((prev[0], prev[1], vr, vl))
                for loop, (u, v) in zip(f.loops, ((0, prev[2]), (1, prev[2]), (1, t * L / w), (0, t * L / w))):
                    loop[uv].uv = (u, v)
            prev = (vl, vr, t * L / w)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.normal.z < 0:
        f.normal_flip()
roads = new_obj("SM_World_Roads", bm, ["Road"])
export(roads)

# ------------------------------------------------------------------ 川の水面（-1.2m、幅は土手まで少し広く）
bm = bmesh.new()
uv = bm.loops.layers.uv.new()
prev = None
x = X0 + 210.0
while x <= X1 - 210.0:
    yc = river_y(x)
    wz = WTR.level(x, yc, river_y) - 1.2   # 川の谷の高さ（r13）
    a = bm.verts.new((x, -(yc - RIVER_W / 2 - 4), wz))
    b = bm.verts.new((x, -(yc + RIVER_W / 2 + 4), wz))
    if prev:
        f = bm.faces.new((prev[0], prev[1], b, a))
        for loop, (u, v) in zip(f.loops, ((0, prev[2]), (1, prev[2]), (1, x / 20.0), (0, x / 20.0))):
            loop[uv].uv = (u, v)
    prev = (a, b, x / 20.0)
    x += 5.0
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    if f.normal.z < 0:
        f.normal_flip()
river_ob = new_obj("SM_World_River", bm, ["Water"])
export(river_ob)

# ------------------------------------------------------------------ 区画（道沿い、道の外側に 20m。街の中と山はさける）
lots = []
rnd_i = 0
for pts, w in ROADS:
    for a, b in zip(pts, pts[1:]):
        ax, ay, bx, by = a[0], a[1], b[0], b[1]
        L = math.hypot(bx - ax, by - ay)
        dx, dy = (bx - ax) / L, (by - ay) / L
        px, py = -dy, dx
        s = 18.0
        while s < L - 18.0:
            for side in (1, -1):
                cx, cy = ax + dx * s + px * side * (w / 2 + 16.0), ay + dy * s + py * side * (w / 2 + 16.0)
                if town_dist(cx, cy) < 25 or min(cx - X0, X1 - cx, cy - Y0, Y1 - cy) < 230:
                    continue
                if road_dist(cx, cy) < 9.0:
                    continue
                if any(math.hypot(cx - l["x"] / 100, cy - l["y"] / 100) < 26 for l in lots):
                    continue
                yaw = math.degrees(math.atan2(-py * side, -px * side))   # 正面を道へ
                lots.append({"x": round(cx * 100), "y": round(cy * 100), "z": round(height(cx, cy) * 100), "yaw": round(yaw, 1), "kind": rnd_i % 5})
                rnd_i += 1
            s += 34.0

# ------------------------------------------------------------------ 目印（北の丘の塔、南の給水塔、西の門）を時代ごとに
PAL = {"Past": ("Stone", "Wood", "RoofRed"), "Present": ("Steel", "Concrete", "SignalRed"),
       "Future": ("MetalDark", "Glass", "NeonCyan"), "Ruins": ("RustDark", "Moss", "CrystalBlue")}


def boxz(bm, slots, slot, cx, cy, z0, sx, sy, sz, rot=0.0):
    m = bmesh.ops.create_cube(bm, size=1.0)
    for v in m["verts"]:
        x, y, z = v.co.x * sx, v.co.y * sy, v.co.z * sz + z0 + sz / 2
        c, s = math.cos(rot), math.sin(rot)
        v.co = Vector((cx + x * c - y * s, -(cy + x * s + y * c), z))
    idx = slots.index(slot)
    for f in {f for v in m["verts"] for f in v.link_faces}:
        f.material_index = idx


def cyl(bm, slots, slot, cx, cy, z0, r1, r2, h, segs=16):
    m = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r1, radius2=r2, depth=h)
    for v in m["verts"]:
        v.co = Vector((v.co.x + cx, -(v.co.y + cy), v.co.z + z0 + h / 2))
    idx = slots.index(slot)
    for f in {f for v in m["verts"] for f in v.link_faces}:
        f.material_index = idx


def landmark_tower(era):
    a, b, c = PAL[era]
    slots = [a, b, c]
    bm = bmesh.new()
    if era == "Past":        # 石の土台の風車小屋
        cyl(bm, slots, a, 0, 0, 0, 7, 5, 18)
        cyl(bm, slots, c, 0, 0, 18, 5.6, 0.4, 8)
        for k in range(4):
            ang = math.radians(45 + 90 * k)
            boxz(bm, slots, b, math.cos(ang) * 6.5 - 5.6, math.sin(ang) * 6.5, 14 + 6.5 * math.sin(ang), 1.2, 13, 0.3, ang)
    elif era == "Present":   # 赤白の電波塔（格子）
        for k, (z0, w) in enumerate(((0, 14), (15, 11), (30, 8), (45, 5.5), (58, 3.5))):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    boxz(bm, slots, a, sx * w / 2, sy * w / 2, z0, 0.6, 0.6, 15)
            boxz(bm, slots, c if k % 2 else b, 0, 0, z0 + 14, w + 0.8, w + 0.8, 1.0)
        cyl(bm, slots, c, 0, 0, 73, 0.6, 0.1, 14, 8)
    elif era == "Future":    # 光の輪をまとった細い塔
        cyl(bm, slots, a, 0, 0, 0, 9, 3, 110, 12)
        for z in (40, 70, 100):
            cyl(bm, slots, c, 0, 0, z, 14 - z / 12, 14 - z / 12, 1.0, 32)
        cyl(bm, slots, b, 0, 0, 110, 3, 0.3, 20, 12)
    else:                    # 根元から割れた巨大な結晶の柱
        for k, (dx, dy, h, r) in enumerate(((0, 0, 90, 8), (8, 4, 55, 5), (-7, 5, 48, 4.5), (3, -8, 38, 4), (-5, -6, 30, 3.5))):
            cyl(bm, slots, c, dx, dy, 0, r, 0.3, h, 6)
        cyl(bm, slots, a, 0, 0, 0, 12, 10, 4, 10)
    return new_obj("SM_Land_NorthTower_" + era, bm, slots)


def landmark_water(era):
    a, b, c = PAL[era]
    slots = [a, b, c]
    bm = bmesh.new()
    legs = 9.0 if era != "Ruins" else 6.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            boxz(bm, slots, a, sx * 4, sy * 4, 0, 0.8, 0.8, 22 if era != "Ruins" else 14)
    if era == "Past":
        cyl(bm, slots, b, 0, 0, 22, 6, 6, 8, 20)
        cyl(bm, slots, c, 0, 0, 30, 6.6, 0.5, 4, 20)
    elif era == "Present":
        cyl(bm, slots, b, 0, 0, 22, 7, 7, 9, 24)
        cyl(bm, slots, a, 0, 0, 31, 7.2, 1.0, 3, 24)
    elif era == "Future":
        cyl(bm, slots, b, 0, 0, 22, 6, 8, 10, 24)
        cyl(bm, slots, c, 0, 0, 26, 8.3, 8.3, 0.8, 32)
    else:
        boxz(bm, slots, b, 2, 1, 14, 9, 7, 5, 0.3)
        for k in range(4):
            cyl(bm, slots, c, -4 + k * 2.5, 3 - k, 0, 1.6, 0.2, 8 + k * 3, 6)
    return new_obj("SM_Land_WaterTower_" + era, bm, slots)


def landmark_gate(era):
    a, b, c = PAL[era]
    slots = [a, b, c]
    bm = bmesh.new()
    if era == "Ruins":       # 片側が崩れた門
        boxz(bm, slots, a, 0, -11, 0, 4, 4, 16)
        boxz(bm, slots, a, 0, 11, 0, 4, 4, 7)
        boxz(bm, slots, b, 0, -4, 16, 4.4, 14, 2.5, 0.12)
        cyl(bm, slots, c, 0, 11, 7, 2.5, 0.2, 9, 6)
    else:
        boxz(bm, slots, a, 0, -11, 0, 4, 4, 18)
        boxz(bm, slots, a, 0, 11, 0, 4, 4, 18)
        boxz(bm, slots, b, 0, 0, 18, 5, 28, 3)
        boxz(bm, slots, c, 0, 0, 21, 3, 20, 1.2)
    return new_obj("SM_Land_WestGate_" + era, bm, slots)


lands = []
for era in PAL:
    for fn, site, (lx, ly) in ((landmark_tower, "NorthTower", (-40, 560)), (landmark_water, "WaterTower", (-150, -540)), (landmark_gate, "WestGate", (-700, 0))):
        ob = fn(era)
        export(ob)
        lands.append({"mesh": ob.name, "era": era, "x": lx * 100, "y": ly * 100, "z": round(height(lx, ly) * 100), "yaw": 0})

# ------------------------------------------------------------------ 区画 C〜F の建物を時代ごとに（tools/blender/world_districts.py）
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world_districts as WD


def new_obj_kit(name, kit):
    bm, slots = kit.finish()
    return new_obj(name, bm, slots)


for dk, (dcx, dcy, _r) in DISTRICTS.items():
    h0 = height(dcx, dcy)

    def H(lx, ly, r=0.0, dcx=dcx, dcy=dcy, h0=h0):
        """区画の中心からの (lx, ly) の地面の高さ（中心との差）。r の範囲の一番低い所（浮かないように）"""
        pts = [(0, 0)] + ([(r, r), (-r, r), (r, -r), (-r, -r)] if r else [])
        return min(height(dcx + lx + a, dcy + ly + b) for a, b in pts) - h0

    for era in PAL:
        ob = new_obj_kit("SM_Dist_%s_%s" % (dk, era), WD.BUILDERS[dk](era, H))
        export(ob)
        lands.append({"mesh": ob.name, "era": era, "x": dcx * 100, "y": dcy * 100, "z": round(h0 * 100), "yaw": 0})
        import world_town as WT0   # 区画のまわりの町並み・前庭・小道
        ob = new_obj_kit("SM_DistTown_%s_%s" % (dk, era), WT0.district_town(dk, era))
        export(ob)
        lands.append({"mesh": ob.name, "era": era, "x": dcx * 100, "y": dcy * 100, "z": round(h0 * 100), "yaw": 0})

ob = new_obj_kit("SM_Present_TowerRoom", WD.present_tower_room())   # 現代の時計台の 2 階の部屋（Tripo の塔の内側）
export(ob)
lands.append({"mesh": ob.name, "era": "Present", "x": 0, "y": 0, "z": 0, "yaw": 0})

# ------------------------------------------------------------------ 塔の広場（A）と通り（B）の町並み（tools/blender/world_town.py）
#   通りの Tripo の家（Art/Export/World/street_houses.json。tools/unreal/dump_street_houses.py で書く）は、過去・現代で種類ごとに
#   広場に一番近い一軒だけ残す（UE 側で、残さない家を消す）。未来・廃墟の家（前の箱の仮）はすべて作り直す
import world_town as WT
houses = json.load(open(os.path.join(OUT, "street_houses.json"), encoding="utf-8"))
town_keep = []
for era in PAL:
    keep = []
    if era in ("Past", "Present"):
        seen = set()
        for hh in sorted((h for h in houses if h["era"] == era), key=lambda h: -h["x"]):
            if hh["mesh"] in seen:
                continue
            seen.add(hh["mesh"])
            town_keep.append(hh["key"])
            keep.append((1 if hh["y"] > 0 else -1, hh["x"] / 100 - hh["half_w"] / 100 - 0.4, hh["x"] / 100 + hh["half_w"] / 100 + 0.4))
    for _m, side, fx, fw, _d in WT.FEATURES.get(era, []):   # 未来・廃墟の Tripo の建物の場所を空ける
        keep.append((side, fx - fw / 2 - 0.4, fx + fw / 2 + 0.4))
    for sx in WTR.RIDGE_STAIRS:   # 尾根から段へ下りる階段の口
        for side in (1, -1):
            keep.append((side, sx - 2.2, sx + 2.2))
    parts = [("B", WT.town_B(era, keep))] + [(n, kt) for n, kt in WTR.build(era, river_y, None).items()]
    for part, kit in parts:
        ob = new_obj_kit("SM_Town_%s_%s" % (part, era), kit)
        export(ob)
        lands.append({"mesh": ob.name, "era": era, "x": 0, "y": 0, "z": 0, "yaw": 0})

def fix_up_normals(ob):
    """高さの面（端が開いている）は、法線の再計算で全部が下向きにそろうことがある。上を向いていない面を裏返す（r14-2: 遠景が消えていた）"""
    bm2 = bmesh.new()
    bm2.from_mesh(ob.data)
    bm2.normal_update()
    for f in bm2.faces:
        if f.normal.z < 0:
            f.normal_flip()
    bm2.to_mesh(ob.data)
    bm2.free()


# ------------------------------------------------------------------ マップ全体を埋める（r14-2、tools/blender/world_outskirts.py）
import world_outskirts as WO
octx = {"height": height, "road_dist": road_dist, "river_dist": river_dist, "district_dist": district_dist, "river_y": river_y,
        "edge": lambda x, y: min(x - X0, X1 - x, y - Y0, Y1 - y), "roads": ROADS,
        "taken0": [(-40.0, 560.0, 16.0), (-150.0, -540.0, 14.0), (-700.0, 0.0, 18.0)]}
out_exclude = []
out_count = {}
forest = {}
octx["fields_out"] = []   # r22: 畑の場所とます目の高さ（world_outskirts.field が足す。UE の作物の HISM 用）
for era in PAL:
    kit, nh, nf, ex, trees = WO.build(era, octx)
    out_count[era] = (nh, nf, len(trees))
    forest[era] = [[round(x * 100), round(y * 100), round(z * 100), round(sc, 2), round(yw)] for x, y, z, sc, yw in trees]
    if era == "Past":
        out_exclude = ex
    ob = new_obj_kit("SM_Out_%s" % era, kit)
    export(ob)
    lands.append({"mesh": ob.name, "era": era, "x": 0, "y": 0, "z": 0, "yaw": 0})
    ob = new_obj_kit("SM_FarLand_%s" % era, WO.far_land(era, X0, X1, Y0, Y1, edge_h=height))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.shade_smooth()   # 遠くの山並みを板の角で見せない
    fix_up_normals(ob)
    export(ob)
    lands.append({"mesh": ob.name, "era": era, "x": 0, "y": 0, "z": 0, "yaw": 0})
print("OUTSKIRTS houses/fields/trees per era", out_count)

road_lines = [{"width": w, "points": [[round(x * 100), round(y * 100), round(height(x, y) * 100 + 8)] for x, y in pts]} for pts, w in ROADS]
json.dump({"forest": forest, "fields": octx["fields_out"], "outskirts_exclude": [[round(x * 100), round(y * 100), round(r * 100), round(height(x, y) * 100)] for x, y, r in out_exclude], "lots": lots, "landmarks": lands, "town_keep": town_keep, "town_houses_all": [h["key"] for h in houses], "roads": road_lines, "districts": {k: [v[0] * 100, v[1] * 100, v[2] * 100] for k, v in DISTRICTS.items()},
           "river": [[round(xx * 100), round(river_y(xx) * 100)] for xx in range(int(X0) + 210, int(X1) - 209, 20)], "palette": PAL, "bounds_m": [X0, X1, Y0, Y1]},
          open(os.path.join(OUT, "placements.json"), "w", encoding="utf-8"), indent=1)
print("WORLD lots", len(lots), "landmarks", len(lands))
import world_town as _WTc
print("BUILDINGS generated per era", _WTc.PLACED)
