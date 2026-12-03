# 雑魚敵「錆びた衛兵」のアニメ（2026-12-03）。骨はマネキンと同じ（SK_Mannequin）なので、UE 同梱のマネキンのアニメ（無料）をそのまま使う
#   - 歩き・走り: マネキンの BS_Idle_Walk_Run（歩き 300・走り 600 = アニメのルートが進む速さ）。歩きの範囲は再生の速さで合わせる（EventGraph）
#   - モンタージュ: 攻撃 AM_Guard_Attack（MM_Attack_01）、被弾 AM_Guard_Hit（MM_Death_Back_01 の最初の 0.32 秒だけ流す。BP_Enemy.EndHitReact）、やられ AM_Guard_Death（MM_Death_Front_01）
#       無料の被弾のアニメ（Rifle/HitReact）は加算用で、モンタージュでそのまま流すと姿勢が崩れた
#   - ABP_EnemyGuard: AnimGraph = BS_Idle_Walk_Run（Y = BSSpeed、PlayRate = BSRate）→ スロット DefaultSlot → 出力
#       MoveSpeed は EventGraph（tools/unreal/finale_graphs/ABP_EnemyGuard.EventGraph.lisp）で、持ち主の位置の前のコマからの水平の変化 ÷ 時間をなめらかにした値（敵は SetActorLocation で動くので、移動の部品の速度は使えない）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_enemy_guard_anim.py
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/ShardsOfTime/Characters/Enemy"
skel = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
A = "/Game/Characters/Mannequins/Anims/"
log = []

# ブレンドスペース: マネキンの BS_Idle_Walk_Run をそのまま使う（ABP_EnemyGuard の AnimGraph）。
#   Python で新しく作ったブレンドスペースは、中の格子が作られずに何も出さなかった（骨が原点に潰れた）
# モンタージュ
for name, anim in (("AM_Guard_Attack", "Unarmed/Attack/MM_Attack_01"), ("AM_Guard_Hit", "Death/MM_Death_Back_01"), ("AM_Guard_Death", "Death/MM_Death_Front_01")):
    p = DIR + "/" + name
    if eal.does_asset_exist(p) and unreal.load_asset(p).get_editor_property("slot_anim_tracks")[0].get_editor_property("anim_track").get_editor_property("anim_segments")[0].get_editor_property("anim_reference").get_name() != anim.split("/")[-1]:
        eal.delete_asset(p)
    if not eal.does_asset_exist(p):
        f = unreal.AnimMontageFactory()
        f.set_editor_property("source_animation", unreal.load_asset(A + anim))
        at.create_asset(name, DIR, unreal.AnimMontage, f)
        eal.save_asset(p, False)   # 作っただけでは保存されず、エディタを閉じると消えた
    log.append("montage %s len %.2f" % (name, unreal.load_asset(p).get_play_length()))

# アニメ BP
P = DIR + "/ABP_EnemyGuard"
if not eal.does_asset_exist(P):
    f = unreal.AnimBlueprintFactory()
    f.set_editor_property("target_skeleton", skel)
    f.set_editor_property("parent_class", unreal.AnimInstance)
    at.create_asset("ABP_EnemyGuard", DIR, unreal.AnimBlueprint, f)
abp = unreal.load_asset(P)
names = [str(v) for v in B.list_variables(abp)]
for n in ("MoveSpeed", "LastLocX", "LastLocY", "BSSpeed", "BSRate"):   # Speed という名前は別のノード（風の SetSpeed）と取り違えられる
    if n not in names:
        B.add_variable(abp, n, "float")
g = unreal.load_object(None, P + ".ABP_EnemyGuard:AnimGraph")


def pin(n, name, out=False):
    info = B._get_node_info(n)
    for p in (info.output_pins if out else info.input_pins):
        if str(p.name) == name:
            return p.pin_id
    raise RuntimeError("pin %s on %s: %s" % (name, n.get_name(), [str(p.name) for p in (info.output_pins if out else info.input_pins)]))


nodes = {n.get_class().get_name(): n for n in B.find_nodes(g)}
if "AnimGraphNode_BlendSpacePlayer" not in nodes:
    import json
    from editor_toolset.toolsets.object import ObjectTools
    bsn = B.create_node(g, "アニメーション|ブレンドスペース|ブレンドスペースプレイヤー'BS_Idle_Walk_Run'", unreal.IntPoint(-700, 0))
    slot = B.create_node(g, [t for t in B.find_node_types(g, "DefaultSlot", [])][0], unreal.IntPoint(-350, 0))
    # 再生の速さ（PlayRate）をピンに出す
    sp = json.loads(ObjectTools.get_properties(bsn, ["ShowPinForProperties"]))
    for e in sp["ShowPinForProperties"]:
        if e["propertyName"] == "PlayRate":
            e["bShowPin"] = True
    ObjectTools.set_properties(bsn, json.dumps(sp))
    vs = B.create_node(g, "変数|デフォルト|BSSpeedを取得", unreal.IntPoint(-950, 60))
    vr = B.create_node(g, "変数|デフォルト|BSRateを取得", unreal.IntPoint(-950, 160))
    B.connect_pins(pin(vs, "BSSpeed", True), pin(bsn, "Y"))
    B.connect_pins(pin(vr, "BSRate", True), pin(bsn, "PlayRate"))
    B.connect_pins(pin(bsn, "Pose", True), pin(slot, "Source"))
    B.connect_pins(pin(slot, "Pose", True), pin(nodes["AnimGraphNode_Root"], "Result"))
unreal.BlueprintEditorLibrary.compile_blueprint(abp)
eal.save_loaded_asset(abp)
for n in B.find_nodes(g):
    i = B._get_node_info(n)
    log.append("%s in=%s" % (n.get_name(), [(str(p.name), [x.node.get_name() for x in p.connected_pins]) for p in i.input_pins]))
open(unreal.Paths.project_saved_dir() + "setup_enemy_guard_anim.txt", "w", encoding="utf-8").write("\n".join(log))
