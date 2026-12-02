# 現代の通りの自動販売機を、Tripo の画像から3Dで作ったものに替える（2026-12-02）
#   参照画像: Art/Reference/vending_machine/vending_machine.png（横のごみ箱は vending_machine_nobin.png で消してから作った。ごみ箱は別に置いてある）
#   Tripo → Art/Tripo/present_vending_machine.glb
#   → tools/blender/convert_tripo_fit.py（1.0 x 0.8 x 1.9m に収め、正面をキットと同じ +Y（UE の -Y）へ。Tripo の正面は Blender の +X だったので 90 度）
#   → Art/Export/TripoPro/SM_TP_Present_VendingMachine.fbx（+ _tex）
#   ここで取り込み、M_TripoMaster の MI を作り、置いてある自動販売機（タグ Prop_Coffee はそのまま）のメッシュを替える
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_vending.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
NAME = "SM_TP_Present_VendingMachine"
SRC = os.path.join(REPO, "Art", "Export", "TripoPro")
DEST = "/Game/ShardsOfTime/Meshes/TripoPro"
TEX = "/Game/ShardsOfTime/Textures/TripoPro"
MAT = "/Game/ShardsOfTime/Materials/TripoPro"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def task(path, dest, opts=None, save=True):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.automated = True
    t.replace_existing = True
    t.save = save
    if opts:
        t.options = opts
    at.import_asset_tasks([t])
    return list(t.imported_object_paths or [])


ui = unreal.FbxImportUI()
ui.import_mesh = True
ui.import_as_skeletal = False
ui.import_materials = False
ui.import_textures = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
ui.static_mesh_import_data.combine_meshes = True
task(os.path.join(SRC, NAME + ".fbx"), DEST, ui)

mi_path = "%s/MI_%s" % (MAT, NAME)
mi = unreal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else at.create_asset(
    "MI_" + NAME, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
mel.set_material_instance_parent(mi, unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster"))
td = os.path.join(SRC, NAME + "_tex")
for key, param in (("Color", "BaseColor"), ("NormalGL", "Normal"), ("ORM", "ORM")):
    f = [x for x in os.listdir(td) if x.split(".")[0].endswith("_" + key)][0]
    tx = unreal.load_asset(task(os.path.join(td, f), TEX, save=False)[0])
    if key == "NormalGL":
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tx.set_editor_property("flip_green_channel", True)
        tx.set_editor_property("srgb", False)
    elif key == "ORM":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tx)
    mel.set_material_instance_texture_parameter_value(mi, param, tx)
mel.update_material_instance(mi)
eal.save_loaded_asset(mi)
m = unreal.load_asset("%s/%s" % (DEST, NAME))
for i in range(len(m.get_editor_property("static_materials"))):
    m.set_material(i, mi)
m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
bs = m.get_editor_property("body_setup")
if bs:
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
eal.save_loaded_asset(m)

n = 0
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and \
            a.static_mesh_component.static_mesh.get_name() in ("SM_Present_VendingMachine", NAME):
        a.static_mesh_component.set_static_mesh(m)
        n += 1
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
b = m.get_bounding_box()
print("vending swapped %d, bounds %s .. %s" % (n, b.min, b.max))
