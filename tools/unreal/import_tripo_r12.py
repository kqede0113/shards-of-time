# Tripo の Smart Mesh P2.0（Quad）で作った建物・時計台・自販機を取り込み、置く（2026-12-02、r12）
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
FOLDER = "Slice/TripoR12"
NAMES = ["SM_TP_Present_ClockTower", "SM_TP_Ruins_ClockTower", "SM_TP_Ruins_Bldg_A", "SM_TP_Ruins_Bldg_B",
         "SM_TP_Future_Bldg_A", "SM_TP_Future_Bldg_B", "SM_TP_Present_VendingMachine"]
FRONT_Y = 10.0   # r13: 道を細く
FEATURES = {"Future": [("SM_TP_Future_Bldg_A", 1, -58.0, 11.8), ("SM_TP_Future_Bldg_B", -1, -96.0, 13.8)],
            "Ruins": [("SM_TP_Ruins_Bldg_A", 1, -82.0, 11.4), ("SM_TP_Ruins_Bldg_B", -1, -124.0, 10.5)]}
TOWERS = {"SM_Present_ClockTower": "SM_TP_Present_ClockTower", "SM_Ruins_ClockTower": "SM_TP_Ruins_ClockTower"}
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
    crystal = False
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        if str(sm.get_editor_property("material_slot_name")).startswith("CrystalBlue"):
            # r14-4: 焼き込まれていた水晶を分けたスロット（tools/blender/split_tripo_crystal.py）に、新しい水晶のマテリアル
            m.set_material(i, unreal.load_asset("/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal"))
            crystal = True
        else:
            m.set_material(i, mi)
    # 半透明（水晶）のスロットがあるメッシュは Nanite にしない（Nanite は半透明を描けない）。どれも 3 万三角以下
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=not crystal))
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    b = m.get_bounding_box()
    out.append("%s %.0fx%.0fx%.0f cm" % (name, b.max.x - b.min.x, b.max.y - b.min.y, b.max.z - b.min.z))

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
# 1. 時計台を差し替える（正面 = メッシュの -X を、南 = 通り B に向ける: yaw 0）
for a in sub.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor) or not a.static_mesh_component.static_mesh:
        continue
    n = a.static_mesh_component.static_mesh.get_name()
    new = TOWERS.get(n) or (n if n in TOWERS.values() else None)
    if new:
        a.static_mesh_component.set_static_mesh(unreal.load_asset("%s/%s" % (DEST, new)))
        a.static_mesh_component.set_editor_property("override_materials", [])   # 仮の箱に当てていた煉瓦などを外す
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
        out.append("tower %s -> %s" % (a.get_actor_label(), new))
# 2. 通りの Tripo の建物（正面 -X を通りへ: +y 側は yaw 90、-y 側は yaw -90）
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith(FOLDER):
        sub.destroy_actor(a)
for era, rows in FEATURES.items():
    for mesh, side, x, depth in rows:
        a = sub.spawn_actor_from_object(unreal.load_asset("%s/%s" % (DEST, mesh)),
                                        unreal.Vector(x * 100, side * (FRONT_Y + depth / 2) * 100, 0), unreal.Rotator(0, 0, 0))
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=90.0 if side > 0 else -90.0), False)
        a.tags = [unreal.Name("Era_" + era)]
        a.set_actor_label(mesh)
        a.set_folder_path(FOLDER)
# 3. 自動販売機の正面（-X）を道（+y）へ向ける
for a in sub.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and             a.static_mesh_component.static_mesh.get_name() == "SM_TP_Present_VendingMachine":
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0 if a.get_actor_location().y < 0 else 90.0), False)
# 5. 物語の流れを壊さない工夫（2026-12-02）
#   現代: Tripo の塔は中が詰まっているので当たり判定なしにし、胴の内側の 2 階の部屋 SM_Present_TowerRoom（tools/blender/world_districts.py、
#         import_world.py が置く）を当たり判定と「大木から 2 階の窓へ入り、止まった時計を見る」流れに使う。仮の箱（SM_Present_ClockTower）は使わない。
#         西の面の窓の所に暗い開口の目印（当たり判定なし）
#   廃墟: Tripo の塔を 0.75 倍（約 19m 四方、前の塔と同じくらい）。声の結晶（VoiceCrystal）は塔の足もとに埋まるので、塔の前へ
for a in sub.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor) or not a.static_mesh_component.static_mesh:
        continue
    n = a.static_mesh_component.static_mesh.get_name()
    if n == "SM_TP_Present_ClockTower":
        a.set_actor_scale3d(unreal.Vector(1.0, 1.0, 1.0))
        a.set_actor_enable_collision(False)
        a.static_mesh_component.set_collision_profile_name("NoCollision")
    elif n == "SM_TP_Ruins_ClockTower":
        a.set_actor_scale3d(unreal.Vector(0.75, 0.75, 0.75))
    if a.get_actor_label() == "SM_Ruins_VoiceCrystal":
        a.set_actor_location(unreal.Vector(-1500, -700, 0), False, False)
win = sub.spawn_actor_from_object(unreal.load_asset("/Engine/BasicShapes/Cube"), unreal.Vector(0, -415, 670), unreal.Rotator(0, 0, 0))
win.set_actor_scale3d(unreal.Vector(3.2, 0.04, 3.0))
win.static_mesh_component.set_material(0, unreal.load_asset("/Game/ShardsOfTime/Materials/Future/MI_FGlassDark"))
win.set_actor_enable_collision(False)
win.static_mesh_component.set_collision_profile_name("NoCollision")
win.tags = [unreal.Name("Era_Present"), unreal.Name("NoCollision")]
win.set_actor_label("Present_TowerWindowMark")
win.set_folder_path(FOLDER)
lamp = sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(-150, -100, 900), unreal.Rotator(0, 0, 0))   # 2 階の部屋の灯り（窓が小さく真っ暗だった）
lc = lamp.get_component_by_class(unreal.PointLightComponent)
lc.set_editor_property("intensity", 80.0)
lc.set_editor_property("attenuation_radius", 700.0)
lc.set_editor_property("light_color", unreal.Color(255, 196, 140, 255))
lamp.tags = [unreal.Name("Era_Present")]
lamp.set_actor_label("Present_TowerRoomLight")
lamp.set_folder_path(FOLDER)
for a in sub.get_all_level_actors():
    if a.get_actor_label() == "Clock_PresentTower":
        a.set_actor_location(unreal.Vector(-505, 0, 2320), False, False)
        a.set_actor_scale3d(unreal.Vector(1.0, 2.0, 2.0))

# 4. 番人の体（Tripo の Smart Mesh、tools/unreal/reimport_characters.py で取り込む）の MI も両面に
gmi = unreal.load_asset("/Game/ShardsOfTime/Materials/TripoPro/MI_SK_Guardian_Future")
if gmi:
    two_sided(gmi)
    mel.update_material_instance(gmi)
    eal.save_loaded_asset(gmi)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("\n".join(out))
