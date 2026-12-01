# 人型の姿勢を数値で比べる（開発用）。"Review/Lineup" に並べたアクタ（review_lineup.py など）を、
# 同じアニメの時刻をいくつか変えて止め、膝の曲がり角・上体の前後の傾き・足先の開きを書き出す。
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/pose_compare.py
# 結果は Saved/pose_compare.txt
import math
import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = [a for a in sub.get_all_level_actors() if str(a.get_folder_path()).startswith("Review/Lineup")]
actors.sort(key=lambda a: a.get_actor_location().y)


def v(c, b):
    p = c.get_socket_location(b)
    return (p.x, p.y, p.z)


def sub3(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def ang(a, b):
    la = math.sqrt(sum(x * x for x in a)) or 1
    lb = math.sqrt(sum(x * x for x in b)) or 1
    d = max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b)) / la / lb))
    return math.degrees(math.acos(d))


out = []
for t in (0.0, 0.2, 0.35, 0.5, 0.7, 0.9):
    row = ["t=%.2f" % t]
    for a in actors:
        c = a.skeletal_mesh_component
        try:
            c.set_position(t, False)
            c.tick_animation(0.0, False)
            c.refresh_bone_transforms()
        except Exception:
            pass
        th, ca, fo, ba = v(c, "thigh_l"), v(c, "calf_l"), v(c, "foot_l"), v(c, "ball_l")
        thr, car, for_ = v(c, "thigh_r"), v(c, "calf_r"), v(c, "foot_r")
        pel, head = v(c, "pelvis"), v(c, "head")
        knee_l = ang(sub3(ca, th), sub3(fo, ca))           # 0 = まっすぐ
        knee_r = ang(sub3(car, thr), sub3(for_, car))
        up = sub3(head, pel)
        lean = math.degrees(math.atan2(math.hypot(up[0], up[1]), up[2]))   # 0 = まっすぐ立つ
        toe = sub3(ba, fo)
        bar = v(c, "ball_r")
        toe_r = sub3(bar, for_)
        spread = math.degrees(math.atan2(toe[0], toe[1]) - math.atan2(toe_r[0], toe_r[1]))   # 左右の足先の開き（度）
        row.append("%s 膝L%3.0f 膝R%3.0f 傾き%3.0f 足先(%4.0f,%4.0f) 開き%4.0f" % (a.get_actor_label().replace("Lineup_", ""), knee_l, knee_r, lean, toe[0], toe[1], (spread + 180) % 360 - 180))
    out.append(" | ".join(row))
open(unreal.Paths.project_saved_dir() + "/pose_compare.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
