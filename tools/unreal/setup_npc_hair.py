# 現代の若い文・咲の髪を濃い茶に染めるマテリアル M_NPCHairTint（r18）。テクスチャの明暗 × 色。骨入りのメッシュ用
#   NPC の体（未来の白髪の人）から、頭の白〜灰色の面を「Hair」スロットに分けてある（tools/blender/npc_variant.py hair）
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/setup_npc_hair.py
import unreal
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
D = "/Game/ShardsOfTime/Materials/TripoPro"
P = D + "/M_NPCHairTint"
if eal.does_asset_exist(P):
    eal.delete_asset(P)
m = at.create_asset("M_NPCHairTint", D, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("used_with_skeletal_mesh", True)
m.set_editor_property("two_sided", True)
t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
t.set_editor_property("parameter_name", "BaseColor")
t.set_editor_property("texture", unreal.load_asset("/Engine/EngineResources/DefaultTexture"))
ds = mel.create_material_expression(m, unreal.MaterialExpressionDesaturation, -500, 0)
mel.connect_material_expressions(t, "RGB", ds, "")
tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 150)
tint.set_editor_property("parameter_name", "HairColor")
tint.set_editor_property("default_value", unreal.LinearColor(0.16, 0.1, 0.07, 1))
# r19: テクスチャの明暗は 3 割だけ（焼き込みの顔の模様が髪に出ないように）
dk = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 80)
dk.set_editor_property("r", 0.62)
dmix = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, -400, 0)
mel.connect_material_expressions(dk, "", dmix, "A")
mel.connect_material_expressions(ds, "", dmix, "B")
dal = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 120)
dal.set_editor_property("r", 0.3)
mel.connect_material_expressions(dal, "", dmix, "Alpha")
mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 50)
mel.connect_material_expressions(dmix, "", mul, "A")
mel.connect_material_expressions(tint, "", mul, "B")
k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200)
k.set_editor_property("r", 1.6)
mul2 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -150, 50)
mel.connect_material_expressions(mul, "", mul2, "A")
mel.connect_material_expressions(k, "", mul2, "B")
mel.connect_material_property(mul2, "", unreal.MaterialProperty.MP_BASE_COLOR)
r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -150, 250)
r.set_editor_property("r", 0.55)
mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.recompile_material(m)
eal.save_loaded_asset(m)
print("M_NPCHairTint ok")
