# 書き出し済みの SM_World_Terrain.fbx に外周の壁（world_outskirts.add_skirt）を足して書き直す（build_world.py を全部回さずに直すとき。r15）
# 使い方: blender -b --factory-startup --python tools/blender/patch_terrain_skirt.py
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_outskirts as WO  # noqa: E402

path = os.path.abspath(os.path.join(HERE, "..", "..", "Art", "Export", "World", "SM_World_Terrain.fbx"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=path)
ob = next(o for o in bpy.context.scene.objects if o.type == "MESH")
bpy.ops.object.select_all(action="DESELECT")
for o in list(bpy.context.scene.objects):
    if o is not ob:
        bpy.data.objects.remove(o, do_unlink=True)
print("dims before", tuple(round(d) for d in ob.dimensions), "loc", tuple(ob.location), "rot", tuple(ob.rotation_euler), "scale", tuple(ob.scale))
import bmesh  # noqa: E402
bm = bmesh.new()   # 前に足した壁があれば外す（壁の下の頂点は z = -60）
bm.from_mesh(ob.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -59.0 or not (-900.5 < v.co.x < 500.5 and -700.5 < v.co.y < 700.5)], context="VERTS")
bm.to_mesh(ob.data)
bm.free()
n = WO.add_skirt(ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                         mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
print("SKIRT edges", n, "dims", tuple(round(d) for d in ob.dimensions), [m.name for m in ob.data.materials])
