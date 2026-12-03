# 雑魚敵「錆びた衛兵」（BP_Enemy_Guard）に、骨入りの体 Rig（SK_Enemy_RustedGuard + ABP_EnemyGuard）を足す（2026-12-03）
#   マネキンの正面は +Y、敵の正面は +X（EnemyTick が MakeRotFromX で向ける）なので、相対 yaw -90
#   元の体 Body（スタティックメッシュ）は、プレイ中は BP_Enemy.SetupAnim が隠す（撃破の分解の形として残す）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_enemy_guard_rig_comp.py
import unreal

bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Enemy_Guard")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def obj(h):
    return lib.get_object(lib.get_data(h))


handles = sub.k2_gather_subobject_data_for_blueprint(bp)
have = {obj(h).get_name().replace("_GEN_VARIABLE", ""): h for h in handles if obj(h)}
if "Rig" not in have:
    h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have["DefaultSceneRoot"], new_class=unreal.SkeletalMeshComponent, blueprint_context=bp))
    sub.rename_subobject(h, "Rig")
    have["Rig"] = h
c = obj(have["Rig"])
c.set_skeletal_mesh_asset(unreal.load_asset("/Game/ShardsOfTime/Characters/Enemy/SK_Enemy_RustedGuard"))
c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
c.set_editor_property("anim_class", unreal.load_asset("/Game/ShardsOfTime/Characters/Enemy/ABP_EnemyGuard").generated_class())
c.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("RIGCOMP", c.get_skeletal_mesh_asset().get_name(), c.get_editor_property("anim_class"))
