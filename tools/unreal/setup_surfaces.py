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
#
#   濡れ（2026-12-03、心情と天気 docs/イベントムービー.md）: マテリアルパラメータコレクション MPC_Weather（Wetness / RainAmount / RainFrozen）を読み、
#     - 濡れるほど色が暗く、ラフネスが下がる（立った面は少なめ、金属は暗くならない）
#     - 上を向いた面には水たまり（T_PuddleNoise のまだら + くぼみ = ARM の AO）。水たまりはラフネス 0.03 の鏡面で、Lumen の映り込みが出る
#     - 雨が降っていて（止まっていない）、近い（25m 以内）水たまりには、波紋のノーマル（T_RainRipple_Atlas、4×4 コマ）
#     WetAffect（0〜1、既定 1）で、屋根の下や室内の物を濡らさないようにできる
#     テクスチャは tools/textures/make_weather_textures.py で作る（自作）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_surfaces.py
#   マスターだけ作り直す（テクスチャの取り込みと MI の付け替えをしない）: Saved/surfaces_master_only.txt を置いてから流す
#   家ごとの色の揺らぎ（r24、2026-12-05）: HouseVar / HouseHue / HouseEra と T_HouseLUT。値は tools/unreal/setup_house_variation.py が MI に入れる
import json
import os
import unreal

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sot_save  # noqa: E402  読み取り専用（LFS の lockable）でも保存できるように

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
    sot_save.save_asset(tex)
    return tex


MASTER_ONLY = os.path.exists(os.path.join(REPO, "Saved", "surfaces_master_only.txt"))
texsets = {}
for n in sorted(set(v[0] for v in ERA.values())):
    d = os.path.join(SRC, n)
    if MASTER_ONLY:
        texsets[n] = {k: unreal.load_asset("%s/T_%s_%s" % (TEX, n, suf)) for k, suf in (("color", "Color"), ("normal", "Normal"), ("arm", "ARM"))}
        continue
    texsets[n] = {
        "color": import_tex(os.path.join(d, "%s_diff_2k.jpg" % n), "T_%s_Color" % n, "color"),
        "normal": import_tex(os.path.join(d, "%s_nor_gl_2k.jpg" % n), "T_%s_Normal" % n, "normal"),
        "arm": import_tex(os.path.join(d, "%s_arm_2k.jpg" % n), "T_%s_ARM" % n, "arm"),
    }
out.append("textures %d sets" % len(texsets))


# ---------------------------------------------------------------- 天気（濡れ）のテクスチャと MPC_Weather
WTEX = "/Game/ShardsOfTime/Textures/Weather"
MPC = "/Game/ShardsOfTime/Materials/MPC_Weather"


def weather_assets():
    src = os.path.join(REPO, "Art", "Textures", "Weather")
    res = {}
    for name, kind in (("T_RainRipple_Atlas", "normal"), ("T_PuddleNoise", "mask")):
        dest = "%s/%s" % (WTEX, name)
        if not eal.does_asset_exist(dest):
            t = unreal.AssetImportTask()
            t.filename = os.path.join(src, name + ".png")
            t.destination_path = WTEX
            t.destination_name = name
            t.automated = True
            t.replace_existing = True
            at.import_asset_tasks([t])
        tex = unreal.load_asset(dest)
        tex.set_editor_property("srgb", False)
        if kind == "normal":
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            # コマの継ぎ目で細かいミップに飛んで線が出ないように、ミップを作らない（遠くでは波紋を消す）
            tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        else:
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
        sot_save.save_asset(tex)
        res[name] = tex
    # r24（2026-12-05）: 家ごとの色の揺らぎの表（tools/unreal/town_houses_lut.py が作る。どこがどの家か）
    hl = os.path.join(REPO, "Art", "Textures", "Town", "T_HouseLUT.png")
    if os.path.exists(hl):
        t = unreal.AssetImportTask()
        t.filename = hl
        t.destination_path = "/Game/ShardsOfTime/Textures/Town"
        t.destination_name = "T_HouseLUT"
        t.automated = True
        t.replace_existing = True
        at.import_asset_tasks([t])
        lut = unreal.load_asset("/Game/ShardsOfTime/Textures/Town/T_HouseLUT")
        lut.set_editor_property("srgb", False)
        lut.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
        lut.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        lut.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
        lut.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_PIXELS2D)
        sot_save.save_asset(lut)
        res["T_HouseLUT"] = lut
    if not eal.does_asset_exist(MPC):
        at.create_asset("MPC_Weather", "/Game/ShardsOfTime/Materials", unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    mpc = unreal.load_asset(MPC)
    params = list(mpc.get_editor_property("scalar_parameters"))
    have = [str(x.get_editor_property("parameter_name")) for x in params]
    for nm in ("Wetness", "RainAmount", "RainFrozen"):
        if nm not in have:
            sp_ = unreal.CollectionScalarParameter()
            sp_.set_editor_property("parameter_name", nm)
            sp_.set_editor_property("default_value", 0.0)
            params.append(sp_)
    mpc.set_editor_property("scalar_parameters", params)
    sot_save.save_asset(mpc)
    res["mpc"] = mpc
    return res


wx = weather_assets()
out.append("weather assets ok")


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
    final_col0 = lerp(-250, -400, tinted, dirtc, sat)
    # ---- 家ごとの色の揺らぎ（r24、2026-12-05）----
    #   広場の環と通りの建物（SM_Town_A / B）は 1 つのメッシュで、壁や屋根のマテリアルを全部の家が分け合うので、同じ家が並んで見えた。
    #   ワールドの位置から「どの家か」を表（T_HouseLUT。tools/unreal/town_houses_lut.py）で引き、家ごとに明るさ（±HouseVar）と色み（暖〜寒、HouseHue）を変える。
    #   HouseEra = 表のどの時代の行を使うか（0〜3）。HouseVar も HouseHue も 0 なら何もしない（既定）
    final_col = final_col0
    if "T_HouseLUT" in wx:
        lut = E(unreal.MaterialExpressionTextureObject, -900, -1150)
        lut.set_editor_property("texture", wx["T_HouseLUT"])
        lut.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        hcus = E(unreal.MaterialExpressionCustom, -500, -1100)
        hcus.set_editor_property("code", """
if (Var <= 0.0 && Hue <= 0.0) return float3(1, 1, 1);
float x = WP.x / 100.0, y = WP.y / 100.0;
float row = -1.0, u = 0.0;
if (x > -172.0 && x < -36.0 && abs(y) > 9.6 && abs(y) < 23.0) { row = y > 0.0 ? 0.0 : 1.0; u = (x + 172.0) / 136.0; }
else { float r = length(float2(x, y)); if (r > 71.5 && r < 105.0) { row = 2.0; u = frac(atan2(y, x) / 6.2831853); } }
if (row < 0.0) return float3(1, 1, 1);
float4 s = Texture2DSampleLevel(Tex, TexSampler, float2(u, (Era * 4.0 + row + 0.5) / 16.0), 0);
if (s.r <= 0.0) return float3(1, 1, 1);
float b = 1.0 + Var * (s.r * 2.0 - 1.0);
// 色み: 4 つの中から家ごとに 1 つ（暖かいクリーム / ばら / 青みの灰 / 緑みの灰）。HouseHue でどれだけ寄せるか
float k = floor(s.g * 3.999);
float3 hue = k < 1.0 ? float3(1.22, 1.02, 0.72) : (k < 2.0 ? float3(1.18, 0.84, 0.82) : (k < 3.0 ? float3(0.80, 0.93, 1.18) : float3(0.90, 1.10, 0.84)));
return b * lerp(float3(1, 1, 1), hue, Hue);
""")
        if os.path.exists(os.path.join(REPO, "Saved", "house_debug.txt")):   # 確かめ用: 通りの +y = 赤、-y = 緑、環 = 青（家のない所は暗く）
            hcus.set_editor_property("code", hcus.get_editor_property("code").replace(
                "if (row < 0.0) return float3(1, 1, 1);",
                "if (row < 0.0) return float3(1, 1, 1);\nfloat4 s0 = Texture2DSampleLevel(Tex, TexSampler, float2(u, (Era * 4.0 + row + 0.5) / 16.0), 0);\n"
                "return float3(row == 0.0 ? 3.0 : 0.3, row == 1.0 ? 3.0 : 0.3, row == 2.0 ? 3.0 : 0.3) * (s0.r > 0.0 ? 1.0 : 0.2);"))
        hcus.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        hcus.set_editor_property("description", "HouseVariation")
        hins = []
        for nm in ("WP", "Tex", "Var", "Hue", "Era"):
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm)
            hins.append(ci)
        hcus.set_editor_property("inputs", hins)
        mel.connect_material_expressions(E(unreal.MaterialExpressionWorldPosition, -900, -1250), "", hcus, "WP")
        mel.connect_material_expressions(lut, "", hcus, "Tex")
        mel.connect_material_expressions(sp("HouseVar", -900, -1050, 0.0), "", hcus, "Var")
        mel.connect_material_expressions(sp("HouseHue", -900, -980, 0.0), "", hcus, "Hue")
        mel.connect_material_expressions(sp("HouseEra", -900, -910, 0.0), "", hcus, "Era")
        final_col = op(unreal.MaterialExpressionMultiply, -100, -400, final_col0, hcus)
    # ラフネス、AO はテクスチャと固定値を TexWeight で混ぜる。メタリックは固定値
    rough0 = lerp(-250, 600, rough, arm, texw, "", "G")
    mel.connect_material_property(lerp(-250, 750, c3(-450, 750, unreal.LinearColor(1, 1, 1, 1)), arm, texw, "R", "R"), "", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.connect_material_property(metal, "", unreal.MaterialProperty.MP_METALLIC)
    # ノーマル: Poly Haven は OpenGL 形式なので緑を反転し、TexWeight で平らなものと混ぜる
    flip = op(unreal.MaterialExpressionMultiply, -1200, 100, nor, c3(-1400, 250, unreal.LinearColor(1, -1, 1, 1)), "RGB")
    normal0 = lerp(-250, 150, c3(-450, 150, unreal.LinearColor(0, 0, 1, 1)), flip, texw)

    # ---- 濡れ（MPC_Weather）----
    def mpc(name, x, y):
        e = E(unreal.MaterialExpressionCollectionParameter, x, y)
        e.set_editor_property("collection", wx["mpc"])
        e.set_editor_property("parameter_name", name)
        return e

    def sc(x, y, v):
        e = E(unreal.MaterialExpressionConstant, x, y)
        e.set_editor_property("r", v)
        return e

    def mask(src, x, y, r, g, b, so=""):
        e = E(unreal.MaterialExpressionComponentMask, x, y)
        e.set_editor_property("r", r)
        e.set_editor_property("g", g)
        e.set_editor_property("b", b)
        e.set_editor_property("a", False)
        mel.connect_material_expressions(src, so, e, "")
        return e

    def sat1(src, x, y):
        e = E(unreal.MaterialExpressionSaturate, x, y)
        mel.connect_material_expressions(src, "", e, "")
        return e

    X, Y = 400, 1200
    wet = op(unreal.MaterialExpressionMultiply, X, Y, mpc("Wetness", X - 250, Y), sp("WetAffect", X - 250, Y + 80, 1.0))
    rain_a = mpc("RainAmount", X - 250, Y + 160)
    frozen = mpc("RainFrozen", X - 250, Y + 240)
    # 上を向いた面ほど 1（VertexNormalWS の Z が 0.55 → 0.88 で 0 → 1）
    vn = E(unreal.MaterialExpressionVertexNormalWS, X - 450, Y + 360)
    up = sat1(op(unreal.MaterialExpressionMultiply, X - 50, Y + 360,
                 op(unreal.MaterialExpressionSubtract, X - 200, Y + 360, mask(vn, X - 300, Y + 360, False, False, True), sc(X - 300, Y + 440, 0.55)),
                 sc(X - 200, Y + 440, 3.0)), X + 100, Y + 360)
    # 水たまりのまだら: ワールドの XY で 12m と 4.3m の 2 つの大きさを混ぜる（くり返しを目立たせない）
    wp = mask(E(unreal.MaterialExpressionWorldPosition, X - 650, Y + 560), X - 450, Y + 560, True, True, False)

    def noise_tex(scale, off, x, y):
        uvn = op(unreal.MaterialExpressionAdd, x - 100, y, op(unreal.MaterialExpressionMultiply, x - 250, y, wp, sc(x - 350, y + 60, scale)), sc(x - 250, y + 60, off))
        t = E(unreal.MaterialExpressionTextureSample, x, y)
        t.set_editor_property("texture", wx["T_PuddleNoise"])
        t.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)   # sRGB オフのテクスチャなので Linear
        mel.connect_material_expressions(uvn, "", t, "UVs")
        return t
    n1 = noise_tex(1.0 / 1200.0, 0.0, X - 100, Y + 560)
    n2 = noise_tex(1.0 / 430.0, 0.37, X - 100, Y + 700)
    noise = op(unreal.MaterialExpressionAdd, X + 150, Y + 600, op(unreal.MaterialExpressionMultiply, X + 50, Y + 560, n1, sc(X - 50, Y + 640, 0.65), "R"),
               op(unreal.MaterialExpressionMultiply, X + 50, Y + 700, n2, sc(X - 50, Y + 780, 0.35), "R"))
    # くぼみ（AO が暗い所）から先に水がたまる
    cav = op(unreal.MaterialExpressionMultiply, X + 50, Y + 860, inv, texw)
    thr = op(unreal.MaterialExpressionSubtract, X + 50, Y + 960, sc(X - 50, Y + 960, 1.15), op(unreal.MaterialExpressionMultiply, X - 50, Y + 1020, wet, sc(X - 150, Y + 1080, 0.95)))
    pud_raw = op(unreal.MaterialExpressionSubtract, X + 300, Y + 900,
                 op(unreal.MaterialExpressionAdd, X + 200, Y + 860, noise, op(unreal.MaterialExpressionMultiply, X + 150, Y + 860, cav, sc(X + 50, Y + 920, 0.3))), thr)
    puddle = op(unreal.MaterialExpressionMultiply, X + 600, Y + 900, sat1(op(unreal.MaterialExpressionMultiply, X + 400, Y + 900, pud_raw, sc(X + 300, Y + 980, 6.0)), X + 500, Y + 900), up)
    # 全体の濡れ（立った面は 45%）
    wet_all = op(unreal.MaterialExpressionMultiply, X + 300, Y + 300, wet, lerp(X + 150, Y + 300, sc(X + 50, Y + 260, 0.45), sc(X + 50, Y + 320, 1.0), up))
    # 色: 濡れると暗く（金属は暗くならない）、水たまりはもう少し暗く
    poro = op(unreal.MaterialExpressionSubtract, X + 300, Y + 150, sc(X + 200, Y + 150, 1.0), op(unreal.MaterialExpressionMultiply, X + 200, Y + 200, metal, sc(X + 100, Y + 200, 0.8)))
    dark = op(unreal.MaterialExpressionSubtract, X + 600, Y + 200, sc(X + 500, Y + 160, 1.0),
              op(unreal.MaterialExpressionMultiply, X + 500, Y + 220, op(unreal.MaterialExpressionMultiply, X + 400, Y + 220, wet_all, poro), sc(X + 400, Y + 280, 0.42)))
    col_w = op(unreal.MaterialExpressionMultiply, X + 900, Y + 100, op(unreal.MaterialExpressionMultiply, X + 750, Y + 100, final_col, dark),
               lerp(X + 750, Y + 200, sc(X + 650, Y + 160, 1.0), sc(X + 650, Y + 220, 0.8), puddle))
    mel.connect_material_property(col_w, "", unreal.MaterialProperty.MP_BASE_COLOR)
    # ラフネス: 濡れると 0.3 倍、水たまりは 0.03
    r_w = lerp(X + 900, Y + 400, rough0, op(unreal.MaterialExpressionMultiply, X + 750, Y + 440, rough0, sc(X + 650, Y + 480, 0.3)), wet_all)
    mel.connect_material_property(lerp(X + 1100, Y + 400, r_w, sc(X + 1000, Y + 480, 0.03), puddle), "", unreal.MaterialProperty.MP_ROUGHNESS)
    # ノーマル: 水たまりは平らに。雨が降っていて止まっていなければ、近くの水たまりに波紋
    n_flat = lerp(X + 900, Y + 600, normal0, c3(X + 750, Y + 660, unreal.LinearColor(0, 0, 1, 1)), op(unreal.MaterialExpressionMultiply, X + 750, Y + 600, puddle, sc(X + 650, Y + 640, 0.9)))
    cus = E(unreal.MaterialExpressionCustom, X + 300, Y + 1200)
    cus.set_editor_property("code", "float f = floor(frac(T) * 16.0);\nfloat2 cell = float2(fmod(f, 4.0), floor(f / 4.0));\nreturn (frac(UV) + cell) * 0.25;")
    cus.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
    ci_uv = unreal.CustomInput()
    ci_uv.set_editor_property("input_name", "UV")
    ci_t = unreal.CustomInput()
    ci_t.set_editor_property("input_name", "T")
    cus.set_editor_property("inputs", [ci_uv, ci_t])
    mel.connect_material_expressions(op(unreal.MaterialExpressionMultiply, X + 150, Y + 1200, wp, sc(X + 50, Y + 1260, 1.0 / 90.0)), "", cus, "UV")
    mel.connect_material_expressions(op(unreal.MaterialExpressionMultiply, X + 150, Y + 1320, E(unreal.MaterialExpressionTime, X + 50, Y + 1320), sc(X + 50, Y + 1380, 1.15)), "", cus, "T")
    rip = E(unreal.MaterialExpressionTextureSample, X + 500, Y + 1200)
    rip.set_editor_property("texture", wx["T_RainRipple_Atlas"])
    rip.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    mel.connect_material_expressions(cus, "", rip, "UVs")
    fade = sat1(op(unreal.MaterialExpressionSubtract, X + 500, Y + 1450, sc(X + 400, Y + 1450, 1.0),
                   op(unreal.MaterialExpressionDivide, X + 400, Y + 1500, E(unreal.MaterialExpressionPixelDepth, X + 300, Y + 1500), sc(X + 300, Y + 1560, 2500.0))), X + 650, Y + 1450)
    live = op(unreal.MaterialExpressionMultiply, X + 650, Y + 1300, rain_a, op(unreal.MaterialExpressionSubtract, X + 550, Y + 1340, sc(X + 450, Y + 1340, 1.0), frozen))
    rstr = op(unreal.MaterialExpressionMultiply, X + 900, Y + 1300, op(unreal.MaterialExpressionMultiply, X + 800, Y + 1300, puddle, live), fade)
    mel.connect_material_property(lerp(X + 1100, Y + 700, n_flat, rip, rstr, "", "RGB"), "", unreal.MaterialProperty.MP_NORMAL)
    emis = op(unreal.MaterialExpressionMultiply, -250, -800, base, emit)
    mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    sot_save.save_asset(m)
    return m


master = build_master()
out.append("master ok")
if MASTER_ONLY:
    with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_surfaces_log.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    raise SystemExit(0)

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
    sot_save.save_asset(mi)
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
    sot_save.save_asset(mi)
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
    sot_save.save_asset(mi)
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
        sot_save.save_asset(mesh)
out.append("slice kit slots replaced: %d (MI_S_* %d)" % (n, len(slice_mi)))

with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_surfaces_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
