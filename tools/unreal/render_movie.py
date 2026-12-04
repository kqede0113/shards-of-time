# イベントムービーを Movie Render Queue（MRQ）で書き出す（2026-12-03、docs/イベントムービー.md）
#   Saved/render_movie_cfg.txt: "<Level Sequence のパス> <名前> [幅 高さ]"。PNG の連番を Saved/MovieRenders/<名前>/ に出す
#   mp4 にするのは tools/unreal/render_movie.sh（ffmpeg）。マップは L_TowerStreet（ゲームとして動かして撮る = PIE の実行）
import os

import unreal

S = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
cfg = open(os.path.join(S, "render_movie_cfg.txt")).read().split()
seq_path, name = cfg[0], cfg[1]
w, h = (int(cfg[2]), int(cfg[3])) if len(cfg) >= 4 else (1920, 1080)
out_dir = os.path.join(S, "MovieRenders", name)
sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
q = sub.get_queue()
for j in list(q.get_jobs()):
    q.delete_job(j)
job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
job.job_name = name
job.sequence = unreal.SoftObjectPath(seq_path)
job.map = unreal.SoftObjectPath("/Game/ShardsOfTime/Maps/L_TowerStreet.L_TowerStreet")
c = job.get_configuration()
o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
o.output_directory = unreal.DirectoryPath(out_dir)
o.file_name_format = "f_{frame_number}"
o.output_resolution = unreal.IntPoint(w, h)
o.zero_pad_frame_numbers = 5
o.use_custom_frame_rate = False
c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
aa = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
aa.engine_warm_up_count = 60          # Lumen とストリーミングが落ち着くまで、最初に空回し
aa.render_warm_up_count = 60
aa.use_camera_cut_for_warm_up = False
st = {"done": False, "world": None}


# 撮っている間は、ゲームの進行役（スライスの進行・終盤の進行・イベントムービー）を止める（2026-12-05）
#   止めないと、始めにオープニング（E01）が重なって流れたり、進行役が時代を切り替えたりする。
#   MRQ の PIE のワールドができたら、オープニングを飛ばし、進行役の毎コマの処理を切る（下見の tools と同じやり方）
#   ゲームの鈴音（タグ Follower の NPC_Suzune）とプレイヤーも隠す（2026-12-05。E02 で、消えたはずのリンが倒れたカエデの後ろへ歩いてきていた）
def quiet_directors(dt):
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if not w or st.get("pawn") == w.get_name():
        return
    if st["world"] != w.get_name():
        n = 0
        hid = 0
        for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            cn = d.get_class().get_name()
            if cn.startswith("BP_EventMovie"):
                d.call_method("SkipMovie")
            if cn.startswith(("BP_SliceDirector", "BP_FinaleDirector", "BP_EventMovie")):
                d.set_actor_tick_enabled(False)
                n += 1
            if unreal.Name("Follower") in list(d.tags):
                d.set_actor_hidden_in_game(True)
                hid += 1
        if n:
            st["world"] = w.get_name()
            unreal.log("render_movie: quieted %d directors, hid %d followers in %s" % (n, hid, w.get_name()))
    pw = unreal.GameplayStatics.get_player_pawn(w, 0)
    if pw and st["world"] == w.get_name():       # プレイヤーは少しあとに生まれるので、見つかるまで毎コマ探す
        pw.set_actor_hidden_in_game(True)
        st["pawn"] = w.get_name()
        unreal.log("render_movie: hid player pawn %s" % pw.get_name())


st["tick"] = unreal.register_slate_post_tick_callback(quiet_directors)


def finished(executor, success):
    unreal.unregister_slate_post_tick_callback(st["tick"])
    open(os.path.join(S, "render_movie_done.txt"), "w").write("success %s quieted %s pawn hidden %s" % (success, st["world"], st.get("pawn")))


ex = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
ex.on_executor_finished_delegate.add_callable(finished)
