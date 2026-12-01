# Tripo 由来のモデルの親マテリアル M_TripoMaster を組み直す（同じ場所・同じパラメータ名なので、MI_* はそのままつながる）
#
# 2026-12-01 に分かったこと: 元の M_TripoMaster はコンパイルに失敗していて、Tripo 由来のモデル（人物・小物）が
# すべて既定のマテリアル（灰色の市松）で描かれていた。原因は、ノーマルと ORM の入口の既定テクスチャがカラー用の
# DefaultTexture のままで、サンプラーの種類（Normal / Masks）と合っていなかったこと
#
# 組み方:
#   BaseColor … Color サンプラー（sRGB のカラーテクスチャ）
#   Normal    … Normal サンプラー。Tripo は OpenGL 形式（NormalGL）なので、緑を反転して UE（DirectX 形式）に合わせる
#   ORM       … Masks サンプラー。R = AO、G = ラフネス、B = メタリック
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/fix_tripo_master.py
import unreal

mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster")
mel.delete_all_material_expressions(m)


def tex(name, x, y, sampler, default):
    e = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("sampler_type", sampler)
    e.set_editor_property("texture", unreal.load_asset(default))
    return e


bc = tex("BaseColor", -900, -300, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "/Engine/EngineResources/DefaultTexture")
nm = tex("Normal", -900, 0, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, "/Engine/EngineMaterials/DefaultNormal")
orm = tex("ORM", -900, 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, "/Game/ShardsOfTime/Textures/TripoPro/SK_Rin_ORM")
flip = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 0)
c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -700, 120)
c.set_editor_property("constant", unreal.LinearColor(1.0, -1.0, 1.0, 1.0))
mel.connect_material_expressions(nm, "RGB", flip, "A")
mel.connect_material_expressions(c, "", flip, "B")
mel.connect_material_property(bc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
mel.connect_material_property(flip, "", unreal.MaterialProperty.MP_NORMAL)
mel.connect_material_property(orm, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
mel.connect_material_property(orm, "G", unreal.MaterialProperty.MP_ROUGHNESS)
mel.connect_material_property(orm, "B", unreal.MaterialProperty.MP_METALLIC)
m.set_editor_property("used_with_skeletal_mesh", True)
mel.recompile_material(m)
unreal.EditorAssetLibrary.save_loaded_asset(m)
print("rebuilt M_TripoMaster")
