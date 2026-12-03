# カエデが浮いて立つ場所を探す（プレイ中、開発用）。過去の広場を 2m 刻みで置き直し、落ち着いたら
#   カプセルの底の高さ − 見えている地面（真下へのレイ、見えない物は無視）の高さ = 浮き を測る。浮きが 8cm を超える所と、そのとき乗っている物を書く
#   結果は Saved/float_scan.txt。Saved/float_scan_cfg.txt に "era x0 y0 x1 y1 step" を書いておくと範囲を変えられる
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
S = unreal.Paths.project_saved_dir()
cfg = os.path.join(S, "float_scan_cfg.txt")
era, x0, y0, x1, y1, step = (open(cfg).read().split() if os.path.exists(cfg) else "0 -3000 -3000 3000 3000 200".split())
era, x0, y0, x1, y1, step = int(era), float(x0), float(y0), float(x1), float(y1), float(step)
pc = unreal.GameplayStatics.get_player_character(w, 0)
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector"):
        d.set_actor_tick_enabled(False)
    if n.startswith("BP_EraManager"):
        d.call_method("SetEra", (era,))
cap = pc.get_editor_property("capsule_component")
pts = []
y = y0
while y <= y1:
    x = x0
    while x <= x1:
        pts.append((x, y))
        x += step
    y += step
st = {"i": 0, "wait": 0, "log": []}


def visible_ground(x, y, ztop):
    ign = [pc]
    for _ in range(6):
        hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, ztop + 200), unreal.Vector(x, y, ztop - 600),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign, unreal.DrawDebugTrace.NONE, True)
        if not hit:
            return None, None
        t = hit.to_tuple()
        a, c = t[9], t[10]
        if a and (a.is_hidden() if hasattr(a, "is_hidden") else a.get_editor_property("hidden")) or (c and not c.is_visible()):
            ign.append(a)
            continue
        return t[4].z, a
    return None, None


def tick(dt):
    try:
        if st["i"] >= len(pts):
            out = sorted(st["log"], key=lambda s: -float(s.split()[1]))
            open(os.path.join(S, "float_scan.txt"), "w", encoding="utf-8").write("points %d, over 8cm %d\n" % (len(pts), len(out)) + "\n".join(out[:60]))
            unreal.unregister_slate_post_tick_callback(st["h"])
            return
        x, y = pts[st["i"]]
        if st["wait"] == 0:
            pc.set_actor_location(unreal.Vector(x, y, 400), False, True)
            pc.get_movement_component().set_movement_mode(unreal.MovementMode.MOVE_FALLING, 0)
        st["wait"] += 1
        if st["wait"] >= 12:
            loc = pc.get_actor_location()
            bottom = loc.z - cap.get_scaled_capsule_half_height()
            gz, ga = visible_ground(loc.x, loc.y, loc.z)
            mv = pc.get_movement_component()
            if gz is not None and mv.movement_mode == unreal.MovementMode.MOVE_WALKING and bottom - gz > 8.0:
                hit = unreal.SystemLibrary.line_trace_single(w, loc, loc - unreal.Vector(0, 0, 300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [pc], unreal.DrawDebugTrace.NONE, True)
                fa = hit.to_tuple()[9] if hit else None
                st["log"].append("float %.1f at (%.0f, %.0f) visible ground %s, standing on %s" % (bottom - gz, loc.x, loc.y, ga.get_actor_label() if ga and hasattr(ga, "get_actor_label") else (ga.get_name() if ga else None), fa.get_name() if fa else None))
            st["i"] += 1
            st["wait"] = 0
    except Exception as e:
        open(os.path.join(S, "float_scan.txt"), "w").write("ERR %r" % e)
        unreal.unregister_slate_post_tick_callback(st["h"])


st["h"] = unreal.register_slate_post_tick_callback(tick)
