# Tripo の GLB を、決めた箱（幅・奥行き・高さ）に収まるように等倍で縮めて、UE 用の FBX にする
# 建物や街灯など、Blender のキットの寸法と入れ替えるとき用
#
# 使い方:
#   blender.exe -b --python tools/blender/convert_tripo_fit.py -- <in.glb|in.fbx> <out.fbx> <幅X(m)> <奥行きY(m)> <高さZ(m)> [向き(度)] [幅の最大伸ばし倍率]
#   向き: Z 軸まわりに回す角度。Tripo の正面は Blender の -Y を向いているので、
#         キットと同じく正面を +Y（UE では -Y）にしたいときは 180、-X に向けたいときは -90
#
# 原点は接地面の中心。テクスチャは <名前>_tex/ に書き出して相対パスで参照する。

import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = argv[0], argv[1]
W, D, H = float(argv[2]), float(argv[3]), float(argv[4])
yaw = float(argv[5]) if len(argv) > 5 else 0.0
stretch = float(argv[6]) if len(argv) > 6 else 1.0  # 幅（X）だけ、この倍率まで伸ばして区画を埋める

bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith(".fbx"):
    bpy.ops.import_scene.fbx(filepath=src)   # Tripo の Smart Mesh（2026-12-02〜）は FBX（色・ラフネス・メタリック・法線が別々の画像）
else:
    bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o != ob:
        bpy.data.objects.remove(o, do_unlink=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesh_cleanup  # noqa: E402
print(mesh_cleanup.clean(ob))   # AI メッシュの掃除。大きさを合わせる前に行う（はぐれた頂点が大きさの計算を狂わせていた）


def bounds(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


ob.rotation_mode = "XYZ"  # glTF はクォータニオンで読み込まれるので、オイラーに直してから回す
ob.rotation_euler = (0, 0, math.radians(yaw))
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
mn, mx = bounds(ob)
ext = mx - mn
s = min(W / ext.x, D / ext.y, H / ext.z)
sx = s * min(stretch, max(1.0, W / (ext.x * s)))
ob.scale = (sx, s, s)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
mn, mx = bounds(ob)
ob.location = (-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
ob.name = os.path.splitext(os.path.basename(dst))[0]

os.makedirs(os.path.dirname(dst), exist_ok=True)
texdir = os.path.join(os.path.dirname(dst), ob.name + "_tex")
os.makedirs(texdir, exist_ok=True)
# FBX: 入力ごとの画像を探し、_Color / _NormalGL はそのまま、_ORM は R = 1（AO なし）、G = ラフネス、B = メタリックを合成して書く
roles = {}
for slot in ob.material_slots:
    m = slot.material
    if not (m and m.use_nodes):
        continue
    for l in m.node_tree.links:
        if l.from_node.type != "TEX_IMAGE":
            continue
        if l.to_node.type == "NORMAL_MAP":
            roles["Normal"] = l.from_node.image
        elif l.to_socket.name in ("Base Color", "Roughness", "Metallic"):
            roles[l.to_socket.name.split()[-1]] = l.from_node.image
if "Roughness" in roles and "Metallic" in roles:
    import numpy as np
    for role, key in (("Color", "Color"), ("Normal", "NormalGL")):
        img = roles.get(role)
        if img is None:
            continue
        data = bytes(img.packed_file.data) if img.packed_file else open(bpy.path.abspath(img.filepath), "rb").read()
        ext_ = ".png" if data[1:4] == b"PNG" else ".jpg"
        with open(os.path.join(texdir, "%s_%s%s" % (ob.name, key, ext_)), "wb") as fh:
            fh.write(data)

    def px(img):
        a = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
        img.pixels.foreach_get(a)
        return a.reshape(-1, 4)
    rgh, mtl = px(roles["Roughness"]), px(roles["Metallic"])
    w, h = roles["Roughness"].size
    orm = np.ones_like(rgh)
    orm[:, 1] = rgh[:, 0]
    orm[:, 2] = mtl[:, 0] if len(mtl) == len(rgh) else 0.0
    oi = bpy.data.images.new(ob.name + "_ORM", w, h, alpha=False)
    oi.colorspace_settings.name = "Non-Color"
    oi.pixels.foreach_set(orm.ravel())
    oi.filepath_raw = os.path.abspath(os.path.join(texdir, ob.name + "_ORM.png"))   # 相対だと Blender の //（ファイルの場所）から見て別の所に書かれる
    oi.file_format = "PNG"
    oi.save()
    # r14-3: 汚れと使用感（blender-skills の blender-texturing の smart_material → blender-texture-baking の bake_maps）
    #   環境変数 TRIPO_WEATHER="擦れ,汚れ,ほこり"（例 0.25,0.4,0.2）と BLENDER_SKILLS（skills のフォルダ）があるときだけ。
    #   角の擦れ・くぼみの汚れ・上のほこり・ラフネスのむらを重ね、色とラフネス・メタリックを 2K に焼いて _Color と _ORM を置き換える（法線は Tripo のまま）
    W, SK = os.environ.get("TRIPO_WEATHER"), os.environ.get("BLENDER_SKILLS")
    if W and SK:
        import shutil
        wear, grime, dust = [float(v) for v in W.split(",")]
        sys.path.insert(0, os.path.join(SK, "blender-texturing", "scripts"))
        import smart_material
        print("WEATHER", smart_material.run(objects=[ob.name], wear=wear, grime=grime, dust=dust, breakup=0.35, scale=0.8,
                                            edge_width=0.15, under_color=(0.45, 0.42, 0.38), under_metallic=0.0, under_roughness=0.8))
        sys.path.insert(0, os.path.join(SK, "blender-texture-baking", "scripts"))
        import bake_maps
        bdir = os.path.abspath(os.path.join(texdir, "_bake"))
        r = bake_maps.run(low=ob.name, maps=["basecolor", "roughness", "metallic"], res=2048, samples=8, out=bdir,
                          name=ob.name, pack_orm=True, device="GPU")
        print("BAKE", r.get("device"), sorted(r.get("maps", {})))
        for f in os.listdir(texdir):
            if f.split(".")[0].endswith(("_Color", "_ORM")):
                os.remove(os.path.join(texdir, f))
        shutil.copy(os.path.join(bdir, "T_%s_BC.png" % ob.name), os.path.join(texdir, ob.name + "_Color.png"))
        shutil.copy(os.path.join(bdir, "T_%s_ORM.png" % ob.name), os.path.join(texdir, ob.name + "_ORM.png"))
        shutil.rmtree(bdir, ignore_errors=True)
    for img in list(bpy.data.images):
        if img.packed_file:
            img.unpack(method="REMOVE")
for img in bpy.data.images:
    if img.packed_file:
        safe = "".join(ch if ch.isalnum() or ch in "_-" else "_" for ch in img.name.split(".")[0])
        data = bytes(img.packed_file.data)
        ext_ = ".png" if data[1:4] == b"PNG" else ".jpg"
        fn = os.path.join(texdir, "%s_%s%s" % (ob.name, safe.split("_")[0], ext_))
        with open(fn, "wb") as fh:
            fh.write(data)
        img.unpack(method="REMOVE")
        img.filepath = fn
        img.reload()
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE",
                         add_leaf_bones=False, bake_anim=False, path_mode="RELATIVE", embed_textures=False)
mn, mx = bounds(ob)
print("CONVERTED", ob.name, "size_m", tuple(round(v, 2) for v in (mx - mn)), "tris~", sum(len(p.vertices) - 2 for p in ob.data.polygons))
