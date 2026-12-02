# 町の芯の平らな地面 SM_Common_Ground（320m×160m、時代のタグなし、茶色の MI_S_Ground 一色）を、時代ごとの 4 枚に分け、
# まわりの地形と同じ MI_World_<時代>_Ground を当てる（2026-12-02。塔の広場のまわりが茶色の板に見えていたため）
# 元の 1 枚は消さずに隠して当たり判定も切り、時代ごとの板が当たり判定を持つ（BP_EraManager.ApplyEra が Era_<時代> で切り替える）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/era_common_ground.py （PIE は止めておく）
import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
src = None
for a in sub.get_all_level_actors():
    if a.get_actor_label().startswith("CommonGround_"):
        sub.destroy_actor(a)
for a in sub.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.get_actor_label() == "SM_Common_Ground":
        src = a
assert src, "SM_Common_Ground が見つからない"
mesh = src.static_mesh_component.static_mesh
for era in ("Past", "Present", "Future", "Ruins"):
    a = sub.spawn_actor_from_object(mesh, src.get_actor_location(), src.get_actor_rotation())
    a.set_actor_scale3d(src.get_actor_scale3d())
    a.static_mesh_component.set_material(0, unreal.load_asset("/Game/ShardsOfTime/Materials/World/MI_World_%s_Ground" % era))
    a.tags = [unreal.Name("Era_" + era)]
    a.set_actor_label("CommonGround_" + era)
    a.set_folder_path(src.get_folder_path())
src.set_actor_hidden_in_game(True)
src.set_is_temporarily_hidden_in_editor(True)
src.set_actor_enable_collision(False)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("era common ground done")
