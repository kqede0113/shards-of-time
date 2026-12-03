# 単体起動（-game）またはプレイ中に、イベントムービー（BP_EventMovie）の再生の状態を読む（スキップの確かめ用、2026-12-03）
#   結果は Saved/movie_probe.txt に足す: ゲームの秒、再生中か、カメラ（ビューターゲット）、移動・視点の入力が止まっているか
import os
import unreal

game = None
for wd in unreal.ObjectIterator(unreal.World):
    if wd.get_name() != "Default__World" and unreal.GameplayStatics.get_player_character(wd, 0):
        game = wd
em = [d for d in unreal.GameplayStatics.get_all_actors_of_class(game, unreal.Actor) if d.get_class().get_name().startswith("BP_EventMovie")][0]
pc = unreal.GameplayStatics.get_player_controller(game, 0)
vt = pc.get_view_target()
sp = em.get_editor_property("SeqPlayer")
line = "t %.1f playing %s seqtime %s view %s moveIgnored %s lookIgnored %s" % (
    unreal.GameplayStatics.get_time_seconds(game), em.get_editor_property("Playing"),
    ("%.2f" % sp.get_current_time().time.frame_number.value) if sp else None,
    vt.get_name() if vt else None, pc.is_move_input_ignored(), pc.is_look_input_ignored())
open(os.path.join(unreal.Paths.project_saved_dir(), "movie_probe.txt"), "a").write(line + "\n")
