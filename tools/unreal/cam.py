# プレイ中に、人物を隠して宙に浮かせ、Saved/cam.txt の "era x y z yaw pitch" の位置と向きにする（見直しの写真用）
import os, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
era, x, y, z, yaw, pitch = open(os.path.join(unreal.Paths.project_saved_dir(), "cam.txt")).read().split()
em = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C"))[0]
if int(era) >= 0: em.call_method("SetEra", (int(era),))
pc = unreal.GameplayStatics.get_player_character(w, 0)
pc.set_actor_hidden_in_game(True)
for _b in pc.get_components_by_class(unreal.SpringArmComponent):   # 地上目線の道具（eye_cam.py）で 0 にしたアームを戻す
    _b.set_editor_property("target_arm_length", 400.0)
    _b.set_editor_property("do_collision_test", True)
pc.get_editor_property("character_movement").set_editor_property("gravity_scale", 0.0)
pc.get_editor_property("character_movement").set_movement_mode(unreal.MovementMode.MOVE_FLYING)
pc.set_actor_location(unreal.Vector(float(x), float(y), float(z)), False, True)
unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=float(pitch), yaw=float(yaw)))
