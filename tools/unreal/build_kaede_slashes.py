# カエデの 3 段コンボを「剣の振り」に見せる（2026-12-05）。いまの攻撃はマネキンの素手の連打（MM_Attack_01〜03）で、剣が振られて見えなかった
#   新しい動きは買わず・拾わず、UE 同梱のマネキンの動き（カエデへリターゲット済みの待機と攻撃）を土台に、上半身を Python で組み直す:
#     - 右手（剣）の通り道を、構え → 振りかぶり → 振り抜き → 残心 → 構え、の弧で決めて、右腕は 2 骨の IK で追わせる
#     - 刃の向きは、弧の中心から手へ向かう向き（腕の延長）にそろえ、振る速さが出ているあいだは刃筋（エッジ）を振る向きへ
#     - 胴（spine_01〜05）は振りかぶりでひねり、振り抜きで逆へ。頭はひねりを半分戻して前を見る。左腕は振りと逆へ（釣り合い）
#     - 右手は柄を握る（RTG_MM_Attack_01 の 1 コマ目のこぶし）
#   1 段目: 右から左への横薙ぎ、2 段目: 左下からの斬り上げ、3 段目: 振りかぶっての振り下ろし（溜めが長い）
#   当たる瞬間は元と同じ（0.40 / 0.40 / 0.80 秒）なので、BP_Kaede.DoAttack の当たりのタイマーはそのまま
#   書くもの: AS_Kaede_Slash1〜3（長さは元の攻撃と同じ）と、モンタージュ AM_Kaede_Slash1〜3（スロット DefaultSlot、入り 0.08 秒・抜け 0.2 秒）
#   刃の向きは BP_Kaede の Blade（hand_r に付いた SM_Held_KokushinBlade）の形と付け方から読む
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_kaede_slashes.py
import math
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pose_math import (Rig, add, sub, mul, dot, cross, length, norm, lerp, qrot, qconj, qmul, qnorm,  # noqa: E402
                       qaxis, qbetween, qslerp, catmull, smooth, eal)

SRC = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/"
DST = SRC
at = unreal.AssetToolsHelpers.get_asset_tools()
out = []

idle = unreal.load_asset(SRC + "RTG_MM_Idle")
att1 = unreal.load_asset(SRC + "RTG_MM_Attack_01")
R = Rig(idle)
IDLE0 = R.local_of_frame(idle, 0)
CS0 = R.fk(IDLE0)
RF = [b for b in R.bones if b.endswith("_r") and any(b.startswith(k) for k in ("index", "middle", "ring", "pinky", "thumb"))]
FIST = R.local_of_frame(att1, 0)
SPINE = [b for b in ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05") if b in R.bones]

# ---------------------------------------------------------------- 刃の向き（hand_r の空間）
sub_ = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
blade = None
for h in sub_.k2_gather_subobject_data_for_blueprint(bp):
    d = lib.get_data(h)
    o = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
    if o and o.get_name().replace("_GEN_VARIABLE", "") == "Blade":
        blade = o
bb = blade.static_mesh.get_bounding_box()
ext = {"x": (bb.min.x, bb.max.x), "y": (bb.min.y, bb.max.y), "z": (bb.min.z, bb.max.z)}
order = sorted(ext, key=lambda k: ext[k][1] - ext[k][0], reverse=True)
AX = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
lo, hi = ext[order[0]]
tip_sign = 1.0 if abs(hi) >= abs(lo) else -1.0          # 柄（原点の近く）から遠い方が刃先
rl = blade.get_editor_property("relative_rotation").quaternion()
rq = (rl.x, rl.y, rl.z, rl.w)
BLADE_L = norm(qrot(rq, mul(AX[order[0]], tip_sign)))    # hand_r の空間での、柄 → 刃先
EDGE_L = norm(qrot(rq, AX[order[1]]))                     # 刃の幅の向き（刃筋はこの軸の上）
BLADE_LEN = max(abs(lo), abs(hi))
out.append("blade %s socket %s long %s%s len %.0f -> hand space blade %s edge %s" % (
    blade.static_mesh.get_name(), blade.get_attach_socket_name(), "+-"[tip_sign < 0], order[0], BLADE_LEN,
    tuple(round(v, 2) for v in BLADE_L), tuple(round(v, 2) for v in EDGE_L)))

S0 = CS0["upperarm_r"][0]
L0 = CS0["upperarm_l"][0]
C0 = CS0["spine_05"][0]
ARM = length(sub(CS0["lowerarm_r"][0], S0)) + length(sub(CS0["hand_r"][0], CS0["lowerarm_r"][0]))
HAND_IDLE_R = sub(CS0["hand_r"][0], S0)
HAND_IDLE_L = sub(CS0["hand_l"][0], L0)
BLADE_IDLE = qrot(CS0["hand_r"][1], BLADE_L)
out.append("shoulder r %s l %s chest %s arm %.1f idle hand r %s" % (
    tuple(round(v) for v in S0), tuple(round(v) for v in L0), tuple(round(v) for v in C0), ARM, tuple(round(v) for v in HAND_IDLE_R)))

# ---------------------------------------------------------------- 3 つの振り
# 右手: (時刻, 右肩からのずれ（+X = 左、+Y = 前、+Z = 上）)。None は待機の手の位置
# 胴: (時刻, (ひねり 度（+ = 右へ向く）, 前かがみ 度))
# 左手: (時刻, 左肩からのずれ)
# 刃の中心: 刃は「中心 → 手」の向きに伸びる（z を弱めると刃は水平に近づく）
I = None
SWINGS = [
    # 2026-12-05: 振りかぶりと戻りをゆっくり、当たる前後（hit の ±0.1 秒）だけ速く。はじめは振りかぶり（0〜0.16 秒）で刃先がいちばん速かった
    {"name": "Slash1", "src": "RTG_MM_Attack_01", "hit": 0.40,
     "hand": [(0.00, I), (0.20, (-30, -6, -2)), (0.29, (-34, 12, 0)), (0.35, (-18, 40, -6)), (0.40, (14, 46, -10)),
              (0.45, (40, 30, -14)), (0.54, (50, 2, -18)), (0.68, (30, 18, -34)), (1.00, I)],
     "body": [(0.00, (0, 0)), (0.20, (28, 2)), (0.29, (26, 4)), (0.40, (0, 8)), (0.54, (-30, 6)), (0.70, (-15, 3)), (1.00, (0, 0))],
     "left": [(0.00, I), (0.20, (8, 30, -30)), (0.40, (10, 10, -38)), (0.54, (16, -14, -42)), (1.00, I)],
     "pole": (-0.6, -0.2, -0.75), "center": (0.0, 0.0, -5.0), "flat": 0.3},
    {"name": "Slash2", "src": "RTG_MM_Attack_02", "hit": 0.40,
     "hand": [(0.00, I), (0.26, (32, 8, -42)), (0.32, (24, 30, -36)), (0.36, (8, 46, -22)), (0.40, (-14, 48, -2)),
              (0.44, (-34, 36, 16)), (0.50, (-44, 10, 30)), (0.64, (-30, 14, 0)), (1.00, I)],
     "body": [(0.00, (0, 0)), (0.26, (-28, 10)), (0.33, (-15, 8)), (0.40, (0, 4)), (0.50, (28, -4)), (0.66, (10, 0)), (1.00, (0, 0))],
     "left": [(0.00, I), (0.26, (14, -10, -40)), (0.40, (12, 22, -30)), (0.50, (6, 30, -22)), (1.00, I)],
     "pole": (-0.7, -0.1, -0.7), "center": (5.0, 0.0, -25.0), "flat": 1.0},
    {"name": "Slash3", "src": "RTG_MM_Attack_03", "hit": 0.80,
     "hand": [(0.00, I), (0.36, (-8, -2, 30)), (0.58, (-2, -6, 46)), (0.68, (-2, 2, 48)), (0.74, (-4, 34, 36)), (0.80, (-4, 48, 4)),
              (0.86, (-2, 40, -26)), (0.98, (0, 28, -44)), (1.25, (0, 26, -42)), (1.67, I)],
     "body": [(0.00, (0, 0)), (0.36, (6, -4)), (0.58, (10, -10)), (0.68, (10, -10)), (0.80, (0, 12)), (0.98, (0, 20)), (1.25, (0, 16)), (1.67, (0, 0))],
     "left": [(0.00, I), (0.58, (10, 12, 8)), (0.80, (12, 20, -26)), (0.98, (14, -6, -40)), (1.67, I)],
     "pole": (-0.8, 0.3, -0.4), "center": "shoulder", "flat": 1.0},
]


def vslerp(a, b, t):
    """向きを角度で回す（まっすぐ混ぜると、逆向きに近いとき途中で長さが 0 に近づき、刃が一瞬でひっくり返る）"""
    return norm(qrot(qslerp((0.0, 0.0, 0.0, 1.0), qbetween(a, b), t), a))


VIA = norm((0.0, 1.0, 0.45))     # 前・少し上（構えと振りかぶりがほぼ逆向きのときは、ここを通す）


def vslerp_via(a, b, t):
    """a → b を、いつも VIA の側を回って（球面の 2 次ベジェ）。途中で道の選び方を切り替えると、そこで刃の向きが飛ぶ"""
    return vslerp(vslerp(a, VIA, t), vslerp(VIA, b, t), t)


def resolve(keys, idle_off):
    return [(t, idle_off if v is None else v) for t, v in keys]


def build(sw):
    src = unreal.load_asset(SRC + sw["src"])
    length_s = src.get_play_length()
    n = int(round(length_s * 30))
    hand_k = resolve(sw["hand"], HAND_IDLE_R)
    left_k = resolve(sw["left"], HAND_IDLE_L)
    body_k = sw["body"]
    frames = []
    prev_tip = None
    speeds = []
    for f in range(n + 1):
        t = f / 30.0
        loc = R.local_of_frame(src, min(f, unreal.AnimationLibrary.get_num_frames(src)))
        loc["root"] = ((0.0, 0.0, 0.0), loc["root"][1])
        # 上半身は待機から（素手の連打の腕を消す）
        for b in R.bones:
            if b in R.subtree("spine_01"):
                loc[b] = IDLE0[b]
        cs = R.fk(loc)
        yaw, pitch = catmull(body_k, t)
        for sb in SPINE:          # ひねりと前かがみを 5 つの背骨に分ける
            R.rot_subtree(cs, sb, qaxis((0, 0, 1), -yaw / len(SPINE)))
            R.rot_subtree(cs, sb, qaxis((1, 0, 0), pitch / len(SPINE)))
        if "neck_01" in R.bones:  # 頭は半分戻して前を見る
            R.rot_subtree(cs, "neck_01", qaxis((1, 0, 0), -pitch * 0.5))
            R.rot_subtree(cs, "neck_01", qaxis((0, 0, 1), yaw * 0.5))
        # 右腕: 弧の上の点へ
        H = add(S0, catmull(hand_k, t))
        R.ik2(cs, "upperarm_r", "lowerarm_r", "hand_r", H, sw["pole"])
        # 左腕: 釣り合い
        R.ik2(cs, "upperarm_l", "lowerarm_l", "hand_l", add(L0, catmull(left_k, t)), (0.6, -0.2, -0.75))
        # 刃の向き: 中心 → 手（腕の延長）を、前腕の向きと少し混ぜる。構えの前後は待機の刃の向きへ寄せる
        hp = cs["hand_r"][0]
        ctr = cs["upperarm_r"][0] if sw["center"] == "shoulder" else add(cs["spine_05"][0], sw["center"])
        rad = sub(hp, ctr)
        rad = norm((rad[0], rad[1], rad[2] * sw["flat"]))
        fore = norm(sub(hp, cs["lowerarm_r"][0]))
        want = norm(add(mul(rad, 0.75), mul(fore, 0.25)))
        k_in = smooth(t / max(0.01, hand_k[1][0]))                      # 構え → 振りかぶり
        k_out = smooth((length_s - t) / max(0.01, length_s - hand_k[-2][0]))   # 残心 → 構え
        k = min(k_in, k_out)
        want = vslerp_via(BLADE_IDLE, want, k)
        cur = qrot(cs["hand_r"][1], BLADE_L)
        R.rot_subtree(cs, "hand_r", qslerp((0, 0, 0, 1), qbetween(cur, want), 1.0))
        # 刃筋: 振る速さが出ているあいだは、刃の幅の向きを振る向きへ
        tip = add(cs["hand_r"][0], mul(qrot(cs["hand_r"][1], BLADE_L), BLADE_LEN))
        if prev_tip is not None:
            vel = mul(sub(tip, prev_tip), 30.0)
            sp = length(vel)
            speeds.append((sp, t))
            w = min(1.0, sp / 900.0) * k
            if w > 0.05:
                bl = qrot(cs["hand_r"][1], BLADE_L)
                R.twist_about(cs, "hand_r", bl, qrot(cs["hand_r"][1], EDGE_L), vel, w * 0.8)
        prev_tip = add(cs["hand_r"][0], mul(qrot(cs["hand_r"][1], BLADE_L), BLADE_LEN))
        lo_ = R.to_local(cs)
        for b in RF:              # 柄を握る
            lo_[b] = (lo_[b][0], qslerp(IDLE0[b][1], FIST[b][1], 0.8))
        frames.append(lo_)
    peak = max(speeds) if speeds else (0, 0)
    h = sw["hit"]
    seg = [max([sp for sp, tt in speeds if a <= tt < b] or [0]) for a, b in ((0, h - 0.12), (h - 0.12, h + 0.1), (h + 0.1, 99))]
    out.append("  tip peak: before %.0f / strike %.0f / after %.0f cm/s" % tuple(seg))
    reach = max(length(sub(add(S0, catmull(hand_k, f / 30.0)), S0)) for f in range(n + 1))
    out.append("%s len %.2f frames %d  blade tip peak %.0f cm/s at %.2f (hit %.2f)  max reach %.0f / arm %.0f" % (
        sw["name"], length_s, n + 1, peak[0], peak[1], sw["hit"], reach, ARM))
    seq = R.write_anim(DST + "AS_Kaede_" + sw["name"], SRC + sw["src"], frames, 30, out)
    # モンタージュ（DefaultSlot）。入りを短くして、押したらすぐ振る
    mp = DST + "AM_Kaede_" + sw["name"]
    if not eal.does_asset_exist(mp):
        fac = unreal.AnimMontageFactory()
        fac.set_editor_property("source_animation", seq)
        at.create_asset("AM_Kaede_" + sw["name"], DST.rstrip("/"), unreal.AnimMontage, fac)
    m = unreal.load_asset(mp)
    for prop, tm in (("blend_in", 0.08), ("blend_out", 0.2)):
        try:
            ab = m.get_editor_property(prop)
            ab.set_editor_property("blend_time", tm)
            m.set_editor_property(prop, ab)
        except Exception as e:
            out.append("  %s: %s" % (prop, e))
    out.append("  montage %s saved %s" % (mp.split("/")[-1], eal.save_asset(mp, False)))


for sw in SWINGS:
    build(sw)
open(unreal.Paths.project_saved_dir() + "build_kaede_slashes.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
