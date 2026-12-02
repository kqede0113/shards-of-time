# 地形と道の傾きを調べる（r20）。道は 25 度以下、歩ける所は 44.77 度未満が目安
# 使い方: blender -b --factory-startup --python tools/blender/slope_check.py
import math
import os

import bpy

D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "World"))
for name in ("SM_World_Roads", "SM_World_Terrain"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(D, name + ".fbx"))
    ob = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    M = ob.matrix_world.to_3x3()
    angs = []
    for p in ob.data.polygons:
        n = (M @ p.normal).normalized()
        if n.z <= 0.05:
            continue   # 壁・縁の外の壁
        c = ob.matrix_world @ p.center
        if name == "SM_World_Terrain" and not (-700 < c.x < 300 and -500 < c.y < 500):
            continue   # 歩ける盆地の中だけ（縁の山は除く）
        angs.append(math.degrees(math.acos(max(-1, min(1, n.z)))))
    angs.sort()
    k = len(angs)
    print("SLOPE", name, "faces", k, "median %.1f" % angs[k // 2], "p95 %.1f" % angs[int(k * 0.95)], "p99 %.1f" % angs[int(k * 0.99)],
          "max %.1f" % angs[-1], "over25 %d" % sum(1 for a in angs if a > 25), "over44.77 %d" % sum(1 for a in angs if a > 44.77))
