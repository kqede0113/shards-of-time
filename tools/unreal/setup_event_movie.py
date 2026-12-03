# イベントムービーをゲームの中で再生する BP_EventMovie（2026-12-03、docs/イベントムービー.md）
#   変数 Movie（Level Sequence）を、プレイの始め（0.3 秒後）に 1 回だけ再生する。再生中はカエデの移動と視点の入力を止める
#   左クリックか Esc で飛ばす（最後へ進めて止める）。グラフは tools/unreal/finale_graphs/BP_EventMovie.EventGraph.lisp と .SkipMovie.lisp
#   ほかの Level Sequence がもう動いているとき（MRQ の書き出し中など）は、再生しない
#   L_TowerStreet に 1 つ置き、Movie = LS_OpeningIntro にする
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_event_movie.py
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

eal = unreal.EditorAssetLibrary
P = "/Game/ShardsOfTime/Blueprints/BP_EventMovie"
if not eal.does_asset_exist(P):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_EventMovie", "/Game/ShardsOfTime/Blueprints", unreal.Blueprint, f)
bp = unreal.load_asset(P)
names = [str(v) for v in B.list_variables(bp)]
for n, t in (("Playing", "bool"), ("Started", "bool"), ("T", "float")):
    if n not in names:
        B.add_variable(bp, n, t)
if "Movie" not in names:
    B.add_object_variable(bp, "Movie", unreal.LevelSequence.static_class())
    B.set_variable_instance_editable(bp, "Movie", True)
if "SeqPlayer" not in names:
    B.add_object_variable(bp, "SeqPlayer", unreal.LevelSequencePlayer.static_class())
# 関数 SkipMovie（試しの手順やデバッグから呼ぶ。まだなら始めない、流れていれば最後へ。tools/unreal/skip_event_movie.py）
if "SkipMovie" not in [str(x.get_name()) for x in B.list_graphs(bp)]:
    B.add_function_graph(bp, "SkipMovie")
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_asset(P, False)
log = ["vars %s" % [str(v) for v in B.list_variables(bp)]]
g = unreal.load_object(None, P + ".BP_EventMovie:EventGraph")
for q in ("CreateLevelSequencePlayer", "GoToEndAndStop", "IsPlaying", "WasInputKeyJustPressed", "SetIgnoreMoveInput", "ResetIgnoreMoveInput", "SetIgnoreLookInput", "ResetIgnoreLookInput", "GetAllActorsOfClass", "GetPlayerController", "Play"):
    log.append("%s: %s" % (q, [str(t) for t in B.find_node_types(g, q, [])][:6]))
open(unreal.Paths.project_saved_dir() + "setup_event_movie.txt", "w", encoding="utf-8").write("\n".join(log))

# レベルに置く（1 つだけ）。Movie = LS_OpeningIntro
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls = unreal.load_class(None, P + ".BP_EventMovie_C")
have = [a for a in sub.get_all_level_actors() if a.get_class() == cls]
a = have[0] if have else sub.spawn_actor_from_class(cls, unreal.Vector(-16300, 300, 600), unreal.Rotator(0, 0, 0))
a.set_actor_label("EventMovie_Opening")
a.set_editor_property("Movie", unreal.load_asset("/Game/ShardsOfTime/Cinematics/LS_OpeningIntro"))
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
log.append("placed %s movie %s" % (a.get_actor_label(), a.get_editor_property("Movie")))
log.append(str(B.read_graph_dsl(g))[:3000])
open(unreal.Paths.project_saved_dir() + "setup_event_movie.txt", "w", encoding="utf-8").write("\n".join(log))
