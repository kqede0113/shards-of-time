# 質感: 単色のマテリアルを、本物のテクスチャ（Poly Haven の CC0）を使うものに替える
#
#   M_SurfaceMaster（マスター1つ）
#     パラメータ: BaseColor（色）、Roughness、Metallic、Emissive（今の MI と同じ名前）
#                ColorTex / NormalTex / ARMTex（テクスチャ）、Tiling（繰り返し）、TexWeight（テクスチャの効き 0〜1）、
#                ColorAmount（0 = テクスチャの明暗だけで色は BaseColor、1 = テクスチャの色そのまま）、Dirt / DirtColor（汚れ）
#   └ 時代ごとのインスタンス /Game/ShardsOfTime/Materials/Surfaces/MI_Era_<時代>_<質感>（テクスチャを持つ）
#       過去 = 温かい木と石、現代 = 灰色のコンクリート、未来 = 青い金属とガラス、廃墟 = 錆と苔
#       └ キットの MI（MI_Past_Cobble、MI_FPanel、MI_RStone など）を、ここの子に付け替える（色は子が持つ）
#   光る物、ガラス、人物、Tripo の物（M_TripoMaster）は変えない
#
# テクスチャ: Art/CC0/polyhaven_tex/<名前>/（出典は docs/クレジット.md）→ /Game/ShardsOfTime/Textures/Surfaces
# 決まりは CLAUDE.md の「質感の決まり」
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_surfaces.py
import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "CC0", "polyhaven_tex")
TEX = "/Game/ShardsOfTime/Textures/Surfaces"
MAT = "/Game/ShardsOfTime/Materials/Surfaces"
MASTER = MAT + "/M_SurfaceMaster"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
out = []

# 時代ごとのインスタンス: 名前 → (テクスチャ, キットの UV 1 = 2m に対する繰り返し, TexWeight, ColorAmount, Dirt)
ERA = {
    "Past_Cobble":       ("cobblestone_floor_001", 0.85, 1.0, 0.55, 0.2),
    "Past_Stone":        ("old_stone_wall", 1.0, 1.0, 0.6, 0.25),
    "Past_Wood":         ("wood_planks", 1.3, 1.0, 0.7, 0.15),
    "Past_Plaster":      ("clay_plaster", 1.0, 0.9, 0.4, 0.2),
    "Present_Concrete":  ("brushed_concrete", 0.8, 1.0, 0.25, 0.3),
    "Present_Asphalt":   ("asphalt_02", 0.7, 1.0, 0.3, 0.1),
    "Future_Metal":      ("blue_metal_plate", 0.8, 1.0, 0.5, 0.0),
    "Future_MetalDark":  ("metal_plate", 4.0, 0.9, 0.2, 0.0),
    "Future_Concrete":   ("brushed_concrete", 0.8, 0.9, 0.15, 0.0),
    "Future_WetAsphalt": ("asphalt_02", 0.7, 0.12, 0.2, 0.0),
    "Ruins_MossStone":   ("concrete_moss", 0.7, 1.0, 0.7, 0.4),
    "Ruins_MossGround":  ("mossy_cobblestone", 1.0, 1.0, 0.8, 0.3),
    "Ruins_Rust":        ("rusty_metal_02", 2.0, 1.0, 0.8, 0.3),
    "Ruins_Dirt":        ("dirt", 1.0, 1.0, 0.7, 0.2),
    "Ruins_Asphalt":     ("asphalt_05", 1.0, 1.0, 0.4, 0.4),
}
# 付け替え: キットの MI → 時代ごとのインスタンス
REMAP = {
    "/Game/ShardsOfTime/Materials/Blockout/MI_Past_Cobble": "Past_Cobble",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Past_Stone": "Past_Stone",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Past_Wood": "Past_Wood",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Past_Roof": "Past_Stone",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Tower_Past": "Past_Stone",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Tree_Bark": "Past_Wood",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Ground": "Ruins_Dirt",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Common_Road": "Present_Asphalt",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Present_Asphalt": "Present_Asphalt",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Present_Concrete": "Present_Concrete",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Present_Shop": "Present_Concrete",
    "/Game/ShardsOfTime/Materials/Blockout/MI_Tower_Present": "Present_Concrete",
    "/Game/ShardsOfTime/Materials/Future/MI_FPanel": "Future_Metal",
    "/Game/ShardsOfTime/Materials/Future/MI_FMetalDark": "Future_MetalDark",
    "/Game/ShardsOfTime/Materials/Future/MI_FDrone": "Future_MetalDark",
    "/Game/ShardsOfTime/Materials/Future/MI_FConcrete": "Future_Concrete",
    "/Game/ShardsOfTime/Materials/Future/MI_FWet": "Future_WetAsphalt",
    "/Game/ShardsOfTime/Materials/Future/MI_FWetWalk": "Future_WetAsphalt",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RStone": "Ruins_MossStone",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RStoneDark": "Ruins_MossStone",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RConcrete": "Ruins_MossStone",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RAsphalt": "Ruins_Asphalt",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RDirt": "Ruins_Dirt",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RRust": "Ruins_Rust",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RIron": "Ruins_Rust",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RWood": "Past_Wood",
    "/Game/ShardsOfTime/Materials/Ruins/MI_RMoss": "Ruins_MossGround",
}


def import_tex(path, name, kind):
    dest = "%s/%s" % (TEX, name)
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = TEX
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    tex = unreal.load_asset(dest)
    if kind == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind == "arm":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)
    return tex


texsets = {}
for n in sorted(set(v[0] for v in ERA.values())):
    d = os.path.join(SRC, n)
    texsets[n] = {
        "color": import_tex(os.path.join(d, "%s_diff_2k.jpg" % n), "T_%s_Color" % n, "color"),
        "normal": import_tex(os.path.join(d, "%s_nor_gl_2k.jpg" % n), "T_%s_Normal" % n, "normal"),
        "arm": import_tex(os.path.join(d, "%s_arm_2k.jpg" % n), "T_%s_ARM" % n, "arm"),
    }
out.append("textures %d sets" % len(texsets))


# ---------------------------------------------------------------- マスター
def build_master():
    m = unreal.load_asset(MASTER) if eal.does_asset_exist(MASTER) else at.create_asset(
        "M_SurfaceMaster", MAT, unreal.Material, unreal.MaterialFactoryNew())
    mel.delete_all_material_expressions(m)

    def E(cls, x, y):
        return mel.create_material_expression(m, cls, x, y)

    def sp(name, x, y, v):
        e = E(unreal.MaterialExpressionScalarParameter, x, y)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("default_value", v)
        return e

    def vp(name, x, y, v):
        e = E(unreal.MaterialExpressionVectorParameter, x, y)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("default_value", v)
        return e

    def c3(x, y, v):
        e = E(unreal.MaterialExpressionConstant3Vector, x, y)
        e.set_editor_property("constant", v)
        return e

    def op(cls, x, y, a, b, ao="", bo=""):
        e = E(cls, x, y)
        mel.connect_material_expressions(a, ao, e, "A")
        mel.connect_material_expressions(b, bo, e, "B")
        return e

    def lerp(x, y, a, b, alpha, ao="", bo="", lo=""):
        e = E(unreal.MaterialExpressionLinearInterpolate, x, y)
        mel.connect_material_expressions(a, ao, e, "A")
        mel.connect_material_expressions(b, bo, e, "B")
        mel.connect_material_expressions(alpha, lo, e, "Alpha")
        return e

    uv = E(unreal.MaterialExpressionTextureCoordinate, -2000, 0)
    tiling = sp("Tiling", -2000, 150, 1.0)
    uvt = op(unreal.MaterialExpressionMultiply, -1800, 50, uv, tiling)
    any_set = list(texsets.values())[0]

    def tex(name, x, y, sampler, default):
        e = E(unreal.MaterialExpressionTextureSampleParameter2D, x, y)
        e.set_editor_property("parameter_name", name)
        e.set_editor_property("sampler_type", sampler)
        e.set_editor_property("texture", default)
        mel.connect_material_expressions(uvt, "", e, "UVs")
        return e

    col = tex("ColorTex", -1500, -400, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, any_set["color"])
    nor = tex("NormalTex", -1500, 100, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, any_set["normal"])
    arm = tex("ARMTex", -1500, 500, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, any_set["arm"])
    base = vp("BaseColor", -1100, -700, unreal.LinearColor(0.5, 0.5, 0.5, 1))
    rough = sp("Roughness", -1100, 700, 0.6)
    metal = sp("Metallic", -1100, 800, 0.0)
    emit = sp("Emissive", -1100, -900, 0.0)
    texw = sp("TexWeight", -1100, -200, 1.0)
    camount = sp("ColorAmount", -1100, -300, 0.5)
    dirt = sp("Dirt", -1100, 300, 0.0)
    dirtc = vp("DirtColor", -1100, 380, unreal.LinearColor(0.06, 0.05, 0.04, 1))
    # 明暗だけ（luminance × 2.2）と、色そのまま（× 2）を ColorAmount で混ぜる
    lum = op(unreal.MaterialExpressionDotProduct, -1250, -450, col, c3(-1400, -250, unreal.LinearColor(0.3, 0.59, 0.11, 1)), "RGB")
    lumv = op(unreal.MaterialExpressionMultiply, -1050, -450, lum, c3(-1200, -350, unreal.LinearColor(2.2, 2.2, 2.2, 1)))
    colv = op(unreal.MaterialExpressionMultiply, -1050, -350, col, c3(-1200, -300, unreal.LinearColor(2.0, 2.0, 2.0, 1)), "RGB")
    detail = lerp(-850, -400, lumv, colv, camount)
    detail_w = lerp(-650, -400, c3(-850, -500, unreal.LinearColor(1, 1, 1, 1)), detail, texw)
    tinted = op(unreal.MaterialExpressionMultiply, -450, -500, base, detail_w)
    # 汚れ: AO（ARM の R）が暗いところほど DirtColor に寄せる
    inv = E(unreal.MaterialExpressionOneMinus, -1100, 500)
    mel.connect_material_expressions(arm, "R", inv, "")
    dmask = op(unreal.MaterialExpressionMultiply, -900, 450, inv, dirt)
    dmask2 = op(unreal.MaterialExpressionMultiply, -750, 450, dmask, sp("DirtContrast", -900, 560, 2.0))
    sat = E(unreal.MaterialExpressionSaturate, -600, 450)
    mel.connect_material_expressions(dmask2, "", sat, "")
    final_col = lerp(-250, -400, tinted, dirtc, sat)
    mel.connect_material_property(final_col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    # ラフネス、AO はテクスチャと固定値を TexWeight で混ぜる。メタリックは固定値
    mel.connect_material_property(lerp(-250, 600, rough, arm, texw, "", "G"), "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(lerp(-250, 750, c3(-450, 750, unreal.LinearColor(1, 1, 1, 1)), arm, texw, "R", "R"), "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    # ノーマル: Poly Haven は OpenGL 形式なので緑を反転し、TexWeight で平らなものと混ぜる
    flip = op(unreal.MaterialExpressionMultiply, -1200, 100, nor, c3(-1400, 250, unreal.LinearColor(1, -1, 1, 1)), "RGB")
    mel.connect_material_property(lerp(-250, 150, c3(-450, 150, unreal.LinearColor(0, 0, 1, 1)), flip, texw), "", unreal.MaterialProperty.MP_NORMAL)
    emis = op(unreal.MaterialExpressionMultiply, -250, -800, base, emit)
    mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


master = build_master()
out.append("master ok")

# ---------------------------------------------------------------- 時代ごとのインスタンス
era_mi = {}
for name, (tn, tiling, tw, ca, dirt) in ERA.items():
    p = "%s/MI_Era_%s" % (MAT, name)
    mi = unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(
        "MI_Era_" + name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    ts = texsets[tn]
    mel.set_material_instance_texture_parameter_value(mi, "ColorTex", ts["color"])
    mel.set_material_instance_texture_parameter_value(mi, "NormalTex", ts["normal"])
    mel.set_material_instance_texture_parameter_value(mi, "ARMTex", ts["arm"])
    mel.set_material_instance_scalar_parameter_value(mi, "Tiling", tiling)
    mel.set_material_instance_scalar_parameter_value(mi, "TexWeight", tw)
    mel.set_material_instance_scalar_parameter_value(mi, "ColorAmount", ca)
    mel.set_material_instance_scalar_parameter_value(mi, "Dirt", dirt)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    era_mi[name] = mi
out.append("era instances %d" % len(era_mi))

# ---------------------------------------------------------------- キットの MI を付け替える（色・粗さ・金属・発光は引き継ぐ）
for path, era in REMAP.items():
    mi = unreal.load_asset(path)
    if not mi:
        out.append("missing " + path)
        continue
    old = mi.get_editor_property("parent")
    vec = {}
    for nm in ("Base Color", "BaseColor"):
        try:
            vec["BaseColor"] = mel.get_material_instance_vector_parameter_value(mi, nm)
            break
        except Exception:
            pass
    sc = {}
    for nm in ("Roughness", "Metallic", "Emissive"):
        try:
            sc[nm] = mel.get_material_instance_scalar_parameter_value(mi, nm)
        except Exception:
            pass
    mel.set_material_instance_parent(mi, era_mi[era])
    if "BaseColor" in vec:
        mel.set_material_instance_vector_parameter_value(mi, "BaseColor", vec["BaseColor"])
    for k, v in sc.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    out.append("%s: %s -> MI_Era_%s" % (path.split("/")[-1], old.get_name() if old else None, era))

# ---------------------------------------------------------------- 過去・現代のキット（Meshes/Slice）
# このキットは FBX と一緒に入った単色のマテリアル（M_Cobble など）を直接使っている。
# Blender の色の表（tools/blender/build_slice_kit.py の PALETTE）から、時代ごとのインスタンスの子 MI_S_<名前> を作って付け直す
import re
SLICE_MAP = {"Stone": "Past_Stone", "StoneDark": "Past_Stone", "Plaster": "Past_Plaster", "Timber": "Past_Wood",
             "RoofTile": "Past_Stone", "Cobble": "Past_Cobble", "Soil": "Ruins_Dirt", "Bark": "Past_Wood",
             "Concrete": "Present_Concrete", "ConcreteLt": "Present_Concrete", "Brick": "Past_Plaster",
             "Asphalt": "Present_Asphalt", "Ground": "Ruins_Dirt", "Metal": "Future_MetalDark", "Barrier": "Present_Concrete"}
src = open(os.path.join(REPO, "tools", "blender", "build_slice_kit.py"), encoding="utf-8").read()
pal = {}
for m_ in re.finditer(r'"(\w+)":\s+\(\(([\d.]+),\s*([\d.]+),\s*([\d.]+)\),\s*([\d.]+)\)', src):
    pal[m_.group(1)] = ((float(m_.group(2)), float(m_.group(3)), float(m_.group(4))), float(m_.group(5)))
slice_mi = {}
for name, era in SLICE_MAP.items():
    if name not in pal:
        continue
    col, rough = pal[name]
    p = "/Game/ShardsOfTime/Materials/Slice/MI_S_%s" % name
    mi = unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(
        "MI_S_" + name, "/Game/ShardsOfTime/Materials/Slice", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, era_mi[era])
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(col[0], col[1], col[2], 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    slice_mi["M_" + name] = mi
n = 0
for ap in eal.list_assets("/Game/ShardsOfTime/Meshes/Slice", recursive=False):
    mesh = unreal.load_asset(ap.split(".")[0])
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    changed = False
    for i, sm in enumerate(mesh.get_editor_property("static_materials")):
        cur = sm.get_editor_property("material_interface")
        key = cur.get_name() if cur else str(sm.get_editor_property("material_slot_name"))
        if key in slice_mi:
            mesh.set_material(i, slice_mi[key])
            changed = True
            n += 1
    if changed:
        eal.save_loaded_asset(mesh)
out.append("slice kit slots replaced: %d (MI_S_* %d)" % (n, len(slice_mi)))

with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_surfaces_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
