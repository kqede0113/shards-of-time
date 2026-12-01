# 刻のカケラ: 試作に4つ目の時代「廃墟（果て）」の時計塔の通りを足す。Blender で作り、FBX と配置表を書き出す
#
# 使い方（リポジトリ直下で）:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --python tools/blender/build_ruins_kit.py
#
# 出力:
#   Art/Blender/ruins_kit.blend        作ったものをまとめた元データ
#   Art/Export/Ruins/SM_Ruins_*.fbx     UE に読み込むメッシュ（原点は接地面の中心）
#   Art/Export/Ruins/placements.json    UE での置き場所（UE の座標、cm）とタグ（Era_Ruins）
#   Art/Export/Ruins/materials.json     マテリアルの色・粗さ・金属・発光（UE で MI_R* になる。親は M_FutureSurface）
# UE には tools/unreal/import_ruins.py で取り込む
#
# 座標の決まりは build_future_kit.py と同じ。Blender はメートル、Z上。UE_y = -Blender_y。建物の正面は Blender の +Y。
# 見た目は docs/concept/era4_ruins.jpg と docs の設定に合わせる:
#   - 塔の根元（A）: 5時59分で止まった塔。崩れかけ、根元から結晶が育っている（docs/マップ設計.md）
#   - 崩れた大通り（B）: 宙で止まって落ちてこない瓦礫（歪み⑪）。蔦の絡んだ建物の抜け殻、錆びた車
#   - 苗と大木の場所: 結晶になった大木の幹
#   - 移動とセーブの点: 止まった時計
#   - リン本人は出てこない。リンの声の結晶（中に小さな銀の鐘）が残っている
#   - 地区の境目の関所は結晶壁
# 素材は Blender の箱と多面体だけ（Tripo は使わない）

import bpy
import bmesh
import json
import math
import os
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXPORT_DIR = os.path.join(ROOT, "Art", "Export", "Ruins")
BLEND_PATH = os.path.join(ROOT, "Art", "Blender", "ruins_kit.blend")
os.makedirs(EXPORT_DIR, exist_ok=True)

# name: (color, roughness, metallic, emissive)
PALETTE = {
    "RStone":       ((0.11, 0.11, 0.115), 0.85, 0.0, 0.0),
    "RStoneDark":   ((0.05, 0.05, 0.052), 0.9, 0.0, 0.0),
    "RConcrete":    ((0.13, 0.13, 0.13), 0.9, 0.0, 0.0),
    "RAsphalt":     ((0.05, 0.05, 0.05), 0.75, 0.0, 0.0),
    "RDirt":        ((0.045, 0.04, 0.032), 0.95, 0.0, 0.0),
    "RRust":        ((0.20, 0.08, 0.04), 0.8, 0.6, 0.0),
    "RIron":        ((0.06, 0.055, 0.05), 0.6, 0.8, 0.0),
    "RMoss":        ((0.05, 0.09, 0.03), 0.95, 0.0, 0.0),
    "RIvy":         ((0.025, 0.06, 0.02), 0.9, 0.0, 0.0),
    "RWood":        ((0.07, 0.05, 0.035), 0.9, 0.0, 0.0),
    "RClockFace":   ((0.55, 0.52, 0.45), 0.6, 0.0, 0.15),
    "RClockHand":   ((0.02, 0.02, 0.02), 0.4, 0.8, 0.0),
    "RCrystal":     ((0.22, 0.45, 1.00), 0.06, 0.2, 0.7),
    "RCrystalDeep": ((0.10, 0.22, 0.65), 0.08, 0.2, 0.25),
    "RCrystalClear": ((0.75, 0.88, 1.00), 0.03, 0.1, 1.6),
    "RSilver":      ((0.80, 0.80, 0.82), 0.25, 1.0, 0.4),
}
MATS = {}


def get_mat(name):
    if name in MATS:
        return MATS[name]
    col, rough, metal, emit = PALETTE[name]
    m = bpy.data.materials.new("M_" + name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (col[0], col[1], col[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    MATS[name] = m
    return m


class Asset:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []

    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _tag(self, faces, mat):
        idx = self.mi(mat)
        for f in faces:
            f.material_index = idx

    def box(self, center, size, mat, rot=None):
        m = Matrix.Translation(Vector(center))
        if rot is not None:
            m = m @ rot.to_4x4()
        m = m @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        self._tag({f for v in res["verts"] for f in v.link_faces}, mat)

    def boxz(self, cx, cy, z0, sx, sy, sz, mat, rot=None):
        self.box((cx, cy, z0 + sz / 2.0), (sx, sy, sz), mat, rot)

    def cyl(self, cx, cy, z0, r1, depth, mat, segs=16, r2=None, rot=None, center=None):
        r2 = r1 if r2 is None else r2
        m = Matrix.Translation(Vector(center if center is not None else (cx, cy, z0 + depth / 2.0)))
        if rot is not None:
            m = m @ rot.to_4x4()
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                    radius1=r1, radius2=r2, depth=depth, matrix=m)
        self._tag({f for v in res["verts"] for f in v.link_faces}, mat)

    def ico(self, center, radius, mat, scale=(1, 1, 1), subdiv=1, rot=None):
        m = Matrix.Translation(Vector(center))
        if rot is not None:
            m = m @ rot.to_4x4()
        m = m @ Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=radius, matrix=m)
        self._tag({f for v in res["verts"] for f in v.link_faces}, mat)

    def spike(self, base, height, radius, mat, tilt=(0.0, 0.0)):
        """結晶の柱（6角の錐）。tilt は (X 軸, Y 軸) の傾き（度）"""
        rot = Matrix.Rotation(math.radians(tilt[0]), 3, "X") @ Matrix.Rotation(math.radians(tilt[1]), 3, "Y")
        c = Vector(base) + rot @ Vector((0, 0, height / 2.0))
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=True, segments=6, radius1=radius, radius2=radius * 0.08,
                                    depth=height, matrix=Matrix.Translation(c) @ rot.to_4x4())
        self._tag({f for v in res["verts"] for f in v.link_faces}, mat)

    def finish(self):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.0005)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        for mname in self.mats:
            me.materials.append(get_mat(mname))
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.cube_project(cube_size=2.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        return ob


ASSETS = []
PLACEMENTS = []
TAGS = ["Era_Ruins"]
ROT_Y90 = Matrix.Rotation(math.radians(90), 3, "Y")


def place(mesh, x, y, z=0.0, yaw=0.0, tags=(), label=None):
    """UE の座標（cm）"""
    PLACEMENTS.append({"mesh": mesh, "label": label or mesh, "x": round(x, 1), "y": round(y, 1),
                       "z": round(z, 1), "yaw": yaw, "tags": TAGS + list(tags)})


def lcg(seed=4242):
    s = [seed]

    def r():
        s[0] = (s[0] * 1103515245 + 12345) % 2147483648
        return s[0] / 2147483648.0
    return r


def crystal_cluster(a, cx, cy, z0, size, rnd, n=6, mat="RCrystal"):
    for i in range(n):
        ang = rnd() * math.tau
        d = rnd() * size * 0.5
        h = size * (0.6 + rnd() * 1.1)
        a.spike((cx + d * math.cos(ang), cy + d * math.sin(ang), z0 - 0.05), h, size * (0.12 + rnd() * 0.08),
                mat if rnd() < 0.75 else "RCrystalDeep", tilt=((rnd() - 0.5) * 50, (rnd() - 0.5) * 50))


def rubble(a, cx, cy, z0, spread, rnd, n=8, mats=("RStone", "RConcrete", "RStoneDark"), spread_y=None):
    sy = spread if spread_y is None else spread_y
    for i in range(n):
        s = 0.2 + rnd() * 0.7
        a.box((cx + (rnd() - 0.5) * spread, cy + (rnd() - 0.5) * sy, z0 + s * 0.3), (s * (0.8 + rnd()), s * (0.6 + rnd()), s * 0.6),
              mats[int(rnd() * len(mats)) % len(mats)],
              rot=Matrix.Rotation(rnd() * 3.0, 3, "Z") @ Matrix.Rotation((rnd() - 0.5) * 0.6, 3, "X"))


# ------------------------------------------------------------------ ground
def build_ground():
    rnd = lcg(11)
    a = Asset("SM_Ruins_PlazaGround")
    a.boxz(0, 0, -0.25, 60, 60, 0.2, "RDirt")                      # 割れ目の下の土（当たり判定を途切れさせない）
    for ix in range(20):                                           # 3m の石板。ところどころ欠け、少し傾く
        for iy in range(20):
            cx, cy = -28.5 + ix * 3.0, -28.5 + iy * 3.0
            if rnd() < 0.12:
                continue
            tilt = Matrix.Rotation((rnd() - 0.5) * 0.04, 3, "X") @ Matrix.Rotation((rnd() - 0.5) * 0.04, 3, "Y")
            a.box((cx, cy, -0.06 + (rnd() - 0.5) * 0.03), (2.9 - rnd() * 0.25, 2.9 - rnd() * 0.25, 0.12),
                  "RStone" if rnd() < 0.7 else "RStoneDark", rot=tilt)
            if rnd() < 0.18:                                       # 苔
                a.box((cx + (rnd() - 0.5), cy + (rnd() - 0.5), 0.005), (1.2 + rnd(), 1.0 + rnd(), 0.02), "RMoss")
    for i in range(10):                                            # 広場の瓦礫
        ang = rnd() * math.tau
        d = 12 + rnd() * 14
        rubble(a, d * math.cos(ang), d * math.sin(ang), 0.0, 3.0, rnd, n=5)
    ASSETS.append(a.finish())
    place("SM_Ruins_PlazaGround", 0, 0, 0)

    rnd = lcg(12)
    a = Asset("SM_Ruins_Street")
    a.boxz(0, 0, -0.2, 145, 20, 0.2, "RDirt")
    x = -72.0
    while x < 72.0:                                                # 割れたアスファルトの板
        w = 3.0 + rnd() * 4.0
        for yy in (-3.5, 3.5):
            if rnd() < 0.08:
                continue
            a.box((x + w / 2, yy + (rnd() - 0.5) * 0.4, -0.04 + (rnd() - 0.5) * 0.03), (w - 0.15 - rnd() * 0.2, 6.6 - rnd() * 0.4, 0.08),
                  "RAsphalt", rot=Matrix.Rotation((rnd() - 0.5) * 0.03, 3, "Z"))
        x += w
    for side in (-1, 1):                                           # 歩道（崩れた縁石）
        x = -72.0
        while x < 72.0:
            w = 2.0 + rnd() * 3.0
            if rnd() > 0.1:
                a.boxz(x + w / 2, side * 8.5, 0, w - 0.1, 3.0, 0.15 + (rnd() - 0.5) * 0.05, "RConcrete")
            x += w
        for i in range(14):
            a.box((-70 + rnd() * 140, side * (5 + rnd() * 6), 0.01), (1.5 + rnd() * 2, 0.8 + rnd(), 0.02), "RMoss")
    ASSETS.append(a.finish())
    place("SM_Ruins_Street", -10250, 0, 0)


# ------------------------------------------------------------------ tower
def clock_hands(a, cz, x_front, dia, hour, minute):
    for ang, ln, w in (((hour % 12 + minute / 60.0) * 30.0, dia * 0.28, dia * 0.05), (minute * 6.0, dia * 0.42, dia * 0.03)):
        r = math.radians(ang)
        c = (x_front, -math.sin(r) * ln / 2, cz + math.cos(r) * ln / 2)
        a.box(c, (0.06, w, ln), "RClockHand", rot=Matrix.Rotation(r, 3, "X"))


def build_tower():
    """5時59分で止まった塔。過去の石の塔の名残に、近代の鉄骨が継ぎ足され、上は崩れている。根元から結晶"""
    rnd = lcg(5959)
    a = Asset("SM_Ruins_ClockTower")
    a.boxz(0, 0, 0, 15, 15, 2.0, "RStoneDark")                     # 基壇
    W = 11.0
    # 本体: 4面の壁を石の段で積む。上へ行くほど欠ける
    for z in range(2, 38, 2):
        for face in range(4):
            for k in range(5):
                if z > 30 and rnd() < (z - 30) / 9.0:
                    continue                                       # 上の崩れ
                if 20 < z < 26 and face == 1 and k in (1, 2, 3):
                    continue                                       # 側面の大穴
                off = -W / 2 + W / 10 + k * W / 5
                if face == 0:
                    c = (off, W / 2, z + 1)
                elif face == 1:
                    c = (W / 2, off, z + 1)
                elif face == 2:
                    c = (off, -W / 2, z + 1)
                else:
                    c = (-W / 2, off, z + 1)
                sz = (W / 5 + 0.02, 1.0, 2.0) if face in (0, 2) else (1.0, W / 5 + 0.02, 2.0)
                a.box(c, sz, "RStoneDark" if rnd() < 0.12 else "RStone")
    for sx in (-1, 1):                                             # 角の柱（崩れずに残っている）
        for sy in (-1, 1):
            h = 36 + rnd() * 6
            a.boxz(sx * 5.6, sy * 5.6, 2.0, 1.4, 1.4, h, "RStoneDark")
    # 継ぎ足された鉄骨の骨（上で折れている）
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        a.box((4.8 * math.cos(ang), 4.8 * math.sin(ang), 41.0), (0.35, 0.35, 8.0), "RRust",
              rot=Matrix.Rotation(ang, 3, "Z") @ Matrix.Rotation(math.radians(12 + 8 * k), 3, "Y"))
    a.box((0, 0, 39.0), (9.0, 0.3, 0.3), "RRust", rot=Matrix.Rotation(0.3, 3, "Z"))
    # 文字盤（-X、正面）。ひびの入った白い盤と、5時59分の針
    a.cyl(0, 0, 0, 3.4, 0.3, "RStoneDark", segs=40, rot=ROT_Y90, center=(-5.75, 0, 31.0))
    a.cyl(0, 0, 0, 3.0, 0.12, "RClockFace", segs=40, rot=ROT_Y90, center=(-5.95, 0, 31.0))
    for k in range(12):
        r = math.radians(k * 30)
        a.box((-6.02, -math.sin(r) * 2.65, 31.0 + math.cos(r) * 2.65), (0.05, 0.12, 0.4), "RClockHand", rot=Matrix.Rotation(r, 3, "X"))
    clock_hands(a, 31.0, -6.06, 6.0, 5, 59)
    a.box((-6.03, 0.9, 30.2), (0.03, 0.06, 2.6), "RStoneDark", rot=Matrix.Rotation(0.5, 3, "X"))   # 盤のひび
    # 入口（-X）: 崩れて塞がっている
    a.boxz(-7.6, 0, 0, 0.6, 4.0, 4.4, "RStoneDark")
    rubble(a, -8.6, 0, 0.0, 3.5, rnd, n=12)
    # 根元から育つ結晶
    for i in range(7):
        ang = rnd() * math.tau
        crystal_cluster(a, 8.2 * math.cos(ang), 8.2 * math.sin(ang), 0.0, 2.6 + rnd() * 1.5, rnd, n=7)
    crystal_cluster(a, 3.5, 5.8, 22.0, 2.0, rnd, n=5)                # 大穴から外へ
    crystal_cluster(a, 5.8, -2.0, 33.5, 1.6, rnd, n=4)
    # 蔦
    for i in range(70):
        f = int(rnd() * 4)
        z = 2 + rnd() * 18
        w, h = 0.08 + rnd() * 0.2, 2 + rnd() * 8
        o = (rnd() - 0.5) * 9
        c = [(o, W / 2 + 0.55, z + h / 2), (W / 2 + 0.55, o, z + h / 2), (o, -W / 2 - 0.55, z + h / 2), (-W / 2 - 0.55, o, z + h / 2)][f]
        a.box(c, (w, 0.06, h) if f in (0, 2) else (0.06, w, h), "RIvy")
    ASSETS.append(a.finish())
    place("SM_Ruins_ClockTower", 0, 0, 0, 0)


# ------------------------------------------------------------------ buildings
VARIANTS = [(12.0, 13.0), (15.0, 17.0), (18.0, 10.0), (20.0, 21.0), (14.0, 15.0)]   # 幅は未来・過去と同じ区画、高さは崩れたあと
DEPTH = 11.0


def build_building(k, w, h):
    """建物の抜け殻。正面は +Y。窓の穴、上の縁はぎざぎざ、床は一部だけ、根元に瓦礫と蔦"""
    rnd = lcg(300 + k)
    a = Asset("SM_Ruins_Bldg_%d" % k)
    d = DEPTH
    piers = max(3, int(w / 3.0))
    pw = w / piers
    for i in range(piers + 1):                                     # 正面の柱
        x = -w / 2 + i * pw
        top = h * (0.55 + rnd() * 0.45)
        a.boxz(x, d / 2 - 0.3, 0, 0.6, 0.6, top, "RConcrete")
    floors = int(h / 3.5)
    for f in range(floors + 1):                                    # 正面の階の帯（ところどころ落ちている）
        z = f * 3.5
        for i in range(piers):
            if f > 0 and rnd() < 0.25 + f * 0.05:
                continue
            a.boxz(-w / 2 + (i + 0.5) * pw, d / 2 - 0.3, z, pw, 0.5, 0.6 if f else 1.0, "RConcrete" if rnd() < 0.7 else "RStoneDark")
    for sx in (-1, 1):                                             # 側面と背面の壁（上は崩れている）
        for j in range(4):
            top = h * (0.5 + rnd() * 0.5)
            a.boxz(sx * (w / 2 - 0.2), -d / 2 + (j + 0.5) * d / 4, 0, 0.4, d / 4 + 0.02, top, "RConcrete")
    for i in range(piers):
        top = h * (0.4 + rnd() * 0.6)
        a.boxz(-w / 2 + (i + 0.5) * pw, -d / 2 + 0.2, 0, pw + 0.02, 0.4, top, "RStoneDark")
    for f in range(1, floors):                                     # 中の床（半分ほど残る）
        if rnd() < 0.5:
            a.boxz(-w / 4 + (rnd() - 0.5) * w / 3, 0, f * 3.5, w / 2, d * 0.8, 0.3, "RConcrete",
                   rot=Matrix.Rotation((rnd() - 0.5) * 0.15, 3, "X"))
    a.boxz(0, 0, 0, w - 0.4, d - 0.4, 0.1, "RDirt")
    rubble(a, 0, d / 2 + 0.6, 0.0, w * 0.8, rnd, n=int(w), spread_y=1.6)
    a.boxz((rnd() - 0.5) * w * 0.5, d / 2 + 1.2, 0, 2.4, 1.5, 0.9, "RRust")     # 落ちた看板
    for i in range(int(w / 3)):                                    # 蔦（細い筋の束が上から垂れる）
        x = -w / 2 + rnd() * w
        top = h * (0.4 + rnd() * 0.5)
        for j in range(5 + int(rnd() * 5)):
            ln = 1.5 + rnd() * top * 0.8
            a.boxz(x + (rnd() - 0.5) * 1.6, d / 2 + 0.03 + rnd() * 0.05, top - ln, 0.06 + rnd() * 0.12, 0.05, ln, "RIvy")
    if rnd() < 0.7:
        crystal_cluster(a, (rnd() - 0.5) * w * 0.6, d / 2 + 1.0, 0.0, 1.4 + rnd(), rnd, n=5)
    ASSETS.append(a.finish())


def lay_street():
    """未来の通りと同じ区画の割り振り（build_future_kit.py の lay_street と同じ乱数）"""
    rnd = lcg(777)
    for side in (-1, 1):
        x = -3300.0
        while x > -17300.0:
            k = int(rnd() * len(VARIANTS)) % len(VARIANTS)
            w = VARIANTS[k][0] * 100.0
            if x - w < -17400.0:
                k = min(range(len(VARIANTS)), key=lambda i: VARIANTS[i][0])
                w = VARIANTS[k][0] * 100.0
                if x - w < -17400.0:
                    break
            cx = x - w / 2.0
            cy = side * (1000.0 + DEPTH * 100.0 / 2.0)
            place("SM_Ruins_Bldg_%d" % k, cx, cy, 0, 0.0 if side > 0 else 180.0)
            x -= w + rnd() * 150.0


# ------------------------------------------------------------------ props
def build_props():
    # 結晶の塊（大・小）
    rnd = lcg(21)
    a = Asset("SM_Ruins_Crystal")
    crystal_cluster(a, 0, 0, 0, 1.8, rnd, n=8)
    ASSETS.append(a.finish())
    rnd = lcg(22)
    for i, (x, y) in enumerate(((-1800, -2200), (1600, 2100), (2400, -1200), (-2900, 1800), (900, -2600),
                                (-5200, -700), (-8300, 650), (-11800, -500), (-14900, 720), (-16300, -300))):
        place("SM_Ruins_Crystal", x, y, 0, rnd() * 360, label="SM_Ruins_Crystal_%d" % i)

    # 宙で止まって落ちてこない瓦礫（歪み⑪）。大通りの上に浮いている。当たり判定なし
    rnd = lcg(1111)
    a = Asset("SM_Ruins_FloatingRubble")
    for i in range(46):
        s = 0.3 + rnd() * 1.4
        c = ((rnd() - 0.5) * 16, (rnd() - 0.5) * 12, 2.8 + rnd() * 9.0)
        a.box(c, (s * (0.8 + rnd()), s * (0.6 + rnd()), s * (0.5 + rnd() * 0.6)), "RConcrete" if rnd() < 0.6 else "RStoneDark",
              rot=Matrix.Rotation(rnd() * 3, 3, "Z") @ Matrix.Rotation(rnd() * 3, 3, "X"))
        if rnd() < 0.3:                                            # 止まった時間の糸（細い結晶）
            a.box((c[0], c[1], c[2] - 1.2), (0.04, 0.04, 2.2), "RCrystal")
    a.box((0, 0, 7.5), (2.5, 6.0, 0.6), "RRust", rot=Matrix.Rotation(0.4, 3, "X") @ Matrix.Rotation(0.3, 3, "Z"))   # 看板の板
    ASSETS.append(a.finish())
    place("SM_Ruins_FloatingRubble", -6800, 0, 0, 0, tags=["NoCollision"])

    # 結晶になった大木の幹（苗と大木の場所。過去の苗、現代の大木と同じ位置）
    rnd = lcg(31)
    a = Asset("SM_Ruins_CrystalTree")
    a.cyl(0, 0, 0, 1.4, 1.0, "RCrystalDeep", segs=10, r2=1.1)
    a.cyl(0, 0, 1.0, 1.05, 12.0, "RCrystal", segs=8, r2=0.55)
    for i in range(9):                                             # 枝
        ang = rnd() * math.tau
        z = 5 + rnd() * 7
        ln = 3 + rnd() * 4
        a.spike((0.4 * math.cos(ang), 0.4 * math.sin(ang), z), ln, 0.35, "RCrystal",
                tilt=(math.degrees(math.sin(ang)) * -0.9, math.degrees(math.cos(ang)) * 0.9 + 0))
    for i in range(6):                                             # 根
        ang = i / 6 * math.tau + rnd() * 0.3
        a.box((1.6 * math.cos(ang), 1.6 * math.sin(ang), 0.2), (2.4, 0.45, 0.4), "RCrystalDeep", rot=Matrix.Rotation(ang, 3, "Z"))
    crystal_cluster(a, 0, 0, 0, 2.2, rnd, n=6)
    ASSETS.append(a.finish())
    place("SM_Ruins_CrystalTree", 0, -1300, 0, 0)

    # リンの声の結晶（中に小さな銀の鐘）。瓦礫の台の上で淡く光る。E で拾う（BP_FinaleDirector）
    rnd = lcg(41)
    a = Asset("SM_Ruins_VoiceCrystal")
    rubble(a, 0, 0, 0.0, 0.9, rnd, n=5, mats=("RStoneDark", "RStone"))
    a.boxz(0, 0, 0, 0.8, 0.8, 0.5, "RStoneDark")
    a.ico((0, 0, 0.95), 0.32, "RCrystalClear", scale=(0.8, 0.8, 1.35), subdiv=1)
    a.cyl(0, 0, 0.82, 0.09, 0.16, "RSilver", segs=12, r2=0.05)      # 銀の鐘
    a.cyl(0, 0, 0.98, 0.015, 0.06, "RSilver", segs=6)
    ASSETS.append(a.finish())
    place("SM_Ruins_VoiceCrystal", -320, -1020, 0, 30, tags=["VoiceCrystal", "NoCollision"])

    # 止まった時計（廃墟の移動とセーブの点）。未来の時報ポールと同じ場所
    a = Asset("SM_Ruins_StoppedClock")
    a.cyl(0, 0, 0, 0.55, 0.3, "RStoneDark", segs=12)
    tilt = Matrix.Rotation(math.radians(7), 3, "Y")
    a.cyl(0, 0, 0, 0.12, 4.0, "RIron", segs=8, rot=tilt, center=(0.25, 0, 2.2))
    a.cyl(0, 0, 0, 0.6, 0.25, "RIron", segs=24, rot=ROT_Y90 @ Matrix.Rotation(math.radians(7), 3, "X"), center=(0.5, 0, 4.2))
    a.cyl(0, 0, 0, 0.5, 0.06, "RClockFace", segs=24, rot=ROT_Y90, center=(0.36, 0, 4.2))
    clock_hands(a, 4.2, 0.32, 1.0, 5, 59)
    a.box((0.4, 0, 3.3), (0.2, 1.4, 0.06), "RRust", rot=Matrix.Rotation(0.2, 3, "X"))
    ASSETS.append(a.finish())
    place("SM_Ruins_StoppedClock", -2600, -1500, 0, 180)

    # 錆びた車（コンセプトの廃車）
    a = Asset("SM_Ruins_Car")
    a.boxz(0, 0, 0.25, 4.3, 1.75, 0.7, "RRust")
    a.boxz(-0.2, 0, 0.95, 2.3, 1.6, 0.55, "RRust")
    a.boxz(-0.2, 0, 1.0, 2.2, 1.62, 0.35, "RAsphalt")              # 窓の穴（暗い）
    for sx in (-1.4, 1.4):
        for sy in (-0.85, 0.85):
            a.cyl(0, 0, 0, 0.32, 0.22, "RAsphalt", segs=10, rot=Matrix.Rotation(math.radians(90), 3, "X"), center=(sx, sy, 0.3))
    a.boxz(0.8, 0, 0.95, 1.2, 1.7, 0.03, "RIvy")
    ASSETS.append(a.finish())
    for i, (x, y, yaw) in enumerate(((-4600, -480, 12), (-7600, 560, -165), (-10400, -420, 200), (-13300, 380, -8))):
        place("SM_Ruins_Car", x, y, 0, yaw, label="SM_Ruins_Car_%d" % i)

    # 傾いた電柱と、垂れた電線
    a = Asset("SM_Ruins_Pole")
    t = Matrix.Rotation(math.radians(9), 3, "Y")
    a.cyl(0, 0, 0, 0.16, 9.0, "RWood", segs=8, rot=t, center=(0.7, 0, 4.5))
    a.box((1.35, 0, 8.4), (0.15, 2.2, 0.15), "RWood", rot=t)
    a.box((1.2, 0, 6.6), (0.3, 0.3, 0.5), "RIron")
    for yy in (-0.9, 0.9):
        a.box((-1.5, yy, 6.0), (6.0, 0.03, 0.03), "RIron", rot=Matrix.Rotation(math.radians(-35), 3, "Y"))
    ASSETS.append(a.finish())
    for x in range(-4800, -17000, -3000):
        for side in (-1, 1):
            place("SM_Ruins_Pole", x + (400 if side > 0 else 0), side * 760, 0, 90 if side < 0 else -90, tags=["NoCollision"],
                  label="SM_Ruins_Pole_%d_%d" % (-x, side + 1))

    # 瓦礫の山
    rnd = lcg(51)
    a = Asset("SM_Ruins_RubblePile")
    rubble(a, 0, 0, 0.0, 3.0, rnd, n=22)
    a.box((0.3, 0.2, 0.9), (2.8, 0.3, 0.3), "RRust", rot=Matrix.Rotation(0.6, 3, "Z") @ Matrix.Rotation(0.4, 3, "Y"))
    ASSETS.append(a.finish())
    rnd = lcg(52)
    for i, (x, y) in enumerate(((-3600, 820), (-5900, -790), (-9200, 900), (-12600, -860), (-15800, 820), (2200, 1900), (-2000, 2600))):
        place("SM_Ruins_RubblePile", x, y, 0, rnd() * 360, label="SM_Ruins_RubblePile_%d" % i)

    # 南の突き当たり: 結晶壁の関所（地区の境目）
    rnd = lcg(61)
    a = Asset("SM_Ruins_CrystalGate")
    for i in range(14):
        crystal_cluster(a, (rnd() - 0.5) * 2, -9 + i * 1.4, 0.0, 3.0 + rnd() * 2.5, rnd, n=4)
    ASSETS.append(a.finish())
    place("SM_Ruins_CrystalGate", -17200, 0, 0, 0)

    # 遠くの崩れた街並み
    rnd = lcg(71)
    a = Asset("SM_Ruins_Skyline")
    for k in range(10):
        w = 10 + rnd() * 14
        h = 25 + rnd() * 70
        cy = -60 + k * 13.0
        cx = rnd() * 20 - 10
        a.boxz(cx, cy, 0, w, w, h, "RStoneDark", rot=Matrix.Rotation((rnd() - 0.5) * 0.12, 3, "X"))
        a.boxz(cx, cy, h, w * 0.5, w * 0.4, 6 + rnd() * 6, "RConcrete", rot=Matrix.Rotation(0.5, 3, "Y"))   # 折れた上の部分
    ASSETS.append(a.finish())
    place("SM_Ruins_Skyline", -24000, 0, 0, 0, tags=["NoCollision"])
    for i, (x, y, yaw) in enumerate(((15000, 0, 180), (2000, 15000, 90), (2000, -15000, -90))):   # 塔の北・東・西にも
        place("SM_Ruins_Skyline", x, y, 0, yaw, tags=["NoCollision"], label="SM_Ruins_Skyline_%d" % (i + 1))

    # 広場と通りの外の荒れ地（何もない空間が見えないように。少し低く置き、瓦礫を散らす）
    rnd = lcg(81)
    a = Asset("SM_Ruins_Wasteland")
    a.boxz(0, 0, -0.45, 400, 400, 0.3, "RDirt")
    for i in range(160):
        x, y = (rnd() - 0.5) * 380, (rnd() - 0.5) * 380
        # この荒れ地は UE の x = -60m を中心に置くので、広場（UE の x ±30m）はここの x = 30〜90m、通り（UE の x -175〜-30m）は x = -115〜30m
        if -118 < x < 33 and -13 < y < 13:
            continue                                               # 通りの上には置かない
        if 26 < x < 94 and -34 < y < 34:
            continue                                               # 広場の上にも置かない
        if rnd() < 0.5:
            rubble(a, x, y, -0.15, 6.0, rnd, n=4)
        else:
            hh = 2 + rnd() * 9
            a.boxz(x, y, -0.15, 2 + rnd() * 6, 0.5 + rnd(), hh, "RStoneDark" if rnd() < 0.5 else "RConcrete",
                   rot=Matrix.Rotation(rnd() * 3, 3, "Z"))          # 崩れ残った壁
    ASSETS.append(a.finish())
    place("SM_Ruins_Wasteland", -6000, 0, 0, 0)


# ------------------------------------------------------------------ main
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 1.0

build_ground()
build_tower()
for k, (w, h) in enumerate(VARIANTS):
    build_building(k, w, h)
lay_street()
build_props()

for ob in ASSETS:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(EXPORT_DIR, ob.name + ".fbx"), use_selection=True,
                             apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, path_mode="AUTO")

with open(os.path.join(EXPORT_DIR, "placements.json"), "w", encoding="utf-8") as f:
    json.dump({"assets": [ob.name for ob in ASSETS], "placements": PLACEMENTS}, f, ensure_ascii=False, indent=1)
with open(os.path.join(EXPORT_DIR, "materials.json"), "w", encoding="utf-8") as f:
    json.dump({"M_" + k: {"color": v[0], "roughness": v[1], "metallic": v[2], "emissive": v[3]} for k, v in PALETTE.items()},
              f, ensure_ascii=False, indent=1)

x = 0.0
for ob in ASSETS:
    if ob.name in ("SM_Ruins_PlazaGround", "SM_Ruins_Street", "SM_Ruins_Skyline", "SM_Ruins_Wasteland"):
        ob.hide_set(True)
        continue
    ob.location.x = x
    x += max(ob.dimensions.x, 4.0) + 4.0
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("EXPORTED", len(ASSETS), "assets,", len(PLACEMENTS), "placements")
