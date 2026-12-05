# r23: RIN-06 の手続き的な脚運び（Control Rig）CR_Rin06_ProcWalk を作る
#   アニメのクリップを使わず、リグの中で脚を動かす（待機のアニメの上に重ねる）:
#     速さ  = リグの原点の世界位置の、前のコマからの水平の変化 ÷ 時間（600cm/s で頭打ち）
#     位相  = ∫ 速さ ÷ 歩幅 × π dt（2 歩で 1 周）
#     効き  = clamp(速さ ÷ 120, 0, 1)（止まると脚はアニメのまま）
#     足の目標 = いまの足の位置 + 前（+Y、RIN-06 の正面）へ ±sin(位相) × 歩幅/2 × 効き + 上へ max(0, ±cos(位相)) × 上げ × 効き（右は逆位相）
#     2 ボーン IK（thigh → calf → foot）で脚を曲げる。膝は前へ
#   公開変数: StrideLen（歩幅 cm、既定 55）、LiftHeight（足の上げ cm、既定 9）
#   2026-12-05（手順 7）: 足を地面に合わせる。足の真下を線で調べて目標の高さと足の向きを地面に合わせ、低いほうの足に合わせて腰を下げる
#     公開変数: GroundReach（上下の幅 cm、既定 40）、GroundBlend（ならしの速さ、既定 12）
#   RIN-06 には Control Rig コンポーネントで載せる（tools/unreal/setup_rin06_procwalk.py）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/build_rin06_procwalk.py
import unreal

PATH = "/Game/ShardsOfTime/Characters/NPC/CR_Rin06_ProcWalk"
log = []
eal = unreal.EditorAssetLibrary
# 何度流してもよい（同じ名前のノードがあればそれを使う）
mesh = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/SK_Rin06")
if eal.does_asset_exist(PATH):
    bp = unreal.load_asset(PATH)
else:
    f = unreal.ControlRigBlueprintFactory()
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("CR_Rin06_ProcWalk", "/Game/ShardsOfTime/Characters/NPC", unreal.ControlRigBlueprint, f)
    bp.get_hierarchy_controller().import_bones(mesh.skeleton, "None", True, False, True, False, True)   # 骨だけ取り込む
c = bp.get_controller_by_name("RigVMModel")
lib = c.get_graph()
have = {n.get_node_path(): n for n in lib.get_nodes()}
names = [str(v.name) for v in bp.get_member_variables()] if hasattr(bp, "get_member_variables") else []
if "StrideLen" not in names:
    bp.add_member_variable("StrideLen", "float", True, False, "55.0")
if "LiftHeight" not in names:
    bp.add_member_variable("LiftHeight", "float", True, False, "9.0")
if "GroundReach" not in names:   # 2026-12-05: 足を地面に合わせる上下の幅（cm）
    bp.add_member_variable("GroundReach", "float", True, False, "40.0")
if "GroundBlend" not in names:   # ならしの速さ（大きいほど速く合う）
    bp.add_member_variable("GroundBlend", "float", True, False, "12.0")

V = unreal.Vector2D
S = "/Script/RigVM."
CR = "/Script/ControlRig."


def unit(struct, name, x, y):
    if name in have:
        return name
    n = c.add_unit_node_from_struct_path(struct, "Execute", V(x, y), name)
    if not n:
        raise RuntimeError("node %s (%s) failed" % (name, struct))
    return n.get_node_path()


def _np(p):
    return p.replace(".ExecuteContext", ".ExecutePin")   # 実行ピンは読み出すと ExecutePin の名前で返る


def _linked(a, b):
    return any(_np(l.get_source_pin().get_pin_path()) == _np(a) and _np(l.get_target_pin().get_pin_path()) == _np(b) for l in lib.get_links())


def link(a, b):
    if _linked(a, b):
        return
    if not c.add_link(a, b):
        raise RuntimeError("link %s -> %s failed" % (a, b))


def val(p, v):
    if not c.set_pin_default_value(p, v, True):
        raise RuntimeError("value %s = %s failed" % (p, v))


def var(name, x, y):
    if "Get" + name in have:
        return "Get" + name
    n = c.add_variable_node(name, "float", None, True, "", V(x, y), "Get" + name)
    return n.get_node_path()


# 開始ノード（Python のファクトリで作ったリグには入っていない）
begin = unit(CR + "RigUnit_BeginExecution", "BeginExecution", -1800, -300)

# --- 速さ ---
w = unit(CR + "RigUnit_ToWorldSpace_Location", "WorldPos", -1600, 0)
d = unit(S + "RigVMFunction_DeltaFromPreviousVector", "Delta", -1400, 0)
link(w + ".World", d + ".Value")
mk = unit(S + "RigVMFunction_MathVectorMake", "DeltaXY", -1200, 0)
link(d + ".Delta.X", mk + ".X")
link(d + ".Delta.Y", mk + ".Y")
ln = unit(S + "RigVMFunction_MathVectorLength", "DeltaLen", -1000, 0)
link(mk + ".Result", ln + ".Value")
dt = unit(S + "RigVMFunction_GetDeltaTime", "DT", -1200, 200)
mx = unit(S + "RigVMFunction_MathFloatMax", "DTSafe", -1000, 200)
link(dt + ".Result", mx + ".A")
val(mx + ".B", "0.001")
sp = unit(S + "RigVMFunction_MathFloatDiv", "Speed0", -800, 0)
link(ln + ".Result", sp + ".A")
link(mx + ".Result", sp + ".B")
spc = unit(S + "RigVMFunction_MathFloatClamp", "Speed", -600, 0)
link(sp + ".Result", spc + ".Value")
val(spc + ".Minimum", "0.0")
val(spc + ".Maximum", "600.0")
# --- 効き ---
wd = unit(S + "RigVMFunction_MathFloatDiv", "Weight0", -400, 200)
link(spc + ".Result", wd + ".A")
val(wd + ".B", "120.0")
wt = unit(S + "RigVMFunction_MathFloatClamp", "Weight", -200, 200)
link(wd + ".Result", wt + ".Value")
val(wt + ".Minimum", "0.0")
val(wt + ".Maximum", "1.0")
# --- 位相 ---
stride = var("StrideLen", -600, 400)
lift = var("LiftHeight", -600, 550)
rate0 = unit(S + "RigVMFunction_MathFloatDiv", "Rate0", -400, 0)
link(spc + ".Result", rate0 + ".A")
link(stride + ".Value", rate0 + ".B")
rate = unit(S + "RigVMFunction_MathFloatMul", "Rate", -200, 0)
link(rate0 + ".Result", rate + ".A")
val(rate + ".B", "3.14159")
ph = unit(S + "RigVMFunction_AccumulateFloatAdd", "Phase", 0, 0)
link(rate + ".Result", ph + ".Increment")
val(ph + ".bIntegrateDeltaTime", "true")
sn = unit(S + "RigVMFunction_MathFloatSin", "SinP", 200, 0)
cs = unit(S + "RigVMFunction_MathFloatCos", "CosP", 200, 150)
link(ph + ".Result", sn + ".Value")
link(ph + ".Result", cs + ".Value")
half = unit(S + "RigVMFunction_MathFloatMul", "HalfStride", 200, 400)
link(stride + ".Value", half + ".A")
val(half + ".B", "0.5")
amp = unit(S + "RigVMFunction_MathFloatMul", "StrideAmp", 400, 400)
link(half + ".Result", amp + ".A")
link(wt + ".Result", amp + ".B")
reach = var("GroundReach", 1200, 1900)
blend = var("GroundBlend", 1200, 2050)
nreach = unit(S + "RigVMFunction_MathFloatNegate", "GroundReachNeg", 1400, 1900)
link(reach + ".Value", nreach + ".Value")
liftw = unit(S + "RigVMFunction_MathFloatMul", "LiftAmp", 400, 550)
link(lift + ".Value", liftw + ".A")
link(wt + ".Result", liftw + ".B")

def unlink(a, b):
    """古い版のつなぎ（足の目標 → IK を直接）を外す。なければ何もしない"""
    if _linked(a, b):
        c.break_link(a, b)


fits = {}
for side, sign, y0 in (("l", 1.0, 800), ("r", -1.0, 1400)):
    # 前後: sign × sin × amp、上下: max(0, sign × cos) × liftAmp
    sg = unit(S + "RigVMFunction_MathFloatMul", "SinS_" + side, 600, y0)
    link(sn + ".Result", sg + ".A")
    val(sg + ".B", str(sign))
    fw = unit(S + "RigVMFunction_MathFloatMul", "Fwd_" + side, 800, y0)
    link(sg + ".Result", fw + ".A")
    link(amp + ".Result", fw + ".B")
    cg = unit(S + "RigVMFunction_MathFloatMul", "CosS_" + side, 600, y0 + 150)
    link(cs + ".Result", cg + ".A")
    val(cg + ".B", str(sign))
    cp = unit(S + "RigVMFunction_MathFloatMax", "CosPos_" + side, 800, y0 + 150)
    link(cg + ".Result", cp + ".A")
    val(cp + ".B", "0.0")
    up = unit(S + "RigVMFunction_MathFloatMul", "Up_" + side, 1000, y0 + 150)
    link(cp + ".Result", up + ".A")
    link(liftw + ".Result", up + ".B")
    off = unit(S + "RigVMFunction_MathVectorMake", "Offset_" + side, 1200, y0)
    val(off + ".X", "0.0")
    link(fw + ".Result", off + ".Y")
    link(up + ".Result", off + ".Z")
    gt = unit(CR + "RigUnit_GetTransform", "Foot_" + side, 1000, y0 - 200)
    val(gt + ".Item", '(Type=Bone,Name="foot_%s")' % side)
    val(gt + ".Space", "GlobalSpace")
    tg = unit(S + "RigVMFunction_MathVectorAdd", "Target_" + side, 1400, y0)
    link(gt + ".Transform.Translation", tg + ".A")
    link(off + ".Result", tg + ".B")
    # --- 2026-12-05 足を地面に合わせる（手順 7）---
    #   足の真下（リグの原点の高さ ±GroundReach）を見えるものへの線で調べ、当たった地面の高さ（原点からの上下）だけ足の目標を上げ下げする（±GroundReach まで）。
    #   上下と地面の向きは、ならして（毎秒 GroundBlend）入れる。足の向きは地面の傾きに合わせる。当たらなければ何もしない
    ts = unit(S + "RigVMFunction_MathVectorMake", "TraceFrom_" + side, 1600, y0 + 300)
    link(tg + ".Result.X", ts + ".X")
    link(tg + ".Result.Y", ts + ".Y")
    link(reach + ".Value", ts + ".Z")
    te = unit(S + "RigVMFunction_MathVectorMake", "TraceTo_" + side, 1600, y0 + 450)
    link(tg + ".Result.X", te + ".X")
    link(tg + ".Result.Y", te + ".Y")
    link(nreach + ".Result", te + ".Z")
    tr = unit(CR + "RigUnit_LineTraceByTraceChannel", "Ground_" + side, 1800, y0 + 300)
    link(ts + ".Result", tr + ".Start")
    link(te + ".Result", tr + ".End")
    dz0 = unit(S + "RigVMFunction_MathFloatSelectBool", "GroundDZ0_" + side, 2000, y0 + 300)
    link(tr + ".bHit", dz0 + ".Condition")
    link(tr + ".HitLocation.Z", dz0 + ".IfTrue")
    val(dz0 + ".IfFalse", "0.0")
    dzc = unit(S + "RigVMFunction_MathFloatClamp", "GroundDZClamp_" + side, 2200, y0 + 300)
    link(dz0 + ".Result", dzc + ".Value")
    link(nreach + ".Result", dzc + ".Minimum")
    link(reach + ".Value", dzc + ".Maximum")
    dz = unit(S + "RigVMFunction_AccumulateFloatLerp", "GroundDZ_" + side, 2400, y0 + 300)
    link(dzc + ".Result", dz + ".TargetValue")
    link(blend + ".Value", dz + ".Blend")
    val(dz + ".bIntegrateDeltaTime", "true")
    nm0 = unit(S + "RigVMFunction_MathVectorSelectBool", "GroundN0_" + side, 2000, y0 + 500)
    link(tr + ".bHit", nm0 + ".Condition")
    link(tr + ".HitNormal", nm0 + ".IfTrue")
    val(nm0 + ".IfFalse", "(X=0.0,Y=0.0,Z=1.0)")
    nm = unit(S + "RigVMFunction_AccumulateVectorLerp", "GroundN_" + side, 2200, y0 + 500)
    link(nm0 + ".Result", nm + ".TargetValue")
    val(nm + ".InitialValue", "(X=0.0,Y=0.0,Z=1.0)")
    link(blend + ".Value", nm + ".Blend")
    val(nm + ".bIntegrateDeltaTime", "true")
    tilt = unit(S + "RigVMFunction_MathQuaternionFromTwoVectors", "GroundTilt_" + side, 2400, y0 + 500)
    val(tilt + ".A", "(X=0.0,Y=0.0,Z=1.0)")
    link(nm + ".Result", tilt + ".B")
    rot = unit(S + "RigVMFunction_MathQuaternionMul", "FootRot_" + side, 2600, y0 + 500)
    link(tilt + ".Result", rot + ".A")
    link(gt + ".Transform.Rotation", rot + ".B")
    up2 = unit(S + "RigVMFunction_MathVectorMake", "GroundUp_" + side, 2600, y0 + 300)
    val(up2 + ".X", "0.0")
    val(up2 + ".Y", "0.0")
    link(dz + ".Result", up2 + ".Z")
    fin = unit(S + "RigVMFunction_MathVectorAdd", "FootGoal_" + side, 2800, y0)
    link(tg + ".Result", fin + ".A")
    link(up2 + ".Result", fin + ".B")
    fits[side] = (gt, tg, fin, rot, dz)

# --- 腰: 低いほうの足が届くように、下がった分（負のときだけ）腰を下げる。IK の前に ---
pmin = unit(S + "RigVMFunction_MathFloatMin", "PelvisDZ0", 3000, 1100)
link(fits["l"][4] + ".Result", pmin + ".A")
link(fits["r"][4] + ".Result", pmin + ".B")
pneg = unit(S + "RigVMFunction_MathFloatMin", "PelvisDZ", 3200, 1100)
link(pmin + ".Result", pneg + ".A")
val(pneg + ".B", "0.0")
pg = unit(CR + "RigUnit_GetTransform", "Pelvis", 3000, 900)
val(pg + ".Item", '(Type=Bone,Name="pelvis")')
val(pg + ".Space", "GlobalSpace")
pv = unit(S + "RigVMFunction_MathVectorMake", "PelvisDown", 3200, 1250)
val(pv + ".X", "0.0")
val(pv + ".Y", "0.0")
link(pneg + ".Result", pv + ".Z")
pa = unit(S + "RigVMFunction_MathVectorAdd", "PelvisGoal", 3400, 1100)
link(pg + ".Transform.Translation", pa + ".A")
link(pv + ".Result", pa + ".B")
ps = unit(CR + "RigUnit_SetTranslation", "PelvisSet", 3600, 1100)
val(ps + ".Item", '(Type=Bone,Name="pelvis")')
val(ps + ".Space", "GlobalSpace")
val(ps + ".bPropagateToChildren", "true")
link(pa + ".Result", ps + ".Value")
unlink(begin + ".ExecuteContext", "IK_l.ExecuteContext")
link(begin + ".ExecuteContext", ps + ".ExecuteContext")

prev_exec = ps + ".ExecuteContext"
for side, y0 in (("l", 800), ("r", 1400)):
    gt, tg, fin, rot, dz = fits[side]
    ik = unit(CR + "RigUnit_TwoBoneIKSimplePerItem", "IK_" + side, 3900, y0)
    val(ik + ".ItemA", '(Type=Bone,Name="thigh_%s")' % side)
    val(ik + ".ItemB", '(Type=Bone,Name="calf_%s")' % side)
    val(ik + ".EffectorItem", '(Type=Bone,Name="foot_%s")' % side)
    unlink(gt + ".Transform.Rotation", ik + ".Effector.Rotation")
    unlink(tg + ".Result", ik + ".Effector.Translation")
    link(rot + ".Result", ik + ".Effector.Rotation")
    link(fin + ".Result", ik + ".Effector.Translation")
    val(ik + ".PoleVectorKind", "Direction")
    val(ik + ".PoleVector", "(X=0.0,Y=1.0,Z=0.0)")
    val(ik + ".PoleVectorSpace", '(Type=Bone,Name="None")')
    val(ik + ".bPropagateToChildren", "true")
    link(prev_exec, ik + ".ExecuteContext")
    prev_exec = ik + ".ExecuteContext"

unreal.BlueprintEditorLibrary.compile_blueprint(bp) if hasattr(unreal, "BlueprintEditorLibrary") else None
bp.recompile_vm()
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sot_save  # noqa: E402
sot_save.save_asset(bp)
log.append("OK nodes=%d" % len(lib.get_nodes()))
open(unreal.Paths.project_saved_dir() + "build_rin06_procwalk.txt", "w", encoding="utf-8").write("\n".join(log))
