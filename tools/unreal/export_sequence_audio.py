# イベントムービーの音の段取りを書き出す（2026-12-05）。MRQ の PIE では音を書き出せないので、mp4 には後から重ねる
#   Saved/render_movie_cfg.txt（render_movie.sh が書く）のシーケンスから、音のトラックの各セクションの
#   音（/Game/...）・始め・終わり・くり返し・音量のキー（秒）を Saved/MovieRenders/<名前>_audio.json に書く
#   重ねるのは tools/unreal/mix_sequence_audio.py（元の wav は Art/Audio/...）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/export_sequence_audio.py（render_movie.sh が呼ぶ）
import json
import os

import unreal

S = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
cfg = open(os.path.join(S, "render_movie_cfg.txt")).read().split()
seq_path, name = cfg[0], cfg[1]
seq = unreal.load_asset(seq_path.split(".")[0])
rate = seq.get_display_rate()
fps = rate.numerator / float(rate.denominator)
start = seq.get_playback_start()


def key_frame(k):
    tm = k.get_time()
    return tm.frame_number.value if hasattr(tm, "frame_number") else tm.value


cues = []
for tr in seq.find_tracks_by_type(unreal.MovieSceneAudioTrack):
    for sec in tr.get_sections():
        snd = sec.get_sound()
        if not snd:
            continue
        vol = []
        for ch in sec.get_all_channels():
            if "Volume" in str(ch.get_name()):
                vol = [((key_frame(k) - start) / fps, k.get_value()) for k in ch.get_keys()]
        try:
            loop = bool(sec.get_editor_property("looping"))
        except Exception:
            loop = False
        cues.append({"sound": snd.get_path_name().split(".")[0], "t0": (sec.get_start_frame() - start) / fps,
                     "t1": (sec.get_end_frame() - start) / fps, "loop": loop, "volume": sorted(vol)})
os.makedirs(os.path.join(S, "MovieRenders"), exist_ok=True)
p = os.path.join(S, "MovieRenders", name + "_audio.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump({"sequence": seq_path, "length": (seq.get_playback_end() - start) / fps, "cues": cues}, f, indent=1, ensure_ascii=False)
print("audio cues", len(cues), "->", p)
