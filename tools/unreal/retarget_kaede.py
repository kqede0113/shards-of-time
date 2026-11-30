# マネキンのアニメ（ABP_Unarmed と参照アニメ）を、IK リターゲットでカエデ用に複製・変換する
# エディタのコンソールで: py "<repo>/tools/unreal/retarget_kaede.py"
import os
import traceback
import unreal

LOG = os.path.join(unreal.Paths.project_saved_dir(), "retarget_kaede_log.txt")
lines = []
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
DIR = "/Game/ShardsOfTime/Characters/Kaede2/Retarget"


def log(s):
    lines.append(str(s))


def make_ik_rig(name, mesh):
    path = "%s/%s" % (DIR, name)
    if eal.does_asset_exist(path):
        rig = unreal.load_asset(path)
    else:
        rig = at.create_asset(name, DIR, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    ok = c.apply_auto_generated_retarget_definition()
    log("%s auto retarget definition: %s, chains=%s" % (name, ok, [ch.chain_name for ch in c.get_retarget_chains()]))
    eal.save_loaded_asset(rig)
    return rig


try:
    manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
    kaede = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede")
    ik_manny = make_ik_rig("IK_Manny", manny)
    ik_kaede = make_ik_rig("IK_Kaede", kaede)

    rtg_path = DIR + "/RTG_Manny_to_Kaede"
    if eal.does_asset_exist(rtg_path):
        rtg = unreal.load_asset(rtg_path)
    else:
        rtg = at.create_asset("RTG_Manny_to_Kaede", DIR, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, ik_manny)
    rc.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, ik_kaede)
    try:
        rc.set_preview_mesh(unreal.RetargetSourceOrTarget.SOURCE, manny)
        rc.set_preview_mesh(unreal.RetargetSourceOrTarget.TARGET, kaede)
    except Exception as e:
        log("preview mesh: %s" % e)
    # 5.6 以降は「op のスタック」方式。既定の op を足し、IK Rig を全 op に割り当て、op ごとにチェーンを対応付ける
    rc.remove_all_ops()
    rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.SOURCE, ik_manny)
    rc.assign_ik_rig_to_all_ops(unreal.RetargetSourceOrTarget.TARGET, ik_kaede)
    for i in range(rc.get_num_retarget_ops()):
        op = rc.get_op_name(i)
        try:
            rc.run_op_initial_setup(i)
        except Exception as e:
            log("setup %s: %s" % (op, e))
        try:
            rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True, op)
        except Exception as e:
            log("auto_map %s: %s" % (op, e))
        log("op %d: %s" % (i, op))
    # Tripo のリグは T ポーズ、マネキンは A ポーズ。ターゲット側の骨をチェーンの向きにそろえて腕が開かないようにする
    try:
        rc.create_retarget_pose("Aligned", unreal.RetargetSourceOrTarget.TARGET)
    except Exception:
        pass
    rc.set_current_retarget_pose("Aligned", unreal.RetargetSourceOrTarget.TARGET)
    rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
    try:
        for ch in ik_kaede and unreal.IKRigController.get_controller(ik_kaede).get_retarget_chains():
            log("map %s <- %s" % (ch.chain_name, rc.get_source_chain(ch.chain_name)))
    except Exception as e:
        log("chain log: %s" % e)
    try:
        log("target root: %s / source root: %s" % (unreal.IKRigController.get_controller(ik_kaede).get_retarget_root(),
                                                    unreal.IKRigController.get_controller(ik_manny).get_retarget_root()))
    except Exception as e:
        log("root log: %s" % e)
    eal.save_loaded_asset(rtg)

    abp = unreal.EditorAssetLibrary.find_asset_data("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed")
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        [abp], manny, kaede, rtg, search="", replace="", prefix="RTG_", suffix="",
        target_path=DIR + "/Anims", use_source_path=False, include_referenced_assets=True, overwrite_existing_files=True)
    for r in res:
        log("retargeted: %s" % r.package_name)
except Exception:
    log(traceback.format_exc())

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("[retarget_kaede] done")
