# r22: 一人称の地上目線の写真用。Saved/eye_cam.txt の "era x y yaw pitch [目の高さ cm]" の所の地面を下向きのレイで測り、
#   地面から目の高さ（既定 165cm）にカメラを置いて、プレイヤーの視点をそのカメラにする（人物は隠す）。進行役と HUD は止める
# 使い方（プレイ中）: sh tools/unreal/eye_shot.sh <era> <x> <y> <yaw> <pitch> <名前>
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
v = open(os.path.join(unreal.Paths.project_saved_dir(), "eye_cam.txt")).read().split()
era, x, y, yaw, pitch = int(v[0]), float(v[1]), float(v[2]), float(v[3]), float(v[4])
eye = float(v[5]) if len(v) > 5 else 165.0
for d in unreal.GameplayStatics.get_all_actors_with_tag(w, "Director"):
    d.set_actor_tick_enabled(False)
    hud = d.get_editor_property("HUD")
    if hud:
        hud.remove_from_parent()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    if a.get_class().get_name().startswith("BP_EraManager"):
        a.call_method("SetEra", (era,))
pawn = unreal.GameplayStatics.get_player_character(w, 0)
pawn.set_actor_hidden_in_game(True)
mc = pawn.get_movement_component()
mc.set_editor_property("gravity_scale", 0.0)
mc.set_movement_mode(unreal.MovementMode.MOVE_FLYING)
# 木（PCG）・作物・森の層・NPC には立たない（地面・道・建物の床だけ）
skip = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
        if a.get_actor_label().startswith(("PCG", "Crops_", "ForestLayer_", "NPC_"))] + [pawn]
hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, 50000), unreal.Vector(x, y, -50000),
                                             unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, skip,
                                             unreal.DrawDebugTrace.NONE, True)
gz = hit.to_tuple()[4].z if hit else 0.0
# プレイヤーのカメラのアームを 0 にして、カメラを人物の目の位置に（三人称の写真の道具 cam.py は 400 に戻す）
boom = next(c for c in pawn.get_components_by_class(unreal.SpringArmComponent))
boom.set_editor_property("target_arm_length", 0.0)
boom.set_editor_property("do_collision_test", False)
boom_z = boom.get_editor_property("relative_location").z
pawn.set_actor_location(unreal.Vector(x, y, gz + eye - boom_z), False, True)
unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))
open(os.path.join(unreal.Paths.project_saved_dir(), "eye_cam_out.txt"), "w").write("ground %.0f cam %.0f %s\n" % (gz, gz + eye, hit.to_tuple()[9].get_actor_label() if hit and hit.to_tuple()[9] else None))
