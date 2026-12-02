# 書き出し済みの SM_FarLand_<時代>.fbx の、下を向いた面を上へ裏返して書き直す（build_world.py の fix_up_normals と同じ。組み直さずに直すとき）
# 使い方: blender -b --factory-startup --python tools/blender/fix_farland_normals.py
import os

import bmesh
import bpy

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Art", "Export", "World")
for era in ("Past", "Present", "Future", "Ruins"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = os.path.abspath(os.path.join(OUT, "SM_FarLand_%s.fbx" % era))
    bpy.ops.import_scene.fbx(filepath=path)
    ob = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    n = 0
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
            n += 1
    names = [m.name if m else "" for m in ob.data.materials]
    g = next((i for i, nm in enumerate(names) if nm.startswith("Ground")), None)
    for f in bm.faces:   # 乾いた草地（Meadow）の面は、100m の階段に見えるので草へ（world_outskirts.far_land と同じ）
        if g is not None and names[f.material_index].startswith("Meadow"):
            f.material_index = g
    bm.to_mesh(ob.data)
    bm.free()
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
    print("FARLAND", era, "flipped", n, "of", len(ob.data.polygons), "dims", tuple(round(d) for d in ob.dimensions))
