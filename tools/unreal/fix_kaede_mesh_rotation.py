# カエデ（BP_Kaede の KaedeMesh）の向きを、正面 +Y で取り込み直したメッシュに合わせる（docs/人型の動き.md）
#   KaedeMesh は CharacterMesh0（マネキンと同じく yaw 270）の子。メッシュの正面がマネキンと同じ +Y になったので、相対の回転は 0
import unreal
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    o = lib.get_associated_object(lib.get_data(h))
    if isinstance(o, unreal.SkeletalMeshComponent) and o.get_name().startswith("KaedeMesh"):
        o.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        print("KaedeMesh", o.get_editor_property("relative_rotation"), o.get_editor_property("relative_location"))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
