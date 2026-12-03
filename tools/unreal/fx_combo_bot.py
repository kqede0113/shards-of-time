# r23: 歩きながらの 3 段コンボを撮る（プレイ中）。カエデを +X へ歩かせ（入力 0.45）、1.0 / 1.65 / 2.3 秒に DoAttack を呼ぶ
#   時刻はゲームの時計（get_time_seconds）。各段の振りの途中（呼んでから 0.3 秒後）に HighResShot で撮る。カメラは横から（向き yaw 125）。結果は Saved/fx_combo.txt
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
pc = unreal.GameplayStatics.get_player_character(w, 0)
ctl = unreal.GameplayStatics.get_player_controller(w, 0)
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector") or "Director" in [str(t) for t in d.tags]:
        d.set_actor_tick_enabled(False)
unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
ctl.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=125.0))
km = [c for c in pc.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "KaedeMesh"][0]
LOG = os.path.join(unreal.Paths.project_saved_dir(), "fx_combo.txt")
HITS = [1.0, 1.65, 2.3]
st = {"t0": unreal.GameplayStatics.get_time_seconds(w), "i": 0, "s": 0, "log": []}


def tick(dt):
    try:
        t = unreal.GameplayStatics.get_time_seconds(w) - st["t0"]   # ゲームの時計で数える（エディタが裏だと実時間より遅い）
        if t < 3.4:
            pc.add_movement_input(unreal.Vector(1, 0, 0), 0.45, False)
        if st["i"] < 3 and t >= HITS[st["i"]]:
            pc.call_method("DoAttack")
            st["i"] += 1
        if st["s"] < 3 and t >= HITS[st["s"]] + 0.3:
            unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
            st["s"] += 1
        ai = km.get_anim_instance()
        m = ai.get_current_active_montage()
        st["log"].append("t %.2f vel %.0f combo %s montage %s" % (t, pc.get_velocity().length(), pc.get_editor_property("ComboIdx"), m.get_name() if m else None))
        if t > 4.0:
            open(LOG, "w").write("\n".join(st["log"][::6]))
            unreal.unregister_slate_post_tick_callback(st["h"])
    except Exception as e:
        open(LOG, "w").write("ERR %r" % e)
        unreal.unregister_slate_post_tick_callback(st["h"])


st["h"] = unreal.register_slate_post_tick_callback(tick)
