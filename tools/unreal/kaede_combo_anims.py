# r23: カエデの 3 段コンボのアニメ。UE 同梱のマネキンの攻撃（MM_Attack_01〜03、無料）を RTG_Manny_to_Kaede でカエデにリターゲットし、
#   モンタージュ AM_Kaede_Combo1〜3（スロット DefaultSlot）を作る。アニメ BP は kaede_upper_body_layer.py で上半身だけに効く形にしてある
#   各段の「次の入力を受ける窓」と「当たる瞬間」は、手首（hand_r / hand_l）の速さがいちばん大きいコマから決めて Saved/kaede_combo_timing.txt に書く
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/kaede_combo_anims.py
import unreal

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims"
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
kaede = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede")
rtg = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/Retarget/RTG_Manny_to_Kaede")
SRC = ["/Game/Characters/Mannequins/Anims/Unarmed/Attack/MM_Attack_0%d" % i for i in (1, 2, 3)]
unreal.IKRetargetBatchOperation.duplicate_and_retarget(
    [eal.find_asset_data(s) for s in SRC], manny, kaede, rtg, search="", replace="", prefix="RTG_", suffix="",
    target_path=DIR, use_source_path=False, include_referenced_assets=False, overwrite_existing_files=True)
APE = unreal.AnimPoseExtensions
out = []
for i in (1, 2, 3):
    seq = unreal.load_asset("%s/RTG_MM_Attack_0%d" % (DIR, i))
    eal.save_loaded_asset(seq)
    name = "AM_Kaede_Combo%d" % i
    p = "%s/%s" % (DIR, name)
    if eal.does_asset_exist(p):
        eal.delete_asset(p)
    f = unreal.AnimMontageFactory()
    f.set_editor_property("source_animation", seq)
    m = at.create_asset(name, DIR, unreal.AnimMontage, f)
    eal.save_loaded_asset(m)
    # 手の速さがいちばん大きいコマ = 当たる瞬間
    L = seq.get_play_length()
    best = (0.0, 0.0)
    prev = None
    t = 0.0
    while t <= L:
        pose = APE.get_anim_pose_at_time(seq, t, unreal.AnimPoseEvaluationOptions())
        h = [APE.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation for b in ("hand_r", "hand_l")]
        if prev:
            v = max((a - b).length() for a, b in zip(h, prev)) * 30.0
            if v > best[0]:
                best = (v, t)
        prev = h
        t += 1.0 / 30
    out.append("%s len %.2f hit %.2f (hand %.0f cm/s)" % (name, L, best[1], best[0]))
open(unreal.Paths.project_saved_dir() + "kaede_combo_timing.txt", "w").write("\n".join(out))
print("\n".join(out))
