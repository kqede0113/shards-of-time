# 水晶のマスターマテリアル M_Crystal を作り、今の水晶の MI（廃墟の MI_RCrystal / Deep / Clear、未来の MI_FCrystal）の親を付け替える（2026-12-02 r14-4）
#   単色だった水晶を: 半透明と屈折、フレネルで光るふち、内部のカケラ模様（ボロノイ）と時計の文字盤、根元から先への発光のグラデーション、
#   根元のひび（暗く濁る）にする。両面描画
#   グラデーション: 生成の水晶は 2 つ目の UV（u = 根元 0〜先 1、tools/blender/world_districts.py の Kit.crystal）。
#   一本ずつのメッシュ（結晶の木・声の結晶・結晶の壁など）は、そのメッシュの高さの中の位置（ObjectLocalBounds）。大きい方を使う
#   模様の画像は自前（tools/textures/make_crystal_textures.py → Art/Textures/Crystal/）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_crystal_material.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIR = "/Game/ShardsOfTime/Materials/Crystal"
TEX = "/Game/ShardsOfTime/Textures/Crystal"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def tex(name):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(REPO, "Art", "Textures", "Crystal", name + ".png")
    t.destination_path = TEX
    t.automated = True
    t.replace_existing = True
    t.save = True
    at.import_asset_tasks([t])
    tx = unreal.load_asset("%s/%s" % (TEX, name))
    tx.set_editor_property("srgb", False)
    tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
    eal.save_loaded_asset(tx)
    return tx


dial, cracks = tex("T_Crystal_Dial"), tex("T_Crystal_Cracks")
path = DIR + "/M_Crystal"
if eal.does_asset_exist(path):
    eal.delete_asset(path)
m = at.create_asset("M_Crystal", DIR, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property("two_sided", True)
m.set_editor_property("used_with_skeletal_mesh", True)   # r16: 廃墟の残響（骨入りの人）にも使う
m.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
try:
    m.set_editor_property("refraction_method", unreal.RefractionMode.RM_INDEX_OF_REFRACTION)
except Exception:
    pass
X = [0]


def E(cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def C(a, ao, b, bi):
    mel.connect_material_expressions(a, ao, b, bi)


def vparam(name, col, x, y):
    return E(unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=unreal.LinearColor(*col))


def sparam(name, v, x, y):
    return E(unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=v)


def op(cls, x, y, a, b, ao="", bo=""):
    e = E(cls, x, y)
    C(a, ao, e, "A")
    C(b, bo, e, "B")
    return e


tint = vparam("Tint", (0.35, 0.62, 0.95, 1), -1600, -400)
glow_base = vparam("GlowBase", (0.03, 0.10, 0.28, 1), -1600, -250)
glow_tip = vparam("GlowTip", (0.55, 0.9, 1.0, 1), -1600, -100)
rim_col = vparam("RimColor", (0.7, 0.95, 1.0, 1), -1600, 50)
glow_int = sparam("GlowIntensity", 2.5, -1600, 200)
rim_int = sparam("RimIntensity", 4.0, -1600, 300)
pat_int = sparam("PatternIntensity", 1.2, -1600, 400)
ior = sparam("IOR", 1.33, -1600, 500)

# 根元 0〜先 1: max(2 つ目の UV の u, メッシュの高さの中の位置)
uv1 = E(unreal.MaterialExpressionTextureCoordinate, -2600, 700, coordinate_index=1)
u1 = E(unreal.MaterialExpressionComponentMask, -2400, 700, r=True, g=False, b=False, a=False)
C(uv1, "", u1, "")
lp = E(unreal.MaterialExpressionLocalPosition, -2600, 850)
lz = E(unreal.MaterialExpressionComponentMask, -2400, 850, r=False, g=False, b=True, a=False)
C(lp, "", lz, "")
lb = E(unreal.MaterialExpressionObjectLocalBounds, -2600, 1000)
bmin = E(unreal.MaterialExpressionComponentMask, -2400, 1000, r=False, g=False, b=True, a=False)
C(lb, "Min", bmin, "")
bext = E(unreal.MaterialExpressionComponentMask, -2400, 1100, r=False, g=False, b=True, a=False)
C(lb, "Extents", bext, "")
lzr = op(unreal.MaterialExpressionSubtract, -2200, 900, lz, bmin)
lzn = op(unreal.MaterialExpressionDivide, -2050, 900, lzr, bext)
lzs = E(unreal.MaterialExpressionSaturate, -1900, 900)
C(lzn, "", lzs, "")
g = op(unreal.MaterialExpressionMax, -1750, 800, u1, lzs)
gpow = E(unreal.MaterialExpressionPower, -1600, 800)
C(g, "", gpow, "Base")
gp_exp = E(unreal.MaterialExpressionConstant, -1750, 950, r=1.6)
C(gp_exp, "", gpow, "Exp")

# 内部のカケラ模様（ボロノイ）と、時計の文字盤。r14-4 改: 大きさに関係なく見えるよう、物の中の位置（0〜1）に投影する
#   （ワールドの座標だと、道の小さな欠片ではセルも文字盤も大きすぎて単色に見えた）
lrel = op(unreal.MaterialExpressionSubtract, -2400, 1250, lp, lb, bo="Min")
lpn = op(unreal.MaterialExpressionDivide, -2250, 1250, lrel, lb, bo="Extents")
vk = E(unreal.MaterialExpressionConstant, -2250, 1350, r=4.0)
vpos = op(unreal.MaterialExpressionMultiply, -2150, 1300, lpn, vk)
noise = E(unreal.MaterialExpressionNoise, -2000, 1300, scale=1.0, levels=1, output_min=0.0, output_max=1.0,
          noise_function=unreal.NoiseFunction.NOISEFUNCTION_VORONOI_ALU, turbulence=False)
C(vpos, "", noise, "Position")
inv = E(unreal.MaterialExpressionOneMinus, -1900, 1300)
C(noise, "", inv, "")
shard = E(unreal.MaterialExpressionPower, -1800, 1300)
C(inv, "", shard, "Base")
shard_e = E(unreal.MaterialExpressionConstant, -1900, 1400, r=6.0)
C(shard_e, "", shard, "Exp")
# r17: 文字盤は物の中の位置（cm）で 60cm ごとにくり返す（物全体に 1 つだと、寄ったとき大きすぎて読めなかった）
dxz = E(unreal.MaterialExpressionComponentMask, -2250, 1550, r=True, g=False, b=True, a=False)
C(lp, "", dxz, "")
dk60 = E(unreal.MaterialExpressionConstant, -2250, 1650, r=1.0 / 60.0)
duv = op(unreal.MaterialExpressionMultiply, -2100, 1550, dxz, dk60)
dial_s = E(unreal.MaterialExpressionTextureSample, -1950, 1550, texture=dial)
C(duv, "", dial_s, "UVs")
dial_r = E(unreal.MaterialExpressionComponentMask, -1800, 1550, r=True, g=False, b=False, a=False)
C(dial_s, "RGB", dial_r, "")
dial_k = E(unreal.MaterialExpressionConstant, -1800, 1650, r=0.9)
# r17: 水晶のセットは 3 つ目の UV（柱ごとに 1 つの文字盤、build_crystal_set.py）。UV が無いメッシュは 60cm ごとのくり返し
uv2 = E(unreal.MaterialExpressionTextureCoordinate, -2250, 1720, coordinate_index=2)
dial2 = E(unreal.MaterialExpressionTextureSample, -2100, 1720, texture=dial)
C(uv2, "", dial2, "UVs")
dial2_r = E(unreal.MaterialExpressionComponentMask, -1950, 1720, r=True, g=False, b=False, a=False)
C(dial2, "RGB", dial2_r, "")
uv2s = E(unreal.MaterialExpressionComponentMask, -2100, 1800, r=True, g=True, b=False, a=False)
C(uv2, "", uv2s, "")
uv2d = E(unreal.MaterialExpressionDotProduct, -1950, 1800)
C(uv2s, "", uv2d, "A")
C(uv2s, "", uv2d, "B")
uv2k = E(unreal.MaterialExpressionConstant, -1950, 1880, r=1000.0)
uv2m = op(unreal.MaterialExpressionMultiply, -1850, 1800, uv2d, uv2k)
uv2a = E(unreal.MaterialExpressionSaturate, -1750, 1800)
C(uv2m, "", uv2a, "")
# r18: くり返しの文字盤（3 つ目の UV が無い町の結晶）は壁紙のように見えたので 35% に弱める
dial_rk = E(unreal.MaterialExpressionConstant, -1850, 1620, r=0.35)
dial_rw = op(unreal.MaterialExpressionMultiply, -1780, 1600, dial_r, dial_rk)
dial_f = E(unreal.MaterialExpressionLinearInterpolate, -1700, 1650)
C(dial_rw, "", dial_f, "A")
C(dial2_r, "", dial_f, "B")
C(uv2a, "", dial_f, "Alpha")
dial_w = op(unreal.MaterialExpressionMultiply, -1700, 1550, dial_f, dial_k)
pattern = op(unreal.MaterialExpressionAdd, -1600, 1400, shard, dial_w)

# 根元のひび（先へ行くほど消える）
cxy = E(unreal.MaterialExpressionComponentMask, -2100, 1800, r=True, g=True, b=False, a=False)
C(lpn, "", cxy, "")
cscale = E(unreal.MaterialExpressionConstant, -2100, 1900, r=1.5)
cuv = op(unreal.MaterialExpressionMultiply, -2000, 1800, cxy, cscale)
crk = E(unreal.MaterialExpressionTextureSample, -1950, 1800, texture=cracks)
C(cuv, "", crk, "UVs")
crk_r = E(unreal.MaterialExpressionComponentMask, -1900, 1800, r=True, g=False, b=False, a=False)
C(crk, "RGB", crk_r, "")
one_g = E(unreal.MaterialExpressionOneMinus, -1900, 1950)
C(g, "", one_g, "")
base_band = E(unreal.MaterialExpressionPower, -1750, 1950)
C(one_g, "", base_band, "Base")
bb_e = E(unreal.MaterialExpressionConstant, -1900, 2050, r=3.0)
C(bb_e, "", base_band, "Exp")
crack = op(unreal.MaterialExpressionMultiply, -1600, 1850, crk_r, base_band)

# フレネル
fres = E(unreal.MaterialExpressionFresnel, -1600, 650, exponent=4.0, base_reflect_fraction=0.04)

# 発光 = グラデーション * 強さ + ふち + 模様 * グラデーション
glow = E(unreal.MaterialExpressionLinearInterpolate, -1300, -200)
C(glow_base, "", glow, "A")
C(glow_tip, "", glow, "B")
C(gpow, "", glow, "Alpha")
glow2 = op(unreal.MaterialExpressionMultiply, -1150, -200, glow, glow_int)
rim = op(unreal.MaterialExpressionMultiply, -1300, 50, fres, rim_int)
rim2 = op(unreal.MaterialExpressionMultiply, -1150, 50, rim, rim_col)
# r17: 根元でも模様が見えるよう、勾配 0.35〜1 で掛ける
g_lo = E(unreal.MaterialExpressionConstant, -1500, 480, r=0.35)
g_hi = E(unreal.MaterialExpressionConstant, -1500, 540, r=1.0)
g_mix = E(unreal.MaterialExpressionLinearInterpolate, -1400, 480)
C(g_lo, "", g_mix, "A")
C(g_hi, "", g_mix, "B")
C(gpow, "", g_mix, "Alpha")
pat_g = op(unreal.MaterialExpressionMultiply, -1300, 400, pattern, g_mix)
pat2 = op(unreal.MaterialExpressionMultiply, -1150, 400, pat_g, pat_int)
pat3 = op(unreal.MaterialExpressionMultiply, -1000, 400, pat2, glow_tip)
em1 = op(unreal.MaterialExpressionAdd, -900, 0, glow2, rim2)
em2 = op(unreal.MaterialExpressionAdd, -750, 100, em1, pat3)
crack_dark = E(unreal.MaterialExpressionOneMinus, -900, 700)
C(crack, "", crack_dark, "")
emissive = op(unreal.MaterialExpressionMultiply, -600, 100, em2, crack_dark)
mel.connect_material_property(emissive, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

# 色（ひびで暗く）、ラフネス、不透明度（根元とひびは濁る、ふちは強く）
crack_k = E(unreal.MaterialExpressionConstant, -900, 800, r=0.65)
crack_w = op(unreal.MaterialExpressionMultiply, -750, 800, crack, crack_k)
crack_w1 = E(unreal.MaterialExpressionOneMinus, -600, 800)
C(crack_w, "", crack_w1, "")
basec0 = op(unreal.MaterialExpressionMultiply, -500, -400, tint, crack_w1)
# r17: 文字盤の輪と針は、中の影のように暗く、少し濁る
dial_dk = E(unreal.MaterialExpressionConstant, -650, -320, r=0.9)
dial_dm = op(unreal.MaterialExpressionMultiply, -550, -320, dial_f, dial_dk)
dial_d1 = E(unreal.MaterialExpressionOneMinus, -450, -320)
C(dial_dm, "", dial_d1, "")
basec = op(unreal.MaterialExpressionMultiply, -400, -400, basec0, dial_d1)
mel.connect_material_property(basec, "", unreal.MaterialProperty.MP_BASE_COLOR)
rough = E(unreal.MaterialExpressionConstant, -450, -250, r=0.06)
mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
spec = E(unreal.MaterialExpressionConstant, -450, -150, r=0.8)
mel.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
op_lerp = E(unreal.MaterialExpressionLinearInterpolate, -750, 1000)
c1 = E(unreal.MaterialExpressionConstant, -900, 1000, r=0.55)
c2 = E(unreal.MaterialExpressionConstant, -900, 1080, r=0.14)
C(c1, "", op_lerp, "A")
C(c2, "", op_lerp, "B")
C(gpow, "", op_lerp, "Alpha")
op_f = op(unreal.MaterialExpressionAdd, -600, 1000, op_lerp, fres)
op_c0 = op(unreal.MaterialExpressionAdd, -500, 1050, op_f, crack_w)
dial_ok = E(unreal.MaterialExpressionConstant, -600, 1150, r=0.7)
dial_op = op(unreal.MaterialExpressionMultiply, -500, 1150, dial_f, dial_ok)
op_c = op(unreal.MaterialExpressionAdd, -450, 1050, op_c0, dial_op)
op_s = E(unreal.MaterialExpressionSaturate, -300, 1050)
C(op_c, "", op_s, "")
mel.connect_material_property(op_s, "", unreal.MaterialProperty.MP_OPACITY)
mel.connect_material_property(ior, "", unreal.MaterialProperty.MP_REFRACTION)
mel.recompile_material(m)
eal.save_loaded_asset(m)

# 今の水晶の MI の親を付け替え、時代と役ごとの色
# r17 調整: 寄りで中の文字盤とふちの光が分かるよう、発光・ふち・模様を上げた（r15: 色を濃く、不透明度 根元 0.55・先 0.14）（Tint, GlowBase, GlowTip, 発光, ふち, 模様）
MIS = {"/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal": ((0.06, 0.3, 0.85), (0.005, 0.02, 0.1), (0.2, 0.75, 1.0), 0.9, 2.0, 1.6),
       "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep": ((0.04, 0.12, 0.65), (0.005, 0.015, 0.08), (0.2, 0.45, 1.0), 0.8, 1.8, 1.5),
       "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalClear": ((0.25, 0.55, 1.0), (0.01, 0.04, 0.12), (0.4, 0.85, 1.0), 0.8, 1.8, 1.5),
       "/Game/ShardsOfTime/Materials/Future/MI_FCrystal": ((0.08, 0.5, 1.0), (0.01, 0.05, 0.15), (0.3, 0.9, 1.0), 1.3, 2.0, 2.0)}
out = []
for p, (tc, gb, gt, gi, ri, pi) in MIS.items():
    mi = unreal.load_asset(p)
    mel.set_material_instance_parent(mi, m)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*tc, 1))
    mel.set_material_instance_vector_parameter_value(mi, "GlowBase", unreal.LinearColor(*gb, 1))
    mel.set_material_instance_vector_parameter_value(mi, "GlowTip", unreal.LinearColor(*gt, 1))
    mel.set_material_instance_scalar_parameter_value(mi, "GlowIntensity", gi)
    mel.set_material_instance_scalar_parameter_value(mi, "RimIntensity", ri)
    mel.set_material_instance_scalar_parameter_value(mi, "PatternIntensity", pi)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    out.append(p.split("/")[-1])
print("M_Crystal ok, reparented", out)
