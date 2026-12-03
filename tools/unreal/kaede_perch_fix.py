# カエデが段の角に浮いて立つ直し（2026-12-03、楓さん「ういてる」）
#   カプセルの半径 35cm に対して、角に乗れる幅（PerchRadiusThreshold）が 15 だと、体の中心が段の角から 20cm 外にあっても、
#   カプセルの丸い縁で段に乗ったまま立てた（足の下は低い床、体は段の高さ = 浮いて見える）。
#   当たり判定の大きさは変えず、PerchRadiusThreshold を 28 に（中心が角から 7cm より外なら段から降りる）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/kaede_perch_fix.py
import unreal

bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
cdo = unreal.get_default_object(bp.generated_class())
mv = cdo.get_editor_property("character_movement")
mv.set_editor_property("perch_radius_threshold", 28.0)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede", False)
cdo = unreal.get_default_object(unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede").generated_class())
print("PERCH", cdo.get_editor_property("character_movement").get_editor_property("perch_radius_threshold"))
