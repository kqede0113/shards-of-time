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
st = {"done": False}


def finished(executor, success):
    open(os.path.join(S, "render_movie_done.txt"), "w").write("success %s" % success)


ex = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
ex.on_executor_finished_delegate.add_callable(finished)
