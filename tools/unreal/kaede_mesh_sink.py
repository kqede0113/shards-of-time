# カエデが平らな地面でも少し浮いて見える直し（2026-12-03、楓さん「ういてる」2 回目）
#   モデルの足の裏はメッシュの原点（z 0）。メッシュ（CharacterMesh0、KaedeMesh はその子で相対 0）はカプセルの底より 1cm 上（相対 z -89、半分の高さ 90）で、
#   キャラクターの移動は床から 2cm ほど浮いて立つので、足の裏が地面から 3〜5cm 浮いていた（番人は同じ理由で -94 にしてある）。
#   CharacterMesh0 を 3.5cm 下げる（-89 → -92.5）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/kaede_mesh_sink.py
import unreal

bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
cdo = unreal.get_default_object(bp.generated_class())
mesh = cdo.get_editor_property("mesh")
loc = mesh.get_editor_property("relative_location")
mesh.set_editor_property("relative_location", unreal.Vector(loc.x, loc.y, -92.5))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede", False)
cdo = unreal.get_default_object(unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede").generated_class())
print("MESHZ", cdo.get_editor_property("mesh").get_editor_property("relative_location").z)
