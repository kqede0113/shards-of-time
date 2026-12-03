# 雑魚敵（骨入りの衛兵）の足の滑りを測る（プレイ中、2026-12-03）
#   過去の時代にして、カエデの前 8m に衛兵を置き、歩かせる（進行役は止める）。3 秒のあいだ毎コマ、左右の足（ball_l / ball_r）の世界の位置を取り、
#   低い方の足（接地）が、地面から 4cm 以内にあるときの水平の速さ = 足の滑り。体の速さと一緒に Saved/foot_slide.txt に書く
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
pc = unreal.GameplayStatics.get_player_character(w, 0)
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector"):
        d.set_actor_tick_enabled(False)
    if n.startswith("BP_EraManager"):
        d.call_method("SetEra", (0,))
unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
pc.set_actor_location(unreal.Vector(-2400, 0, 100), False, True)
g = [a for a in unreal.GameplayStatics.get_all_actors_with_tag(w, "EnemyPast") if "Guard" in a.get_name()][0]
g.set_actor_location(unreal.Vector(-1600, 0, 5), False, True)
g.set_actor_hidden_in_game(False)
rig = [c for c in g.get_components_by_class(unreal.SkeletalMeshComponent)][0]
LOG = os.path.join(unreal.Paths.project_saved_dir(), "foot_slide.txt")
st = {"t0": unreal.GameplayStatics.get_time_seconds(w), "prev": None, "rows": []}


def tick(dt):
    try:
        t = unreal.GameplayStatics.get_time_seconds(w) - st["t0"]
        a, b = rig.get_socket_location("ball_l"), rig.get_socket_location("ball_r")
        body = g.get_actor_location()
        if st["prev"] is not None and t - st["prev"][0] > 1e-4:
            pt, pa, pb, pbody = st["prev"]
            d = t - pt
            low = (a, pa) if a.z < b.z else (b, pb)
            bx_, by_ = body.x - pbody.x, body.y - pbody.y
            bl_ = max(1e-3, (bx_ * bx_ + by_ * by_) ** 0.5)
            # 体の進む向きに沿った足の速さ（+ = 前へ流れる = アニメが遅い、- = 後ろへ流れる = アニメが速い）
            foot_v = ((low[0].x - low[1].x) * bx_ / bl_ + (low[0].y - low[1].y) * by_ / bl_) / d
            body_v = ((body.x - pbody.x) ** 2 + (body.y - pbody.y) ** 2) ** 0.5 / d
            far = ((body.x - pc.get_actor_location().x) ** 2 + (body.y - pc.get_actor_location().y) ** 2) ** 0.5 > 260   # 攻撃の間合いの外だけ
            st["rows"].append((t, body_v, foot_v, min(a.z, b.z) - body.z, far))
        st["prev"] = (t, a, b, body)
        if t > 3.0:
            rows = [r for r in st["rows"] if r[0] > 0.6 and r[4]]
            lo = min(r[3] for r in rows)
            planted = sorted(r[2] for r in rows if r[3] < lo + 1.0 and r[1] > 50)   # 符号付き   # 接地 = 低い方の足が、そのあいだの最低 + 1cm 以内（2cm だと上がりかけのコマが混ざった）
            avg_body = sum(r[1] for r in rows) / len(rows)
            med = planted[len(planted) // 2] if planted else -1
            out = "body speed avg %.0f cm/s, planted-foot world speed median %.0f cm/s (%d samples, 25%% %.0f / 75%% %.0f) = slide %.0f%%" % (
                avg_body, med, len(planted), planted[len(planted) // 4] if planted else -1, planted[3 * len(planted) // 4] if planted else -1, 100.0 * abs(med) / max(1, avg_body))
            open(LOG, "w").write(out + "\n" + "\n".join("t %.2f body %.0f foot %.0f footz %.1f far %s" % r for r in rows[::5]))
            unreal.unregister_slate_post_tick_callback(st["h"])
    except Exception as e:
        open(LOG, "w").write("ERR %r" % e)
        unreal.unregister_slate_post_tick_callback(st["h"])


st["h"] = unreal.register_slate_post_tick_callback(tick)
