# r23: RIN-06 の手続き的な脚運びを確かめる（プレイ中）。4 秒のあいだ、体の速さと左右の足（foot_l / foot_r）の高さを 0.1 秒ごとに書く（Saved/fx_rin06.txt）
#   1.2 / 2.2 / 3.2 秒に HighResShot で撮る。カメラは tools/unreal/cam.py で先に置いておく
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):   # 撮るあいだは始まりの演出（白いフェード）を止める
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector") or "Director" in [str(t) for t in d.tags]:
        d.set_actor_tick_enabled(False)
unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
r = unreal.GameplayStatics.get_all_actors_with_tag(w, "Pacer")[0]
skc = r.get_components_by_class(unreal.SkeletalMeshComponent)[0]
LOG = os.path.join(unreal.Paths.project_saved_dir(), "fx_rin06.txt")
st = {"t0": unreal.GameplayStatics.get_time_seconds(w), "n": 0, "s": 0, "prev": None, "log": []}
SHOTS = [1.2, 2.2, 3.2]


def tick(dt):
    try:
        t = unreal.GameplayStatics.get_time_seconds(w) - st["t0"]
        if st["s"] < 3 and t >= SHOTS[st["s"]]:
            unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
            st["s"] += 1
        if t >= st["n"] * 0.1:
            st["n"] += 1
            loc = r.get_actor_location()
            sp = 0.0 if st["prev"] is None else (loc - st["prev"][0]).length() / max(1e-3, t - st["prev"][1])
            st["prev"] = (loc, t)
            fl, fr = skc.get_socket_location("foot_l"), skc.get_socket_location("foot_r")
            st["log"].append("t %.1f speed %4.0f footL z %5.1f footR z %5.1f  L-R %6.1f" % (t, sp, fl.z - loc.z, fr.z - loc.z, (fl - fr).length()))
        if t > 4.0:
            open(LOG, "w").write("\n".join(st["log"]))
            unreal.unregister_slate_post_tick_callback(st["h"])
    except Exception as e:
        open(LOG, "w").write("ERR %r" % e)
        unreal.unregister_slate_post_tick_callback(st["h"])


st["h"] = unreal.register_slate_post_tick_callback(tick)
