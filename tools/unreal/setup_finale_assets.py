# 刻のカケラ: 試作の後半（未来の塔広場 → 時報機の間で番人戦）のアセットを用意する
#   - 番人（SK_Guardian_Future）に、マネキンの ABP_Unarmed（歩き・待機）と倒れるアニメをリターゲット
#   - RIN-06（SK_Rin06）に待機アニメをリターゲット
#   - 予告の円のマテリアル M_Telegraph（赤く光る半透明）
#   - ブループリントの土台 BP_Boss_Guardian（Character）と BP_FinaleDirector（Actor）
# グラフ（動き）は MCP の write_graph_dsl で書く。ここでは作るだけ
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_finale_assets.py
# 結果は Saved/setup_finale_assets_log.txt
import os
import traceback
import unreal

LOG = os.path.join(unreal.Paths.project_saved_dir(), "setup_finale_assets_log.txt")
lines = []
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
IK_MANNY = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/IK_Manny"
ABP = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
IDLE = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle"
DEATH = "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01"
NPC = "/Game/ShardsOfTime/Characters/NPC"
BOSS_DIR = "/Game/ShardsOfTime/Characters/Boss"
BP_DIR = "/Game/ShardsOfTime/Blueprints"
MAT_DIR = "/Game/ShardsOfTime/Materials"


def log(s):
    lines.append(str(s))


def get_or_create(path, cls, factory):
    d, n = path.rsplit("/", 1)
    return unreal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(n, d, cls, factory)


def make_retargeter(short, mesh, folder):
    ik_manny = unreal.load_asset(IK_MANNY)
    rig = get_or_create("%s/IK_%s" % (folder, short), unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    c = unreal.IKRigController.get_controller(rig)
    c.set_skeletal_mesh(mesh)
    c.apply_auto_generated_retarget_definition()
    eal.save_loaded_asset(rig)
    rtg = get_or_create("%s/RTG_Manny_to_%s" % (folder, short), unreal.IKRetargeter, unreal.IKRetargetFactory())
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
    # Tripo のリグは T ポーズ、マネキンは A ポーズ。腕が開かないよう、ターゲット側をチェーンの向きにそろえる
    try:
        rc.create_retarget_pose("Aligned", unreal.RetargetSourceOrTarget.TARGET)
    except Exception:
        pass
    rc.set_current_retarget_pose("Aligned", unreal.RetargetSourceOrTarget.TARGET)
    rc.auto_align_all_bones(unreal.RetargetSourceOrTarget.TARGET)
    eal.save_loaded_asset(rtg)
    return rtg


def retarget(assets, mesh, rtg, folder, prefix="", suffix="", refs=False):
    manny = unreal.load_asset(MANNY)
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        [eal.find_asset_data(a) for a in assets], manny, mesh, rtg, search="", replace="", prefix=prefix, suffix=suffix,
        target_path=folder, use_source_path=False, include_referenced_assets=refs, overwrite_existing_files=True)
    out = [str(r.package_name) for r in res]
    log("retargeted -> %s" % out)
    return out


def make_telegraph_material():
    path = MAT_DIR + "/M_Telegraph"
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    m = at.create_asset("M_Telegraph", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    col = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -400, 0)
    col.set_editor_property("parameter_name", "Color")
    col.set_editor_property("default_value", unreal.LinearColor(4.0, 0.25, 0.12, 1.0))
    op = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 200)
    op.set_editor_property("parameter_name", "Opacity")
    op.set_editor_property("default_value", 0.45)
    mel.connect_material_property(col, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def make_bp(name, parent):
    path = "%s/%s" % (BP_DIR, name)
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", parent)
    return at.create_asset(name, BP_DIR, unreal.Blueprint, f)


def add_component(bp, cls, name):
    sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = sub.k2_gather_subobject_data_for_blueprint(bp)
    for h in handles:
        o = lib.get_associated_object(lib.get_data(h)) if hasattr(lib, "get_associated_object") else lib.get_object(lib.get_data(h))
        if o and o.get_name().startswith(name):
            return o
    params = unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=cls, blueprint_context=bp)
    h, fail = sub.add_new_subobject(params)
    sub.rename_subobject(h, name)
    d = lib.get_data(h)
    return lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)


try:
    # ---------------------------------------------------------------- 番人
    guardian = unreal.load_asset(NPC + "/SK_Guardian_Future")
    rtg = make_retargeter("Guardian", guardian, BOSS_DIR)
    retarget([ABP], guardian, rtg, BOSS_DIR + "/Anims", prefix="", suffix="_Guardian", refs=True)
    retarget([DEATH], guardian, rtg, BOSS_DIR + "/Anims", prefix="", suffix="_Guardian")

    # ---------------------------------------------------------------- RIN-06
    rin06 = unreal.load_asset(NPC + "/SK_Rin06")
    rtg2 = make_retargeter("Rin06", rin06, NPC + "/Retarget")
    retarget([IDLE], rin06, rtg2, NPC + "/Retarget", suffix="_Rin06")

    tel = make_telegraph_material()

    # ---------------------------------------------------------------- BP_Boss_Guardian
    boss = make_bp("BP_Boss_Guardian", unreal.Character)
    tcomp = add_component(boss, unreal.StaticMeshComponent, "Telegraph")
    unreal.BlueprintEditorLibrary.compile_blueprint(boss)
    cdo = unreal.get_default_object(boss.generated_class())
    mesh = cdo.get_editor_property("mesh")
    mesh.set_editor_property("skeletal_mesh_asset", guardian)
    abp_cls = unreal.load_class(None, BOSS_DIR + "/Anims/ABP_Unarmed_Guardian.ABP_Unarmed_Guardian_C")
    log("abp class %s" % abp_cls)
    mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    mesh.set_editor_property("anim_class", abp_cls)
    # 足の裏をカプセルの底より 2cm 下げる（キャラクターの移動は床から 2cm ほど浮いて立つので、そのぶん影が足から離れて見えていた。2026-12-01）
    mesh.set_editor_property("relative_location", unreal.Vector(0, 0, -94))
    mesh.set_editor_property("relative_rotation", unreal.Rotator(0, 0, -90))
    cap = cdo.get_editor_property("capsule_component")
    cap.set_editor_property("capsule_half_height", 92.0)
    cap.set_editor_property("capsule_radius", 38.0)
    cdo.set_editor_property("auto_possess_ai", unreal.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)
    cdo.set_editor_property("use_controller_rotation_yaw", False)
    cdo.set_editor_property("tags", [unreal.Name("Enemy"), unreal.Name("Boss")])  # Era_Future は付けない（時代切り替えで当たり判定を切られて落ちないように）
    cm = cdo.get_editor_property("character_movement")
    cm.set_editor_property("max_walk_speed", 380.0)
    log("boss telegraph comp %s" % tcomp)
    if tcomp:
        tcomp.set_editor_property("static_mesh", unreal.load_asset("/Engine/BasicShapes/Cylinder"))
        tcomp.set_material(0, tel)
        tcomp.set_editor_property("relative_location", unreal.Vector(0, 0, -90))
        tcomp.set_editor_property("relative_scale3d", unreal.Vector(4, 4, 0.02))
        tcomp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        tcomp.set_editor_property("cast_shadow", False)
        tcomp.set_editor_property("visible", False)
        tcomp.set_editor_property("absolute_rotation", True)
    eal.save_loaded_asset(boss)

    # ---------------------------------------------------------------- BP_FinaleDirector
    fin = make_bp("BP_FinaleDirector", unreal.Actor)
    eal.save_loaded_asset(fin)

    # カエデのメッシュの置き方（参考）
    kcdo = unreal.get_default_object(unreal.load_class(None, BP_DIR + "/BP_Kaede.BP_Kaede_C"))
    km = kcdo.get_editor_property("mesh")
    log("kaede mesh rel %s %s cap %s" % (km.get_editor_property("relative_location"), km.get_editor_property("relative_rotation"),
                                         kcdo.get_editor_property("capsule_component").get_editor_property("capsule_half_height")))
except Exception:
    log(traceback.format_exc())

with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("[setup_finale_assets] " + " | ".join(lines))
