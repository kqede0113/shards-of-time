import os, unreal
world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
T = km.get_socket_transform("hand_r", unreal.RelativeTransformSpace.RTS_WORLD)
out = ["hand scale %s rot %s loc %s" % (T.scale3d, T.rotation.rotator(), T.translation), "comp scale %s" % km.get_world_scale()]
for c in pawn.get_components_by_class(unreal.StaticMeshComponent):
    out.append("%s world loc %s scale %s visible %s" % (c.get_name(), c.get_world_location(), c.get_world_scale(), c.is_visible()))
with open(os.path.join(unreal.Paths.project_saved_dir(), "debug_hand.txt"), "w") as f:
    f.write("\n".join(out))
