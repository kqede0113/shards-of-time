# 雑魚敵「錆びた衛兵」の骨入り版（tools/blender/rig_enemy_guard.py の書き出し）を、マネキンの骨（SK_Mannequin）として取り込む
#   マテリアルは元のスタティックメッシュ（SM_Enemy_RustedGuard）と同じ物を使う
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/import_enemy_guard_rig.py
import os

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEST = "/Game/ShardsOfTime/Characters/Enemy"
skel = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
t = unreal.AssetImportTask()
t.filename = os.path.join(REPO, "Art", "Export", "Enemy", "SK_Enemy_RustedGuard.fbx")
t.destination_path = DEST
t.automated = True
t.replace_existing = True
t.save = True
o = unreal.FbxImportUI()
o.import_mesh = True
o.import_as_skeletal = True
o.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
o.skeleton = skel
o.import_animations = False
o.import_materials = False
o.import_textures = False
o.create_physics_asset = False
o.skeletal_mesh_import_data.set_editor_property("import_morph_targets", False)
t.options = o
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
sk = unreal.load_asset(DEST + "/SK_Enemy_RustedGuard")
src = unreal.load_asset("/Game/ShardsOfTime/Meshes/Tripo/SM_Enemy_RustedGuard")
# マテリアルは、エディタのプロパティの変更として入れる（set_editor_property では保存まで残らず、灰色の WorldGrid になった）
import json  # noqa: E402
from editor_toolset.toolsets.object import ObjectTools  # noqa: E402
m = json.loads(ObjectTools.get_properties(sk, ["Materials"]))
for x in m["Materials"]:
    x["materialInterface"] = src.get_material(0).get_path_name()
ObjectTools.set_properties(sk, json.dumps(m))
unreal.EditorAssetLibrary.save_asset(DEST + "/SK_Enemy_RustedGuard", False)
mats = sk.get_editor_property("materials")
print("GUARD", sk, "skeleton", sk.skeleton.get_path_name(), "bounds", sk.get_bounds().box_extent, "mats", len(mats))
