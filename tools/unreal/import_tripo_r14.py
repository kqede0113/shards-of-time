# r14-3: 目立つ建物を Tripo の Smart Mesh P2.0（Quad、テキストから 3D）で作り直し、汚れを重ねて置く（2026-12-02）
#   参照画像: Art/Reference/<present_clocktower | ruins_clocktower | ruins_building | future_building | vending_machine>/
#   Tripo → Art/Tripo/r12/<名前>.fbx → tools/blender/convert_tripo_fit.py（向き 180 度）。変換後のメッシュの正面は -X（写真で確かめた）
#   → Art/Export/TripoPro/SM_TP_*.fbx（+ _tex/ の Color・NormalGL・ORM）。設定と面の数は docs/Tripo用素材.md
#   1. 現代の時計台（仮の箱 SM_Present_ClockTower）と廃墟の時計台（SM_Ruins_ClockTower）を、同じ場所で差し替える（文字盤を南 = 通り B へ）
#   2. 未来・廃墟の通り B に、Tripo の建物を 1 軒ずつ置く（場所は tools/blender/world_town.py の FEATURES と同じ。生成の建物はそこを空ける）
#   3. 自動販売機（SM_TP_Present_VendingMachine）を作り直したもので取り込み直す（置いてある所はそのまま）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_tripo_r12.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "TripoPro")
DEST = "/Game/ShardsOfTime/Meshes/TripoPro"
TEX = "/Game/ShardsOfTime/Textures/TripoPro"
MAT = "/Game/ShardsOfTime/Materials/TripoPro"
FOLDER = "Slice/TripoR14"
NAMES = ["SM_TP_Present_Station", "SM_TP_Past_WaterMill", "SM_TP_Present_HighSchool", "SM_TP_Past_Archive"]
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
out = []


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


master = unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster")


def two_sided(mi):
    """AI メッシュは面の向きがところどころずれている（blender-asset-qa の点検）。片面だと穴に見えるので、この MI だけ両面にする"""
    o = mi.get_editor_property("base_property_overrides")
    o.set_editor_property("override_two_sided", True)
    o.set_editor_property("two_sided", True)
    mi.set_editor_property("base_property_overrides", o)


for name in NAMES:
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.combine_meshes = True
    task(os.path.join(SRC, name + ".fbx"), DEST, ui)
    mi_path = "%s/MI_%s" % (MAT, name)
    mi = unreal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else at.create_asset(
        "MI_" + name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    td = os.path.join(SRC, name + "_tex")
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
    two_sided(mi)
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
    b = m.get_bounding_box()
    out.append("%s %.0fx%.0fx%.0f cm" % (name, b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z))

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
#   Tripo → Art/Tripo/r14/<名前>.fbx → convert_tripo_fit.py（向き 180 度、TRIPO_WEATHER で blender-skills の汚れを焼く）→ Art/Export/TripoPro/
#   区画の生成（tools/blender/world_districts.py の TRIPO_LANDMARKS）ではこの 4 つを作らない
# (メッシュ, 時代, 区画の中心 m, 区画の中のローカルの位置 m, 向き 度)
PLACE = [("SM_TP_Present_Station", "Present", (-300.0, 0.0), (4.0, 25.0), 0.0),
         ("SM_TP_Past_WaterMill", "Past", (0.0, -215.0), (-32.0, -88.0), 0.0),
         ("SM_TP_Present_HighSchool", "Present", (235.0, 0.0), (2.0, 30.0), 180.0),   # 正面（玄関と時計）を広場（-y）へ。写真で確かめた
         ("SM_TP_Past_Archive", "Past", (235.0, 0.0), (0.0, -27.0), 180.0)]
YAW = {}
try:
    for line in open(os.path.join(unreal.Paths.project_saved_dir(), "tripo_r14_yaw.txt"), encoding="utf-8"):
        k, v = line.split()
        YAW[k] = float(v)
except OSError:
    pass


def ground(era, x, y):
    for t in sub.get_all_level_actors():
        if t.get_actor_label() == "World_Terrain_" + era:
            return t.static_mesh_component.line_trace_component(unreal.Vector(x, y, 20000), unreal.Vector(x, y, -20000), True, False, False)[0].z
    return 0.0


for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith(FOLDER):
        sub.destroy_actor(a)
dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
layers = {d.get_data_layer_short_name(): d for d in dls.get_all_data_layers()}
for mesh, era, (cx, cy), (lx, ly), yaw in PLACE:
    x, y = (cx + lx) * 100, (cy + ly) * 100
    a = sub.spawn_actor_from_object(unreal.load_asset("%s/%s" % (DEST, mesh)), unreal.Vector(x, y, ground(era, x, y)), unreal.Rotator(0, 0, 0))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=YAW.get(mesh, yaw)), False)
    a.tags = [unreal.Name("Era_" + era)]
    a.set_actor_label(mesh)
    a.set_folder_path(FOLDER)
    if ("DL_Era_" + era) in layers:
        dls.add_actor_to_data_layer(a, layers["DL_Era_" + era])
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()   # r19: 外部アクタも確実に保存（再起動で戻っていた）
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print(chr(10).join(out))
