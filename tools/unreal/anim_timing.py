# アニメの「当たる瞬間」を探す（手の速さが一番大きい時刻）。Saved/anim_timing.txt にアニメのパスを書いて流す
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/anim_timing.py
import os
import unreal
path = open(os.path.join(unreal.Paths.project_saved_dir(), "anim_timing.txt")).read().strip()
seq = unreal.load_asset(path)
L = seq.get_play_length()
opt = unreal.AnimPoseEvaluationOptions()
APE = unreal.AnimPoseExtensions
SPACE = unreal.AnimPoseSpaces.WORLD
prev = None
rows = []
step = 1.0 / 24
t = 0.0
while t <= L + 1e-4:
    pose = APE.get_anim_pose_at_time(seq, t, opt)
    hr = APE.get_bone_pose(pose, "hand_r", SPACE).translation
    hl = APE.get_bone_pose(pose, "hand_l", SPACE).translation
    pv = APE.get_bone_pose(pose, "pelvis", SPACE).translation
    if prev:
        vr = (hr - prev[0]).length() / step
        vl = (hl - prev[1]).length() / step
        rows.append((t, vr, vl, hr, hl, pv))
    prev = (hr, hl)
    t += step
print("length %.2f" % L)
for t, vr, vl, hr, hl, pv in rows[::3]:
    print("t %.2f  vR %5.0f vL %5.0f  handR (%4.0f %4.0f %4.0f) pelvis (%4.0f %4.0f %4.0f)" % (t, vr, vl, hr.x, hr.y, hr.z, pv.x, pv.y, pv.z))
best = max(rows, key=lambda r: max(r[1], r[2]))
print("fastest t %.2f vR %.0f vL %.0f" % (best[0], best[1], best[2]))
