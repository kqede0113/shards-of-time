# イベントムービーの mp4 に、シーケンスの音を重ねる（2026-12-05）
#   export_sequence_audio.py が書いた Saved/MovieRenders/<名前>_audio.json を読み、元の wav（/Game/ShardsOfTime/Audio/X/Y → Art/Audio/X/Y.wav）を
#   始めの時刻へずらし、音量のキーを折れ線でかけ、くり返しはセクションの長さまで回して、ffmpeg で 1 本にまとめる
# 使い方（リポジトリ直下で）: python tools/unreal/mix_sequence_audio.py <名前>
#   Saved/Screenshots/review_20261203/movie_<名前>.mp4 に音を入れて置き換える（映像はそのまま）
import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FF = r"C:\Program Files\ffmpeg-8.1.2-essentials_build\ffmpeg-8.1.2-essentials_build\bin\ffmpeg.exe"
name = sys.argv[1]
cfg = json.load(open(os.path.join(REPO, "Saved", "MovieRenders", name + "_audio.json"), encoding="utf-8"))
mp4 = os.path.join(REPO, "Saved", "Screenshots", "review_20261203", "movie_%s.mp4" % name)
tmp = mp4[:-4] + "_mix.mp4"


def envelope(keys):
    """[(秒, 音量)] → ffmpeg の式（t はその音の中の秒）。キーの外は端の値"""
    if not keys:
        return "1"
    expr = "%.4f" % keys[-1][1]
    for (ta, va), (tb, vb) in reversed(list(zip(keys, keys[1:]))):
        if tb - ta < 1e-6:
            continue
        expr = "if(lt(t,%.4f),%.4f+(%.4f)*(t-%.4f)/%.4f,%s)" % (tb, va, vb - va, ta, tb - ta, expr)
    return "if(lt(t,%.4f),%.4f,%s)" % (keys[0][0], keys[0][1], expr)


inputs, chains, labels = [], [], []
for c in cfg["cues"]:
    rel = c["sound"].replace("/Game/ShardsOfTime/Audio/", "")
    wav = os.path.join(REPO, "Art", "Audio", *rel.split("/")) + ".wav"
    if not os.path.exists(wav):
        print("元の音が見つからない:", wav)
        continue
    if c["loop"]:
        inputs += ["-stream_loop", "-1"]
    inputs += ["-i", wav]
    idx = len(labels) + 1          # 0 番は映像
    dur = c["t1"] - c["t0"]
    keys = [(t - c["t0"], v) for t, v in c["volume"]]
    ms = max(0, int(round(c["t0"] * 1000)))
    chains.append("[%d:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
                  "volume='%s':eval=frame,adelay=%d|%d[a%d]" % (idx, dur, envelope(keys), ms, ms, idx))
    labels.append("[a%d]" % idx)
    print("%-45s %6.2f-%6.2f loop=%s keys=%d" % (rel, c["t0"], c["t1"], c["loop"], len(keys)))
if not labels:
    sys.exit("重ねる音がない")
chains.append("%samix=inputs=%d:normalize=0:duration=longest,atrim=0:%.3f[aout]" % ("".join(labels), len(labels), cfg["length"]))
cmd = [FF, "-y", "-loglevel", "error", "-i", mp4] + inputs + [
    "-filter_complex", ";".join(chains), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", tmp]
subprocess.run(cmd, check=True)
os.replace(tmp, mp4)
print("音を重ねた:", mp4)
