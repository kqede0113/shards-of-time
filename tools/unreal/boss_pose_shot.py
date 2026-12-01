# 番人の技アニメの1コマを、時報機の間の決まった場所で見せる（見直し用。プレイ中に流す。番人は考えるのを止めるので、撮ったらプレイを止めてやり直す）
#   Saved/boss_pose.txt: "<アニメ名> <アニメの秒> <予告 0なし/1斬る/2突進/3時の環>"
#   予告の形と位置は BP_Boss_Guardian の SetTelegraph と同じ（前へ 170 の円 4.4m / 前へ 560 の帯 11m×1.6m / 足元の円 13m）
#   カメラは FaceCam を借りて、見本の斜め前から見る
import math
import os
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
name, t, mode = open(os.path.join(unreal.Paths.project_saved_dir(), "boss_pose.txt")).read().split()
t, mode = float(t), int(mode)
BASE = unreal.Vector(700.0, -700.0, -20000.0)   # 時報機の間の床、真ん中の台から離れたところ
YAW = 135.0                                      # 部屋の真ん中から外へ向く
rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=YAW)
fwd = unreal.MathLibrary.get_forward_vector(rot)
# 番人そのものを見本にする（考えるのを止め、決まった場所へ移し、アニメを1コマに固定する）
boss = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C"))[0]
boss.set_actor_tick_enabled(False)
boss.set_actor_location_and_rotation(BASE + unreal.Vector(0, 0, 94.15), rot, False, True)
c = boss.get_editor_property("mesh")
seq = unreal.load_asset("/Game/ShardsOfTime/Characters/Boss/Anims/" + name)
c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
c.play_animation(seq, False)
c.set_position(t, False)
c.set_play_rate(0.0)
tel = [x for x in boss.get_components_by_class(unreal.StaticMeshComponent) if x.get_name().startswith("Telegraph")][0]
tel.set_visibility(mode > 0, True)
tel.set_hidden_in_game(mode == 0, True)
if mode:
    off, sx, sy = {1: (170.0, 4.4, 4.4), 2: (560.0, 11.0, 1.6), 3: (0.0, 13.0, 13.0)}[mode]
    tel.set_world_rotation(rot, False, True)
    tel.set_relative_location(unreal.Vector(off, 0.0, -88.0), False, True)
    tel.set_relative_scale3d(unreal.Vector(sx, sy, 0.02))
# カメラ: 見本の右斜め前、少し高いところから
right = unreal.MathLibrary.get_right_vector(rot)
dist = (650.0 if not os.path.exists(os.path.join(unreal.Paths.project_saved_dir(), "boss_pose_close.txt")) else 330.0) if mode == 3 else (520.0 if mode == 2 else 300.0)
cam = BASE + fwd * (dist * 0.55) + right * (dist * 0.85) + unreal.Vector(0, 0, 260.0 if mode == 3 else 170.0)
look = BASE + fwd * (180.0 if mode == 2 else 60.0) + unreal.Vector(0, 0, 90)
# 写すのは決め顔用の FaceCam（タグ FaceCam。番人戦のあとの演出で使うカメラ）を借りる
fc = unreal.GameplayStatics.get_all_actors_with_tag(w, "FaceCam")[0]
d = look - cam
yaw = math.degrees(math.atan2(d.y, d.x))
pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
fc.set_actor_location_and_rotation(cam, unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False, True)
fc.camera_component.set_field_of_view(60.0)
unreal.GameplayStatics.get_player_controller(w, 0).set_view_target_with_blend(fc, 0.0)
print("pose", name, t, "mode", mode)
