# 番人の足が床に沈まないかを、技・歩き・走り・待ちのアニメのすべてのコマで調べる（2026-12-02）
#   足首（foot_l/r）とつま先の付け根（ball_l/r）の高さ（root 基準、cm）の一番低い値を、待ち（MM_Idle_Guardian）の一番低い値と比べる。
#   待ちより低い分が「沈み」。結果は Saved/foot_floor_check.txt にも書く
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/foot_floor_check.py
import os
import unreal

APE = unreal.AnimPoseExtensions
W = unreal.AnimPoseSpaces.WORLD
A = "/Game/ShardsOfTime/Characters/Boss/Anims/"
CLIPS = ["MM_Idle_Guardian", "A_Guardian_Slash", "A_Guardian_Dash", "A_Guardian_Ring", "MF_Unarmed_Walk_Fwd_Guardian", "MF_Unarmed_Jog_Fwd_Guardian"]
BONES = ["foot_l", "foot_r", "ball_l", "ball_r"]
res = {}
for clip in CLIPS:
    seq = unreal.load_asset(A + clip)
    lo = {b: (1e9, 0.0) for b in BONES}
    t = 0.0
    while t <= seq.get_play_length() + 1e-4:
        pose = APE.get_anim_pose_at_time(seq, t, unreal.AnimPoseEvaluationOptions())
        for b in BONES:
            z = APE.get_bone_pose(pose, b, W).translation.z
            if z < lo[b][0]:
                lo[b] = (z, t)
        t += 1.0 / 30
    res[clip] = lo
base = {b: res["MM_Idle_Guardian"][b][0] for b in BONES}
out = ["待ちの一番低い高さ: " + ", ".join("%s %.1f" % (b, base[b]) for b in BONES)]
for clip in CLIPS[1:]:
    worst = min(((res[clip][b][0] - base[b], b, res[clip][b][1]) for b in BONES))
    out.append("%-30s 沈み %.1f cm（%s %.2f 秒）" % (clip, -worst[0] if worst[0] < 0 else 0.0, worst[1], worst[2]))
txt = "\n".join(out)
open(os.path.join(unreal.Paths.project_saved_dir(), "foot_floor_check.txt"), "w", encoding="utf-8").write(txt)
print(txt)
