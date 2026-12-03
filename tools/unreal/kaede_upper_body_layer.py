# r23: カエデのアニメ BP（RTG_ABP_Unarmed）を、歩きながら攻撃できる形にする（Layered Blend per Bone）
#   前: Main States（移動・ジャンプ）→ スロット（モンタージュ）→ 足の Control Rig → 出力。攻撃のモンタージュは全身を上書きし、足が止まった
#   後: Main States → キャッシュ「Main」
#       ボーン毎のレイヤードブレンド: 下地 = Main、上に重ねる = スロット（中身は Main）。spine_01 から上だけスロット（攻撃）を使う
#       → 下半身は歩き・走りのまま、上半身だけ振る。モンタージュが流れていなければスロットは Main をそのまま通すので、見た目は前と同じ
#   上半身の回転はメッシュ空間で混ぜる（腰の向きがずれても腕の向きが崩れない）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/kaede_upper_body_layer.py
#   2 回流さない（作り直すときは retarget_kaede.py からやり直し、kaede_foot_ik_off.py → fix_kaede_blendspace.py → これ）
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

P = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/RTG_ABP_Unarmed"
bp = unreal.load_asset(P)
g = unreal.load_object(None, P + ".RTG_ABP_Unarmed:AnimGraph")
log = []


def node(name):
    return unreal.find_object(None, "%s.RTG_ABP_Unarmed:AnimGraph.%s" % (P, name))


def pin(n, name, out=False):
    info = B._get_node_info(n)
    for p in (info.output_pins if out else info.input_pins):
        if str(p.name) == name:
            return p.pin_id
    raise RuntimeError("pin %s not found on %s: %s" % (name, n.get_name(), [str(p.name) for p in (info.output_pins if out else info.input_pins)]))


if any(n.get_class().get_name() == "AnimGraphNode_LayeredBoneBlend" for n in B.find_nodes(g)):
    raise RuntimeError("もうレイヤードブレンドがある（2 回流さない）")

sm1, slot, cr = node("AnimGraphNode_StateMachine_1"), node("AnimGraphNode_Slot_0"), node("AnimGraphNode_ControlRig_0")
# 1. Main States をキャッシュ「Main」に
for a, b in ((pin(sm1, "Pose", True), pin(slot, "Source")), (pin(slot, "Pose", True), pin(cr, "Source"))):
    try:
        B.break_pins(a, b)
    except Exception as e:   # もう外れていれば何もしない
        log.append("break: %s" % e)
save = B.create_node(g, "Animation|CachedPoses|新規保存のキャッシュされたポーズ...", unreal.IntPoint(-900, 500))
save.set_editor_property("cache_name", "Main")
B.connect_pins(pin(sm1, "Pose", True), pin(save, "Pose"))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
# 2. キャッシュを 2 か所で使う（下地と、スロットの中身）
use_a = B.create_node(g, "Animation|CachedPoses|キャッシュしたポーズを使用'Main'", unreal.IntPoint(-700, 150))
use_b = B.create_node(g, "Animation|CachedPoses|キャッシュしたポーズを使用'Main'", unreal.IntPoint(-700, 300))
B.connect_pins(pin(use_b, "Pose", True), pin(slot, "Source"))
# 3. ボーン毎のレイヤードブレンド
lb = B.create_node(g, "Animation|Blends|ボーン毎のレイヤードブレンド", unreal.IntPoint(-250, 150))
info = B._get_node_info(lb)
log.append("layered pins in=%s out=%s" % ([str(p.name) for p in info.input_pins], [str(p.name) for p in info.output_pins]))
ins = [p for p in info.input_pins]
base = [p for p in ins if "Base" in str(p.name)][0]
blend = [p for p in ins if "Blend Poses" in str(p.name) or "BlendPoses" in str(p.name)][0]
B.connect_pins(pin(use_a, "Pose", True), base.pin_id)
B.connect_pins(pin(slot, "Pose", True), blend.pin_id)
B.connect_pins(pin(lb, "Pose", True), pin(cr, "Source"))
# 4. spine_01 から上を上に重ねる
an = lb.get_editor_property("node")
f = unreal.BranchFilter()
f.set_editor_property("bone_name", "spine_01")
f.set_editor_property("blend_depth", 0)
ib = unreal.InputBlendPose()
ib.set_editor_property("branch_filters", [f])
an.set_editor_property("layer_setup", [ib])
an.set_editor_property("mesh_space_rotation_blend", True)
lb.set_editor_property("node", an)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(P, False)
for n in B.find_nodes(g):
    i = B._get_node_info(n)
    log.append("%s in=%s" % (n.get_name(), [(str(p.name), [x.node.get_name() for x in p.connected_pins]) for p in i.input_pins]))
open(unreal.Paths.project_saved_dir() + "kaede_upper_body_layer.txt", "w", encoding="utf-8").write("\n".join(log))
