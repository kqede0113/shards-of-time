# 古い仮の遠景（SM_Ruins_Skyline / SM_Future_Skyline / SM_Ruins_Wasteland）、古い平らな地面（CommonGround）、古い見えない壁（Bound_*）を隠して保存する（r19）
#   import_world.py でも隠しているが、エディタを再起動したら戻っていた（外部アクタのパッケージが保存されていなかった）。ここで隠して、レベルごと保存する
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/hide_old_skylines.py （PIE は止めておく）
import unreal
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
n = 0
for a in sub.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and \
            a.static_mesh_component.static_mesh.get_name() in ("SM_Ruins_Wasteland", "SM_Ruins_Skyline", "SM_Future_Skyline"):
        a.modify()
        a.tags = []
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        a.set_is_temporarily_hidden_in_editor(True)
        a.mark_package_dirty() if hasattr(a, "mark_package_dirty") else None
        n += 1
# 段々の街を塞ぐ古い平らな地面（r13 から隠している）と、古い見えない壁（r14 から隠している）も同じく戻っていた
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "SM_Common_Ground" or lab.startswith("CommonGround_"):
        a.modify()
        a.tags = []   # 時代のタグが残ると、時代の切り替え（ApplyEra）でまた見える
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        a.set_is_temporarily_hidden_in_editor(True)
        n += 1
    elif lab.startswith("Bound_"):
        a.modify()
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        n += 1
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("hidden old skylines", n)
