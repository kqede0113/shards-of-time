# 仮ボイスを VOICEVOX で作る（tools/voice/lines.json の台本から Art/Audio/Voice/VO_<id>.wav）
#
# 先に VOICEVOX のエンジンを立てておく（この PC の場合）:
#   %LOCALAPPDATA%\Programs\VOICEVOX\vv-engine\run.exe --host 127.0.0.1 --port 50021
# 使い方（リポジトリ直下で）: python tools/voice/make_voices.py   （一部だけ: VOICE_ONLY=suzune_05 python tools/voice/make_voices.py）
#
# 調声の方針（楓さんの指定）: イントネーションと間（休止）を中心に
#   - intonation … 抑揚の大きさ（VOICEVOX の intonationScale）
#   - pause      … 読点「、」の間の長さの倍率（pauseLengthScale）。「、、」と重ねるとさらに長い間になる
#   - pre / post … 声の前後の無音（秒）。字幕の「……」は前の無音で表す
#   - speed / pitch / volume … 話速、高さ（番人はめたんを低め・遅めにする）
# 後加工:
#   - guardian … 少しこもらせる（未来のカエデ。正体が分かりすぎない程度に）
#   - crystal  … 残響を乗せる（廃墟の声の結晶。docs の「廃墟の声の結晶は残響を乗せる」）
# クレジット: VOICEVOX:四国めたん、VOICEVOX:冥鳴ひまり（docs/クレジット.md）
import io
import json
import os
import urllib.parse
import urllib.request
import wave

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "Audio", "Voice")
HOST = "http://127.0.0.1:50021"
os.makedirs(OUT, exist_ok=True)
spec = json.load(open(os.path.join(os.path.dirname(__file__), "lines.json"), encoding="utf-8"))
SPEAKER = spec["_話者"]
BASE = spec["_人ごとの既定"]


def post(path, params, body=None):
    url = HOST + path + "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode("utf-8") if body is not None else b""
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req).read()


def read_wav(b):
    w = wave.open(io.BytesIO(b))
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    return x, sr


def write_wav(path, x, sr):
    y = np.clip(x, -1.0, 1.0)
    w = wave.open(path, "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes((y * 32767).astype(np.int16).tobytes())
    w.close()


def lowpass(x, a):
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = acc + a * (v - acc)
        y[i] = acc
    return y


def reverb(x, sr):
    out = np.concatenate([x, np.zeros(int(sr * 1.6), dtype=np.float32)])
    for delay, gain in ((0.045, 0.35), (0.09, 0.28), (0.15, 0.22), (0.23, 0.16), (0.33, 0.12), (0.47, 0.08), (0.62, 0.05)):
        d = int(sr * delay)
        out[d:d + len(x)] += x * gain
    return out * 0.8


done = []
ONLY = [x for x in os.environ.get("VOICE_ONLY", "").split(",") if x]   # 2026-12-03: 一部だけ作る（例 VOICE_ONLY=suzune_05）
for ln in spec["lines"]:
    if ONLY and ln["id"] not in ONLY:
        continue
    p = dict(BASE[ln["who"]])
    p.update({k: v for k, v in ln.items() if k in ("speed", "pitch", "intonation", "volume", "pause", "pre", "post_sil")})
    q = json.loads(post("/audio_query", {"text": ln["read"], "speaker": SPEAKER[ln["who"]]}))
    q["speedScale"] = p.get("speed", 1.0)
    q["pitchScale"] = p.get("pitch", 0.0)
    q["intonationScale"] = p.get("intonation", 1.0)
    q["volumeScale"] = p.get("volume", 1.0)
    q["pauseLengthScale"] = p.get("pause", 1.0)
    q["prePhonemeLength"] = 0.1 + p.get("pre", 0.0)
    q["postPhonemeLength"] = 0.25
    wav = post("/synthesis", {"speaker": SPEAKER[ln["who"]]}, q)
    x, sr = read_wav(wav)
    post_fx = ln.get("post", BASE[ln["who"]].get("post"))
    if post_fx == "guardian":
        x = 0.7 * x + 0.3 * lowpass(x, 0.25)
    elif post_fx == "crystal":
        x = reverb(lowpass(x, 0.55), sr)
    write_wav(os.path.join(OUT, "VO_%s.wav" % ln["id"]), x, sr)
    done.append("%s %.2fs" % (ln["id"], len(x) / sr))
print("\n".join(done))
