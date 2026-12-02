# 遠景の地面（SM_FarLand_<時代>）だけを組み直して書き出す（build_world.py を全部回さずに直すとき。r14-2）
# 使い方: blender -b --factory-startup --python tools/blender/build_farland.py
import os
import sys

import bmesh
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_outskirts as WO  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "Art", "Export", "World")
X0, X1, Y0, Y1 = -900.0, 500.0, -700.0, 700.0   # build_world.py と同じ
for era in ("Past", "Present", "Future", "Ruins"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm, slots = WO.far_land(era, X0, X1, Y0, Y1).finish()
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    me = bpy.data.meshes.new("SM_FarLand_" + era)
    bm.to_mesh(me)
    bm.free()
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.shade_smooth()
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(os.path.join(OUT, ob.name + ".fbx")), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")
    print("FARLAND", era, len(me.polygons), slots)
