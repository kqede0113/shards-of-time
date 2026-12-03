# レベルシーケンスの絵を、プレイ中に時刻を指定して確かめる（MRQ の前の、構図の下見。2026-12-03）
#   Saved/seq_shot_cfg.txt: "<シーケンスのパス> <秒>"。はじめの 1 回でプレイヤーを作り、あとは時刻へ飛んで止める。そのあと HighResShot を撮る
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
path, t = open(unreal.Paths.project_saved_dir() + "seq_shot_cfg.txt").read().split()
t = float(t)
st = getattr(unreal, "_seq_shot_state", None)
if st is None or st.get("world") != w.get_name() or st.get("path") != path:
    for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        n = d.get_class().get_name()
        if n.startswith("BP_SliceDirector") or n.startswith("BP_FinaleDirector") or n.startswith("BP_EventMovie"):
            d.set_actor_tick_enabled(False)
    seq = unreal.load_asset(path)
    player, actor = unreal.LevelSequencePlayer.create_level_sequence_player(w, seq, unreal.MovieSceneSequencePlaybackSettings())
    player.play()
    st = {"world": w.get_name(), "path": path, "player": player}
    unreal._seq_shot_state = st
p = st["player"]
fps = 60
params = unreal.MovieSceneSequencePlaybackParams()
params.set_editor_property("frame", unreal.FrameTime(unreal.FrameNumber(int(t * fps))))
params.set_editor_property("position_type", unreal.MovieScenePositionType.FRAME)
params.set_editor_property("update_method", unreal.UpdatePositionMethod.JUMP)
p.set_playback_position(params)
p.pause()
