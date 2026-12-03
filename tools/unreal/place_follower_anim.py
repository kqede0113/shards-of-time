# ついてくる鈴音が滑る直し（2026-12-03）
#   BP_SliceDirector は鈴音（NPC_Suzune）の位置だけをプレイヤーの横へ補間して動かし、アニメは待機のまま・向きも変えていなかった（滑って見えた）。
#   BP_FollowerAnim（tools/unreal/finale_graphs/BP_FollowerAnim.EventGraph.lisp）が、タグ Follower のアクタの動きから速さを出し、
#   歩き（MF_Unarmed_Walk_Fwd_Suzune）と待機を切り替え、歩きの速さを移動の速さに合わせ、進む向き（止まるとカエデの方）へ体を回す。
#   このスクリプトは、NPC_Suzune にタグを付け、BP_FollowerAnim をレベルに 1 つ置いて保存する
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/place_follower_anim.py
import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "NPC_Suzune":
        a.modify()   # 外部アクタのパッケージを変更ありにする（しないとタグが保存されない）
        tags = list(a.tags)
        if unreal.Name("Follower") not in tags:
            tags.append(unreal.Name("Follower"))
            a.tags = tags
        a.root_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        out.append("tagged %s mobility %s" % (lab, a.root_component.get_editor_property("mobility")))
    if lab == "FollowerAnim":
        sub.destroy_actor(a)
cls = unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_FollowerAnim.BP_FollowerAnim_C")
f = sub.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
f.set_actor_label("FollowerAnim")
f.set_folder_path("Slice")
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)   # 外部アクタ（One File Per Actor）も保存する
unreal.EditorAssetLibrary.save_asset("/Game/ShardsOfTime/Blueprints/BP_FollowerAnim", False)
print("\n".join(out))
