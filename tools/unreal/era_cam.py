# 見直しの写真用: 進行役（Director）と HUD を止め、時代を直接決めてから、Saved/cam.txt の位置と向きにする（2026-12-02）
#   cam.sh は時代を SwitchEra で回すので、物語の初め（時代を切り替えられない間）や事故の光の演出と重なると、違う時代や白い画面が写った
#   Saved/era_cam.txt: "era x y z yaw pitch"（era 0 過去 / 1 現代 / 2 未来 / 3 廃墟）
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
era, x, y, z, yaw, pitch = open(os.path.join(unreal.Paths.project_saved_dir(), "era_cam.txt")).read().split()
for d in unreal.GameplayStatics.get_all_actors_with_tag(w, "Director"):
    d.set_actor_tick_enabled(False)
    hud = d.get_editor_property("HUD")
    if hud:
        hud.remove_from_parent()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    if a.get_class().get_name().startswith("BP_EraManager"):
        a.call_method("SetEra", (int(era),))
open(os.path.join(unreal.Paths.project_saved_dir(), "cam.txt"), "w").write("-1 %s %s %s %s %s" % (x, y, z, yaw, pitch))
