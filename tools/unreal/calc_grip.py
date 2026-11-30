# プレイ中に、カエデの右手（hand_r）に対する剣と銃の向き（相対回転）を計算して Saved/calc_grip.txt に書く
import os
import unreal

world = unreal.EditorLevelLibrary.get_game_world()
pc = unreal.GameplayStatics.get_player_character(world, 0)
km = None
for c in pc.get_components_by_class(unreal.SkeletalMeshComponent):
    if c.get_name().startswith("KaedeMesh"):
        km = c
out = []
T = km.get_socket_transform("hand_r", unreal.RelativeTransformSpace.RTS_WORLD)
q = T.rotation
fwd = pc.get_actor_forward_vector()
up = unreal.Vector(0, 0, 1)
# 剣: 刃（メッシュの +Z）を、前に45度下げた向きへ
blade_dir = (fwd * 0.75 + up * -0.66).normal()
lb = q.unrotate_vector(blade_dir)
lb_up = q.unrotate_vector(fwd)
blade_rot = unreal.MathLibrary.make_rot_from_zx(lb, lb_up)
# 銃: 銃口（メッシュの +X）を前へ、上（+Z）を上へ
lf = q.unrotate_vector(fwd)
lu = q.unrotate_vector(up)
gun_rot = unreal.MathLibrary.make_rot_from_xz(lf, lu)
out.append("hand_r world rot %s" % q.rotator())
out.append("blade_rel_rot pitch=%.2f yaw=%.2f roll=%.2f" % (blade_rot.pitch, blade_rot.yaw, blade_rot.roll))
out.append("gun_rel_rot pitch=%.2f yaw=%.2f roll=%.2f" % (gun_rot.pitch, gun_rot.yaw, gun_rot.roll))
with open(os.path.join(unreal.Paths.project_saved_dir(), "calc_grip.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
