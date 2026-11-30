# プレイ中の状態を Saved/debug_pie.txt に書き出す（進行役の段階、HUD の有無、時代）
import os
import unreal

out = []
world = unreal.EditorLevelLibrary.get_game_world()
if world is None:
    out.append("no game world")
else:
    ws = []
    for w in ws:
        out.append("  in viewport: %s" % w.is_in_viewport())
        for n in ("EraText", "ObjectiveText", "SubtitleText", "HintText"):
            try:
                tb = w.get_editor_property(n)
                out.append("  %s = %s" % (n, tb.get_text()))
            except Exception as e:
                out.append("  %s ERR %s" % (n, e))
    dcls = unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C")
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, dcls):
        for p in ("Stage", "StageTime", "HUD", "EraMgr", "Rin", "Suzune"):
            try:
                out.append("director %s = %s" % (p, a.get_editor_property(p)))
            except Exception as e:
                out.append("director %s ERR %s" % (p, e))
        try:
            w = a.get_editor_property("HUD")
            if w:
                out.append("  hud in viewport: %s visible: %s" % (w.is_in_viewport(), w.get_visibility()))
                for n in ("EraText", "ObjectiveText", "SubtitleText", "HintText"):
                    tb = w.get_editor_property(n)
                    out.append("  %s = %s" % (n, tb.get_text() if tb else None))
        except Exception as e:
            out.append("hud ERR %s" % e)
    ecls = unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C")
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, ecls):
        out.append("era=%s can=%s planted=%s" % (a.get_editor_property("CurrentEra"), a.get_editor_property("bCanSwitchEra"), a.get_editor_property("bSaplingPlanted")))
    pc = unreal.GameplayStatics.get_player_character(world, 0)
    out.append("player at %s" % (pc.get_actor_location() if pc else None))
with open(os.path.join(unreal.Paths.project_saved_dir(), "debug_pie.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(str(x) for x in out))
