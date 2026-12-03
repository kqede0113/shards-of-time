# アニメが地面を進む速さ（足が滑らない移動の速さ）を測る（2026-12-03）
#   その場で足踏みするアニメ（ルートが動かない）では、接地している足（低い方の ball）が後ろへ動く速さ = 体が進むべき速さ。
#   接地 = 足の高さが、そのアニメでの最低 + 2cm 以内。結果は Saved/anim_ground_speed.txt
import unreal

APE = unreal.AnimPoseExtensions
W = unreal.AnimPoseSpaces.WORLD
A = "/Game/Characters/Mannequins/Anims/Unarmed/"
CLIPS = ["Walk/MF_Unarmed_Walk_Fwd", "Jog/MF_Unarmed_Jog_Fwd"]
out = []
for c in CLIPS:
    seq = unreal.load_asset(A + c)
    L = seq.get_play_length()
    dt = 1.0 / 60
    samples = []
    t = 0.0
    while t <= L:
        p = APE.get_anim_pose_at_time(seq, t, unreal.AnimPoseEvaluationOptions())
        samples.append((t, APE.get_bone_pose(p, "ball_l", W).translation, APE.get_bone_pose(p, "ball_r", W).translation, APE.get_bone_pose(p, "root", W).translation))
        t += dt
    # ルートが進む作り（ルートモーション）のアニメもあるので、足はルートに対して測る
    samples = [(t, l - r, rr - r, r) for t, l, rr, r in samples]
    lo = min(min(s[1].z, s[2].z) for s in samples)
    v = []
    for (t0, l0, r0, _), (t1, l1, r1, _) in zip(samples, samples[1:]):
        for a, b in ((l0, l1), (r0, r1)):
            if max(a.z, b.z) < lo + 2.0:
                v.append(((b.x - a.x) / dt, (b.y - a.y) / dt))
    vx = sum(x for x, _ in v) / max(1, len(v))
    vy = sum(y for _, y in v) / max(1, len(v))
    root_move = (samples[-1][3] - samples[0][3]).length()
    out.append("  root speed %.0f cm/s" % (root_move / (samples[-1][0] - samples[0][0])))
    out.append("%s len %.2fs planted-foot speed %.0f cm/s (x %.0f, y %.0f) root moved %.1f cm" % (c, L, (vx * vx + vy * vy) ** 0.5, vx, vy, root_move))
open(unreal.Paths.project_saved_dir() + "anim_ground_speed.txt", "w").write("\n".join(out))
print("\n".join(out))
