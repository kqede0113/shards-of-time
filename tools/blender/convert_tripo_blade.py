# Tripo の画像から3Dで作った剣（GLB）を、番人の手に付ける決まりの向き・大きさ・原点にそろえて、UE 用の FBX にする
#
# 使い方（開いている Blender には触らない）:
#   blender.exe -b --factory-startup --python tools/blender/convert_tripo_blade.py -- <in.glb> <out.fbx> <全長(m)>
#
# 決まり（BP_Boss_Guardian の BladeR / BladeL、tools/unreal/setup_guardian_blades.py の握りと同じ）:
#   - 刃は +Z、柄頭は -Z。刃の平らな面は ±X（いちばん薄い向き）、刃の幅は Y
#   - 原点は握りの中ほど（柄頭と鍔のあいだ）
#   - 全長（柄頭から刃先まで）を <全長> にそろえる
# 向きの見つけ方: 頂点の広がりの主軸（いちばん長い向き）を刃の軸にし、細いほうの端を刃先とする。
#   鍔は、柄頭側 15〜45% の中でいちばん幅の広いところ（柄頭の歯車を鍔とまちがえないように）
import bpy
import math
import os
import sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, total = argv[0], argv[1], float(argv[2])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in list(bpy.context.scene.objects):
    if o.type != "MESH":
        o.select_set(False)
bpy.ops.object.select_all(action="DESELECT")
for m in meshes:
    m.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = ob.data
pts = [v.co.copy() for v in me.vertices]
n = len(pts)
c = sum(pts, Vector()) / n

# 主軸（共分散の固有ベクトルを、べき乗法で順に求める）
def cov(vs):
    m = [[0.0] * 3 for _ in range(3)]
    for p in vs:
        d = p - c
        for i in range(3):
            for j in range(3):
                m[i][j] += d[i] * d[j]
    return Matrix(m) * (1.0 / len(vs))


C = cov(pts)


def power(M, it=200):
    v = Vector((0.3, 0.6, 0.74)).normalized()
    for _ in range(it):
        v = (M @ v).normalized()
    return v


a1 = power(C)
lam1 = (C @ a1).dot(a1)
C2 = C - lam1 * Matrix(((a1.x * a1.x, a1.x * a1.y, a1.x * a1.z), (a1.y * a1.x, a1.y * a1.y, a1.y * a1.z), (a1.z * a1.x, a1.z * a1.y, a1.z * a1.z)))
a2 = power(C2)
a2 = (a2 - a2.dot(a1) * a1).normalized()

# 刃の軸の上での位置ごとの幅（a2 方向の広がり）
ts = [(p - c).dot(a1) for p in pts]
tmin, tmax = min(ts), max(ts)
L = tmax - tmin
bins = 40
wid = [0.0] * bins
for p, t in zip(pts, ts):
    k = min(bins - 1, int((t - tmin) / L * bins))
    wid[k] = max(wid[k], abs((p - c).dot(a2)))
# 細いほうの端が刃先
tip_hi = sum(wid[-4:]) < sum(wid[:4])
if not tip_hi:
    a1 = -a1
    ts = [-t for t in ts]
    tmin, tmax = -tmax, -tmin
    wid = wid[::-1]
# 鍔: 柄頭側 15〜45% でいちばん幅の広いところ。握りの中ほど = 柄頭と鍔のまん中
lo, hi = int(bins * 0.15), int(bins * 0.45)   # 柄頭の飾り（歯車など）を鍔とまちがえないよう、柄頭側 15〜45% で探す
kg = max(range(lo, hi), key=lambda k: wid[k])
t_guard = tmin + (kg + 0.5) / bins * L
t_grip = (tmin + t_guard) / 2.0
origin = c + a1 * t_grip
a3 = a2.cross(a1).normalized()   # X × Y = Z になるように

# 新しい座標: Z = a1（刃先へ）、Y = a2（刃の幅）、X = a3（薄い向き）
R = Matrix((a3, a2, a1))   # 行ベクトル = 新しい軸 → 古い座標を新しい座標へ
s = total / L
M = Matrix.Diagonal((s, s, s, 1.0)) @ R.to_4x4() @ Matrix.Translation(-origin)
me.transform(M)
me.update()
ob.matrix_world = Matrix.Identity(4)
zs = [v.co.z for v in me.vertices]
print("BLADE axis length %.3f -> %.3f m, guard at %.2f, grip origin, z range %.3f..%.3f, widths(tip..butt) %s" % (
    L, total, (kg + 0.5) / bins, min(zs), max(zs), [round(w * s, 3) for w in wid[::-8]]))

name = os.path.splitext(os.path.basename(dst))[0]
ob.name = name
me.name = name
os.makedirs(os.path.dirname(dst), exist_ok=True)
texdir = os.path.join(os.path.dirname(dst), name + "_tex")
os.makedirs(texdir, exist_ok=True)
for img in bpy.data.images:
    if img.packed_file:
        safe = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in img.name.split(".")[0])
        data = bytes(img.packed_file.data)
        ext = ".png" if data[1:4] == b"PNG" else ".jpg"
        fn = os.path.join(texdir, "%s_%s%s" % (name, safe.split("_")[0], ext))
        with open(fn, "wb") as fh:
            fh.write(data)
        img.unpack(method="REMOVE")
        img.filepath = fn
        img.reload()
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="RELATIVE", embed_textures=False)
print("CONVERTED_BLADE", name, "textures", sorted(os.listdir(texdir)))
