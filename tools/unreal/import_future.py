# 刻のカケラ: 未来（近未来SF）の時計塔の通りを取り込み、L_TowerStreet に置く
#
#   Art/Export/Future/*.fbx           -> /Game/ShardsOfTime/Meshes/Future
#   Art/Export/Future/materials.json  -> /Game/ShardsOfTime/Materials/Future/MI_F*（共通の M_FutureSurface から作る）
#   Art/Export/Future/placements.json -> レベルの "Slice/Future" フォルダに置き直す（タグ Era_Future）
#   Tripo で作り直したもの（/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Future_<名前>）があれば、そちらを置く
#
# エディタのコンソールで: py "<repo>/tools/unreal/import_future.py"
# またはリポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_future.py
# 先に L_TowerStreet を開いておく。結果は Saved/future_import_log.txt に書く

import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# 廃墟など別の時代のキットにも使う: import_ruins.py が KIT = "Ruins" を決めてからこのファイルを流す
KIT = globals().get("KIT", "Future")
SRC = os.path.join(REPO, "Art", "Export", KIT)
DEST = "/Game/ShardsOfTime/Meshes/" + KIT
DEST_TP = "/Game/ShardsOfTime/Meshes/TripoPro"
MAT_DIR = "/Game/ShardsOfTime/Materials/" + KIT
MASTER = "/Game/ShardsOfTime/Materials/Future/M_FutureSurface"  # 親マテリアルは時代で共通
LOG = os.path.join(unreal.Paths.project_saved_dir(), "%s_import_log.txt" % KIT.lower())
FOLDER = "Slice/" + KIT

at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
lines = []


def log(s):
    lines.append(str(s))
    unreal.log("[future_import] " + str(s))


# ------------------------------------------------------------------ materials
def make_master():
    if eal.does_asset_exist(MASTER):
        return unreal.load_asset(MASTER)
    m = at.create_asset("M_FutureSurface", "/Game/ShardsOfTime/Materials/Future", unreal.Material, unreal.MaterialFactoryNew())

    def vparam(name, x, y, default):
        p = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, x, y)
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", default)
        return p

    def sparam(name, x, y, default):
        p = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, x, y)
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", default)
        return p

    bc = vparam("BaseColor", -600, -300, unreal.LinearColor(0.1, 0.1, 0.1, 1))
    rough = sparam("Roughness", -600, -100, 0.5)
    metal = sparam("Metallic", -600, 0, 0.0)
    emit = sparam("Emissive", -600, 150, 0.0)
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 150)
    mel.connect_material_expressions(bc, "", mul, "A")
    mel.connect_material_expressions(emit, "", mul, "B")
    mel.connect_material_property(bc, "", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    log("created " + MASTER)
    return m


def make_instances(master):
    with open(os.path.join(SRC, "materials.json"), encoding="utf-8") as f:
        pal = json.load(f)
    out = {}
    for name, v in pal.items():  # name = "M_FPanel" など
        mi_name = "MI_" + name[2:]
        path = MAT_DIR + "/" + mi_name
        mi = unreal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(
            mi_name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        par = mi.get_editor_property("parent")
        if not (par and par.get_path_name().startswith("/Game/ShardsOfTime/Materials/Surfaces/")):
            mel.set_material_instance_parent(mi, master)   # 質感を付けたもの（setup_surfaces.py）は親を戻さない
        c = v["color"]
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(c[0], c[1], c[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", v["roughness"])
        mel.set_material_instance_scalar_parameter_value(mi, "Metallic", v["metallic"])
        mel.set_material_instance_scalar_parameter_value(mi, "Emissive", v["emissive"])
        eal.save_loaded_asset(mi)
        out[name] = mi
    log("material instances: %d" % len(out))
    return out


# ------------------------------------------------------------------ meshes
def import_meshes():
    files = [os.path.join(SRC, f) for f in sorted(os.listdir(SRC)) if f.lower().endswith(".fbx")]
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.filename = f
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
        tasks.append(t)
    at.import_asset_tasks(tasks)
    for t in tasks:
        log("imported %s -> %s" % (os.path.basename(t.filename), list(t.imported_object_paths or [])))


def setup_mesh(name, mis):
    m = unreal.load_asset("%s/%s.%s" % (DEST, name, name))
    if m is None:
        log("MISSING " + name)
        return None
    mats = m.get_editor_property("static_materials")
    for i, sm in enumerate(mats):
        slot = str(sm.get_editor_property("material_slot_name"))
        # スロット名は Blender のマテリアル名（M_FPanel）。番号付き（M_FPanel.001）や _skin も吸収する
        key = slot.split(".")[0]
        for suffix in ("_skin",):
            key = key.replace(suffix, "")
        mi = mis.get(key)
        if mi is None:
            log("  %s slot %s: no material" % (name, slot))
            continue
        m.set_material(i, mi)
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    b = m.get_bounding_box()
    log("%s slots=%d bounds %s .. %s" % (name, len(mats), b.min, b.max))
    return m


# ------------------------------------------------------------------ place
def place_all(data):
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for a in sub.get_all_level_actors():
        if str(a.get_folder_path()).startswith(FOLDER):
            sub.destroy_actor(a)
            removed += 1
    log("removed previous future actors: %d" % removed)
    placed = 0
    for p in data["placements"]:
        tp = DEST_TP + "/SM_TP_" + p["mesh"][3:]
        if eal.does_asset_exist(tp):
            m = unreal.load_asset(tp)
        else:
            m = unreal.load_asset("%s/%s.%s" % (DEST, p["mesh"], p["mesh"]))
        if m is None:
            log("skip (no mesh) " + p["mesh"])
            continue
        a = sub.spawn_actor_from_object(m, unreal.Vector(p["x"], p["y"], p["z"]), unreal.Rotator(0.0, 0.0, p["yaw"]))
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=p["yaw"]), False)
        a.set_actor_label(p["label"])
        a.tags = [unreal.Name(t) for t in p["tags"]]
        a.set_folder_path(FOLDER)
        if "NoCollision" in p["tags"]:
            a.set_actor_enable_collision(False)
            a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        placed += 1
    log("placed: %d" % placed)


level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).get_current_level()
if "L_TowerStreet" not in level.get_path_name():
    raise RuntimeError("L_TowerStreet を開いてから流してください: " + level.get_path_name())

master = make_master()
mis = make_instances(master)
import_meshes()
with open(os.path.join(SRC, "placements.json"), encoding="utf-8") as f:
    data = json.load(f)
for name in data["assets"]:
    setup_mesh(name, mis)
place_all(data)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
log("done")
