# r23: RIN-06 の手続き的な脚運び（Control Rig）CR_Rin06_ProcWalk を作る
#   アニメのクリップを使わず、リグの中で脚を動かす（待機のアニメの上に重ねる）:
#     速さ  = リグの原点の世界位置の、前のコマからの水平の変化 ÷ 時間（600cm/s で頭打ち）
#     位相  = ∫ 速さ ÷ 歩幅 × π dt（2 歩で 1 周）
#     効き  = clamp(速さ ÷ 120, 0, 1)（止まると脚はアニメのまま）
#     足の目標 = いまの足の位置 + 前（+Y、RIN-06 の正面）へ ±sin(位相) × 歩幅/2 × 効き + 上へ max(0, ±cos(位相)) × 上げ × 効き（右は逆位相）
#     2 ボーン IK（thigh → calf → foot）で脚を曲げる。膝は前へ
#   公開変数: StrideLen（歩幅 cm、既定 55）、LiftHeight（足の上げ cm、既定 9）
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


def link(a, b):
    if b in [l.get_target_pin().get_pin_path() for l in lib.get_links() if l.get_source_pin().get_pin_path() == a]:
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
liftw = unit(S + "RigVMFunction_MathFloatMul", "LiftAmp", 400, 550)
link(lift + ".Value", liftw + ".A")
link(wt + ".Result", liftw + ".B")

prev_exec = begin + ".ExecuteContext"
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
    ik = unit(CR + "RigUnit_TwoBoneIKSimplePerItem", "IK_" + side, 1700, y0)
    val(ik + ".ItemA", '(Type=Bone,Name="thigh_%s")' % side)
    val(ik + ".ItemB", '(Type=Bone,Name="calf_%s")' % side)
    val(ik + ".EffectorItem", '(Type=Bone,Name="foot_%s")' % side)
    link(gt + ".Transform.Rotation", ik + ".Effector.Rotation")
    link(tg + ".Result", ik + ".Effector.Translation")
    val(ik + ".PoleVectorKind", "Direction")
    val(ik + ".PoleVector", "(X=0.0,Y=1.0,Z=0.0)")
    val(ik + ".PoleVectorSpace", '(Type=Bone,Name="None")')
    val(ik + ".bPropagateToChildren", "true")
    link(prev_exec, ik + ".ExecuteContext")
    prev_exec = ik + ".ExecuteContext"

unreal.BlueprintEditorLibrary.compile_blueprint(bp) if hasattr(unreal, "BlueprintEditorLibrary") else None
bp.recompile_vm()
eal.save_loaded_asset(bp)
log.append("OK nodes=%d" % len(lib.get_nodes()))
open(unreal.Paths.project_saved_dir() + "build_rin06_procwalk.txt", "w", encoding="utf-8").write("\n".join(log))
