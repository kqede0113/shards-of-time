# 後半のディレクターの段階と経過時間を直接変える（字幕の見直しの写真用）。Saved/set_stage.txt に "<段階> <時間>"
import os
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
s, t = open(os.path.join(unreal.Paths.project_saved_dir(), "set_stage.txt")).read().split()
fd = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_FinaleDirector.BP_FinaleDirector_C"))[0]
fd.set_editor_property("Stage", int(s))
fd.set_editor_property("StageTime", float(t))
