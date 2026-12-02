# 現代の時計台を Tripo の塔（SM_TP_Present_ClockTower、文字盤は南 = -X の面）に替えたので、針の BP（Clock_PresentTower、タグ PresentClock）を
# テクスチャの文字盤に重ねる（2026-12-02）。位置と大きさは Saved/present_clock.txt（x z scale）で微調整できる
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/align_present_clock.py （PIE は止めておく）
import os
import unreal

x, z, sc = -505.0, 2320.0, 2.0
try:
    x, z, sc = [float(v) for v in open(os.path.join(unreal.Paths.project_saved_dir(), "present_clock.txt")).read().split()]
except Exception:
    pass
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in sub.get_all_level_actors():
    if a.get_actor_label() == "Clock_PresentTower":
        a.set_actor_location(unreal.Vector(x, 0, z), False, False)
        a.set_actor_scale3d(unreal.Vector(1.0, sc, sc))
        print("moved", a.get_actor_location(), sc)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
