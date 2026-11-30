# BP_Kaede のジャンプ力を上げる（500 だと最高点 127 cm で、大木の枝の段差 85 cm に余裕がない）
import unreal
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
cdo = unreal.get_default_object(bp.generated_class())
mc = cdo.get_editor_property("character_movement")
mc.set_editor_property("jump_z_velocity", 620.0)
mc.set_editor_property("air_control", 0.5)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
unreal.log("[set_jump] jump=%s air=%s" % (mc.get_editor_property("jump_z_velocity"), mc.get_editor_property("air_control")))
