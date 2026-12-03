# プレイ中に2秒歩かせて、剣と銃の握りが手のひらについてくるか（腕を振っても離れないか）を確かめる（Saved/walk_grip_check.txt。開発用）
import os, unreal
world = unreal.EditorLevelLibrary.get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": world})  # オープニングを飛ばす
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
# 持ち方を焼き込んだメッシュ（SM_Held_*）では、握りの点はどちらも (-11, 11.6, -7.4)
GRIP = {"Blade": unreal.Vector(-11, 11.6, -7.4), "Pistol": unreal.Vector(-11, 11.6, -7.4)}
comps = {c.get_name(): c for c in pawn.get_components_by_class(unreal.StaticMeshComponent) if c.get_name() in GRIP}
st = {"t": 0.0, "log": [], "next": 0.2}
def tick(dt):
    st["t"] += dt
    pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0, False)
    if st["t"] >= st["next"]:
        st["next"] += 0.2
        hand = km.get_socket_location("hand_r")
        palm = hand + (km.get_socket_location("middle_01_r") - hand) * 0.55
        row = ["t=%.1f speed=%.0f" % (st["t"], pawn.get_velocity().length())]
        for n, c in comps.items():
            row.append("%s %.1fcm" % (n, (c.get_world_transform().transform_location(GRIP[n]) - palm).length()))
        st["log"].append("  ".join(row))
    if st["t"] > 2.0:
        unreal.unregister_slate_post_tick_callback(unreal._walk_handle)
        with open(os.path.join(unreal.Paths.project_saved_dir(), "walk_grip_check.txt"), "w") as f:
            f.write("\n".join(st["log"]))
unreal._walk_handle = unreal.register_slate_post_tick_callback(tick)
