# カエデの待機の小さな動き（2026-12-05、カエデの見た目）。しばらく立ち止まっていると、ときどき 1 つ流れる（BP_Kaede.UpdateFace が選ぶ）
#   新しい動きは買わず・拾わず、UE 同梱のマネキンの待機（カエデへリターゲット済みの RTG_MM_Idle）を土台に、上半身だけ Python で足す
#   （アニメ BP はモンタージュを上半身にだけ使うので、足は待機のまま）
#     - Look: あたりを見回す（右 → 左 → 前）。首と頭で回し、胸が少しついていく
#     - Breath: 深く息を吸って、肩が上がり、吐いて少し沈む
#     - Glance: 右手の剣のほうへ目を落とし、右肩を後ろへ回す
#   書くもの: AS_Kaede_Idle<名前> と、モンタージュ AM_Kaede_Idle<名前>（DefaultSlot、入り 0.4 秒・抜け 0.5 秒）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_kaede_idles.py
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pose_math import Rig, qaxis, catmull, eal  # noqa: E402

SRC = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/"
at = unreal.AssetToolsHelpers.get_asset_tools()
out = []
idle = unreal.load_asset(SRC + "RTG_MM_Idle")
R = Rig(idle)
NI = unreal.AnimationLibrary.get_num_frames(idle)
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)   # 体の座標: Z 上、+Y 前、+X 左


def k1(keys, t):
    return catmull([(a, (v,)) for a, v in keys], t)[0]


def look(cs, t):
    yaw = k1([(0, 0), (0.5, 0), (1.3, 36), (2.3, 36), (3.1, -30), (3.9, -30), (4.6, 0), (5.0, 0)], t)   # + = 右
    pit = k1([(0, 0), (0.5, 0), (1.3, -4), (2.3, -4), (3.1, -3), (3.9, -3), (4.6, 0), (5.0, 0)], t)
    R.rot_subtree(cs, "spine_05", qaxis(Z, yaw * 0.18))
    R.rot_subtree(cs, "neck_01", qaxis(Z, yaw * 0.32))
    R.rot_subtree(cs, "head", qaxis(Z, yaw * 0.5))
    R.rot_subtree(cs, "head", qaxis(X, pit))


def breath(cs, t):
    k = k1([(0, 0), (0.3, 0), (1.4, 1), (1.9, 1), (3.0, -0.35), (3.6, 0), (4.0, 0)], t)
    R.rot_subtree(cs, "spine_03", qaxis(X, 2.5 * k))
    R.rot_subtree(cs, "spine_05", qaxis(X, 2.0 * k))
    R.rot_subtree(cs, "clavicle_l", qaxis(Y, -6.0 * k))
    R.rot_subtree(cs, "clavicle_r", qaxis(Y, 6.0 * k))
    R.rot_subtree(cs, "head", qaxis(X, 5.0 * k))


def glance(cs, t):
    g = k1([(0, 0), (0.4, 0), (1.1, 1), (2.6, 1), (3.4, 0), (4.2, 0)], t)
    roll = k1([(0, 0), (1.5, 0), (2.0, 1), (2.5, -0.6), (3.0, 0), (4.2, 0)], t)
    R.rot_subtree(cs, "neck_01", qaxis(X, -8.0 * g))
    R.rot_subtree(cs, "head", qaxis(Z, 18.0 * g))
    R.rot_subtree(cs, "head", qaxis(X, -12.0 * g))
    R.rot_subtree(cs, "clavicle_r", qaxis(Y, 7.0 * max(roll, 0.0)))     # 右肩を上げて
    R.rot_subtree(cs, "clavicle_r", qaxis(Z, 9.0 * min(roll, 0.0)))     # 後ろへ
    R.rot_subtree(cs, "spine_05", qaxis(Z, 6.0 * g))


IDLES = [("Look", 5.0, look), ("Breath", 4.0, breath), ("Glance", 4.2, glance)]
for name, length_s, fn in IDLES:
    n = int(round(length_s * 30))
    frames = []
    for f in range(n + 1):
        loc = R.local_of_frame(idle, f % NI)
        cs = R.fk(loc)
        fn(cs, f / 30.0)
        frames.append(R.to_local(cs))
    seq = R.write_anim(SRC + "AS_Kaede_Idle" + name, SRC + "RTG_MM_Idle", frames, 30, out)
    mp = SRC + "AM_Kaede_Idle" + name
    if not eal.does_asset_exist(mp):
        fac = unreal.AnimMontageFactory()
        fac.set_editor_property("source_animation", seq)
        at.create_asset("AM_Kaede_Idle" + name, SRC.rstrip("/"), unreal.AnimMontage, fac)
    m = unreal.load_asset(mp)
    for prop, tm in (("blend_in", 0.4), ("blend_out", 0.5)):
        ab = m.get_editor_property(prop)
        ab.set_editor_property("blend_time", tm)
        m.set_editor_property(prop, ab)
    out.append("  montage %s len %.2f saved %s" % (mp.split("/")[-1], m.get_play_length(), eal.save_asset(mp, False)))
open(unreal.Paths.project_saved_dir() + "build_kaede_idles.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
