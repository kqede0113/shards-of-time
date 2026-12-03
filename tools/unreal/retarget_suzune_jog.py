# 鈴音（ついてくる）用に、マネキンの走り（MF_Unarmed_Jog_Fwd）をリターゲットする（2026-12-03）。歩きは review_lineup.py で作ったもの
#   BP_FollowerAnim が、鈴音の速さで 待機 / 歩き / 走り を切り替える。足の速さ（cm/s）も測って書き出す（再生の速さの基準）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/retarget_suzune_jog.py
import unreal

eal = unreal.EditorAssetLibrary
DIR = "/Game/ShardsOfTime/Characters/NPC/Retarget"
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
mesh = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/SK_Suzune")
rtg = unreal.load_asset(DIR + "/RTG_Manny_to_Suzune")
src = "/Game/Characters/Mannequins/Anims/Unarmed/Jog/MF_Unarmed_Jog_Fwd"
unreal.IKRetargetBatchOperation.duplicate_and_retarget(
    [eal.find_asset_data(src)], manny, mesh, rtg, search="", replace="", prefix="", suffix="_Suzune",
    target_path=DIR, use_source_path=False, include_referenced_assets=False, overwrite_existing_files=True)
APE = unreal.AnimPoseExtensions
out = []
for n in ("MF_Unarmed_Walk_Fwd_Suzune", "MF_Unarmed_Jog_Fwd_Suzune"):
    seq = unreal.load_asset(DIR + "/" + n)
    eal.save_loaded_asset(seq)
    L = seq.get_play_length()
    # 地面に着いている足（低い方の ball）が後ろへ動く速さ = 体が進む速さ
    pts = []
    t = 0.0
    while t < L:
        p = APE.get_anim_pose_at_time(seq, t, unreal.AnimPoseEvaluationOptions())
        a = APE.get_bone_pose(p, "ball_l", unreal.AnimPoseSpaces.WORLD).translation
        b = APE.get_bone_pose(p, "ball_r", unreal.AnimPoseSpaces.WORLD).translation
        pts.append((t, a if a.z < b.z else b))
        t += 1.0 / 60
    v = []
    for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
        v.append(((p1.y - p0.y) / (t1 - t0), min(p0.z, p1.z)))
    lowz = min(z for _, z in v)
    st = [-vy for vy, z in v if z < lowz + 3.0]
    out.append("%s len %.2fs ground foot speed %.0f cm/s" % (n, L, sum(st) / max(1, len(st))))
print("\n".join(out))
