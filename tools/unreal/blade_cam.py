# 番人の刃がよく見える寄りのアングルにする（boss_pose_shot.py で1コマに止めたあと、プレイ中に流す）
#   二本の刃の中ほどの真ん中を、刃の並びに対して横から見る。FaceCam を借りる。距離は Saved/blade_cam.txt（無ければ刃の広がりから決める）
import math
import os
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
boss = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C"))[0]
bl = {c.get_name(): c for c in boss.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("Blade")}
mids = []
for n, L in (("BladeR", 105.0), ("BladeL", 74.0)):
    t = bl[n].get_world_transform()
    mids.append(t.transform_location(unreal.Vector(0, 0, L * 0.45)))
c = (mids[0] + mids[1]) * 0.5
spread = (mids[0] - mids[1]).length()
try:
    dist = float(open(os.path.join(unreal.Paths.project_saved_dir(), "blade_cam.txt")).read())
except Exception:
    dist = max(170.0, spread * 1.6 + 120.0)
fwd = boss.get_actor_forward_vector()
right = boss.get_actor_right_vector()
d = (fwd * 0.55 + right * 0.83).normal()     # 番人の右斜め前から
cam = c + d * dist + unreal.Vector(0, 0, 25)
look = c - cam
fc = unreal.GameplayStatics.get_all_actors_with_tag(w, "FaceCam")[0]
fc.set_actor_location_and_rotation(cam, unreal.Rotator(roll=0.0, pitch=math.degrees(math.atan2(look.z, math.hypot(look.x, look.y))), yaw=math.degrees(math.atan2(look.y, look.x))), False, True)
fc.camera_component.set_field_of_view(45.0)
unreal.GameplayStatics.get_player_controller(w, 0).set_view_target_with_blend(fc, 0.0)
print("blade cam dist %.0f spread %.0f" % (dist, spread))
