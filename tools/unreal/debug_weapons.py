# プレイ中のカエデの剣と銃の状態（見えるか、位置、大きさ）を Saved/debug_weapons.txt に書く（開発用）
import os, unreal
world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
out = ["pawn %s" % pawn.get_actor_location()]
for c in pawn.get_components_by_class(unreal.StaticMeshComponent):
    b = c.get_editor_property("static_mesh")
    out.append("%s mesh=%s visible=%s hidden=%s parent=%s socket=%s loc=%s relscale=%s bounds=%s" % (
        c.get_name(), b.get_name() if b else None, c.is_visible(), c.get_editor_property("hidden_in_game"),
        c.get_attach_parent().get_name() if c.get_attach_parent() else None, c.get_attach_socket_name(),
        c.get_world_location(), c.get_editor_property("relative_scale3d"), c.get_local_bounds()))
with open(os.path.join(unreal.Paths.project_saved_dir(), "debug_weapons.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
