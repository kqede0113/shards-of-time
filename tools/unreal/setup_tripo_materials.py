# Tripo モデルのテクスチャを取り込み、共通マテリアル M_TripoMaster のインスタンスを作って割り当てる
#   Art/Export/Tripo/<Mesh>_tex/<Mesh>_{Color,NormalGL,ORM}.* と Art/Export/TripoRigged/... を使う
# エディタのコンソールで: py "<repo>/tools/unreal/setup_tripo_materials.py"
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_DEST = "/Game/ShardsOfTime/Textures/Tripo"
MAT_DIR = "/Game/ShardsOfTime/Materials"
MASTER = MAT_DIR + "/M_TripoMaster"
LOG = os.path.join(unreal.Paths.project_saved_dir(), "tripo_materials_log.txt")
lines = []
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary


def make_master():
    if eal.does_asset_exist(MASTER):
        return unreal.load_asset(MASTER)
    m = at.create_asset("M_TripoMaster", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    bc = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, -200)
    bc.set_editor_property("parameter_name", "BaseColor")
    nm = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 100)
    nm.set_editor_property("parameter_name", "Normal")
    nm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    orm = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 400)
    orm.set_editor_property("parameter_name", "ORM")
    orm.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    mel.connect_material_property(bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(nm, "RGB", unreal.MaterialProperty.MP_NORMAL)
    mel.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
    m.set_editor_property("used_with_skeletal_mesh", True)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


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


master = make_master()
targets = [
    ("Tripo", "SM_Char_Kaede", "/Game/ShardsOfTime/Meshes/Tripo/SM_Char_Kaede"),
    ("Tripo", "SM_Char_RinPast", "/Game/ShardsOfTime/Meshes/Tripo/SM_Char_RinPast"),
    ("Tripo", "SM_Char_Suzune", "/Game/ShardsOfTime/Meshes/Tripo/SM_Char_Suzune"),
    ("Tripo", "SM_Enemy_RustedGuard", "/Game/ShardsOfTime/Meshes/Tripo/SM_Enemy_RustedGuard"),
    ("Tripo", "SM_Enemy_PendulumBat", "/Game/ShardsOfTime/Meshes/Tripo/SM_Enemy_PendulumBat"),
    ("Tripo", "SM_Weapon_KokushinBlade", "/Game/ShardsOfTime/Meshes/Tripo/SM_Weapon_KokushinBlade"),
    ("TripoRigged", "SK_Kaede", "/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede"),
]
for folder, name, mesh_path in targets:
    texdir = os.path.join(REPO, "Art", "Export", folder, name + "_tex")
    files = {f.split("_")[-1].split(".")[0]: os.path.join(texdir, f) for f in os.listdir(texdir)} if os.path.isdir(texdir) else {}
    mi_path = "%s/MI_%s" % (MAT_DIR, name)
    if eal.does_asset_exist(mi_path):
        mi = unreal.load_asset(mi_path)
    else:
        mi = at.create_asset("MI_" + name, MAT_DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    for key, param, normal, linear in (("Color", "BaseColor", False, False), ("NormalGL", "Normal", True, False), ("ORM", "ORM", False, True)):
        if key in files:
            tex = import_tex(files[key], normal, linear)
            if tex:
                mel.set_material_instance_texture_parameter_value(mi, param, tex)
    eal.save_loaded_asset(mi)
    mesh = unreal.load_asset(mesh_path)
    if isinstance(mesh, unreal.StaticMesh):
        mesh.set_material(0, mi)
    elif isinstance(mesh, unreal.SkeletalMesh):
        mats = mesh.get_editor_property("materials")
        for sm in mats:
            sm.set_editor_property("material_interface", mi)
        mesh.set_editor_property("materials", mats)
    eal.save_loaded_asset(mesh)
    lines.append("%s -> %s (%s)" % (name, mi_path, sorted(files)))

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("[tripo_materials] done")
