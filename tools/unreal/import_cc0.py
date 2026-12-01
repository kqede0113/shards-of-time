# CC0 の素材（Art/Export/CC0/、tools/blender/convert_cc0.sh で作る）を取り込み、L_TowerStreet の "Slice/CC0" に置く
#   メッシュ → /Game/ShardsOfTime/Meshes/CC0、テクスチャ → /Game/ShardsOfTime/Textures/CC0
#   マテリアルは M_TripoMaster から MI を作る（Color / NormalGL / ORM の3枚。Poly Haven の arm は ORM と同じ並び）
#   出典とライセンスは docs/クレジット.md
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_cc0.py
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "CC0")
DEST = "/Game/ShardsOfTime/Meshes/CC0"
TEX = "/Game/ShardsOfTime/Textures/CC0"
MAT = "/Game/ShardsOfTime/Materials/CC0"
FOLDER = "Slice/CC0"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
out = []

# 置き場所（UE の cm）: メッシュ, x, y, z, yaw, 時代のタグ
PLACE = [
    # 現代の通り（時計台通り商店街）: 路肩に止めて覆いを掛けた車、消火栓、電気の箱、工事の車止め
    ("SM_CC0_CoveredCar", -6300, 560, 15, 90, "Era_Present"),
    ("SM_CC0_CoveredCar", -11600, -560, 15, -88, "Era_Present"),
    ("SM_CC0_FireHydrant", -4900, 860, 15, 0, "Era_Present"),
    ("SM_CC0_FireHydrant", -12900, -860, 15, 180, "Era_Present"),
    ("SM_CC0_UtilityBox", -7300, 920, 15, 0, "Era_Present"),
    ("SM_CC0_UtilityBox", -10700, -920, 15, 180, "Era_Present"),
    ("SM_CC0_RoadBarrier", -16600, -300, 15, 0, "Era_Present"),
    ("SM_CC0_RoadBarrier", -16600, 300, 15, 0, "Era_Present"),
    # 廃墟の大通り: 覆いを掛けたまま置き去りの車（箱の車の代わり）、錆びた消火栓
    ("SM_CC0_CoveredCar", -4600, -480, 0, 102, "Era_Ruins"),
    ("SM_CC0_CoveredCar", -7600, 560, 0, -75, "Era_Ruins"),
    ("SM_CC0_CoveredCar", -10400, -420, 0, 110, "Era_Ruins"),
    ("SM_CC0_CoveredCar", -13300, 380, 0, 82, "Era_Ruins"),
    ("SM_CC0_FireHydrantAged", -8800, 900, 0, 20, "Era_Ruins"),
]


def import_tex(path, kind):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = TEX
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    tex = unreal.load_asset(list(t.imported_object_paths)[0])
    if kind == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind == "orm":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)
    return tex


names = sorted(os.path.splitext(f)[0] for f in os.listdir(SRC) if f.endswith(".fbx"))
master = unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster")
for name in names:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = DEST
    t.automated = True
    t.replace_existing = True
    t.save = True
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.combine_meshes = True
    t.options = ui
    at.import_asset_tasks([t])
    td = os.path.join(SRC, name + "_tex")
    mi_path = "%s/MI_%s" % (MAT, name)
    mi = unreal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else at.create_asset(
        "MI_" + name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    for key, kind, param in (("Color", "color", "BaseColor"), ("NormalGL", "normal", "Normal"), ("ORM", "orm", "ORM")):
        f = os.path.join(td, "%s_%s.jpg" % (name, key))
        if os.path.exists(f):
            mel.set_material_instance_texture_parameter_value(mi, param, import_tex(f, kind))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    m = unreal.load_asset("%s/%s" % (DEST, name))
    for i in range(len(m.get_editor_property("static_materials"))):
        m.set_material(i, mi)
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    out.append("imported %s" % name)

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith(FOLDER):
        sub.destroy_actor(a)
for i, (mesh, x, y, z, yaw, tag) in enumerate(PLACE):
    m = unreal.load_asset("%s/%s" % (DEST, mesh))
    a = sub.spawn_actor_from_object(m, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
    a.tags = [unreal.Name(tag)]
    a.set_actor_label("%s_%d" % (mesh, i))
    a.set_folder_path(FOLDER)
out.append("placed %d" % len(PLACE))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
with open(os.path.join(unreal.Paths.project_saved_dir(), "import_cc0_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
