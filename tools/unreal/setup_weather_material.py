# 雨粒・止まった粒子のマテリアル M_WeatherDrop（2026-12-03、心情と天気 docs/イベントムービー.md）
#   - 半透明・Unlit。粒の形は UV の中心からの距離（縦長のスプライトなら細い筋、正方形なら丸い粒）
#   - 色と濃さはパーティクルの色（NS_Weather の User.DropColor）。地面や壁の近くでは消す（DepthFade）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_weather_material.py
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
P = "/Game/ShardsOfTime/FX/M_WeatherDrop"
m = unreal.load_asset(P) if eal.does_asset_exist(P) else at.create_asset("M_WeatherDrop", "/Game/ShardsOfTime/FX", unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("used_with_niagara_sprites", True)


def E(cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def sc(x, y, v):
    e = E(unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def op(cls, x, y, a, b, ao="", bo=""):
    e = E(cls, x, y)
    mel.connect_material_expressions(a, ao, e, "A")
    mel.connect_material_expressions(b, bo, e, "B")
    return e


uv = E(unreal.MaterialExpressionTextureCoordinate, -1200, 0)
c = E(unreal.MaterialExpressionConstant2Vector, -1200, 120)
c.set_editor_property("r", 0.5)
c.set_editor_property("g", 0.5)
dvec = op(unreal.MaterialExpressionMultiply, -850, 60, op(unreal.MaterialExpressionSubtract, -1000, 60, uv, c), sc(-1000, 160, 2.0))
ln = E(unreal.MaterialExpressionLength, -700, 60)
mel.connect_material_expressions(dvec, "", ln, "")
shape0 = E(unreal.MaterialExpressionOneMinus, -550, 60)
mel.connect_material_expressions(ln, "", shape0, "")
sat = E(unreal.MaterialExpressionSaturate, -420, 60)
mel.connect_material_expressions(shape0, "", sat, "")
shape = E(unreal.MaterialExpressionPower, -280, 60)   # Power のピンは Base / Exponent
mel.connect_material_expressions(sat, "", shape, "Base")
mel.connect_material_expressions(sc(-420, 160, 1.6), "", shape, "Exponent")
pc = E(unreal.MaterialExpressionParticleColor, -700, -250)
df = E(unreal.MaterialExpressionDepthFade, -420, 300)
df.set_editor_property("fade_distance_default", 20.0)
opacity = op(unreal.MaterialExpressionMultiply, -100, 160, op(unreal.MaterialExpressionMultiply, -250, 160, shape, pc, "", "A"), df)
mel.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
mel.connect_material_property(op(unreal.MaterialExpressionMultiply, -100, -200, pc, sc(-250, -120, 1.0), "RGB"), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m)
eal.save_loaded_asset(m)
print("M_WeatherDrop ok")
