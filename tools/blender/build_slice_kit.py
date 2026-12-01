# 刻のカケラ: 試作（時計塔の通り、過去と現代）のアセットを Blender で作り、FBX と配置表を書き出す
#
# 使い方（リポジトリ直下で）:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --python tools/blender/build_slice_kit.py
#
# 出力:
#   Art/Blender/slice_kit.blend       作ったものをまとめた元データ
#   Art/Export/Slice/SM_*.fbx         UE に読み込むメッシュ（1アセット1ファイル、原点は接地面の中心）
#   Art/Export/Slice/placements.json  UE での置き場所（UE の座標、cm）とタグ
#
# 座標: Blender はメートル、Z上。UE に入ると Y が反転する（UE_y = -Blender_y）。
# 建物の正面は Blender の +Y（UE では -Y）に向けて作る。

import bpy
import bmesh
import json
import math
import os
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXPORT_DIR = os.path.join(ROOT, "Art", "Export", "Slice")
BLEND_PATH = os.path.join(ROOT, "Art", "Blender", "slice_kit.blend")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(os.path.dirname(BLEND_PATH), exist_ok=True)

# ------------------------------------------------------------------ materials
PALETTE = {
    "Stone":      ((0.55, 0.46, 0.33), 0.9),
    "StoneDark":  ((0.36, 0.31, 0.25), 0.9),
    "Plaster":    ((0.78, 0.72, 0.60), 0.85),
    "Timber":     ((0.30, 0.19, 0.10), 0.8),
    "RoofTile":   ((0.45, 0.17, 0.10), 0.75),
    "Cobble":     ((0.40, 0.37, 0.32), 0.95),
    "Soil":       ((0.24, 0.16, 0.09), 1.0),
    "Leaf":       ((0.13, 0.36, 0.10), 0.9),
    "Bark":       ((0.28, 0.18, 0.09), 0.95),
    "Brass":      ((0.72, 0.53, 0.20), 0.35),
    "ClockFace":  ((0.90, 0.88, 0.80), 0.5),
    "ClockHand":  ((0.04, 0.04, 0.04), 0.4),
    "Concrete":   ((0.52, 0.52, 0.54), 0.8),
    "ConcreteLt": ((0.70, 0.69, 0.66), 0.8),
    "Brick":      ((0.48, 0.24, 0.17), 0.85),
    "Glass":      ((0.16, 0.24, 0.32), 0.15),
    "WindowDark": ((0.07, 0.09, 0.12), 0.3),
    "SignRed":    ((0.75, 0.18, 0.13), 0.5),
    "SignBlue":   ((0.12, 0.28, 0.62), 0.5),
    "Awning":     ((0.20, 0.42, 0.30), 0.8),
    "Asphalt":    ((0.06, 0.06, 0.07), 0.9),
    "LineWhite":  ((0.85, 0.85, 0.82), 0.6),
    "Metal":      ((0.25, 0.26, 0.28), 0.4),
    "Barrier":    ((0.85, 0.55, 0.10), 0.6),
    "Ground":     ((0.20, 0.19, 0.17), 0.95),
    "Grass":      ((0.18, 0.32, 0.12), 0.95),
}
MATS = {}


def get_mat(name):
    if name in MATS:
        return MATS[name]
    col, rough = PALETTE[name]
    m = bpy.data.materials.new("M_" + name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if name in ("Brass", "Metal", "ClockHand"):
        bsdf.inputs["Metallic"].default_value = 0.8
    MATS[name] = m
    return m


# ------------------------------------------------------------------ builder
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
        """center=(x,y,z) of box center, size=(sx,sy,sz) in m. rot: Matrix(3x3) or None."""
        m = Matrix.Translation(Vector(center))
        if rot is not None:
            m = m @ rot.to_4x4()
        m = m @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        faces = {f for v in res["verts"] for f in v.link_faces}
        self._tag(faces, mat)

    def boxz(self, cx, cy, z0, sx, sy, sz, mat, rot=None):
        self.box((cx, cy, z0 + sz / 2.0), (sx, sy, sz), mat, rot)

    def cyl(self, cx, cy, z0, r1, depth, mat, segs=16, r2=None, rot=None, center=None):
        r2 = r1 if r2 is None else r2
        if center is None:
            m = Matrix.Translation(Vector((cx, cy, z0 + depth / 2.0)))
        else:
            m = Matrix.Translation(Vector(center))
        if rot is not None:
            m = m @ rot.to_4x4()
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                    radius1=r1, radius2=r2, depth=depth, matrix=m)
        faces = {f for v in res["verts"] for f in v.link_faces}
        self._tag(faces, mat)

    def ico(self, center, radius, mat, scale=(1, 1, 1), subdiv=2):
        m = Matrix.Translation(Vector(center)) @ Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=subdiv, radius=radius, matrix=m)
        faces = {f for v in res["verts"] for f in v.link_faces}
        self._tag(faces, mat)

    def poly(self, verts, faces, mat):
        vs = [self.bm.verts.new(v) for v in verts]
        fs = [self.bm.faces.new([vs[i] for i in f]) for f in faces]
        self._tag(fs, mat)

    def gable_roof(self, w, d, z0, h, mat, overhang=0.3):
        """ridge along X; w along X, d along Y."""
        x0, x1 = -w / 2 - overhang, w / 2 + overhang
        y0, y1 = -d / 2 - overhang, d / 2 + overhang
        t = 0.18
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, 0, z0 + h), (x1, 0, z0 + h),
             (x0, y0, z0 + t), (x1, y0, z0 + t), (x1, y1, z0 + t), (x0, y1, z0 + t), (x0, 0, z0 + h + t), (x1, 0, z0 + h + t)]
        f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5),
             (6, 10, 11, 7), (8, 11, 10, 9), (6, 9, 10), (7, 11, 8),
             (0, 6, 7, 1), (2, 8, 9, 3)]
        self.poly(v, f, mat)

    def pyramid(self, half, z0, h, mat):
        v = [(-half, -half, z0), (half, -half, z0), (half, half, z0), (-half, half, z0), (0, 0, z0 + h)]
        f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]
        self.poly(v, f, mat)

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
        # UV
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


def place(mesh, x, y, z=0.0, yaw=0.0, tags=(), label=None):
    """UE coordinates in cm."""
    PLACEMENTS.append({"mesh": mesh, "label": label or mesh, "x": round(x, 1), "y": round(y, 1),
                       "z": round(z, 1), "yaw": yaw, "tags": list(tags)})


def clock_hands_south(a, cx, cz, x_front, dia, hour, minute):
    """face on the -X side (UE south). viewer looks +X; screen right = UE +Y = Blender -Y."""
    for ang, ln, w in (((hour % 12 + minute / 60.0) * 30.0, dia * 0.28, dia * 0.05), (minute * 6.0, dia * 0.42, dia * 0.03)):
        r = math.radians(ang)
        c = (x_front, -math.sin(r) * ln / 2, cz + math.cos(r) * ln / 2)
        a.box(c, (0.04, w, ln), "ClockHand", rot=Matrix.Rotation(r, 3, "X"))


def clock_hands_facing_plusY(a, cx, y_front, cz, dia, hour, minute):
    """face looking toward Blender +Y (UE -Y). viewer screen right = UE -X = Blender -X."""
    for ang, ln, w in (((hour % 12 + minute / 60.0) * 30.0, dia * 0.28, dia * 0.05), (minute * 6.0, dia * 0.42, dia * 0.03)):
        r = math.radians(ang)
        c = (cx - math.sin(r) * ln / 2, y_front, cz + math.cos(r) * ln / 2)
        a.box(c, (w, 0.04, ln), "ClockHand", rot=Matrix.Rotation(-r, 3, "Y"))


ROT_Y90 = Matrix.Rotation(math.radians(90), 3, "Y")
ROT_X90 = Matrix.Rotation(math.radians(90), 3, "X")

# ------------------------------------------------------------------ ground
def build_ground():
    a = Asset("SM_Common_Ground")
    a.boxz(0, 0, -0.2, 320, 160, 0.2, "Ground")
    ASSETS.append(a.finish())
    place("SM_Common_Ground", -7000, 0, 0)

    # past plaza + street: cobble slabs with a stone border
    a = Asset("SM_Past_PlazaGround")
    a.boxz(0, 0, 0, 60, 60, 0.05, "Cobble")
    for i in range(-29, 30, 2):  # paving joints
        a.boxz(i, 0, 0.05, 0.06, 60, 0.005, "StoneDark")
    a.boxz(0, 0, 0.05, 6.0, 6.0, 0.05, "StoneDark")  # around tower base
    ASSETS.append(a.finish())
    place("SM_Past_PlazaGround", 0, 0, 0, tags=["Era_Past"])

    a = Asset("SM_Past_StreetGround")
    a.boxz(0, 0, 0, 145, 20, 0.05, "Cobble")
    a.boxz(0, 0, 0.05, 145, 1.2, 0.01, "StoneDark")  # gutter line in the middle
    ASSETS.append(a.finish())
    place("SM_Past_StreetGround", -10250, 0, 0, tags=["Era_Past"])

    a = Asset("SM_Present_PlazaGround")
    a.boxz(0, 0, 0, 60, 60, 0.05, "ConcreteLt")
    for i in range(-28, 29, 4):
        a.boxz(i, 0, 0.05, 0.05, 60, 0.004, "Concrete")
        a.boxz(0, i, 0.05, 60, 0.05, 0.004, "Concrete")
    ASSETS.append(a.finish())
    place("SM_Present_PlazaGround", 0, 0, 0, tags=["Era_Present"])

    a = Asset("SM_Present_Street")
    a.boxz(0, 0, 0, 145, 14, 0.05, "Asphalt")
    for i in range(-70, 71, 6):  # center dashed line
        a.boxz(i, 0, 0.05, 3.0, 0.15, 0.005, "LineWhite")
    for side in (-1, 1):
        a.boxz(0, side * 8.5, 0, 145, 3.0, 0.15, "Concrete")  # sidewalk
        a.boxz(0, side * 7.05, 0, 145, 0.1, 0.17, "ConcreteLt")  # curb
    ASSETS.append(a.finish())
    place("SM_Present_Street", -10250, 0, 0, tags=["Era_Present"])

    a = Asset("SM_Present_Crosswalk")
    a.boxz(0, 0, 0, 6, 20, 0.05, "Asphalt")
    for k in range(6):
        a.boxz(0, -9 + k * 3.6, 0.05, 3, 1.6, 0.005, "LineWhite")
    ASSETS.append(a.finish())
    place("SM_Present_Crosswalk", -17900, 0, 0, tags=["Era_Present"])


# ------------------------------------------------------------------ buildings
PAST_VARIANTS = [(10.0, 7.0), (12.0, 9.0), (14.0, 8.0), (16.0, 10.0), (19.0, 7.5)]
PRESENT_VARIANTS = [(12.0, 12.0), (15.0, 18.0), (18.0, 10.0), (20.0, 24.0), (14.0, 15.0)]
DEPTH = 11.0


def build_past_house(k, w, h):
    a = Asset("SM_Past_House_%d" % k)
    d = DEPTH
    timber = k % 2 == 1
    body = "Plaster" if timber else "Stone"
    a.boxz(0, 0, 0, w, d, 0.6, "StoneDark")  # plinth
    a.boxz(0, 0, 0.6, w, d, h - 0.6, body)
    fy = d / 2  # facade at +Y
    if timber:  # half-timbering on the facade
        for x in [i for i in range(int(-w / 2) + 1, int(w / 2), 2)]:
            a.boxz(x, fy + 0.05, 0.6, 0.25, 0.12, h - 0.6, "Timber")
        a.boxz(0, fy + 0.05, h * 0.5, w, 0.12, 0.25, "Timber")
    # door
    a.boxz(0, fy + 0.03, 0.0, 1.4, 0.12, 2.5, "Timber")
    a.boxz(0, fy + 0.08, 2.5, 1.8, 0.16, 0.3, "StoneDark")
    # windows (two rows)
    for row_z in (1.4, h * 0.5 + 0.6):
        if row_z + 1.4 > h:
            continue
        for x in [x for x in range(int(-w / 2) + 2, int(w / 2) - 1, 3) if abs(x) > 1.5]:
            a.boxz(x, fy + 0.02, row_z, 1.0, 0.1, 1.3, "WindowDark")
            a.boxz(x, fy + 0.08, row_z - 0.12, 1.3, 0.2, 0.12, "StoneDark")
            a.boxz(x, fy + 0.06, row_z, 0.08, 0.12, 1.3, "Timber")
    a.gable_roof(w, d, h, 3.2, "RoofTile")
    if k in (1, 3):
        a.boxz(w / 4, -1.5, h + 1.0, 0.8, 0.8, 3.5, "StoneDark")
    ASSETS.append(a.finish())


def build_present_building(k, w, h):
    a = Asset("SM_Present_Bldg_%d" % k)
    d = DEPTH
    body = ["Concrete", "ConcreteLt", "Brick", "Concrete", "ConcreteLt"][k]
    a.boxz(0, 0, 0, w, d, h, body)
    fy = d / 2
    # ground floor shop front
    a.boxz(0, fy + 0.02, 0.2, w - 2.0, 0.1, 3.0, "Glass")
    a.boxz(0, fy + 0.05, 0.0, w - 1.6, 0.16, 0.2, "Metal")
    a.boxz(0, fy + 0.75, 3.3, w - 1.0, 1.5, 0.12, "Awning")
    a.boxz(0, fy + 0.10, 3.6, w * 0.6, 0.2, 1.0, "SignRed" if k % 2 == 0 else "SignBlue")
    # upper floors: window bands
    z = 4.8
    while z + 1.8 < h - 0.5:
        a.boxz(0, fy + 0.02, z, w - 1.6, 0.1, 1.6, "WindowDark")
        for x in range(int(-w / 2) + 2, int(w / 2) - 1, 2):
            a.boxz(x, fy + 0.07, z, 0.12, 0.12, 1.6, "Metal")
        z += 3.0
    a.boxz(0, 0, h, w + 0.2, d + 0.2, 0.4, "ConcreteLt")  # parapet
    if k in (1, 3):
        a.boxz(-w / 4, -2, h + 0.4, 2.0, 2.0, 1.6, "Metal")  # rooftop unit
    # vertical sign on the side corner
    a.boxz(w / 2 - 0.4, fy + 0.6, 5.0, 0.2, 0.9, 4.0, "SignBlue" if k % 2 == 0 else "SignRed")
    ASSETS.append(a.finish())


def lcg():
    s = [12345]

    def r():
        s[0] = (s[0] * 1103515245 + 12345) % 2147483648
        return s[0] / 2147483648.0
    return r


def lay_street(era, variants, prefix, gaps):
    rnd = lcg() if era == "Past" else (lambda r=lcg(): (r(), r())[1])
    rnd = lcg()
    if era == "Present":
        for _ in range(7):
            rnd()
    tags = ["Era_" + era]
    for side in (-1, 1):
        x = -3300.0
        while x > -17300.0:
            k = int(rnd() * len(variants)) % len(variants)
            w = variants[k][0] * 100.0
            if x - w < -17400.0:
                # pick the narrowest that fits, or stop
                k = min(range(len(variants)), key=lambda i: variants[i][0])
                w = variants[k][0] * 100.0
                if x - w < -17400.0:
                    break
            cx = x - w / 2.0
            cy = side * (1000.0 + DEPTH * 100.0 / 2.0)
            # facade faces UE -Y by default (east side, side=+1). west side faces +Y -> yaw 180
            yaw = 0.0 if side > 0 else 180.0
            place("%s_%d" % (prefix, k), cx, cy, 0, yaw, tags)
            x -= w + gaps[0] + rnd() * (gaps[1] - gaps[0])


# ------------------------------------------------------------------ towers
def build_past_tower():
    a = Asset("SM_Past_ClockTower")
    a.boxz(0, 0, 0, 14, 14, 4, "StoneDark")
    a.boxz(0, 0, 4, 12, 12, 26, "Stone")
    for z in (10, 18):  # string courses
        a.boxz(0, 0, z, 12.4, 12.4, 0.4, "StoneDark")
    for sx in (-1, 1):  # corner buttresses
        for sy in (-1, 1):
            a.boxz(sx * 6.1, sy * 6.1, 0, 1.4, 1.4, 30, "StoneDark")
    # belfry: four corner posts and a floor, open arches
    a.boxz(0, 0, 30, 13, 13, 0.5, "Timber")
    for sx in (-1, 1):
        for sy in (-1, 1):
            a.boxz(sx * 5.8, sy * 5.8, 30.5, 1.2, 1.2, 4.5, "Timber")
    a.boxz(0, 0, 35, 13.4, 13.4, 0.6, "Timber")
    a.cyl(0, 0, 31.5, 1.6, 2.4, "Brass", segs=16, r2=0.9)  # the bell
    a.pyramid(7.4, 35.6, 12.0, "RoofTile")
    # clock face on the south (-X) side, 4:20
    a.cyl(0, 0, 0, 3.0, 0.15, "ClockFace", segs=32, rot=ROT_Y90, center=(-6.08, 0, 25.0))
    a.cyl(0, 0, 0, 3.2, 0.1, "Brass", segs=32, rot=ROT_Y90, center=(-6.02, 0, 25.0))
    clock_hands_south(a, 0, 25.0, -6.2, 6.0, 4, 20)
    # arched door
    a.boxz(-7.02, 0, 0, 0.1, 2.4, 3.4, "Timber")
    ASSETS.append(a.finish())
    place("SM_Past_ClockTower", 0, 0, 0, 0, ["Era_Past"])


def build_present_tower():
    """hollow; 2F window on the UE -Y side (= Blender +Y); stopped clock inside on the opposite wall."""
    a = Asset("SM_Present_ClockTower")
    H = 28.0
    t = 0.5
    # walls: N(+X), S(-X), E(UE +Y = Blender -Y), W(UE -Y = Blender +Y) with window
    a.boxz(5.75, 0, 0, t, 12, H, "Brick")
    a.boxz(-5.75, 0, 0, t, 12, H, "Brick")
    a.boxz(0, -5.75, 0, 11, t, H, "Brick")
    wy = 5.75
    a.boxz(0, wy, 0, 11, t, 5.2, "Brick")
    a.boxz(0, wy, 8.2, 11, t, H - 8.2, "Brick")
    a.boxz(3.75, wy, 5.2, 3.5, t, 3.0, "Brick")
    a.boxz(-3.75, wy, 5.2, 3.5, t, 3.0, "Brick")
    a.boxz(0, wy + 0.45, 5.0, 4.2, 1.4, 0.2, "ConcreteLt")  # sill
    a.boxz(0, wy + 0.3, 8.2, 4.6, 0.8, 0.3, "ConcreteLt")   # lintel
    a.boxz(0, 0, 4.8, 11, 11, 0.3, "Timber")                # 2F floor
    # trims and corners
    for z in (0, 12, 22):
        a.boxz(0, 0, z, 12.3, 12.3, 0.5, "ConcreteLt")
    for sx in (-1, 1):
        for sy in (-1, 1):
            a.boxz(sx * 6.0, sy * 6.0, 0, 0.8, 0.8, H, "ConcreteLt")
    a.boxz(0, 0, H, 13, 13, 0.6, "Concrete")
    a.pyramid(4.6, H + 0.6, 5.0, "Metal")
    # exterior clock on the south face. 針は焼き込まず UE の BP_ClockHands で付ける（ふだんは 5時59分59秒で止まり、
    # 敗北エンドでは動き出す。tools/unreal/setup_clocks.py）
    a.cyl(0, 0, 0, 3.0, 0.15, "ClockFace", segs=32, rot=ROT_Y90, center=(-6.08, 0, 22.0 - 2.0))
    a.cyl(0, 0, 0, 3.2, 0.1, "Metal", segs=32, rot=ROT_Y90, center=(-6.02, 0, 20.0))
    # closed entrance (south) with barrier
    a.boxz(-6.3, 0, 0, 0.3, 3.0, 3.2, "Timber")
    a.boxz(-6.6, 0, 1.0, 0.15, 4.5, 0.25, "Barrier")
    a.boxz(-6.6, 0, 0.4, 0.15, 4.5, 0.25, "Barrier")
    # stopped clock inside 2F on the far wall (Blender -Y wall), facing +Y
    a.cyl(0, 0, 0, 1.1, 0.12, "ClockFace", segs=32, rot=ROT_X90, center=(0, -5.44, 7.0))
    a.cyl(0, 0, 0, 1.2, 0.08, "Brass", segs=32, rot=ROT_X90, center=(0, -5.49, 7.0))
    clock_hands_facing_plusY(a, 0, -5.35, 7.0, 2.2, 5, 59)
    # a little interior: workbench and gears so the room reads as a clock room
    a.boxz(3.5, -3.5, 5.1, 2.5, 1.2, 0.9, "Timber")
    a.cyl(0, 0, 0, 0.9, 0.15, "Brass", segs=12, rot=ROT_X90, center=(-3.0, -5.3, 6.3))
    a.cyl(0, 0, 0, 0.6, 0.15, "Brass", segs=10, rot=ROT_X90, center=(-1.8, -5.3, 7.4))
    ASSETS.append(a.finish())
    place("SM_Present_ClockTower", 0, 0, 0, 0, ["Era_Present"])


# ------------------------------------------------------------------ tree & sapling
def build_tree():
    # tree center in UE: (0, -1300). Blender local origin = tree center.
    a = Asset("SM_Present_BigTree")
    a.cyl(0, 0, 0.5, 1.3, 2.0, "Bark", segs=12, r2=1.1)
    a.cyl(0, 0, 2.5, 1.1, 13.0, "Bark", segs=12, r2=0.7)
    # branch platforms: UE angles measured from +X toward UE +Y. Blender y = -UE y.
    # 枝は幹から離して（半径 2.5 m）、上の枝と重ならないようにする（重なると跳んだとき頭がつかえる）。
    # 進む向き（幹のまわり）に 1.5 m、外向きに 1.2 m。枝と枝のすき間は 30 cm ほど
    # 最後の枝（0 度）は、橋の枝の下に入らないようさらに外へ（橋は x -0.9..1.7 m、この枝は 2.3..3.5 m）
    steps = [(180, 0.95, 2.5), (225, 1.80, 2.5), (270, 2.65, 2.5), (315, 3.50, 2.5), (0, 4.35, 2.9)]
    for ang, ztop, rad in steps:
        r = math.radians(ang)
        cx, cy = rad * math.cos(r), -rad * math.sin(r)
        a.box((cx, cy, ztop - 0.15), (1.2, 1.5, 0.3), "Bark", rot=Matrix.Rotation(-r, 3, "Z"))
        a.box((cx * 0.5, cy * 0.5, ztop - 0.25), (2.0, 0.5, 0.35), "Bark", rot=Matrix.Rotation(-r, 3, "Z"))
    # bridge branch toward the tower window: UE +Y => Blender -Y; top at 5.2 m
    # spans UE y from -1300 to -680 (local 0 .. +6.2 in UE => Blender 0 .. -6.2)
    a.boxz(0.4, -3.1, 4.9, 2.6, 6.2, 0.3, "Bark")  # 太めにして、最後の枝（+X 側）とつなげる
    # roots
    for k in range(5):
        r = math.radians(k * 72 + 20)
        a.box((1.6 * math.cos(r), 1.6 * math.sin(r), 0.5), (1.8, 0.5, 0.4), "Bark", rot=Matrix.Rotation(r, 3, "Z"))
    for (dx, dy, dz, s) in ((0, 0, 16.5, 7.0), (2.5, -1.5, 14.5, 4.5), (-2.5, 1.5, 15.0, 5.0), (1.0, 3.0, 17.5, 4.5), (-1.5, -3.0, 18.0, 4.0)):
        a.ico((dx, dy, dz), s / 2.0, "Leaf", scale=(1, 1, 0.8))
    ASSETS.append(a.finish())
    place("SM_Present_BigTree", 0, -1300, 0, 0, ["Era_Present", "Gimmick_BigTree"])

    a = Asset("SM_Present_Planter")
    a.cyl(0, 0, 0, 2.1, 0.5, "ConcreteLt", segs=24)
    a.cyl(0, 0, 0.45, 1.9, 0.08, "Soil", segs=24)
    ASSETS.append(a.finish())
    place("SM_Present_Planter", 0, -1300, 0, 0, ["Era_Present"])

    a = Asset("SM_Past_SoilPatch")
    a.cyl(0, 0, 0, 1.3, 0.12, "Soil", segs=16)
    a.cyl(1.5, -1.5, 0, 0.04, 1.2, "Timber", segs=6)  # stake
    ASSETS.append(a.finish())
    place("SM_Past_SoilPatch", 0, -1300, 0, 0, ["Era_Past"])

    a = Asset("SM_Past_Sapling")
    a.cyl(0, 0, 0, 0.05, 0.8, "Bark", segs=6, r2=0.03)
    for (dx, dy, dz) in ((0.15, 0, 0.7), (-0.12, 0.1, 0.6), (0, -0.12, 0.85)):
        a.ico((dx, dy, dz), 0.18, "Leaf", subdiv=1)
    ASSETS.append(a.finish())
    # the sapling is placed by the gameplay (hidden until planted)
    place("SM_Past_Sapling", 0, -1300, 12, 0, ["Era_Past", "Gimmick_Sapling"])


# ------------------------------------------------------------------ props
def build_props():
    a = Asset("SM_Past_Stall")
    a.boxz(0, 0, 0, 4.0, 3.0, 0.9, "Timber")
    for dx in (-1.8, 1.8):
        for dy in (-1.3, 1.3):
            a.boxz(dx, dy, 0.9, 0.2, 0.2, 1.6, "Timber")
    a.boxz(0, 0, 2.5, 4.4, 3.4, 0.15, "RoofTile")
    for k in range(4):
        a.boxz(-1.4 + k * 0.9, 0.6, 0.9, 0.6, 0.5, 0.35, "Brass" if k % 2 else "Leaf")
    ASSETS.append(a.finish())
    for (sx, sy) in ((-1800, -2200), (-1800, 2200), (1500, -2300), (1500, 2300)):
        place("SM_Past_Stall", sx, sy, 0, 90 if sy > 0 else -90, ["Era_Past"])

    a = Asset("SM_Past_Well")
    a.cyl(0, 0, 0, 1.3, 0.9, "Stone", segs=16)
    a.cyl(0, 0, 0.85, 1.0, 0.1, "WindowDark", segs=16)
    for dx in (-1.1, 1.1):
        a.boxz(dx, 0, 0.9, 0.2, 0.2, 2.0, "Timber")
    a.boxz(0, 0, 2.9, 2.6, 0.2, 0.2, "Timber")
    a.gable_roof(2.8, 1.6, 3.0, 0.7, "RoofTile", overhang=0.1)
    ASSETS.append(a.finish())
    place("SM_Past_Well", 1800, 0, 0, 0, ["Era_Past"])

    a = Asset("SM_Past_Lantern")
    a.cyl(0, 0, 0, 0.1, 3.0, "Timber", segs=8)
    a.boxz(0, 0, 3.0, 0.5, 0.5, 0.5, "Brass")
    a.pyramid(0.35, 3.5, 0.3, "Metal")
    ASSETS.append(a.finish())
    for (lx, ly) in ((-2800, -800), (-2800, 800), (-1000, -1600), (-1000, 1600)):
        place("SM_Past_Lantern", lx, ly, 0, 0, ["Era_Past"])

    a = Asset("SM_Past_Gate")
    for dy in (-9, 9):
        a.boxz(0, dy, 0, 2.0, 2.0, 7.0, "Stone")
    a.boxz(0, 0, 7.0, 2.2, 20.0, 2.0, "Stone")
    a.boxz(0, 0, 0, 0.6, 16.0, 6.0, "Timber")
    for dy in range(-7, 8, 2):
        a.boxz(-0.32, dy, 0, 0.06, 0.15, 6.0, "Metal")
    ASSETS.append(a.finish())
    place("SM_Past_Gate", -17200, 0, 0, 0, ["Era_Past"])

    a = Asset("SM_Past_BellHill")
    a.ico((0, 0, -6), 25.0, "Grass", scale=(1.0, 1.2, 0.6), subdiv=3)
    a.boxz(0, 0, 8.0, 4, 4, 9, "Stone")  # distant belfry
    a.pyramid(2.4, 17.0, 3.0, "RoofTile")
    ASSETS.append(a.finish())
    place("SM_Past_BellHill", -22000, 0, 0, 0, ["Era_Past"])

    a = Asset("SM_Present_StreetLamp")
    a.cyl(0, 0, 0, 0.12, 5.0, "Metal", segs=8)
    a.boxz(0.4, 0, 5.0, 1.0, 0.25, 0.15, "Metal")
    a.boxz(0.8, 0, 4.85, 0.5, 0.3, 0.15, "ClockFace")
    ASSETS.append(a.finish())
    for (lx, ly) in ((-2800, -900), (-2800, 900), (-1000, -1700), (-1000, 1700), (1500, -1700), (1500, 1700)):
        place("SM_Present_StreetLamp", lx, ly, 0, 0, ["Era_Present"])
    for x in range(-4500, -17000, -2500):
        for side in (-1, 1):
            place("SM_Present_StreetLamp", x, side * 760, 15, 90 if side < 0 else -90, ["Era_Present"])

    a = Asset("SM_Present_Bench")
    a.boxz(0, 0, 0.4, 1.8, 0.5, 0.08, "Timber")
    a.boxz(0, 0.22, 0.48, 1.8, 0.06, 0.45, "Timber")
    for dx in (-0.8, 0.8):
        a.boxz(dx, 0, 0, 0.08, 0.5, 0.4, "Metal")
    ASSETS.append(a.finish())
    for (bx, by) in ((-1500, -2400), (-1500, 2400), (1200, -2400), (1200, 2400)):
        place("SM_Present_Bench", bx, by, 0, 0 if by < 0 else 180, ["Era_Present"])

    a = Asset("SM_Present_VendingMachine")
    a.boxz(0, 0, 0, 1.0, 0.8, 1.9, "SignRed")
    a.boxz(0, 0.41, 0.9, 0.8, 0.02, 0.8, "Glass")
    for k in range(3):
        a.boxz(-0.25 + k * 0.25, 0.42, 1.2, 0.15, 0.03, 0.3, "ClockFace")
    a.boxz(0, 0.41, 0.2, 0.6, 0.04, 0.2, "WindowDark")
    ASSETS.append(a.finish())
    place("SM_Present_VendingMachine", -9000, -900, 15, 180, ["Era_Present", "Prop_Coffee"])

    a = Asset("SM_Present_Puddle")
    a.cyl(0, 0, 0, 1.8, 0.02, "Glass", segs=20)
    ASSETS.append(a.finish())
    place("SM_Present_Puddle", -12500, 250, 5, 0, ["Era_Present", "Prop_Puddle"])

    a = Asset("SM_Present_Fence")
    for dy in range(-8, 9, 2):
        a.boxz(0, dy, 0, 0.12, 0.12, 1.6, "Metal")
    for z in (0.4, 1.2):
        a.boxz(0, 0, z, 0.1, 17.0, 0.25, "Barrier")
    ASSETS.append(a.finish())
    place("SM_Present_Fence", -17200, 0, 15, 0, ["Era_Present"])

    a = Asset("SM_Present_StationFacade")
    a.boxz(0, 0, 0, 4, 30, 12, "ConcreteLt")
    a.boxz(2.02, 0, 0.2, 0.1, 20, 3.5, "Glass")
    a.boxz(2.2, 0, 9.0, 0.4, 10, 2.0, "SignBlue")
    a.cyl(0, 0, 0, 1.4, 0.15, "ClockFace", segs=24, rot=ROT_Y90, center=(2.1, 8.0, 9.5))
    ASSETS.append(a.finish())
    place("SM_Present_StationFacade", -19800, 0, 0, 180, ["Era_Present"])


# ------------------------------------------------------------------ main
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 1.0

# ------------------------------------------------------------------ signs (Tripo only)
def build_signs():
    """看板は Tripo で作ったもの（SM_TP_Present_Sign / SM_TP_Past_Sign）だけを置く。キットのメッシュは作らない"""
    for x in (-5600, -9800, -14200):
        for side in (-1, 1):
            place("SM_Present_Sign", x + side * 300, side * 900, 15, 90 if side < 0 else -90, ["Era_Present"])
    for x in (-6200, -11500, -15600):
        for side in (-1, 1):
            place("SM_Past_Sign", x - side * 400, side * 880, 0, 90 if side < 0 else -90, ["Era_Past"])


build_ground()
for k, (w, h) in enumerate(PAST_VARIANTS):
    build_past_house(k, w, h)
for k, (w, h) in enumerate(PRESENT_VARIANTS):
    build_present_building(k, w, h)
lay_street("Past", PAST_VARIANTS, "SM_Past_House", (120.0, 420.0))
lay_street("Present", PRESENT_VARIANTS, "SM_Present_Bldg", (0.0, 150.0))
build_past_tower()
build_present_tower()
build_tree()
build_props()
build_signs()

# lay the assets out side by side in the .blend so they are easy to inspect
x = 0.0
for ob in ASSETS:
    pass

for ob in ASSETS:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(EXPORT_DIR, ob.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, path_mode="AUTO")

with open(os.path.join(EXPORT_DIR, "placements.json"), "w", encoding="utf-8") as f:
    json.dump({"assets": [ob.name for ob in ASSETS], "placements": PLACEMENTS}, f, ensure_ascii=False, indent=1)

# spread out for viewing, then save
x = 0.0
for ob in ASSETS:
    if ob.name.startswith("SM_Common_Ground") or ob.name.endswith("Ground") or ob.name in ("SM_Present_Street",):
        ob.hide_set(True)
        continue
    ob.location.x = x
    x += max(ob.dimensions.x, 4.0) + 4.0
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
print("EXPORTED", len(ASSETS), "assets,", len(PLACEMENTS), "placements")
