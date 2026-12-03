# r20: 起伏の歩行確認。プレイ中に、カエデを本当の移動だけ（跳ばない）で、盆地のうねり・棚田・坂を歩かせる
#   通った点ごとに、着いたか・足もとの高さ・地面に立っているかを Saved/walk_slope.txt に書く。6 秒進めなければ STUCK
# 使い方（プレイ中）: python tools/unreal/run_in_editor.py tools/unreal/walk_slope_bot.py
import math
import os

import unreal

LOG = os.path.join(unreal.Paths.project_saved_dir(), "walk_slope.txt")
# 南の道（半径 340m）から、東のうねりの畑を横切り、斜面を上って戻る（cm）
WAYPOINTS = [(0, -34000), (9000, -38000), (18000, -42000), (26000, -38000), (22000, -30000), (8000, -33000)]
# r21: Saved/walk_waypoints.txt があれば、その点（"x y" を 1 行ずつ、cm）を歩く（例: 区画 C から尾根の坂を上って町の最上段へ）
_wp = os.path.join(unreal.Paths.project_saved_dir(), "walk_waypoints.txt")
if os.path.exists(_wp):
    WAYPOINTS = [tuple(float(v) for v in l.split()) for l in open(_wp) if l.strip()]

world = unreal.EditorLevelLibrary.get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": world})  # オープニングを飛ばす
pawn = unreal.GameplayStatics.get_player_character(world, 0)
for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
    n = a.get_class().get_name()
    if n.startswith("BP_EraManager"):
        a.call_method("SetEra", (1,))
    if n.startswith("BP_FinaleDirector") or "Director" in [str(t) for t in a.tags]:
        a.set_actor_tick_enabled(False)
pawn.set_actor_location(unreal.Vector(WAYPOINTS[0][0] - 300, WAYPOINTS[0][1], 3000), False, True)
mc = pawn.get_movement_component()
mc.set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)   # 撮影の道具（cam.py）で飛ぶ状態のままのことがあるので、落として歩かせる
mc.set_editor_property("gravity_scale", 1.0)
state = {"i": 0, "t": 0.0, "log": [], "stuck": 0.0, "best": 1e9, "zs": []}


def tick(dt):
    try:
        _tick(dt)
    except Exception:   # プレイを止めたら自分で外れる（外れないと毎コマ例外を出してログが膨らむ）
        unreal.unregister_slate_post_tick_callback(unreal._walk_handle)


def _tick(dt):
    s = state
    s["t"] += dt
    p = pawn.get_actor_location()
    on_ground = pawn.get_movement_component().is_moving_on_ground()
    if on_ground:
        s["zs"].append((p.x, p.y, p.z))
    if s["t"] < 3.0:   # 最初の 3 秒は地面に落ちるのを待つ
        return
    i = s["i"]
    if i >= len(WAYPOINTS) or s["t"] > 150.0:
        z = [q[2] for q in s["zs"]]
        grade = 0.0
        for a, b in zip(s["zs"][::10], s["zs"][10::10]):
            dxy = math.hypot(b[0] - a[0], b[1] - a[1])
            if dxy > 50:
                grade = max(grade, math.degrees(math.atan2(abs(b[2] - a[2]), dxy)))
        s["log"].append("END t=%.1f wp=%d/%d pos=(%.0f,%.0f,%.0f) height range %.1fm, steepest walked %.1f deg" % (
            s["t"], i, len(WAYPOINTS), p.x, p.y, p.z, (max(z) - min(z)) / 100.0 if z else 0, grade))
        with open(LOG, "w", encoding="utf-8") as f:
            f.write("\n".join(s["log"]))
        unreal.unregister_slate_post_tick_callback(unreal._walk_handle)
        return
    wx, wy = WAYPOINTS[i]
    d = unreal.Vector(wx - p.x, wy - p.y, 0)
    dist = d.length()
    if dist < 150:
        s["log"].append("wp %d reached t=%.1f pos=(%.0f,%.0f,%.0f) ground=%s" % (i, s["t"], p.x, p.y, p.z, on_ground))
        s["i"] += 1
        s["stuck"] = 0.0
        s["best"] = 1e9
        return
    pawn.add_movement_input(d.normal(), 1.0, False)
    if dist < s["best"] - 5:
        s["best"] = dist
        s["stuck"] = 0.0
    else:
        s["stuck"] += dt
        if s["stuck"] > 6.0:
            s["log"].append("STUCK at wp %d pos=(%.0f,%.0f,%.0f)" % (i, p.x, p.y, p.z))
            s["stuck"] = 0.0
            s["i"] += 1   # 次の点へ（どこで詰まったかを残す）


unreal._walk_handle = unreal.register_slate_post_tick_callback(tick)
print("walk started")
