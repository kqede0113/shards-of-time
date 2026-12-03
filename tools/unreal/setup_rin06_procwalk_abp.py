# r23: RIN-06 の手続き的な脚運びを、アニメ BP（ABP_Rin06）で載せる
#   AnimGraph: 再生「MM_Idle_Rin06」→ Control Rig（CR_Rin06_ProcWalk）→ 出力
#     待機のアニメの姿勢がリグの入力になり、リグは脚（thigh / calf / foot）だけを IK で直す
#   NPC_Rin06 の骨は、単一のアニメ（MM_Idle_Rin06）から、この ABP に切り替える
#   最初は Control Rig コンポーネントで載せた（setup_rin06_procwalk.py）が、リグの全部の骨（古いスケルトンの基準ポーズ）を毎コマ書き戻し、
#   待機のアニメが消えて脚が開いた形に崩れたので、コンポーネントは外す
# リグを作る: build_rin06_procwalk.py、行き来: setup_rin06_procwalk.py（タグ Pacer と BP_Pacer）。そのあとこれ
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_rin06_procwalk_abp.py
import warnings

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

warnings.filterwarnings("ignore")   # 非推奨の警告（ControlRigClass など）を止める
P = "/Game/ShardsOfTime/Characters/NPC/ABP_Rin06"
mesh = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/SK_Rin06")
cr = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/CR_Rin06_ProcWalk")
log = []
if not unreal.EditorAssetLibrary.does_asset_exist(P):
    f = unreal.AnimBlueprintFactory()
    f.set_editor_property("target_skeleton", mesh.skeleton)
    f.set_editor_property("parent_class", unreal.AnimInstance)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("ABP_Rin06", "/Game/ShardsOfTime/Characters/NPC", unreal.AnimBlueprint, f)
bp = unreal.load_asset(P)
g = unreal.load_object(None, P + ".ABP_Rin06:AnimGraph")
nodes = {n.get_class().get_name(): n for n in B.find_nodes(g)}


def pin(n, name, out=False):
    info = B._get_node_info(n)
    for p in (info.output_pins if out else info.input_pins):
        if str(p.name) == name:
            return p.pin_id
    raise RuntimeError("pin %s on %s: %s" % (name, n.get_name(), [str(p.name) for p in (info.output_pins if out else info.input_pins)]))


root = nodes["AnimGraphNode_Root"]
seq = nodes.get("AnimGraphNode_SequencePlayer") or B.create_node(g, "アニメーション|シーケンス|再生「MM_Idle_Rin06」", unreal.IntPoint(-700, 0))
crn = nodes.get("AnimGraphNode_ControlRig") or B.create_node(g, "Misc.|コントロールリグ", unreal.IntPoint(-300, 0))
# リグの指定は Node.controlRigAssetReference.blueprintRigClass（UE 5.8。古い ControlRigClass は Python から書くと非推奨のエラーになる）
from editor_toolset.toolsets.object import ObjectTools  # noqa: E402
ObjectTools.set_properties(crn, '{"Node":{"controlRigAssetReference":{"blueprintRigClass":"%s","controlRigAsset":"None"}}}' % cr.generated_class().get_path_name())
for a, b in ((pin(seq, "Pose", True), pin(crn, "Source")), (pin(crn, "Pose", True), pin(root, "Result"))):
    try:
        B.connect_pins(a, b)
    except Exception as e:
        log.append("connect: %s" % e)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(P, False)

# NPC_Rin06 を ABP に切り替え、Control Rig コンポーネントを外す
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
so = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
for a in sub.get_all_level_actors():
    if a.get_actor_label() == "NPC_Rin06":
        a.modify()
        skc = a.get_components_by_class(unreal.SkeletalMeshComponent)[0]
        skc.set_animation_mode(unreal.AnimationMode.ANIMATION_BLUEPRINT)
        skc.set_editor_property("anim_class", bp.generated_class())   # set_anim_instance_class はエディタでは残らない
        handles = so.k2_gather_subobject_data_for_instance(a)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        dels = [h for h in handles if isinstance(lib.get_object(lib.get_data(h)), unreal.ControlRigComponent)]
        if dels:
            n = so.delete_subobjects(handles[0], dels, None)
            log.append("removed control rig component: %s" % n)
        log.append("rin06 anim mode %s class %s comps %s" % (skc.get_animation_mode(), skc.get_editor_property("anim_class"), [c.get_name() for c in a.get_components_by_class(unreal.ActorComponent)]))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
for n in B.find_nodes(g):
    i = B._get_node_info(n)
    log.append("%s in=%s" % (n.get_name(), [(str(p.name), [x.node.get_name() for x in p.connected_pins]) for p in i.input_pins]))
open(unreal.Paths.project_saved_dir() + "setup_rin06_procwalk_abp.txt", "w", encoding="utf-8").write("\n".join(log))
