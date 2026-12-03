# r23: ポリゴン分解エフェクトの部品を取り込む・作る
#   SM_PolyShard（tools/blender/make_poly_shard.py の三角形の破片）と、その材質 M_PolyShard
#   M_PolyShard: 色 = パーティクルの色（RGB）、発光 = 色 × パーティクルの色の A × 6（A を「光る強さ」に使う。分解の途中だけ結晶のように光らせる）
#   光る物なので M_SurfaceMaster の子にはしない（CLAUDE.md の質感の決まりの対象外）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_poly_shard.py
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEST = "/Game/ShardsOfTime/FX"
at = unreal.AssetToolsHelpers.get_asset_tools()
t = unreal.AssetImportTask()
t.filename = os.path.join(REPO, "Art", "Export", "FX", "SM_PolyShard.fbx")
t.destination_path = DEST
t.automated = True
t.replace_existing = True
t.save = True
o = unreal.FbxImportUI()
o.import_mesh = True
o.import_materials = False
o.import_textures = False
o.static_mesh_import_data.combine_meshes = True
o.static_mesh_import_data.auto_generate_collision = False
t.options = o
at.import_asset_tasks([t])
mesh = unreal.load_asset(DEST + "/SM_PolyShard")

mel = unreal.MaterialEditingLibrary
P = DEST + "/M_PolyShard"
if unreal.EditorAssetLibrary.does_asset_exist(P):
    unreal.EditorAssetLibrary.delete_asset(P)
m = at.create_asset("M_PolyShard", DEST, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("two_sided", True)
pc = mel.create_material_expression(m, unreal.MaterialExpressionParticleColor, -600, 0)
mel.connect_material_property(pc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 150)
mel.connect_material_expressions(pc, "RGB", mul, "A")
mel.connect_material_expressions(pc, "A", mul, "B")
k = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -350, 300)
k.set_editor_property("r", 6.0)
mul2 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -150, 150)
mel.connect_material_expressions(mul, "", mul2, "A")
mel.connect_material_expressions(k, "", mul2, "B")
mel.connect_material_property(mul2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
rough = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -350, 400)
rough.set_editor_property("r", 0.22)
mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
met = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -350, 480)
met.set_editor_property("r", 0.35)
mel.connect_material_property(met, "", unreal.MaterialProperty.MP_METALLIC)
ok = mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
mel.recompile_material(m)
unreal.EditorAssetLibrary.save_loaded_asset(m)
mesh.set_material(0, m)
unreal.EditorAssetLibrary.save_loaded_asset(mesh)
print("POLYSHARD", mesh.get_bounding_box(), ok)
