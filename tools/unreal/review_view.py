# プレイ中に、時代・立ち位置・視線をまとめて変える（見直しの写真用）
#   Saved/review_view.txt に "era x y yaw pitch" を書いて流す（era が -1 なら時代はそのまま）
import os
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
era, x, y, yaw, pitch = open(os.path.join(unreal.Paths.project_saved_dir(), "review_view.txt")).read().split()
em = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C"))[0]
if int(era) >= 0:
    em.call_method("SetEra", (int(era),))
pc = unreal.GameplayStatics.get_player_character(w, 0)
pc.set_actor_location(unreal.Vector(float(x), float(y), 120), False, True)
unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=float(pitch), yaw=float(yaw)))
