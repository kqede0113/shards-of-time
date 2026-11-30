# Tripo Pro で作り直したモデルを UE に取り込み、マテリアルを付けて、刻銃と止まり傘を差し替える
#   Art/Export/TripoPro/*.fbx        -> /Game/ShardsOfTime/Meshes/TripoPro（Nanite、複雑形状の当たり判定）
#   Art/Export/TripoRiggedNPC/*.fbx  -> /Game/ShardsOfTime/Characters/NPC（リンと鈴音のスケルタルメッシュ）
#   Art/Export/Held/*.fbx           -> 持ち方を焼き込んだ剣と銃。BP_Kaede の Blade / Pistol に入れ、相対は 0 にする
# 街の建物・街灯・時計塔の置き換えは、このあと import_slice.py を流すと入る（SM_TP_ があれば優先して置く）
# エディタのコンソールで: py "<repo>/tools/unreal/import_tripo_pro.py"
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEST_SM = "/Game/ShardsOfTime/Meshes/TripoPro"
DEST_SK = "/Game/ShardsOfTime/Characters/NPC"
TEX_DEST = "/Game/ShardsOfTime/Textures/TripoPro"
MAT_DIR = "/Game/ShardsOfTime/Materials/TripoPro"
MASTER = "/Game/ShardsOfTime/Materials/M_TripoMaster"
LOG = os.path.join(unreal.Paths.project_saved_dir(), "tripo_pro_import_log.txt")
lines = []
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary


def import_dir(src_dir, dest):
    tasks = []
    for f in sorted(os.listdir(src_dir)):
        if f.lower().endswith(".fbx"):
            t = unreal.AssetImportTask()
            t.filename = os.path.join(src_dir, f)
            t.destination_path = dest
            t.automated = True
            t.replace_existing = True
            t.save = True
            tasks.append(t)
    at.import_asset_tasks(tasks)
    out = []
    for t in tasks:
        name = os.path.splitext(os.path.basename(t.filename))[0]
        lines.append("%s -> %s" % (name, list(t.imported_object_paths or [])))
        out.append((src_dir, name))
    return out


def import_tex(path, normal=False, linear=False):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = TEX_DEST
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    objs = list(t.imported_object_paths or [])
    if not objs:
        lines.append("FAILED texture " + path)
        return None
    tex = unreal.load_asset(objs[0])
    if normal:
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("flip_green_channel", True)
        tex.set_editor_property("srgb", False)
    elif linear:
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tex)
    return tex


def make_mi(src_dir, name):
    texdir = os.path.join(src_dir, name + "_tex")
    files = {f.split("_")[-1].split(".")[0]: os.path.join(texdir, f) for f in os.listdir(texdir)} if os.path.isdir(texdir) else {}
    mi_path = "%s/MI_%s" % (MAT_DIR, name)
    mi = unreal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else at.create_asset(
        "MI_" + name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, unreal.load_asset(MASTER))
    for key, param, normal, linear in (("Color", "BaseColor", False, False), ("NormalGL", "Normal", True, False), ("ORM", "ORM", False, True)):
        if key in files:
            tex = import_tex(files[key], normal, linear)
            if tex:
                mel.set_material_instance_texture_parameter_value(mi, param, tex)
    eal.save_loaded_asset(mi)
    lines.append("  MI_%s %s" % (name, sorted(files)))
    return mi


# スタティックメッシュ
for src_dir, name in import_dir(os.path.join(REPO, "Art", "Export", "TripoPro"), DEST_SM):
    mesh = unreal.load_asset("%s/%s" % (DEST_SM, name))
    if not isinstance(mesh, unreal.StaticMesh):
        lines.append("  not a static mesh: " + name)
        continue
    mesh.set_material(0, make_mi(src_dir, name))
    ns = mesh.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", True)
    mesh.set_editor_property("nanite_settings", ns)
    bs = mesh.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(mesh)

# リンと鈴音
for src_dir, name in import_dir(os.path.join(REPO, "Art", "Export", "TripoRiggedNPC"), DEST_SK):
    mesh = unreal.load_asset("%s/%s" % (DEST_SK, name))
    if not isinstance(mesh, unreal.SkeletalMesh):
        lines.append("  not a skeletal mesh: " + name)
        continue
    mi = make_mi(src_dir, name)
    # 配列の要素（構造体）は取り出すとコピーになるので、書き換えたものを入れ直す
    mats = mesh.get_editor_property("materials")
    for i in range(len(mats)):
        sm = mats[i]
        sm.set_editor_property("material_interface", mi)
        mats[i] = sm
    mesh.set_editor_property("materials", mats)
    eal.save_loaded_asset(mesh)

# 持ち方を焼き込んだ武器（Art/Export/Held、tools/blender/bake_grip.py で作る）
held = {}
for src_dir, name in import_dir(os.path.join(REPO, "Art", "Export", "Held"), DEST_SM):
    mesh = unreal.load_asset("%s/%s" % (DEST_SM, name))
    if isinstance(mesh, unreal.StaticMesh):
        mesh.set_material(0, make_mi(src_dir, name))
        eal.save_loaded_asset(mesh)
        held[name] = mesh

# BP_Kaede の剣と銃: 焼き込んだメッシュにして、相対位置・回転は 0（UpdateWeapons が付け直しで 0 に戻すため）
WEAPONS = {"Blade": held.get("SM_Held_KokushinBlade"), "Pistol": held.get("SM_Held_SekondoPistol")}
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h))
    n = obj.get_name().replace("_GEN_VARIABLE", "") if obj else ""
    if WEAPONS.get(n):
        obj.set_editor_property("static_mesh", WEAPONS[n])
        obj.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
        obj.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
        lines.append("BP_Kaede.%s -> %s (rel 0)" % (n, WEAPONS[n].get_name()))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp)

# 止まり傘（BP_Enemy_Umbrella の MeshAsset）
ub = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Enemy_Umbrella")
cdo = unreal.get_default_object(ub.generated_class())
cdo.set_editor_property("MeshAsset", unreal.load_asset(DEST_SM + "/SM_TP_Enemy_StoppedUmbrella"))
unreal.BlueprintEditorLibrary.compile_blueprint(ub)
eal.save_loaded_asset(ub)
lines.append("BP_Enemy_Umbrella.MeshAsset -> SM_TP_Enemy_StoppedUmbrella")

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("[tripo_pro_import] done")
