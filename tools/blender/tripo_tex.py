# Tripo の Smart Mesh の FBX（色・ラフネス・メタリック・法線が別々の画像）から、UE の M_TripoMaster 用の
# <名前>_Color / <名前>_NormalGL / <名前>_ORM（R = 1、G = ラフネス、B = メタリック）を書き出す（2026-12-02）
# convert_tripo_rigged.py から使う（convert_tripo_fit.py には同じ処理が入っている）
import os

import bpy


def write_pbr(objs, texdir, name):
    """書き出せたら True（ラフネスとメタリックの画像が無いとき＝ GLB のときは False を返し、呼ぶ側の今の処理に任せる）"""
    roles = {}
    for ob in objs:
        for slot in ob.material_slots:
            m = slot.material
            if not (m and m.node_tree):
                continue
            for l in m.node_tree.links:
                if l.from_node.type != "TEX_IMAGE":
                    continue
                if l.to_node.type == "NORMAL_MAP":
                    roles["Normal"] = l.from_node.image
                elif l.to_socket.name in ("Base Color", "Roughness", "Metallic"):
                    roles[l.to_socket.name.split()[-1]] = l.from_node.image
    if "Roughness" not in roles or "Metallic" not in roles:
        return False
    import numpy as np
    os.makedirs(texdir, exist_ok=True)
    for role, key in (("Color", "Color"), ("Normal", "NormalGL")):
        img = roles.get(role)
        if img is None:
            continue
        data = bytes(img.packed_file.data) if img.packed_file else open(bpy.path.abspath(img.filepath), "rb").read()
        ext = ".png" if data[1:4] == b"PNG" else ".jpg"
        with open(os.path.join(texdir, "%s_%s%s" % (name, key, ext)), "wb") as fh:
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
    oi = bpy.data.images.new(name + "_ORM", w, h, alpha=False)
    oi.colorspace_settings.name = "Non-Color"
    oi.pixels.foreach_set(orm.ravel())
    oi.filepath_raw = os.path.abspath(os.path.join(texdir, name + "_ORM.png"))
    oi.file_format = "PNG"
    oi.save()
    for img in list(bpy.data.images):
        if img.packed_file:
            img.unpack(method="REMOVE")
    return True
