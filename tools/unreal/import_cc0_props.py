# 背景の小物を CC0（Poly Haven）の素材に差し替え・足す（2026-12-02）
#   Art/Export/CC0/SM_CC0_<名前>.fbx と <名前>_tex/（tools/blender/convert_cc0_multi.sh で作る）を取り込み、
#   マテリアルのスロットごとに M_TripoMaster から MI を作る（Color / NormalGL / ORM）。ガラスと電球は既存のマテリアルを当てる
#   1. 時計台の広場の街灯と広場のベンチ（4脚）を、同じ場所・向き・タグのまま CC0 のメッシュに替える（通りの街灯は Tripo のまま）
#   2. ごみ箱・ごみ袋・マンホール・花の箱を "Slice/CC0Props" に足す（廃墟には錆びたごみ箱とごみ袋）
#   出典とライセンスは docs/クレジット.md
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_cc0_props.py （PIE は止めておく）
import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "CC0")
DEST = "/Game/ShardsOfTime/Meshes/CC0"
TEX = "/Game/ShardsOfTime/Textures/CC0"
MAT = "/Game/ShardsOfTime/Materials/CC0"
FOLDER = "Slice/CC0Props"
NAMES = ["SM_CC0_StreetLamp", "SM_CC0_Bench", "SM_CC0_TrashCan", "SM_CC0_TrashCanRust", "SM_CC0_TrashBag", "SM_CC0_Manhole", "SM_CC0_Planter"]
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
out = []


def import_tex(path, kind):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = TEX
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    tex = unreal.load_asset(list(t.imported_object_paths)[0])
    if kind == "NormalGL":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind == "ORM":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)
    return tex


def bulb_mi():
    p = MAT + "/MI_CC0_LampBulb"
    if eal.does_asset_exist(p):
        return unreal.load_asset(p)
    mi = at.create_asset("MI_CC0_LampBulb", MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset("/Game/ShardsOfTime/Materials/Future/M_FutureSurface"))
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(1.0, 0.78, 0.5, 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Emissive", 6.0)
    eal.save_loaded_asset(mi)
    return mi


master = unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster")
glass = unreal.load_asset("/Game/ShardsOfTime/Materials/Blockout/MI_Present_Glass")
for name in NAMES:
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
    slots = json.load(open(os.path.join(td, "slots.json"), encoding="utf-8"))
    m = unreal.load_asset("%s/%s" % (DEST, name))
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
        src_name = (slots.get(key) or {}).get("source") or ""
        if "glass" in src_name:
            m.set_material(i, glass)
            continue
        if "bulb" in src_name:
            m.set_material(i, bulb_mi())
            continue
        mi_path = "%s/MI_%s_%s" % (MAT, name, key)
        mi = unreal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else at.create_asset(
            "MI_%s_%s" % (name, key), MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        for k, param in (("Color", "BaseColor"), ("NormalGL", "Normal"), ("ORM", "ORM")):
            f = os.path.join(td, "%s_%s_%s.jpg" % (name, key, k))
            if os.path.exists(f):
                mel.set_material_instance_texture_parameter_value(mi, param, import_tex(f, k))
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
        m.set_material(i, mi)
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    out.append("imported %s (%d slots)" % (name, len(m.get_editor_property("static_materials"))))

# ---------------------------------------------------------------- 1. 差し替え（場所・向き・タグはそのまま）
# 街灯は、時計台の広場（|x| < 3500）だけ飾りの CC0 の街灯にする。商店街の通りは Tripo の今風の街灯（SM_TP_Present_StreetLamp）のまま
# （Poly Haven の街灯はヨーロッパ風の飾り灯なので、現代日本の通りより、塔の広場に合う）
SWAP = {"Present_StreetLamp": "SM_CC0_StreetLamp", "Present_Bench": "SM_CC0_Bench"}
STREET_LAMP = "/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Present_StreetLamp"
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
n = 0
for a in sub.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    sm = a.static_mesh_component.static_mesh
    if not sm:
        continue
    for k, new in SWAP.items():
        if k in sm.get_name() or (k == "Present_StreetLamp" and sm.get_name() == "SM_CC0_StreetLamp"):
            path = "%s/%s" % (DEST, new)
            if k == "Present_StreetLamp" and abs(a.get_actor_location().x) >= 3500:
                path = STREET_LAMP
            a.static_mesh_component.set_static_mesh(unreal.load_asset(path))
            n += 1
out.append("swapped %d actors" % n)

# ---------------------------------------------------------------- 2. 足す（UE の cm）: メッシュ, x, y, z, yaw, タグ
PLACE = [
    # 現代の広場: ベンチの横のごみ箱、塔のまわりの花の箱
    ("SM_CC0_TrashCan", -1180, -2450, 0, 0, "Era_Present"),
    ("SM_CC0_TrashCan", -1820, 2450, 0, 180, "Era_Present"),
    ("SM_CC0_Planter", -900, -800, 0, 90, "Era_Present"),
    ("SM_CC0_Planter", -900, 800, 0, 90, "Era_Present"),
    # 現代の通り: 自動販売機の横のごみ箱とごみ袋、道のマンホール、店先の花の箱
    ("SM_CC0_TrashCan", -8900, -980, 15, 0, "Era_Present"),
    ("SM_CC0_TrashBag", -8800, -1020, 15, 30, "Era_Present"),
    ("SM_CC0_TrashBag", -8700, -960, 15, -40, "Era_Present"),
    ("SM_CC0_Manhole", -5600, -150, 15, 0, "Era_Present"),
    ("SM_CC0_Manhole", -9600, 200, 15, 0, "Era_Present"),
    ("SM_CC0_Manhole", -14200, -150, 15, 0, "Era_Present"),
    ("SM_CC0_Planter", -6900, 980, 15, 0, "Era_Present"),
    ("SM_CC0_Planter", -11200, -980, 15, 0, "Era_Present"),
    # 廃墟の大通り: 錆びたごみ箱と、置き去りのごみ袋。建物の影に沈まないよう、日の当たる側（+Y、太陽が来る側）の歩道のふちに置き、
    # 一つは倒れかけに傾ける（2026-12-02 に、影の中で見えなかったので移した）
    ("SM_CC0_TrashCanRust", -6050, 520, 0, 25, "Era_Ruins"),
    ("SM_CC0_TrashBag", -5940, 470, 0, 70, "Era_Ruins"),
    ("SM_CC0_TrashBag", -6170, 600, 0, -30, "Era_Ruins"),
    ("SM_CC0_TrashCanRust", -12100, 540, 0, 160, "Era_Ruins"),
    ("SM_CC0_TrashBag", -12000, 600, 0, -20, "Era_Ruins"),
]
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith(FOLDER):
        sub.destroy_actor(a)
for i, (mesh, x, y, z, yaw, tag) in enumerate(PLACE):
    a = sub.spawn_actor_from_object(unreal.load_asset("%s/%s" % (DEST, mesh)), unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
    a.tags = [unreal.Name(tag)]
    a.set_actor_label("%s_%d" % (mesh, i))
    a.set_folder_path(FOLDER)
out.append("placed %d" % len(PLACE))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("\n".join(out))
