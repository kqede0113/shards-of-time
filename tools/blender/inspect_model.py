# モデル（FBX / GLB）の面の数（四角と三角）、三角に直した数、大きさ（m）、マテリアルとテクスチャを書く（開いている Blender には触らない）
# 使い方: blender.exe -b --factory-startup --python tools/blender/inspect_model.py -- <in.fbx|in.glb> [...]
import bpy
import sys
from mathutils import Vector

for src in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if src.lower().endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=src)
    else:
        bpy.ops.import_scene.gltf(filepath=src)
    ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    q = t = n = tri = 0
    pts = []
    for o in ms:
        for p in o.data.polygons:
            k = len(p.vertices)
            q += k == 4
            t += k == 3
            n += k > 4
            tri += k - 2
        pts += [o.matrix_world @ v.co for v in o.data.vertices]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    mats = sorted({s.material.name for o in ms for s in o.material_slots if s.material})
    imgs = sorted({i.name for i in bpy.data.images})
    arm = [o.name for o in bpy.context.scene.objects if o.type == "ARMATURE"]
    print("MODEL %s faces quad=%d tri=%d ngon=%d -> tris=%d size_m=%s mats=%s imgs=%s arm=%s" % (
        src, q, t, n, tri, tuple(round(v, 2) for v in (mx - mn)), mats, imgs, arm))
