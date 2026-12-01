# リンと鈴音（Tripo でリグを付けたもの）に、マネキンの待機アニメ（MM_Idle）をリターゲットして、
# レベルの NPC_Rin / NPC_Suzune にスケルタルメッシュとして付ける（元のスタティックメッシュは隠す）
# エディタのコンソールで: py "<repo>/tools/unreal/setup_npc_anim.py"
import os
import traceback
import unreal

LOG = os.path.join(unreal.Paths.project_saved_dir(), "setup_npc_anim_log.txt")
lines = []
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
DIR = "/Game/ShardsOfTime/Characters/NPC/Retarget"
IK_MANNY = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/IK_Manny"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
IDLE = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"
NPCS = {"NPC_Rin": "SK_Rin", "NPC_Suzune": "SK_Suzune"}


def log(s):
    lines.append(str(s))


def asset(path, name, cls, factory):
    p = "%s/%s" % (DIR, name)
    return unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, DIR, cls, factory)


def align_target_pose(rc):
    # Tripo のリグは T ポーズ、マネキンは A ポーズ。ターゲット側の骨をチェーンの向きにそろえて腕が開かないようにする
    try:
        rc.create_retarget_pose("Aligned", unreal.RetargetSourceOrTarget.TARGET)
    except Exception:
        pass
    rc.set_current_retarget_pose("Aligned", unreal.RetargetSourceOrTarget.TARGET)
    rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)


def retarget_idle(sk_name):
    manny = unreal.load_asset(MANNY)
    ik_manny = unreal.load_asset(IK_MANNY)
    mesh = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/" + sk_name)
    short = sk_name[3:]
    rig = asset(DIR, "IK_" + short, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    c.apply_auto_generated_retarget_definition()
    eal.save_loaded_asset(rig)
    rtg = asset(DIR, "RTG_Manny_to_" + short, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, ik_manny)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig)
    rc.remove_all_ops()
    rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, ik_manny)
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, rig)
    for i in range(rc.get_num_retarget_ops()):
        op = rc.get_op_name(i)
        try:
            rc.run_op_initial_setup(i)
            rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True, op)
        except Exception as e:
            log("op %s: %s" % (op, e))
    align_target_pose(rc)
    eal.save_loaded_asset(rtg)
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        [eal.find_asset_data(IDLE)], manny, mesh, rtg, search="", replace="", prefix="", suffix="_" + short,
        target_path=DIR, use_source_path=False, include_referenced_assets=False, overwrite_existing_files=True)
    anim = unreal.load_asset("%s/MM_Idle_%s" % (DIR, short))
    log("%s idle: %s (%s)" % (sk_name, anim, [r.package_name for r in res]))
    return mesh, anim


def attach_to_npc(actor, mesh, anim):
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = sub.k2_gather_subobject_data_for_instance(actor)
    comp = None
    for h in handles:
        o = lib.get_object(lib.get_data(h))
        if isinstance(o, unreal.SkeletalMeshComponent):
            comp = o
    if comp is None:
        params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.SkeletalMeshComponent, blueprint_context=None)
        h, fail = sub.add_new_subobject(params)
        sub.rename_subobject(h, "RigMesh")
        comp = lib.get_object(lib.get_data(h))
    comp.set_skeletal_mesh_asset(mesh)
    comp.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    data = unreal.SingleAnimationPlayData()
    data.set_editor_property("anim_to_play", anim)
    data.set_editor_property("saved_looping", True)
    data.set_editor_property("saved_playing", True)
    comp.set_editor_property("animation_data", data)
    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    # Tripo の人型は正面を +Y（マネキンと同じ）にして取り込んでいる。アクタの向き（+X）に合わせて -90 度回す（docs/人型の動き.md）
    comp.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0))
    root = actor.get_component_by_class(unreal.StaticMeshComponent)
    if root:
        root.set_editor_property("visible", False)  # 元のスタティックメッシュは隠す（当たり判定と動きはそのまま）
    log("%s <- %s / %s" % (actor.get_actor_label(), mesh.get_name(), anim.get_name() if anim else None))


try:
    actors = {a.get_actor_label(): a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()}
    for label, sk in NPCS.items():
        mesh, anim = retarget_idle(sk)
        if label in actors:
            attach_to_npc(actors[label], mesh, anim)
        else:
            log("missing actor " + label)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
except Exception:
    log(traceback.format_exc())

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("[setup_npc_anim] done")
