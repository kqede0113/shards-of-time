# プレイ中に、剣と銃の「右手（hand_r）に対する」持ち方を計算して Saved/calc_held.json に書く（焼き込み用）
#   py "<repo>/tools/unreal/calc_held.py"
# 計算は元のメッシュ（握りの点がわかっているもの）で行うので、プレイ中だけ部品のメッシュを元のものに差し替える。
# 結果は tools/blender/bake_grip.py にそのまま渡せる形（UE の cm、hand_r の座標での X/Y/Z 軸の向きと位置）。
#
# 注意: 部品が hand_r に付いていることを確かめてから計算する。前に grip_view.py が変更通知つきで
# プロパティを書き換えていたため、部品がカプセルに付いた状態で計算してしまい、持ち方がずれていた。
import json
import os
import unreal

# 元のメッシュと、その中の握りの点（cm）。刻針の双剣は柄が +Z 側（握りの中ほどが 80 cm）、刃先が z=0。
# 刻銃は銃口が +X、握りの中ほどが (-8, 0, 10)
SRC = {
    "Blade": ("/Game/ShardsOfTime/Meshes/Tripo/SM_Weapon_KokushinBlade", unreal.Vector(0, 0, 80)),
    "Pistol": ("/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Weapon_SekondoPistol", unreal.Vector(-8, 0, 10)),
}

world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
hand = km.get_socket_location("hand_r")
palm = hand + (km.get_socket_location("middle_01_r") - hand) * 0.55
hand_t = km.get_socket_transform("hand_r", unreal.RelativeTransformSpace.RTS_WORLD)
fwd = pawn.get_actor_forward_vector()
up = unreal.Vector(0, 0, 1)

aim = {
    # 剣: 刃先（-Z）を前へ45度下げる（柄の +Z は後ろ上へ）。(メッシュの +Z を向ける先, メッシュの +X を向ける先)
    "Blade": ((fwd * -0.71 + up * 0.71).normal(), (fwd * 0.71 + up * 0.71).normal(), "zx"),
    # 銃: 銃口（+X）を少し前に向けた下向き（手を下ろした待機の持ち方）。(メッシュの +X を向ける先, メッシュの +Z を向ける先)
    "Pistol": ((fwd * 0.35 + up * -0.94).normal(), (fwd * 0.94 + up * 0.35).normal(), "xz"),
}

out = {}
log = []
for c in pawn.get_components_by_class(unreal.StaticMeshComponent):
    name = c.get_name()
    if name not in SRC:
        continue
    if c.get_attach_parent() != km or str(c.get_attach_socket_name()) != "hand_r":
        raise RuntimeError("%s が hand_r に付いていない（%s / %s）。プレイを開き直してから流す" % (
            name, c.get_attach_parent().get_name(), c.get_attach_socket_name()))
    path, grip = SRC[name]
    c.set_static_mesh(unreal.load_asset(path))
    a, b, mode = aim[name]
    wrot = unreal.MathLibrary.make_rot_from_zx(a, b) if mode == "zx" else unreal.MathLibrary.make_rot_from_xz(a, b)
    wloc = palm - wrot.quaternion().rotate_vector(grip)
    want = unreal.Transform(wloc, wrot, unreal.Vector(1, 1, 1))
    rel = want.multiply(hand_t.inverse())  # hand_r の座標での変換（World = Rel * Hand）
    q = rel.rotation
    ax = [q.rotate_vector(v) for v in (unreal.Vector(1, 0, 0), unreal.Vector(0, 1, 0), unreal.Vector(0, 0, 1))]
    t = rel.translation
    out[name] = {"src": path, "t": [t.x, t.y, t.z], "ax": [[v.x, v.y, v.z] for v in ax]}
    # その場でも当てて見えるようにする（相対で置く。焼き込み後は相対 0 になる）
    c.set_relative_location_and_rotation(t, q.rotator(), False, True)
    gw = c.get_world_transform().transform_location(grip)
    log.append("%s rel t=(%.1f,%.1f,%.1f) rot=%s grip->palm %.1f" % (name, t.x, t.y, t.z, q.rotator(), (gw - palm).length()))
with open(os.path.join(unreal.Paths.project_saved_dir(), "calc_held.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
with open(os.path.join(unreal.Paths.project_saved_dir(), "calc_held.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(log))
