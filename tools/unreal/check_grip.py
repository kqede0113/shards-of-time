# プレイ中に、剣と銃の握り・先端が手に対してどこにあるかを数値で確かめる（Saved/check_grip.txt。開発用）
import os, unreal
world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
hand = km.get_socket_location("hand_r")
palm = hand + (km.get_socket_location("middle_01_r") - hand) * 0.55
fwd = pawn.get_actor_forward_vector()
right = pawn.get_actor_right_vector()
out = ["fwd %s" % fwd]
pts = {"Blade": {"grip": unreal.Vector(0, 0, 80), "tip": unreal.Vector(0, 0, 0)},
       "Pistol": {"grip": unreal.Vector(-8, 0, 10), "muzzle": unreal.Vector(16, 0, 20)}}
def rel(v):
    d = v - pawn.get_actor_location()
    return "fwd=%.0f right=%.0f up=%.0f" % (d.dot(fwd), d.dot(right), d.z)
out.append("palm " + rel(palm))
for c in pawn.get_components_by_class(unreal.StaticMeshComponent):
    n = c.get_name()
    if n in pts:
        t = c.get_world_transform()
        for k, p in pts[n].items():
            w = t.transform_location(p)
            out.append("%s %s %s  (dist to palm %.1f)" % (n, k, rel(w), (w - palm).length()))
with open(os.path.join(unreal.Paths.project_saved_dir(), "check_grip.txt"), "w") as f:
    f.write("\n".join(out))
