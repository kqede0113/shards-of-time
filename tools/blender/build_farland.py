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

# r17: 地形の高さは、書き出し済みの SM_World_Terrain.fbx にレイを当てて読む（build_world.py の height と同じ値）
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=os.path.abspath(os.path.join(OUT, "SM_World_Terrain.fbx")))
_t = next(o for o in bpy.context.scene.objects if o.type == "MESH")
_dg = bpy.context.evaluated_depsgraph_get()
_bvh = BVHTree.FromObject(_t, _dg)
_M = _t.matrix_world
_Mi = _M.inverted()


def terrain_h(x, y):
    """UE の (x, y) m → 地形の高さ m（Blender では y を反転して置いてある）"""
    o = _Mi @ Vector((x, -y, 2000.0))
    d = (_Mi.to_3x3() @ Vector((0, 0, -1))).normalized()
    hit = _bvh.ray_cast(o, d)
    return (_M @ hit[0]).z if hit[0] is not None else 90.0

for era in ("Past", "Present", "Future", "Ruins"):
    for o in list(bpy.data.objects):
        if o is not _t:
            bpy.data.objects.remove(o, do_unlink=True)
    bm, slots = WO.far_land(era, X0, X1, Y0, Y1, edge_h=terrain_h).finish()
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
    _t.select_set(False)
    bpy.ops.export_scene.fbx(filepath=os.path.abspath(os.path.join(OUT, ob.name + ".fbx")), use_selection=True, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")
    print("FARLAND", era, len(me.polygons), slots)
