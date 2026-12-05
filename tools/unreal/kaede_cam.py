# カエデの見た目の寄り（トゥーン陰影・輪郭線・表情の前後比較）を撮る位置に FaceCam を置く（プレイ中に流す。2026-12-05）
#   Saved/kaede_cam.txt: "<寄り> <時代>"  寄り = full（全身・正面）/ face（顔）/ bust（胸から上、少し斜め）/ side（全身・斜め横）/ back（全身・斜め後ろ、逆光）
#   時代 = 0 過去 / 1 現代 / 2 未来 / 3 廃墟。カエデは広場の同じ位置（-2400, 0）に立たせ、進行役は止める
#   撮るのは tools/unreal/kaede_shot.sh
import math
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
exec(open(os.path.join(os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})
mode, era = (open(os.path.join(unreal.Paths.project_saved_dir(), "kaede_cam.txt")).read().split() + ["0"])[:2]
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector") or "Director" in [str(t) for t in d.tags]:
        d.set_actor_tick_enabled(False)
    if n.startswith("BP_EraManager"):
        d.call_method("SetEra", (int(era),))
unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
pc = unreal.GameplayStatics.get_player_character(w, 0)
pc.set_actor_location(unreal.Vector(-2400, 0, 100), False, True)
pc.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=200.0), False)
k = pc.get_actor_location()
f = pc.get_actor_forward_vector()
r = pc.get_actor_right_vector()
if mode == "face":
    cam, aim, fov = k + f * 95 + unreal.Vector(0, 0, 46), k + unreal.Vector(0, 0, 43), 30.0
elif mode == "bust":
    cam, aim, fov = k + f * 170 + r * 40 + unreal.Vector(0, 0, 40), k + unreal.Vector(0, 0, 32), 32.0
elif mode == "side":
    cam, aim, fov = k + f * 230 + r * 170 + unreal.Vector(0, 0, 30), k + unreal.Vector(0, 0, 5), 40.0
elif mode == "back":
    cam, aim, fov = k - f * 200 + r * 160 + unreal.Vector(0, 0, 40), k + unreal.Vector(0, 0, 10), 40.0
else:
    cam, aim, fov = k + f * 300 + unreal.Vector(0, 0, 20), k + unreal.Vector(0, 0, 0), 40.0
look = aim - cam
fc = unreal.GameplayStatics.get_all_actors_with_tag(w, "FaceCam")[0]
fc.set_actor_location_and_rotation(cam, unreal.Rotator(roll=0.0, pitch=math.degrees(math.atan2(look.z, math.hypot(look.x, look.y))), yaw=math.degrees(math.atan2(look.y, look.x))), False, True)
fc.camera_component.set_field_of_view(fov)
unreal.GameplayStatics.get_player_controller(w, 0).set_view_target_with_blend(fc, 0.0)
