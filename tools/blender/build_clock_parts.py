# 刻のカケラ: 動かせる時計の部品（文字盤と針3本）を作り、FBX に書き出す
#
# 使い方（リポジトリ直下で。開いている Blender には触らない）:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/blender/build_clock_parts.py
#
# 出力: Art/Export/Clock/SM_Clock_*.fbx → tools/unreal/setup_clocks.py で取り込み、BP_ClockHands に付ける
#
# 決まり（UE の BP_ClockHands と合わせる）:
#   - 大きさは半径 1m の文字盤が基準。UE ではアクタの拡大で文字盤の大きさに合わせる
#   - 原点は文字盤の中心。文字盤の表は -X（UE の南）を向く。針は 12 時（+Z）を指した形で作る
#   - 針は X 方向に少しずつ手前（-X）へずらして重ねる（短針 → 長針 → 秒針）
#   - Blender の -Y が UE の +Y（見る人の右）

import bpy
import bmesh
import math
import os
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "Export", "Clock")
os.makedirs(OUT, exist_ok=True)

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)


def mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    return m


def build(name, parts):
    """parts: [(slot, kind, args)]  kind = box(center, size, rotX) / disc(center_x, r, depth, segs)"""
    bm = bmesh.new()
    slots = []
    for slot, kind, args in parts:
        if slot not in slots:
            slots.append(slot)
        idx = slots.index(slot)
        if kind == "box":
            c, s, rx = args
            m = Matrix.Rotation(rx, 4, "X") @ Matrix.Translation(Vector(c)) @ Matrix.Diagonal(Vector((s[0], s[1], s[2], 1.0)))
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
        else:
            cx, r, depth, segs = args
            m = Matrix.Translation(Vector((cx, 0, 0))) @ Matrix.Rotation(math.radians(90), 4, "Y")
            res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                                        radius1=r, radius2=r, depth=depth, matrix=m)
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(mat(s))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, path_mode="AUTO")


# 文字盤: 円盤と縁、12 の目盛り（3・6・9・12 は長い）
face = [("ClockFace", "disc", (0.0, 1.0, 0.03, 48)),
        ("ClockRim", "disc", (0.012, 1.08, 0.03, 48))]
for k in range(12):
    ang = math.radians(30 * k)
    ln = 0.2 if k % 3 == 0 else 0.11
    w = 0.05 if k % 3 == 0 else 0.03
    r = 0.86 - ln / 2
    face.append(("ClockMark", "box", ((-0.02, 0, r), (0.012, w, ln), -ang)))
build("SM_Clock_Face", face)

# 針（12 時を指す。少しだけ反対側にはみ出す）
build("SM_Clock_HandHour", [("ClockHand", "box", ((-0.03, 0, 0.21), (0.014, 0.075, 0.56), 0.0))])
build("SM_Clock_HandMinute", [("ClockHand", "box", ((-0.045, 0, 0.33), (0.014, 0.045, 0.8), 0.0))])
build("SM_Clock_HandSecond", [("ClockSecond", "box", ((-0.06, 0, 0.3), (0.01, 0.018, 0.92), 0.0)),
                              ("ClockSecond", "disc", (-0.06, 0.045, 0.014, 16))])
print("clock parts ->", OUT)
