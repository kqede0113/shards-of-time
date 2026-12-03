# 現代の時計台の 2 階の窓へ入れるかの確かめ（2026-12-02 r13。Tripo の塔の内側に 2 階の部屋 SM_Present_TowerRoom を置いたあと）
#   大木の橋の枝（高さ 5.2m）の上にカエデを置き、本当の移動入力だけで窓（西の面、y -3.95m）から部屋の中（y -2m 付近）まで歩く。
#   木を登るところは tools/unreal/climb_bot.py。結果は Saved/window_walk.txt
# プレイ中に: python tools/unreal/run_in_editor.py tools/unreal/window_walk_test.py
import os
import unreal

LOG = os.path.join(unreal.Paths.project_saved_dir(), "window_walk.txt")
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
pawn = unreal.GameplayStatics.get_player_character(w, 0)
for d in unreal.GameplayStatics.get_all_actors_with_tag(w, "Director"):
    d.set_actor_tick_enabled(False)
em = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name().startswith("BP_EraManager")][0]
em.call_method("SetEra", (0,))
em.call_method("TryInteract", (unreal.Vector(-200, -1300, 120),))
em.call_method("SetEra", (1,))
pawn.set_actor_hidden_in_game(False)
pawn.get_movement_component().set_movement_mode(unreal.MovementMode.MOVE_WALKING)
pawn.set_actor_location(unreal.Vector(40, -760, 620), False, True)
WP = [(0, -540), (0, -330), (0, -150)]
st = {"t": 0.0, "i": 0, "log": []}


def tick(dt):
    st["t"] += dt
    p = pawn.get_actor_location()
    if st["i"] >= len(WP) or st["t"] > 12.0:
        st["log"].append("END t=%.1f wp=%d/%d pos=(%.0f,%.0f,%.0f) inside_room=%s" % (st["t"], st["i"], len(WP), p.x, p.y, p.z, p.y > -380 and p.z > 500))
        open(LOG, "w", encoding="utf-8").write("\n".join(st["log"]))
        unreal.unregister_slate_post_tick_callback(unreal._ww_handle)
        return
    tx, ty = WP[st["i"]]
    dx, dy = tx - p.x, ty - p.y
    dist = (dx * dx + dy * dy) ** 0.5
    if dist < 60:
        st["log"].append("wp %d reached t=%.1f pos=(%.0f,%.0f,%.0f)" % (st["i"], st["t"], p.x, p.y, p.z))
        st["i"] += 1
        return
    pawn.add_movement_input(unreal.Vector(dx / dist, dy / dist, 0), 0.6, False)
    if int(st["t"] * 4) != int((st["t"] - dt) * 4):
        st["log"].append("  t=%.2f pos=(%.0f,%.0f,%.0f)" % (st["t"], p.x, p.y, p.z))


unreal._ww_handle = unreal.register_slate_post_tick_callback(tick)
