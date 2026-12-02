# 結晶の大木 SM_Ruins_CrystalTree を、枝なしの作り直し（tools/blender/build_crystal_tree_trunk.py）に取り込み直す（r17b）
#   同じアセットを上書きするので、塔の根元の大木も、CC0Props の結晶の木も、まとめて枝が消える
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/swap_crystal_tree.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
DEST = "/Game/ShardsOfTime/Meshes/Ruins"
t = unreal.AssetImportTask()
t.filename = os.path.join(REPO, "Art", "Export", "CrystalSet", "SM_Ruins_CrystalTree.fbx")
t.destination_path = DEST
t.destination_name = "SM_Ruins_CrystalTree"
t.automated = True
t.replace_existing = True
t.save = False
ui = unreal.FbxImportUI()
ui.import_mesh = True
ui.import_as_skeletal = False
ui.import_materials = False
ui.import_textures = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
ui.static_mesh_import_data.combine_meshes = True
t.options = ui
at.import_asset_tasks([t])
m = unreal.load_asset(DEST + "/SM_Ruins_CrystalTree")
for i, sm in enumerate(m.get_editor_property("static_materials")):
    key = str(sm.get_editor_property("material_slot_name"))
    if "Dial" in key:
        m.set_material(i, unreal.load_asset("/Game/ShardsOfTime/Materials/Crystal/M_CrystalDial"))
    elif "Deep" in key:
        m.set_material(i, unreal.load_asset("/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep"))
    else:
        m.set_material(i, unreal.load_asset("/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal"))
m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=False))
eal.save_loaded_asset(m)
b = m.get_bounding_box()
print("crystal tree reimported", [str(s.get_editor_property("material_slot_name")) for s in m.get_editor_property("static_materials")],
      round(b.max.z - b.min.z), "cm tall")
