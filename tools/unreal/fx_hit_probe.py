# r23: ダメージが「当たる瞬間」に出るかを確かめる（プレイ中）
#   過去の時代にして、カエデの 1.5m 前に過去の敵（Guard）を置き（動かさない）、0.2 秒に DoAttack（1 段目）を呼ぶ。
#   敵の HP が減ったゲームの時刻を Saved/fx_hit.txt に書き、減ったコマを HighResShot で撮る（ゲームの時間は 1/4）
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
pc = unreal.GameplayStatics.get_player_character(w, 0)
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector") or "Director" in [str(t) for t in d.tags]:
        d.set_actor_tick_enabled(False)
    if n.startswith("BP_EraManager"):
        d.call_method("SetEra", (0,))
unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
yaw = pc.get_actor_rotation().yaw
# カエデはカメラ（コントロール）の向きに体を合わせるので、向きを先に決めて、その正面に敵を置く
unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-12.0, yaw=yaw))
pc.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
loc, fwd = pc.get_actor_location(), pc.get_actor_forward_vector()
enemy = None
for a in unreal.GameplayStatics.get_all_actors_with_tag(w, "EnemyPast"):
    if "Guard" in a.get_name():
        enemy = a
        break
enemy.set_actor_location(unreal.Vector(loc.x + fwd.x * 150, loc.y + fwd.y * 150, loc.z - 80), False, True)
enemy.set_actor_hidden_in_game(False)
enemy.set_actor_tick_enabled(False)
unreal.SystemLibrary.execute_console_command(w, "slomo 0.25")
LOG = os.path.join(unreal.Paths.project_saved_dir(), "fx_hit.txt")
st = {"t0": unreal.GameplayStatics.get_time_seconds(w), "hp0": enemy.get_editor_property("HP"), "pressed": None, "hit": None, "log": []}


def tick(dt):
    try:
        t = unreal.GameplayStatics.get_time_seconds(w) - st["t0"]
        if st["pressed"] is None and t >= 0.2:
            pc.call_method("DoAttack")
            st["pressed"] = t
        hp = enemy.get_editor_property("HP")
        if st["hit"] is None and hp < st["hp0"]:
            st["hit"] = t
            unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
        st["log"].append("t %.3f hp %.0f" % (t, hp))
        if t > 1.2:
            unreal.SystemLibrary.execute_console_command(w, "slomo 1")
            res = "pressed %.3f hit %s delay %s hp %.0f -> %.0f" % (st["pressed"], st["hit"], None if st["hit"] is None else round(st["hit"] - st["pressed"], 3), st["hp0"], hp)
            open(LOG, "w").write(res + "\n" + "\n".join(st["log"][::4]))
            unreal.unregister_slate_post_tick_callback(st["h"])
    except Exception as e:
        unreal.SystemLibrary.execute_console_command(w, "slomo 1")
        open(LOG, "w").write("ERR %r" % e)
        unreal.unregister_slate_post_tick_callback(st["h"])


st["h"] = unreal.register_slate_post_tick_callback(tick)
