# 武器のメッシュに「右手（hand_r）に対する持ち方」を焼き込んで、別名の FBX に書き出す
# BP_Kaede の UpdateWeapons は武器を手に付け直すときに相対位置・回転を 0 に戻すので、
# 持ち方はコンポーネントではなくメッシュの側に入れておく（相対 0 のままで正しく握る）
#
# 使い方:
#   blender.exe -b --python tools/blender/bake_grip.py -- <in.fbx> <out.fbx> <x> <y> <z> <pitch>
#   x y z: UE での相対位置（cm）、pitch: UE での相対ピッチ（度）。値は tools/unreal/calc_grip.py が出す
#   （今の持ち方はロールとヨーが 0 なので、ピッチだけを扱う）
#
# UE と Blender の向き: UE (x, y, z) cm = Blender (x, -y, z) m。XZ 面は同じなので、
# UE のピッチ P（+X を +Z へ倒す）は Blender の Y 軸まわり -P の回転になる
import bpy
import math
import os
import shutil
import sys
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
x, y, z, pitch = (float(v) for v in a[2:6])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
m = Matrix.Translation(Vector((x, -y, z)) / 100.0) @ Matrix.Rotation(math.radians(-pitch), 4, "Y")
name = os.path.splitext(os.path.basename(dst))[0]
for o in obs:
    o.data.transform(m @ o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    o.name = name

# テクスチャは元の <名前>_tex/ を新しい名前でコピーして使う
src_tex = os.path.join(os.path.dirname(src), os.path.splitext(os.path.basename(src))[0] + "_tex")
dst_tex = os.path.join(os.path.dirname(dst), name + "_tex")
os.makedirs(dst_tex, exist_ok=True)
src_name = os.path.splitext(os.path.basename(src))[0]
if os.path.isdir(src_tex):
    for f in os.listdir(src_tex):
        shutil.copy(os.path.join(src_tex, f), os.path.join(dst_tex, f.replace(src_name, name)))
for img in bpy.data.images:
    if img.filepath:
        fn = os.path.basename(bpy.path.abspath(img.filepath)).replace(src_name, name)
        img.filepath = os.path.join(dst_tex, fn)

bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                         add_leaf_bones=False, bake_anim=False, path_mode="RELATIVE", embed_textures=False)
# 確かめ: 元の握りの点がどこへ行ったか（UE の cm で表示）
for label, p in (("grip", Vector(map(float, a[6:9])) / 100.0 if len(a) >= 9 else None),):
    if p is not None:
        q = m @ Vector((p.x, -p.y, p.z))
        print("BAKED", name, label, "-> UE cm", round(q.x * 100, 1), round(-q.y * 100, 1), round(q.z * 100, 1))
print("BAKED", name, "ok")
