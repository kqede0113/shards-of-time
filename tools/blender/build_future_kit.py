# 刻のカケラ: 試作に「未来（近未来SF）」の時計塔の通りを足す。Blender で作り、FBX と配置表を書き出す
#
# 使い方（リポジトリ直下で）:
#   "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b --python tools/blender/build_future_kit.py
#
# 出力:
#   Art/Blender/future_kit.blend        作ったものをまとめた元データ
#   Art/Export/Future/SM_Future_*.fbx    UE に読み込むメッシュ（原点は接地面の中心）
#   Art/Export/Future/placements.json    UE での置き場所（UE の座標、cm）とタグ（Era_Future）
#   Art/Export/Future/materials.json     マテリアルの色・粗さ・金属・発光（UE 側でマテリアルインスタンスにする）
#
# 座標の決まりは build_slice_kit.py と同じ。Blender はメートル、Z上。UE_y = -Blender_y。
# 建物の正面は Blender の +Y（UE では -Y）に向けて作る。
# 見た目はコンセプト docs/concept/era3_future.jpg（夜、濡れた路面、ネオン、光の輪をのせた塔）に寄せる。
# あとで Tripo で作り直したら、SM_TP_Future_<名前> を置けば差し替わる（import_future.py）。

import bpy
import bmesh
import json
import math
import os
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXPORT_DIR = os.path.join(ROOT, "Art", "Export", "Future")
BLEND_PATH = os.path.join(ROOT, "Art", "Blender", "future_kit.blend")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)

# ------------------------------------------------------------------ materials
# name: (color, roughness, metallic, emissive strength)  発光 > 0 は UE で発光マテリアルになる
PALETTE = {
    "FPanel":      ((0.10, 0.11, 0.13), 0.45, 0.6, 0.0),
    "FMetalDark":  ((0.05, 0.055, 0.065), 0.30, 0.9, 0.0),
    "FConcrete":   ((0.16, 0.16, 0.18), 0.70, 0.0, 0.0),
    "FGlassDark":  ((0.02, 0.035, 0.06), 0.06, 0.3, 0.0),
    "FWet":        ((0.018, 0.02, 0.026), 0.10, 0.0, 0.0),
    "FWetWalk":    ((0.05, 0.05, 0.06), 0.18, 0.0, 0.0),
    "FClockHand":  ((0.02, 0.02, 0.025), 0.3, 0.8, 0.0),
    "FDrone":      ((0.03, 0.03, 0.035), 0.35, 0.8, 0.0),
    "FLeaf":       ((0.05, 0.22, 0.12), 0.8, 0.0, 0.0),
    "FNeonCyan":   ((0.10, 0.75, 1.00), 0.4, 0.0, 30.0),
    "FNeonMagenta": ((1.00, 0.15, 0.75), 0.4, 0.0, 30.0),
    "FNeonAmber":  ((1.00, 0.55, 0.12), 0.4, 0.0, 20.0),
    "FNeonRed":    ((1.00, 0.08, 0.05), 0.4, 0.0, 25.0),
    "FGlowWhite":  ((0.90, 0.95, 1.00), 0.4, 0.0, 12.0),
    "FWindowWarm": ((1.00, 0.72, 0.42), 0.4, 0.0, 4.0),
    "FWindowCool": ((0.45, 0.70, 1.00), 0.4, 0.0, 4.0),
    "FLineCyan":   ((0.10, 0.75, 1.00), 0.4, 0.0, 8.0),
    "FCrystal":    ((0.22, 0.48, 1.00), 0.08, 0.3, 0.6),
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


# ------------------------------------------------------------------ builder（build_slice_kit.py と同じ作り）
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

    def ico(self, center, radius, mat, scale=(1, 1, 1), subdiv=2):
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=radius, matrix=m)
        self._tag({f for v in res["verts"] for f in v.link_faces}, mat)

    def ring(self, cz, radius, thick, height, mat, segs=40, cx=0.0, cy=0.0):
        """水平な輪（箱をつなげる）"""
        seg_len = 2 * math.pi * radius / segs * 1.08
        for k in range(segs):
            a = 2 * math.pi * k / segs
            self.box((cx + radius * math.cos(a), cy + radius * math.sin(a), cz), (thick, seg_len, height), mat,
                     rot=Matrix.Rotation(a, 3, "Z"))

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
TAGS = ["Era_Future"]
ROT_Y90 = Matrix.Rotation(math.radians(90), 3, "Y")


def place(mesh, x, y, z=0.0, yaw=0.0, tags=(), label=None, era=True):
    """UE の座標（cm）。era=False は時代の切り替えで消さない（地下の時報機の間など。床が消えると番人が落ちる）"""
    PLACEMENTS.append({"mesh": mesh, "label": label or mesh, "x": round(x, 1), "y": round(y, 1),
                       "z": round(z, 1), "yaw": yaw, "tags": (TAGS if era else []) + list(tags)})


def lcg(seed=4242):
    s = [seed]

    def r():
        s[0] = (s[0] * 1103515245 + 12345) % 2147483648
        return s[0] / 2147483648.0
    return r


# ------------------------------------------------------------------ ground
def build_ground():
    a = Asset("SM_Future_PlazaGround")
    a.boxz(0, 0, 0, 60, 60, 0.05, "FPanel")
    for i in range(-27, 28, 6):  # 光る目地
        a.boxz(i, 0, 0.05, 0.08, 60, 0.006, "FLineCyan")
        a.boxz(0, i, 0.05, 60, 0.08, 0.006, "FLineCyan")
    a.ring(0.06, 10.0, 0.25, 0.012, "FLineCyan", segs=48)  # 塔のまわりの光の輪
    a.ring(0.06, 13.0, 0.12, 0.012, "FLineCyan", segs=56)
    ASSETS.append(a.finish())
    place("SM_Future_PlazaGround", 0, 0, 0)

    a = Asset("SM_Future_Street")
    a.boxz(0, 0, 0, 145, 14, 0.05, "FWet")
    for i in range(-70, 71, 5):  # 自動運転レーンの光る破線
        a.boxz(i, 3.5, 0.05, 2.5, 0.12, 0.005, "FLineCyan")
        a.boxz(i, -3.5, 0.05, 2.5, 0.12, 0.005, "FLineCyan")
    for side in (-1, 1):
        a.boxz(0, side * 8.5, 0, 145, 3.0, 0.15, "FWetWalk")     # 歩道
        a.boxz(0, side * 7.05, 0, 145, 0.1, 0.17, "FNeonAmber")  # 縁石の光
    ASSETS.append(a.finish())
    place("SM_Future_Street", -10250, 0, 0)

    a = Asset("SM_Future_Crosswalk")
    a.boxz(0, 0, 0, 6, 20, 0.05, "FWet")
    for k in range(6):
        a.boxz(0, -9 + k * 3.6, 0.05, 3, 1.6, 0.005, "FGlowWhite")
    ASSETS.append(a.finish())
    place("SM_Future_Crosswalk", -17900, 0, 0)


# ------------------------------------------------------------------ tower
def clock_hands_south(a, cz, x_front, dia, hour, minute):
    for ang, ln, w in (((hour % 12 + minute / 60.0) * 30.0, dia * 0.28, dia * 0.05), (minute * 6.0, dia * 0.42, dia * 0.03)):
        r = math.radians(ang)
        c = (x_front, -math.sin(r) * ln / 2, cz + math.cos(r) * ln / 2)
        a.box(c, (0.05, w, ln), "FClockHand", rot=Matrix.Rotation(r, 3, "X"))


def build_tower():
    """ガラスの高い塔。南（-X）の面に 5時59分 の文字盤、頂上に光の輪"""
    a = Asset("SM_Future_ClockTower")
    a.boxz(0, 0, 0, 14, 14, 3.0, "FMetalDark")            # 基壇
    a.boxz(0, 0, 3.0, 11, 11, 59.0, "FGlassDark")         # 本体
    for z in range(10, 62, 10):                            # 階の帯
        a.boxz(0, 0, z, 11.4, 11.4, 0.6, "FPanel")
    for sx in (-1, 1):                                     # 角の柱
        for sy in (-1, 1):
            a.boxz(sx * 5.6, sy * 5.6, 3.0, 1.0, 1.0, 59.0, "FMetalDark")
    # 縦の光の筋（4面）
    for off in (-3.0, 3.0):
        for z0, z1 in ((4.0, 44.0),):
            a.boxz(-5.55, off, z0, 0.12, 0.25, z1 - z0, "FNeonCyan")
            a.boxz(5.55, off, z0, 0.12, 0.25, 58.0, "FNeonCyan")
            a.boxz(off, 5.55, z0, 0.25, 0.12, 58.0, "FNeonCyan")
            a.boxz(off, -5.55, z0, 0.25, 0.12, 58.0, "FNeonCyan")
    # 王冠と尖塔
    a.boxz(0, 0, 62.0, 9.0, 9.0, 6.0, "FMetalDark")
    a.boxz(0, 0, 68.0, 6.0, 6.0, 2.0, "FPanel")
    a.cyl(0, 0, 70.0, 0.6, 12.0, "FMetalDark", segs=8, r2=0.1)
    # 光の輪（細い支柱で吊る）
    a.ring(74.0, 11.0, 0.7, 0.9, "FNeonCyan", segs=48)
    a.ring(72.6, 11.0, 0.35, 0.25, "FGlowWhite", segs=48)
    for k in range(4):
        ang = math.radians(45 + 90 * k)
        cx, cy = 5.5 * math.cos(ang), 5.5 * math.sin(ang)
        a.box((cx, cy, 71.0), (11.2, 0.25, 0.25), "FMetalDark",
              rot=Matrix.Rotation(ang, 3, "Z") @ Matrix.Rotation(math.radians(-14), 3, "Y"))
    # 文字盤（南 = -X）、5時59分で止まっている
    a.cyl(0, 0, 0, 3.2, 0.15, "FGlowWhite", segs=40, rot=ROT_Y90, center=(-5.62, 0, 50.0))
    a.cyl(0, 0, 0, 3.5, 0.1, "FMetalDark", segs=40, rot=ROT_Y90, center=(-5.56, 0, 50.0))
    clock_hands_south(a, 50.0, -5.75, 6.4, 5, 59)
    # 入口（南）：光る枠と閉じた扉
    a.boxz(-7.02, 0, 0, 0.1, 3.0, 3.6, "FPanel")
    a.boxz(-7.06, -1.6, 0, 0.12, 0.15, 3.8, "FNeonCyan")
    a.boxz(-7.06, 1.6, 0, 0.12, 0.15, 3.8, "FNeonCyan")
    a.boxz(-7.06, 0, 3.7, 0.12, 3.35, 0.15, "FNeonCyan")
    ASSETS.append(a.finish())
    place("SM_Future_ClockTower", 0, 0, 0, 0)


# ------------------------------------------------------------------ buildings
VARIANTS = [(12.0, 28.0), (15.0, 40.0), (18.0, 22.0), (20.0, 52.0), (14.0, 34.0)]
DEPTH = 11.0
NEONS = ["FNeonCyan", "FNeonMagenta", "FNeonAmber", "FNeonMagenta", "FNeonCyan"]


def build_building(k, w, h):
    a = Asset("SM_Future_Bldg_%d" % k)
    d = DEPTH
    fy = d / 2
    rnd = lcg(100 + k)
    a.boxz(0, 0, 0, w, d, h, "FPanel" if k % 2 else "FConcrete")
    # 1階：ガラスの店先と光の帯
    a.boxz(0, fy + 0.02, 0.2, w - 2.0, 0.1, 3.2, "FGlassDark")
    a.boxz(0, fy + 0.06, 3.4, w - 1.0, 0.12, 0.18, NEONS[k])
    a.boxz(0, fy + 0.9, 3.6, w - 0.6, 1.8, 0.15, "FMetalDark")   # ひさし
    # 上の階：窓の帯（明かりの点いた窓をまばらに）
    z = 5.0
    while z + 1.8 < h - 1.0:
        a.boxz(0, fy + 0.02, z, w - 1.4, 0.1, 1.8, "FGlassDark")
        x = -w / 2 + 1.2
        while x < w / 2 - 1.6:
            if rnd() < 0.35:
                a.boxz(x + 0.7, fy + 0.06, z + 0.15, 1.2, 0.06, 1.5, "FWindowWarm" if rnd() < 0.6 else "FWindowCool")
            x += 1.6
        a.boxz(0, fy + 0.08, z + 1.85, w - 1.0, 0.18, 0.25, "FMetalDark")
        z += 3.4
    # 縦の看板（角）
    sh = min(10.0, h * 0.45)
    a.boxz(w / 2 - 0.6, fy + 0.9, 6.0, 0.25, 1.3, sh, "FMetalDark")
    a.boxz(w / 2 - 0.6, fy + 0.9, 6.2, 0.32, 1.1, sh - 0.4, NEONS[(k + 1) % 5])
    # 屋上：手すりの光、アンテナ
    a.boxz(0, 0, h, w + 0.2, d + 0.2, 0.5, "FMetalDark")
    a.boxz(0, fy + 0.11, h + 0.5, w, 0.06, 0.08, NEONS[k])
    if k in (1, 3):
        a.cyl(-w / 4, -1.5, h + 0.5, 0.12, 8.0, "FMetalDark", segs=6)
        a.ico((-w / 4, -1.5, h + 8.6), 0.25, "FNeonRed", subdiv=1)
    ASSETS.append(a.finish())


def lay_street():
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
            place("SM_Future_Bldg_%d" % k, cx, cy, 0, 0.0 if side > 0 else 180.0)
            x -= w + rnd() * 150.0


# ------------------------------------------------------------------ props
def build_props():
    a = Asset("SM_Future_StreetLamp")
    a.cyl(0, 0, 0, 0.1, 6.0, "FMetalDark", segs=8)
    a.boxz(0.6, 0, 5.9, 1.4, 0.18, 0.12, "FMetalDark")
    a.boxz(0.9, 0, 5.82, 1.0, 0.12, 0.06, "FNeonCyan")
    a.boxz(0, 0, 1.0, 0.24, 0.24, 1.2, "FPanel")          # 足もとの案内板
    a.boxz(0.13, 0, 1.2, 0.02, 0.18, 0.8, "FWindowCool")
    ASSETS.append(a.finish())
    for (lx, ly) in ((-2800, -900), (-2800, 900), (-1000, -1700), (-1000, 1700), (1500, -1700), (1500, 1700)):
        place("SM_Future_StreetLamp", lx, ly, 0, 0)
    for x in range(-4500, -17000, -2500):
        for side in (-1, 1):
            place("SM_Future_StreetLamp", x, side * 760, 15, 90 if side < 0 else -90)

    # 時報ポール（未来の移動とセーブの点）
    a = Asset("SM_Future_TimePole")
    a.cyl(0, 0, 0, 0.6, 0.3, "FMetalDark", segs=16)
    a.cyl(0, 0, 0.3, 0.25, 4.2, "FPanel", segs=12)
    for z in (1.5, 2.6, 3.7):
        a.ring(z, 0.42, 0.08, 0.1, "FNeonAmber", segs=16)
    a.cyl(0, 0, 4.5, 0.55, 0.6, "FMetalDark", segs=16)
    a.cyl(0, 0, 0, 0.45, 0.05, "FGlowWhite", segs=24, rot=ROT_Y90, center=(-0.56, 0, 4.8))
    ASSETS.append(a.finish())
    place("SM_Future_TimePole", -2600, -1500, 0, 0)

    a = Asset("SM_Future_Bench")
    a.boxz(0, 0, 0.42, 2.0, 0.55, 0.1, "FPanel")
    a.boxz(0, 0, 0.0, 1.6, 0.4, 0.42, "FMetalDark")
    a.boxz(0, -0.24, 0.05, 1.5, 0.04, 0.04, "FLineCyan")
    ASSETS.append(a.finish())
    for (bx, by) in ((-1500, -2400), (-1500, 2400), (1200, -2400), (1200, 2400)):
        place("SM_Future_Bench", bx, by, 0, 0 if by < 0 else 180)

    # 案内端末（現代の自販機の場所）
    a = Asset("SM_Future_HoloKiosk")
    a.boxz(0, 0, 0, 0.9, 0.5, 2.1, "FMetalDark")
    a.boxz(0, 0.26, 0.9, 0.7, 0.02, 1.0, "FWindowCool")
    a.boxz(0, 0.27, 2.0, 0.8, 0.02, 0.06, "FNeonMagenta")
    ASSETS.append(a.finish())
    place("SM_Future_HoloKiosk", -9000, -900, 15, 180)

    # セキュリティゲート（通りの南端。見えない壁は Bounds のまま）
    a = Asset("SM_Future_SecurityGate")
    for dy in (-9, 9):
        a.boxz(0, dy, 0, 1.4, 1.4, 6.0, "FMetalDark")
        a.boxz(-0.72, dy, 0.5, 0.06, 0.3, 5.0, "FNeonRed")
    a.boxz(0, 0, 6.0, 1.6, 19.4, 1.0, "FMetalDark")
    a.boxz(-0.82, 0, 6.3, 0.06, 16.0, 0.3, "FNeonRed")
    for z in (0.6, 1.2, 1.8, 2.4):  # 光の柵
        a.boxz(0, 0, z, 0.06, 16.6, 0.05, "FNeonRed")
    ASSETS.append(a.finish())
    place("SM_Future_SecurityGate", -17200, 0, 15, 0)

    # 遠くの摩天楼（南の突き当たり）
    a = Asset("SM_Future_Skyline")
    rnd = lcg(31)
    for k in range(9):
        w = 12 + rnd() * 14
        h = 60 + rnd() * 110
        cy = -55 + k * 13.5
        cx = rnd() * 20 - 10
        a.boxz(cx, cy, 0, w, w, h, "FGlassDark")
        a.boxz(cx - w / 2 - 0.05, cy, h * 0.1, 0.1, w * 0.12, h * 0.85, NEONS[k % 5])
        z = 6.0
        while z < h - 4:
            if rnd() < 0.5:
                a.boxz(cx - w / 2 - 0.04, cy + (rnd() - 0.5) * w * 0.6, z, 0.08, w * 0.3, 1.2, "FWindowWarm")
            z += 5.0
        a.boxz(cx, cy, h, w * 0.4, w * 0.4, 0.8, "FNeonRed")
    ASSETS.append(a.finish())
    place("SM_Future_Skyline", -24000, 0, 0, 0)

    # ドローン（浮いているだけ。当たり判定は UE 側で切る）
    a = Asset("SM_Future_Drone")
    a.boxz(0, 0, 0, 0.7, 0.7, 0.22, "FDrone")
    for sx in (-1, 1):
        for sy in (-1, 1):
            a.box((sx * 0.45, sy * 0.45, 0.1), (0.6, 0.06, 0.04), "FDrone",
                  rot=Matrix.Rotation(math.radians(45 * sx * sy), 3, "Z"))
            a.cyl(sx * 0.62, sy * 0.62, 0.12, 0.28, 0.02, "FMetalDark", segs=12)
    a.ico((0.38, 0, 0.0), 0.06, "FNeonRed", subdiv=1)
    a.ico((-0.38, 0, 0.0), 0.06, "FNeonRed", subdiv=1)
    ASSETS.append(a.finish())
    for i, (dx, dy, dz, yaw) in enumerate(((-3500, -600, 2200, 20), (-6200, 500, 2800, -30), (-9800, -300, 1900, 60),
                                          (-13000, 400, 3300, 0), (1500, 1200, 2600, 120), (-1800, -1800, 3600, -70))):
        place("SM_Future_Drone", dx, dy, dz, yaw, tags=["NoCollision"], label="SM_Future_Drone_%d" % i)

    # 塔の西の植え込み（現代の大木の場所）。ガラスの覆いの中に低木
    a = Asset("SM_Future_GreenPod")
    a.cyl(0, 0, 0, 2.2, 0.5, "FMetalDark", segs=24)
    a.ring(0.5, 2.15, 0.12, 0.06, "FLineCyan", segs=32)
    for (dx, dy, s) in ((0, 0, 0.9), (0.8, 0.5, 0.6), (-0.7, -0.4, 0.7), (0.3, -0.9, 0.5)):
        a.ico((dx, dy, 0.5 + s * 0.6), s, "FLeaf", scale=(1, 1, 0.8))
    ASSETS.append(a.finish())
    place("SM_Future_GreenPod", 0, -1300, 0, 0)


# ------------------------------------------------------------------ 塔の中「時報機の間」（番人戦）
# 塔の中は街とは別の場所に作り、扉で移す（docs/マップ設計.md: 屋内は扉から入る）。
# 試作では、街の地面の 200m 下（UE の Z = HALL_Z）に置く。部屋の床の中心が (0, 0, HALL_Z)。
# 入口の通路は -X（塔の正面と同じ向き）。床は大きな文字盤で、真ん中の台に時報機（Tripo）が立つ。
HALL_Z = -20000.0
HALL_R = 16.0     # 部屋の半径 (m)
HALL_H = 14.0     # 天井の高さ (m)
# 塔広場の扉の前の結晶壁（UE の cm）。Tripo の塔の扉の前に合わせる
CRYSTAL_X = -1180.0


def build_tower_hall():
    a = Asset("SM_Future_TowerHall")
    R, H = HALL_R, HALL_H
    # 床（文字盤）
    a.cyl(0, 0, -0.4, R + 1.0, 0.4, "FPanel", segs=64)
    a.ring(0.01, 12.0, 0.18, 0.02, "FLineCyan", segs=64)
    a.ring(0.01, 4.6, 0.12, 0.02, "FLineCyan", segs=40)
    for k in range(12):                                   # 時の目盛り。6時（-X、入口）は空ける
        ang = math.radians(30 * k)
        if k == 6:
            continue
        ln = 2.2 if k % 3 == 0 else 1.2
        a.box((13.6 * math.cos(ang), 13.6 * math.sin(ang), 0.02), (ln, 0.35, 0.04), "FGlowWhite",
              rot=Matrix.Rotation(ang, 3, "Z"))
    # 床の針（5時59分。長針は 59 分、短針は 5 時の手前）。時計回りに見えるよう、上から見て 12 時を +X に
    for deg, ln, w in ((59 * 6.0, 11.0, 0.35), ((5 + 59 / 60.0) * 30.0, 7.0, 0.55)):
        r = math.radians(-deg)
        a.box((ln / 2 * math.cos(r), ln / 2 * math.sin(r), 0.03), (ln, w, 0.05), "FClockHand",
              rot=Matrix.Rotation(r, 3, "Z"))
    # 真ん中の台（時報機をのせる）
    a.cyl(0, 0, 0, 3.4, 0.5, "FMetalDark", segs=40)
    a.ring(0.5, 3.35, 0.12, 0.05, "FNeonCyan", segs=40)
    # 壁（入口の 6 時方向は ±11 度あける）
    segs = 48
    seg_len = 2 * math.pi * (R + 0.5) / segs * 1.08
    for k in range(segs):
        ang = 2 * math.pi * k / segs
        d = abs(((math.degrees(ang) - 180.0) + 180.0) % 360.0 - 180.0)
        if d < 11.0:
            a.box(((R + 0.5) * math.cos(ang), (R + 0.5) * math.sin(ang), 5.0 + (H - 5.0) / 2), (1.0, seg_len, H - 5.0),
                  "FMetalDark", rot=Matrix.Rotation(ang, 3, "Z"))   # 入口の上だけ
            continue
        a.box(((R + 0.5) * math.cos(ang), (R + 0.5) * math.sin(ang), H / 2), (1.0, seg_len, H), "FMetalDark",
              rot=Matrix.Rotation(ang, 3, "Z"))
    # 柱 12 本と光の筋（入口の両脇も柱）
    for k in range(12):
        ang = math.radians(15 + 30 * k)
        cx, cy = (R - 0.6) * math.cos(ang), (R - 0.6) * math.sin(ang)
        a.box((cx, cy, H / 2), (1.0, 1.0, H), "FPanel", rot=Matrix.Rotation(ang, 3, "Z"))
        a.box(((R - 1.13) * math.cos(ang), (R - 1.13) * math.sin(ang), H / 2), (0.06, 0.18, H - 1.0), "FNeonCyan",
              rot=Matrix.Rotation(ang, 3, "Z"))
    a.ring(0.35, R - 0.05, 0.12, 0.08, "FNeonCyan", segs=64)
    a.ring(H - 1.0, R - 0.05, 0.25, 0.35, "FNeonCyan", segs=64)
    # 天井と天窓（白い光の円盤が部屋の明かり）
    a.cyl(0, 0, H, R + 1.0, 0.6, "FMetalDark", segs=64)
    a.cyl(0, 0, H - 0.05, 3.5, 0.05, "FGlowWhite", segs=40)
    a.ring(H - 0.1, 6.0, 0.3, 0.2, "FNeonCyan", segs=40)
    # 入口の通路（-X へ 8m）
    x0, x1, w, h = -(R + 0.3), -(R + 8.5), 4.4, 5.0
    a.boxz((x0 + x1) / 2, 0, -0.4, x0 - x1, w + 1.0, 0.4, "FPanel")
    for sy in (-1, 1):
        a.boxz((x0 + x1) / 2, sy * (w / 2 + 0.4), 0, x0 - x1, 0.8, h, "FMetalDark")
        a.boxz((x0 + x1) / 2, sy * (w / 2 - 0.02), 0.3, x0 - x1, 0.04, 0.1, "FLineCyan")
    a.boxz((x0 + x1) / 2, 0, h, x0 - x1, w + 1.6, 0.5, "FMetalDark")
    a.boxz(x1 - 0.4, 0, 0, 0.8, w + 1.6, h + 0.5, "FMetalDark")      # 突き当たり（外への扉）
    a.boxz(x1 + 0.02, 0, 0, 0.06, 2.6, 3.4, "FPanel")
    for sy in (-1, 1):
        a.boxz(x1 + 0.05, sy * 1.4, 0, 0.08, 0.14, 3.6, "FNeonCyan")
    a.boxz(x1 + 0.05, 0, 3.5, 0.08, 2.9, 0.14, "FNeonCyan")
    ASSETS.append(a.finish())
    place("SM_Future_TowerHall", 0, 0, HALL_Z, 0, tags=["TowerHall"], era=False)

    # 結晶壁（塔広場の扉を塞ぐ。初炎の環で壊す。試作では E）
    a = Asset("SM_Future_CrystalWall")
    rnd = lcg(5959)
    for i in range(26):
        y = (rnd() - 0.5) * 6.0
        z = rnd() * 3.2
        s = 0.5 + rnd() * 0.9
        a.ico((rnd() * 0.8 - 0.4, y, z + s), s, "FCrystal", scale=(0.45, 0.6, 1.5 + rnd()), subdiv=1)
    a.boxz(0, 0, 0, 0.6, 6.4, 0.3, "FCrystal")
    ASSETS.append(a.finish())
    place("SM_Future_CrystalWall", CRYSTAL_X, 0, 0, 0, tags=["CrystalWall"])

    # 部屋に置く Tripo のもの（Blender のキットには無い。SM_TP_Future_* だけを置く）
    place("SM_Future_TimeSignal", 0, 0, HALL_Z + 50, 0, tags=["TowerHall"], era=False)
    for k, deg in enumerate((-120, -60, 0, 60, 120)):    # 壁の大歯車（柱と柱のあいだ。入口の 180 度は空ける）
        r = math.radians(deg)
        place("SM_Future_WallGear", (HALL_R - 1.7) * 100 * math.cos(r), (HALL_R - 1.7) * 100 * math.sin(r),
              HALL_Z + 650, deg, tags=["TowerHall", "NoCollision"], label="SM_Future_WallGear_%d" % k, era=False)
    for k, deg in enumerate((-120, 0, 120)):              # 制御盤（真ん中を向く）
        r = math.radians(deg + 30)
        place("SM_Future_Console", 1150 * math.cos(r), 1150 * math.sin(r), HALL_Z, deg + 30,
              tags=["TowerHall"], label="SM_Future_Console_%d" % k, era=False)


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
build_tower_hall()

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
    if ob.name.endswith("Ground") or ob.name in ("SM_Future_Street", "SM_Future_Skyline"):
        ob.hide_set(True)
        continue
    ob.location.x = x
    x += max(ob.dimensions.x, 4.0) + 4.0
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("EXPORTED", len(ASSETS), "assets,", len(PLACEMENTS), "placements")
