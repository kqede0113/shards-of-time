# 刻のカケラ: 通しプレイ用の効果音を合成して書き出す（外部の音源は使わない。自作なのでライセンスの問題なし）
#   Art/Audio/SFX/SFX_Bell.wav        … 手で鳴らす鐘（廃墟の三つの鐘、過去の鐘つきの鐘の呼び声）。打ってから 5 秒ほど響く
#   Art/Audio/SFX/SFX_TimeSignal.wav  … 6時を告げる時報（真エンドで、止まってから初めて鳴る）。短いチャイムのあとに鐘を 6 回
# 鐘の音は、教会の鐘の倍音の比（ハム 0.5、プライム 1、短三度 1.2、五度 1.5、ノミナル 2、…）を、減衰の速さを変えて足したもの
# リポジトリ直下で: python tools/audio/make_story_sfx.py
import math
import os
import random
import struct
import wave

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "Art", "Audio", "SFX"))

# (倍音の比, 大きさ, 減衰の時定数 秒)
PARTIALS = [(0.5, 0.55, 3.2), (1.0, 0.75, 2.4), (1.19, 0.45, 1.8), (1.5, 0.30, 1.4), (2.0, 0.65, 1.6),
            (2.52, 0.22, 0.9), (3.01, 0.16, 0.7), (4.16, 0.10, 0.45), (5.43, 0.06, 0.3)]


def bell(buf, t0, f0, gain, length=5.0, seed=1):
    rnd = random.Random(seed)
    n0 = int(t0 * SR)
    n = int(length * SR)
    # わずかな揺れ（うなり）を足すため、倍音ごとに少しずらした組を 2 本重ねる
    comps = []
    for r, a, tau in PARTIALS:
        for det in (-0.6, 0.6):
            comps.append((2 * math.pi * f0 * r + det * 2 * math.pi * 0.35, a * 0.5, tau, rnd.random() * 2 * math.pi))
    for i in range(n):
        k = n0 + i
        if k >= len(buf):
            break
        t = i / SR
        s = 0.0
        for w, a, tau, ph in comps:
            s += a * math.exp(-t / tau) * math.sin(w * t + ph)
        # 打った瞬間の金属の当たり（短い雑音）
        if t < 0.03:
            s += (rnd.random() * 2 - 1) * 0.35 * (1 - t / 0.03)
        # 立ち上がりを 3ms でならす（プチ音を防ぐ）
        s *= min(1.0, t / 0.003)
        buf[k] += s * gain


def write(name, buf):
    peak = max(1e-6, max(abs(x) for x in buf))
    scale = 0.85 / peak
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        # 終わりの 0.3 秒をフェードアウト
        fade = int(0.3 * SR)
        frames = bytearray()
        for i, x in enumerate(buf):
            g = scale
            if len(buf) - i < fade:
                g *= (len(buf) - i) / fade
            v = int(max(-32767, min(32767, x * g * 32767)))
            frames += struct.pack("<h", v)
        w.writeframes(bytes(frames))
    print("wrote", path, "%.1f s" % (len(buf) / SR))


def main():
    # 手で鳴らす鐘: ノミナル 2 倍が 440Hz あたりになる、少し低めの鐘
    b = [0.0] * int(5.5 * SR)
    bell(b, 0.0, 196.0, 1.0, 5.5, seed=3)
    write("SFX_Bell.wav", b)

    # 時報: 4 音のチャイム（高い鐘）→ 間 → 低い鐘を 6 回（1.7 秒おき）
    total = 1.0 + 4 * 0.9 + 1.2 + 6 * 1.7 + 4.5
    tbuf = [0.0] * int(total * SR)
    t = 0.6
    for f in (330.0, 262.0, 294.0, 196.0):   # E4 C4 D4 G3（ノミナルはその 2 倍）
        bell(tbuf, t, f, 0.55, 3.0, seed=int(f))
        t += 0.9
    t += 1.2
    for i in range(6):
        bell(tbuf, t, 131.0, 1.0, 5.0, seed=10 + i)
        t += 1.7
    write("SFX_TimeSignal.wav", tbuf)


if __name__ == "__main__":
    main()
