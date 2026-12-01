# 番人「歯車の執行者」の武器: 時計の針の二刀流（右手＝長針、左手＝短針）を作り、FBX に書き出す
#
# 使い方（リポジトリ直下で。開いている Blender には触らない）:
#   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/blender/build_guardian_blades.py
#
# 出力: Art/Export/Guardian/SM_Guardian_HandMinute.fbx（長針）, SM_Guardian_HandHour.fbx（短針）
#   → tools/unreal/setup_guardian_blades.py で取り込み、BP_Boss_Guardian の手に付ける
#
# 形: 古い塔時計の針を剣にしたもの。黒い鉄の刃、真鍮の飾り輪と柄、ひびから結晶がのぞく（番人の体の結晶と同じ色）。
#   カエデの刻針の双剣（Tripo）とは形を変える。同じ物だと分かりすぎないように、壊れて継ぎ足した古い針にする
# 決まり: 原点は握りの中ほど。刃は +Z、柄頭は -Z。刃の平らな面は ±X、刃の幅は Y
import bpy
import bmesh
import math
import os
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "Export", "Guardian")
os.makedirs(OUT, exist_ok=True)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)


def build(name, parts):
    bm = bmesh.new()
    slots = []
    for slot, verts2d, z0, thick in parts:
        """verts2d: 刃の輪郭（y, z）を反時計回りに。X 方向に thick の厚みで押し出す"""
        if slot not in slots:
            slots.append(slot)
        idx = slots.index(slot)
        front = [bm.verts.new((-thick / 2, y, z + z0)) for y, z in verts2d]
        back = [bm.verts.new((thick / 2, y, z + z0)) for y, z in verts2d]
        faces = [bm.faces.new(front[::-1]), bm.faces.new(back)]
        n = len(verts2d)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((front[i], front[j], back[j], back[i])))
        for f in faces:
            f.material_index = idx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=0.5)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                             add_leaf_bones=False, bake_anim=False, path_mode="AUTO")


def ring(r_out, r_in, cz, segs=20):
    """飾り輪（y-z 面の輪）を、細い四角の集まりで作る"""
    out = []
    for k in range(segs):
        a0, a1 = 2 * math.pi * k / segs, 2 * math.pi * (k + 1) / segs
        out.append([(r_out * math.sin(a0), cz + r_out * math.cos(a0)), (r_out * math.sin(a1), cz + r_out * math.cos(a1)),
                    (r_in * math.sin(a1), cz + r_in * math.cos(a1)), (r_in * math.sin(a0), cz + r_in * math.cos(a0))][::-1])
    return out


def hand_blade(length, width, tip, ring_z, ring_r):
    """針の刃: 細い軸 → 飾り輪 → 尖った先。柄は真鍮"""
    w = width / 2
    blade = [(-w * 0.55, 0.10), (w * 0.55, 0.10), (w * 0.7, ring_z - ring_r), (w, length - tip),
             (w * 1.9, length - tip * 0.75), (0, length), (-w * 1.9, length - tip * 0.75), (-w, length - tip),
             (-w * 0.7, ring_z - ring_r)]
    parts = [("BladeIron", blade[::-1], 0.0, 0.016)]
    for q in ring(ring_r, ring_r * 0.62, ring_z):
        parts.append(("BladeBrass", q, 0.0, 0.022))
    # ひびの結晶（刃の中ほど、少し出っ張る）
    for k, z in enumerate((length * 0.42, length * 0.63)):
        s = 0.018 + 0.006 * k
        parts.append(("BladeCrystal", [(-s, z - s * 2.2), (s, z - s * 1.4), (s * 0.7, z + s * 2.4), (-s * 0.9, z + s * 1.2)], 0.0, 0.03))
    # つば（真鍮）と柄（黒い革巻き）、柄頭（真鍮の歯車の小片）
    parts.append(("BladeBrass", [(-w * 2.4, 0.07), (w * 2.4, 0.07), (w * 2.4, 0.11), (-w * 2.4, 0.11)], 0.0, 0.04))
    parts.append(("BladeGrip", [(-0.017, -0.11), (0.017, -0.11), (0.017, 0.07), (-0.017, 0.07)], 0.0, 0.034))
    pom = [(0.032 * math.sin(2 * math.pi * k / 8 + (0.2 if k % 2 else 0)) * (1.0 if k % 2 else 0.75),
            -0.13 + 0.032 * math.cos(2 * math.pi * k / 8) * (1.0 if k % 2 else 0.75)) for k in range(8)]
    parts.append(("BladeBrass", pom[::-1], 0.0, 0.03))
    return parts


# 右手: 長針（長くて細い）。左手: 短針（短くて幅広）
build("SM_Guardian_HandMinute", hand_blade(length=1.05, width=0.034, tip=0.16, ring_z=0.30, ring_r=0.055))
build("SM_Guardian_HandHour", hand_blade(length=0.74, width=0.05, tip=0.17, ring_z=0.24, ring_r=0.065))
print("blades ->", OUT)
