# プレイ中に、カエデを本当の移動とジャンプだけで大木に登らせ、塔の2階の窓まで行けるか確かめる
# （テレポートはしない。苗を植えた状態にして、大木の根元から始める）
# プレイ中のエディタのコンソールで: py "<repo>/tools/unreal/climb_bot.py" [story]
# 結果は Saved/climb_bot.txt
import os
import sys
import unreal

# 引数 story: 物語を通しで進めた続きとして登る（苗を植えたり Director を止めたりしない）
STORY = len(sys.argv) > 1 and sys.argv[1] == "story"

LOG = os.path.join(unreal.Paths.project_saved_dir(), "climb_bot.txt")
# 大木の中心は (0, -1300)。枝の上面の高さ（cm）は 95, 180, 265, 350, 435（半径 250、最後だけ 290）、橋の枝は 520
WAYPOINTS = [
    (-400, -1300, 0),
    (-250, -1300, 95),
    (-177, -1477, 180),
    (0, -1550, 265),
    (177, -1477, 350),
    (290, -1300, 435),
    (110, -1260, 520),
    (40, -760, 520),
    (0, -540, 520),
    (0, -300, 510),
]

world = unreal.EditorLevelLibrary.get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": world})  # オープニングを飛ばす
pawn = unreal.GameplayStatics.get_player_character(world, 0)
em = unreal.GameplayStatics.get_all_actors_with_tag(world, "EraManager")
em = em[0] if em else None
if em is None:
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
        if a.get_class().get_name().startswith("BP_EraManager"):
            em = a
director = unreal.GameplayStatics.get_all_actors_with_tag(world, "Director")
director = director[0] if director else None
# 物語の進行（事故で過去へ飛ばすなど）が割り込まないよう、テスト中は Director を止める
if director and not STORY:
    director.set_actor_tick_enabled(False)

# 過去で苗を植えてから現代にする（目的の段階は進めないので、おわりの判定はしない）
if em and not STORY:
    em.call_method("SetEra", (0,))
    em.call_method("TryInteract", (unreal.Vector(-200, -1300, 120),))
    em.call_method("SetEra", (1,))
pawn.set_actor_location(unreal.Vector(-520, -1300, 120), False, True)

state = {"i": 0, "t": 0.0, "jumped": 0.0, "log": [], "stuck": 0.0, "best": 1e9}


def tick(dt):
    s = state
    s["t"] += dt
    p = pawn.get_actor_location()
    i = s["i"]
    if i >= len(WAYPOINTS) or s["t"] > 60.0:
        stage = director.get_editor_property("Stage") if director else -1
        s["log"].append("END t=%.1f wp=%d/%d pos=(%.0f,%.0f,%.0f) stage=%s" % (s["t"], i, len(WAYPOINTS), p.x, p.y, p.z, stage))
        with open(LOG, "w", encoding="utf-8") as f:
            f.write("\n".join(s["log"]))
        unreal.unregister_slate_post_tick_callback(unreal._climb_handle)
        return
    wx, wy, wz = WAYPOINTS[i]
    d = unreal.Vector(wx - p.x, wy - p.y, 0)
    dist = d.length()
    feet = p.z - 96
    if dist < 45 and feet > wz - 30:
        s["log"].append("wp %d reached t=%.1f pos=(%.0f,%.0f,%.0f)" % (i, s["t"], p.x, p.y, p.z))
        s["i"] += 1
        s["stuck"] = 0.0
        s["best"] = 1e9
        return
    if int(s["t"] * 4) != int((s["t"] - dt) * 4):
        s["log"].append("  t=%.2f wp=%d pos=(%.0f,%.0f,%.0f) ground=%s" % (s["t"], i, p.x, p.y, p.z, pawn.get_movement_component().is_moving_on_ground()))
    # 空中では弱く押す（fps が高いと、枝から枝へ跳んだ勢いで外へ飛び出して落ちた。2026-12-02 r13）
    on_ground = pawn.get_movement_component().is_moving_on_ground()
    pawn.add_movement_input(d.normal(), (1.0 if dist > 140 else 0.4) if on_ground else min(0.5, dist / 300.0), False)
    # 次の点が今の足元より高ければ、近づいたところで跳ぶ
    if wz - feet > 35 and dist < 240 and s["t"] - s["jumped"] > 0.5 and pawn.get_movement_component().is_moving_on_ground():
        pawn.jump()
        s["log"].append("  jump t=%.2f" % s["t"])
        s["jumped"] = s["t"]
    elif s["t"] - s["jumped"] > 0.2:
        pawn.stop_jumping()
    if dist < s["best"] - 5:
        s["best"] = dist
        s["stuck"] = 0.0
    else:
        s["stuck"] += dt
        if s["stuck"] > 6.0:
            s["log"].append("STUCK at wp %d pos=(%.0f,%.0f,%.0f)" % (i, p.x, p.y, p.z))
            s["t"] = 999.0


unreal._climb_handle = unreal.register_slate_post_tick_callback(tick)
