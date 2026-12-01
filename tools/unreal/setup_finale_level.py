# 刻のカケラ: 試作の後半に使うアクタを L_TowerStreet に置く（何度流しても同じ結果。"Slice/Finale" フォルダを置き直す）
#   - BP_FinaleDirector（後半の進行）
#   - BP_Boss_Guardian（番人「歯車の執行者」）… 時報機の間、時報機の前
#   - RIN-06 … 未来の塔広場、扉の手前（待機アニメ）。タグ NPC_Rin06 / Era_Future
#   - 時報機の間の明かり（天井の白、壁ぎわの青、時報機を照らすスポット）
# 時報機の間は build_future_kit.py の build_tower_hall で、街の 200m 下（Z = -20000）に置いてある
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_finale_level.py
import math
import os
import unreal

FOLDER = "Slice/Finale"
HALL_Z = -20000.0
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []

level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).get_current_level()
if "L_TowerStreet" not in level.get_path_name():
    raise RuntimeError("L_TowerStreet を開いてから流してください")

removed = 0
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith(FOLDER):
        sub.destroy_actor(a)
        removed += 1
out.append("removed %d" % removed)


def spawn_class(path, loc, yaw, label):
    cls = unreal.load_class(None, path)
    a = sub.spawn_actor_from_class(cls, loc, unreal.Rotator(0.0, 0.0, yaw))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
    a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    return a


# 進行
spawn_class("/Game/ShardsOfTime/Blueprints/BP_FinaleDirector.BP_FinaleDirector_C", unreal.Vector(0, 0, 200), 0, "FinaleDirector")

# 番人（時報機の手前。入口のほう = -X を向く）
boss = spawn_class("/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C", unreal.Vector(-560, 0, HALL_Z + 95), 180, "Boss_Guardian_Future")

# RIN-06（塔の扉の手前、目覚める場所のほうを向く）
mesh = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/SK_Rin06")
idle = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/Retarget/MM_Idle_Rin06")
rx, ry = -1700.0, 420.0
face = math.degrees(math.atan2(0.0 - ry, -2600.0 - rx))          # 目覚める場所 (-2600, 0) の方向
rin = sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(rx, ry, 0), unreal.Rotator(0, 0, 0))
rin.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=face - 90.0), False)   # Tripo の骨格は +Y が正面
comp = rin.skeletal_mesh_component
comp.set_skeletal_mesh_asset(mesh)
comp.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
data = unreal.SingleAnimationPlayData()
data.set_editor_property("anim_to_play", idle)
data.set_editor_property("saved_looping", True)
data.set_editor_property("saved_playing", True)
comp.set_editor_property("animation_data", data)
comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
rin.tags = [unreal.Name("NPC_Rin06"), unreal.Name("Era_Future"), unreal.Name("NoCollision")]
rin.set_actor_label("NPC_Rin06")
rin.set_folder_path(FOLDER)


# 番人に勝ったあと、番人の顔を写すカメラ（BP_FinaleDirector が番人の頭の前へ動かして使う）
cam = sub.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(-400, 0, HALL_Z + 160), unreal.Rotator(0, 0, 0))
cam.camera_component.set_editor_property("field_of_view", 40.0)
cam.tags = [unreal.Name("FaceCam")]
cam.set_actor_label("FaceCam")
cam.set_folder_path(FOLDER)


# 時報機の間の明かり
def light(cls, loc, rot, intensity, color, radius, label, inner=None, outer=None):
    a = sub.spawn_actor_from_class(cls, loc, rot)
    c = a.get_component_by_class(unreal.LocalLightComponent)
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_intensity(intensity)
    c.set_light_color(color, True)
    c.set_attenuation_radius(radius)
    if inner is not None:
        c.set_editor_property("inner_cone_angle", inner)
        c.set_editor_property("outer_cone_angle", outer)
    a.set_actor_label(label)
    a.set_folder_path(FOLDER)
    return a


light(unreal.PointLight, unreal.Vector(0, 0, HALL_Z + 1250), unreal.Rotator(0, 0, 0), 900.0,
      unreal.LinearColor(0.85, 0.92, 1.0, 1.0), 3200.0, "HallLight_Top")
for k in range(6):
    ang = math.radians(60 * k + 30)
    light(unreal.PointLight, unreal.Vector(1150 * math.cos(ang), 1150 * math.sin(ang), HALL_Z + 420), unreal.Rotator(0, 0, 0), 260.0,
          unreal.LinearColor(0.25, 0.7, 1.0, 1.0), 1500.0, "HallLight_Ring_%d" % k)
light(unreal.SpotLight, unreal.Vector(-1100, 0, HALL_Z + 1250), unreal.Rotator(roll=0.0, pitch=-38.0, yaw=0.0), 1600.0,
      unreal.LinearColor(0.9, 0.95, 1.0, 1.0), 3000.0, "HallLight_TimeSignal", inner=14.0, outer=30.0)
light(unreal.PointLight, unreal.Vector(-1950, 0, HALL_Z + 330), unreal.Rotator(0, 0, 0), 120.0,
      unreal.LinearColor(0.35, 0.75, 1.0, 1.0), 900.0, "HallLight_Corridor")

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
out.append("placed finale actors")
with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_finale_level_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
