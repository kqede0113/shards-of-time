# プレイ中に、焼き込み版の剣と銃（SM_Held_*）が右手のどこにあるかを数値で確かめる（Saved/check_held.txt。開発用）
#   - 部品の相対位置・回転が 0 のままか
#   - 手のひらの中心からメッシュの外形（バウンディング）までの距離と、メッシュの中心・両端の位置
import os
import unreal

world = unreal.EditorLevelLibrary.get_game_world()
pawn = unreal.GameplayStatics.get_player_character(world, 0)
km = [c for c in pawn.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name().startswith("KaedeMesh")][0]
hand = km.get_socket_location("hand_r")
palm = hand + (km.get_socket_location("middle_01_r") - hand) * 0.55
fwd = pawn.get_actor_forward_vector()
right = pawn.get_actor_right_vector()


def rel(v):
    d = v - pawn.get_actor_location()
    return "fwd=%.0f right=%.0f up=%.0f" % (d.dot(fwd), d.dot(right), d.z)


out = ["palm " + rel(palm)]
for c in pawn.get_components_by_class(unreal.StaticMeshComponent):
    n = c.get_name()
    if n not in ("Blade", "Pistol"):
        continue
    sm = c.static_mesh
    out.append("%s mesh=%s visible=%s parent=%s socket=%s" % (
        n, sm.get_name() if sm else None, c.is_visible(), c.get_attach_parent().get_name() if c.get_attach_parent() else None,
        c.get_attach_socket_name()))
    out.append("  rel loc=%s rot=%s" % (c.get_editor_property("relative_location"), c.get_editor_property("relative_rotation")))
    if not sm:
        continue
    b = sm.get_bounding_box()
    t = c.get_world_transform()
    lo, hi = b.min, b.max
    # 握り（メッシュ原点付近）と、いちばん長い軸の両端
    ext = hi - lo
    axis = max(("x", ext.x), ("y", ext.y), ("z", ext.z), key=lambda a: a[1])[0]
    mid = (lo + hi) * 0.5
    ends = []
    for v in (getattr(lo, axis), getattr(hi, axis)):
        p = unreal.Vector(mid.x, mid.y, mid.z)
        setattr(p, axis, v)
        ends.append(t.transform_location(p))
    org = t.transform_location(unreal.Vector(0, 0, 0))
    out.append("  local bounds lo=(%.0f,%.0f,%.0f) hi=(%.0f,%.0f,%.0f) long=%s" % (lo.x, lo.y, lo.z, hi.x, hi.y, hi.z, axis))
    out.append("  origin %s (to palm %.1f)" % (rel(org), (org - palm).length()))
    for i, e in enumerate(ends):
        out.append("  end%d %s (to palm %.1f)" % (i, rel(e), (e - palm).length()))
    # 外形の8つの角のうち、手のひらからいちばん遠いもの（剣なら刃先、銃なら銃口側のはず）
    corners = [t.transform_location(unreal.Vector(x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    far = max(corners, key=lambda p: (p - palm).length())
    out.append("  farthest corner %s (to palm %.1f)" % (rel(far), (far - palm).length()))
with open(os.path.join(unreal.Paths.project_saved_dir(), "check_held.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
