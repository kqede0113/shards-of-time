# 番人の体の寄り（正面・横）を撮る位置に FaceCam を置く（boss_pose.sh で1コマに止めたあと、プレイ中に流す）
#   Saved/body_cam.txt: front（正面）/ side（右横）
import math
import os
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
boss = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C"))[0]
mode = open(os.path.join(unreal.Paths.project_saved_dir(), "body_cam.txt")).read().strip()
b = boss.get_actor_location()
d = boss.get_actor_forward_vector() if mode == "front" else boss.get_actor_right_vector()
cam = b + d * 260 + unreal.Vector(0, 0, 10)
look = b + unreal.Vector(0, 0, 5) - cam
fc = unreal.GameplayStatics.get_all_actors_with_tag(w, "FaceCam")[0]
fc.set_actor_location_and_rotation(cam, unreal.Rotator(roll=0.0, pitch=math.degrees(math.atan2(look.z, math.hypot(look.x, look.y))), yaw=math.degrees(math.atan2(look.y, look.x))), False, True)
fc.camera_component.set_field_of_view(50.0)
unreal.GameplayStatics.get_player_controller(w, 0).set_view_target_with_blend(fc, 0.0)
