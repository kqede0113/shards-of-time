# 廃墟の「宙で止まった瓦礫」を、作り直した SM_Ruins_FloatingRubble2（tools/blender/build_floating_rubble.py）に差し替える（r16）
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/swap_floating_rubble.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
DEST = "/Game/ShardsOfTime/Meshes/Ruins"
NAME = "SM_Ruins_FloatingRubble2"
t = unreal.AssetImportTask()
t.filename = os.path.join(REPO, "Art", "Export", "CrystalSet", NAME + ".fbx")
t.destination_path = DEST
t.destination_name = NAME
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
m = unreal.load_asset("%s/%s" % (DEST, NAME))
for i, sm in enumerate(m.get_editor_property("static_materials")):
    key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
    for k in ("RConcrete", "RStoneDark", "RRust", "RCrystal"):
        if key.startswith(k):
            m.set_material(i, unreal.load_asset("/Game/ShardsOfTime/Materials/Ruins/MI_" + k))
m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=False))   # 結晶の糸（半透明）があるので
eal.save_loaded_asset(m)
n = 0
for a in sub.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and \
            a.static_mesh_component.static_mesh.get_name() == "SM_Ruins_FloatingRubble":
        a.modify()
        a.static_mesh_component.modify()
        a.static_mesh_component.set_static_mesh(m)
        a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()   # r19: 外部アクタも確実に保存（再起動で戻っていた）
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("floating rubble swapped on %d actors" % n)
