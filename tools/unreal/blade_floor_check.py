# 番人の刃（BladeR 長針 / BladeL 短針）が床にめり込まないかを、技のアニメで流す区間すべてのコマで調べる
#   刃の先・刃の中ほど・柄頭の高さを（メッシュの大きさから）、アニメの骨と BP の握り（手の骨に対する位置と向き）から計算する。床は z=0（足の裏）
#   Saved/blade_floor_check.txt が "apply" なら、刃先が床から MARGIN 以上に保たれ、突進の突きの刃の向きが KEEP_DEG 度以上は変わらない、
#   一番小さい握りの傾き直しを探して BP に入れる
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/blade_floor_check.py （PIE は止めておく）
import os
import unreal

MARGIN = 2.0
KEEP_DEG = 30.0
APE = unreal.AnimPoseExtensions
W = unreal.AnimPoseSpaces.WORLD
A = "/Game/ShardsOfTime/Characters/Boss/Anims/"
# 技で流す区間（BossTick のモンタージュの始める位置〜アニメの終わり）
CLIPS = [("A_Guardian_Slash", 0.85, 3.6), ("A_Guardian_Dash", 0.15, 2.0), ("A_Guardian_Ring", 0.0, 2.5),
         ("MF_Unarmed_Walk_Fwd_Guardian", 0.0, 9.0), ("MF_Unarmed_Jog_Fwd_Guardian", 0.0, 9.0), ("MM_Idle_Guardian", 0.0, 9.0)]  # 歩き・走り・待ちも
BLADES = {"BladeR": ("hand_r", 105.0), "BladeL": ("hand_l", 74.0)}
mode = ""
extra = None
try:
    mode = open(os.path.join(unreal.Paths.project_saved_dir(), "blade_floor_check.txt")).read().strip()
except Exception:
    pass
# "regrip <名前> <X 度> <Y 度> <Z cm>": 握りを直してから（手の骨に対する刃の向きを X/Y に回し、刃の軸に沿って Z ずらす）、床を確かめて直す
if mode.startswith("regrip"):
    _, en, ex, ey, ez = mode.split()
    extra = (en, float(ex), float(ey), float(ez))
    mode = "apply"

bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
comps = {}
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    d = lib.get_data(h)
    o = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
    if o and o.get_name().replace("_GEN_VARIABLE", "") in BLADES:
        comps[o.get_name().replace("_GEN_VARIABLE", "")] = o

# 手の骨の姿勢をあらかじめ集める
hands = {n: [] for n in BLADES}
for clip, t0, t1 in CLIPS:
    seq = unreal.load_asset(A + clip)
    t = t0
    while t <= min(t1, seq.get_play_length()) + 1e-4:
        pose = APE.get_anim_pose_at_time(seq, t, unreal.AnimPoseEvaluationOptions())
        for n, (bone, _) in BLADES.items():
            hands[n].append((clip, t, APE.get_bone_pose(pose, bone, W)))
        t += 1.0 / 24


def lowest(name, rel):
    b = comps[name].static_mesh.get_bounding_box()   # 刃先（+Z の端）と、刃の中ほど、柄頭（-Z の端）を調べる
    pts = (b.max.z, b.max.z * 0.6, b.min.z)
    worst = (1e9, None, None)
    for clip, t, H in hands[name]:
        m = rel.multiply(H)
        for zz in pts:
            z = m.transform_location(unreal.Vector(0, 0, zz)).z
            if z < worst[0]:
                worst = (z, clip, t)
    return worst


out = []
for name, c in comps.items():
    rel = unreal.Transform(c.get_editor_property("relative_location"), c.get_editor_property("relative_rotation"), unreal.Vector(1, 1, 1))
    if extra and extra[0] == name:
        rel = unreal.Transform(unreal.Vector(0, 0, extra[3]), unreal.Rotator(roll=extra[1], pitch=extra[2], yaw=0.0), unreal.Vector(1, 1, 1)).multiply(rel)
        c.set_editor_property("relative_location", rel.translation)
        c.set_editor_property("relative_rotation", rel.rotation.rotator())
        out.append("%s 握りを直した: X %+g 度、Y %+g 度、刃の軸に沿って %+g cm" % (name, extra[1], extra[2], extra[3]))
    z, clip, t = lowest(name, rel)
    out.append("%s 今の握り: 一番低い %.1f cm（%s %.2f 秒）" % (name, z, clip, t))
    if mode == "apply" and z < MARGIN:
        # 突進の突き（1.3 秒）の刃の向きが今から KEEP_DEG 以上変わらない傾きのうち、一番小さいものを選ぶ
        dseq = unreal.load_asset(A + "A_Guardian_Dash")
        Hd = APE.get_bone_pose(APE.get_anim_pose_at_time(dseq, 1.3, unreal.AnimPoseEvaluationOptions()), BLADES[name][0], W)

        def bdir(r):
            m = r.multiply(Hd)
            return (m.transform_location(unreal.Vector(0, 0, 100)) - m.transform_location(unreal.Vector(0, 0, 0))).normal()
        d0 = bdir(rel)
        best = None
        for rx in range(-40, 41, 4):
            for ry in range(-40, 41, 4):
                cost = abs(rx) + abs(ry)
                if best and cost >= best[0]:
                    continue
                r = unreal.Rotator(roll=float(rx), pitch=float(ry), yaw=0.0)
                nr = unreal.Transform(unreal.Vector(0, 0, 0), r, unreal.Vector(1, 1, 1)).multiply(rel)
                ang = unreal.MathLibrary.radians_to_degrees(unreal.MathLibrary.acos(max(-1.0, min(1.0, d0.dot(bdir(nr))))))
                if ang > KEEP_DEG:
                    continue
                zz = lowest(name, nr)[0]
                if zz >= MARGIN:
                    best = (cost, rx, ry, nr, zz, ang)
        if best:
            cost, rx, ry, nr, zz, ang = best
            c.set_editor_property("relative_location", nr.translation)
            c.set_editor_property("relative_rotation", nr.rotation.rotator())
            out.append("  → 刃を X %+d 度・Y %+d 度傾けた。一番低い %.1f cm、突進の刃の向きの変わり %.0f 度" % (rx, ry, zz, ang))
        else:
            out.append("  → 突進の向きを保ったままでは床から離せなかった")
if mode == "apply":
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("\n".join(out))
