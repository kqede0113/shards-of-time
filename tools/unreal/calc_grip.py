# プレイ中に、カエデの右手に持たせる剣と銃の相対位置・回転を計算して Saved/calc_grip.json に書き、
# その場でも当てて見えるようにする。BP への反映は、プレイを止めてから set_grip.py で行う
#   - 握りの点（メッシュの座標、cm）を手のひらの中心（hand_r と中指の付け根の間）に合わせる
#   - 剣: 刃先（-Z）を前へ45度下げる（柄の +Z は後ろ上へ）。銃: 銃口（+X）を少し前に向けた下向き（手を下ろした待機の持ち方）
#   - 親（付いている骨）のワールド変換は、部品の今のワールド変換と相対変換から逆算する（World = Rel * Parent）
import json
import os
import unreal

# 刻針の双剣は柄が +Z 側（上端 90 cm、握りの中ほどが 80 cm）、刃先が z=0。刻銃は銃口が +X、握りの中ほどが (-8, 0, 10)
GRIP = {"Blade": unreal.Vector(0, 0, 80), "Pistol": unreal.Vector(-8, 0, 10)}

world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
hand = km.get_socket_location("hand_r")
palm = hand + (km.get_socket_location("middle_01_r") - hand) * 0.55
fwd = pawn.get_actor_forward_vector()
up = unreal.Vector(0, 0, 1)

aim = {
    # (メッシュの +Z を向ける先, メッシュの +X を向ける先)
    "Blade": ((fwd * -0.71 + up * 0.71).normal(), (fwd * 0.71 + up * 0.71).normal(), "zx"),
    # (メッシュの +X を向ける先, メッシュの +Z を向ける先)
    "Pistol": ((fwd * 0.35 + up * -0.94).normal(), (fwd * 0.94 + up * 0.35).normal(), "xz"),
}
result = {}
for c in pawn.get_components_by_class(unreal.StaticMeshComponent):
    name = c.get_name()
    if name not in aim:
        continue
    a, b, mode = aim[name]
    wrot = unreal.MathLibrary.make_rot_from_zx(a, b) if mode == "zx" else unreal.MathLibrary.make_rot_from_xz(a, b)
    wloc = palm - wrot.quaternion().rotate_vector(GRIP[name])
    want = unreal.Transform(wloc, wrot, unreal.Vector(1, 1, 1))
    parent = c.get_relative_transform().inverse().multiply(c.get_world_transform())
    rel = want.multiply(parent.inverse())
    loc, rot = rel.translation, rel.rotation.rotator()
    result[name] = {"loc": [loc.x, loc.y, loc.z], "rot": [rot.roll, rot.pitch, rot.yaw]}
    c.set_relative_location_and_rotation(loc, rot, False, True)
with open(os.path.join(unreal.Paths.project_saved_dir(), "calc_grip.json"), "w", encoding="utf-8") as f:
    json.dump(result, f, indent=1)
