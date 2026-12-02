# プレイ中に 4 時代を順に切り替え、今の時代でないアクタ（タグ Era_<時代>）が見えていないか・当たり判定が残っていないかを数える（2026-12-02 r14）
# 結果は Saved/era_visibility.txt。プレイ中に: python tools/unreal/run_in_editor.py tools/unreal/check_era_visibility.py
import os
import unreal

ERAS = ["Past", "Present", "Future", "Ruins"]
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
em = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor) if a.get_class().get_name().startswith("BP_EraManager")][0]
actors = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
out = []
for i, era in enumerate(ERAS):
    em.call_method("SetEra", (i,))
    vis_other = col_other = vis_own = 0
    bad = []
    for a in actors:
        tags = [str(t) for t in a.tags]
        e = next((t[4:] for t in tags if t.startswith("Era_")), None)
        if e is None:
            continue
        hidden = a.get_editor_property("hidden")
        col = a.get_actor_enable_collision()
        if e == era:
            vis_own += 0 if hidden else 1
        else:
            if not hidden:
                vis_other += 1
                bad.append(a.get_actor_label())
            if col and "NoCollision" not in tags:
                col_other += 1
    out.append("%s: own visible %d, other eras visible %d, other eras with collision %d %s" % (era, vis_own, vis_other, col_other, bad[:5]))
em.call_method("SetEra", (1,))
open(os.path.join(unreal.Paths.project_saved_dir(), "era_visibility.txt"), "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
