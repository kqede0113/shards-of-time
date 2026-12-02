# 水晶の中の文字盤の円盤のマテリアル M_CrystalDial（r17）。両面・マスク（T_Crystal_Dial の線だけ残す）・淡く光る
#   水晶のセット（build_crystal_set.py）のスロット CrystalDialDisc に付ける
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/setup_crystal_dial.py
import unreal
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
D = "/Game/ShardsOfTime/Materials/Crystal"
P = D + "/M_CrystalDial"
if eal.does_asset_exist(P):
    eal.delete_asset(P)
m = at.create_asset("M_CrystalDial", D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
m.set_editor_property("two_sided", True)
dial = unreal.load_asset("/Game/ShardsOfTime/Textures/Crystal/T_Crystal_Dial")
t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSample, -600, 0)
t.set_editor_property("texture", dial)
r = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -400, 0)
r.set_editor_property("r", True); r.set_editor_property("g", False); r.set_editor_property("b", False); r.set_editor_property("a", False)
mel.connect_material_expressions(t, "RGB", r, "")
col = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, 200)
col.set_editor_property("parameter_name", "DialColor")
col.set_editor_property("default_value", unreal.LinearColor(0.35, 0.8, 1.0, 1))
k = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 350)
k.set_editor_property("parameter_name", "DialGlow")
k.set_editor_property("default_value", 2.0)
e1 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 200)
mel.connect_material_expressions(col, "", e1, "A")
mel.connect_material_expressions(k, "", e1, "B")
base = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, -150)
base.set_editor_property("constant", unreal.LinearColor(0.02, 0.05, 0.12, 1))
mel.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(e1, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.connect_material_property(r, "", unreal.MaterialProperty.MP_OPACITY_MASK)
m.set_editor_property("opacity_mask_clip_value", 0.35)
mel.recompile_material(m)
eal.save_loaded_asset(m)
print("M_CrystalDial ok")
