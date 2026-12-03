# r23: RIN-06（NPC_Rin06、未来の広場）を、その場で行き来させる（脚は CR_Rin06_ProcWalk が手続き的に運ぶ）
#   - タグ Pacer を付け、BP_Pacer（tools/unreal/finale_graphs/BP_Pacer.EventGraph.lisp）を 1 つ置く。
#     置いた場所から ±1.5m を sin で行き来（最大 105cm/s、9 秒で 1 往復。端では止まって向きを変える）。
#     BP_FinaleDirector の「RIN-06 から 4.5m 以内」の判定には影響しない幅にしてある
#   - リグを載せるのは setup_rin06_procwalk_abp.py（アニメ BP）。最初は Control Rig コンポーネントで載せたが、
#     リグの骨（古いスケルトンの基準ポーズ）を全部書き戻して崩れたのでやめた（残っていれば外す）
# 順番: build_rin06_procwalk.py → これ → setup_rin06_procwalk_abp.py
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_rin06_procwalk.py
import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "NPC_Rin06":
        a.modify()
        tags = list(a.tags)
        if unreal.Name("Pacer") not in tags:
            tags.append(unreal.Name("Pacer"))
            a.tags = tags
        skc = a.get_components_by_class(unreal.SkeletalMeshComponent)[0]
        skc.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        out.append("rin06: tags %s" % [str(t) for t in a.tags])
    if lab == "Pacer":
        sub.destroy_actor(a)
p = sub.spawn_actor_from_class(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Pacer.BP_Pacer_C"), unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
p.set_actor_label("Pacer")
p.set_folder_path("Slice")
unreal.EditorAssetLibrary.save_asset("/Game/ShardsOfTime/Blueprints/BP_Pacer", False)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("\n".join(out))
