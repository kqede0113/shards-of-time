# 武器のメッシュに「右手（hand_r）に対する持ち方」を焼き込んで、別名の FBX に書き出す
# BP_Kaede の InitKaede は武器を手に付けるときに相対位置・回転を 0 にする（SnapToTarget）ので、
# 持ち方はコンポーネントではなくメッシュの側に入れておく（相対 0 のままで正しく握る）
#
# 使い方:
#   blender.exe -b --python tools/blender/bake_grip.py -- <in.fbx> <out.fbx> <calc_held.json> <Blade|Pistol>
#   calc_held.json はプレイ中に tools/unreal/calc_held.py が Saved/ に書く（hand_r の座標での位置 t と X/Y/Z 軸の向き ax、UE の cm）
#
# UE と Blender の向き: UE (x, y, z) cm = Blender (x, -y, z) m。S = diag(1, -1, 1) とすると、
# UE での変換 p' = R p + t は、Blender では b' = (S R S) b + S t / 100 になる
import bpy
import json
import os
import shutil
import sys
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index("--") + 1:]
src, dst, jpath, key = a[0], a[1], a[2], a[3]
with open(jpath, encoding="utf-8") as f:
    g = json.load(f)[key]

S = Matrix(((1, 0, 0), (0, -1, 0), (0, 0, 1)))
R = Matrix(g["ax"]).transposed()  # ax[i] は UE のメッシュの i 軸が hand_r の座標で向く先 = R の列
Rb = S @ R @ S
tb = S @ Vector(g["t"]) / 100.0
m = Matrix.Translation(tb) @ Rb.to_4x4()

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=src)
obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
name = os.path.splitext(os.path.basename(dst))[0]
for o in obs:
    o.data.transform(m @ o.matrix_world)
    o.matrix_world = Matrix.Identity(4)
    o.name = name

# テクスチャは元の <名前>_tex/ を新しい名前でコピーして使う
src_name = os.path.splitext(os.path.basename(src))[0]
src_tex = os.path.join(os.path.dirname(src), src_name + "_tex")
dst_tex = os.path.join(os.path.dirname(dst), name + "_tex")
os.makedirs(dst_tex, exist_ok=True)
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

# 確かめ: 握りの点が hand_r のどこへ行ったか（UE の cm で表示。calc_held.py の手のひらの位置と同じになるはず）
GRIP = {"Blade": (0, 0, 80), "Pistol": (-8, 0, 10)}
p = Vector(GRIP[key])
q = m @ (S @ p / 100.0)
q = S @ q * 100.0
print("BAKED", name, "grip -> hand_r cm", round(q.x, 1), round(q.y, 1), round(q.z, 1))
