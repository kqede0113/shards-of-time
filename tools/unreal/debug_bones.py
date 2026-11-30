# プレイ中のカエデの骨の名前と、右手まわりの骨の位置を Saved/debug_bones.txt に書く（開発用）
import os, unreal
world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
names = [str(n) for n in km.get_all_socket_names()]
out = ["comp loc %s" % km.get_world_location(), "does hand_r exist: %s" % km.does_socket_exist("hand_r")]
for n in names:
    if any(k in n.lower() for k in ("hand", "arm", "wrist", "r_", "right")):
        out.append("%s %s" % (n, km.get_socket_location(n)))
out.append("ALL: " + ", ".join(names))
with open(os.path.join(unreal.Paths.project_saved_dir(), "debug_bones.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
