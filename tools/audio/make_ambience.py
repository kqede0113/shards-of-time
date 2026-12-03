# 環境音と小さな効果音を数式で作る（自作、2026-12-03。心情と天気 docs/イベントムービー.md）
#   出力: Art/Audio/Ambience/*.wav（48kHz、16bit）。ループするものは、終わりと始めを重ねてつなぐ
#     AMB_Dawn.wav      … 冬の明け方の街: 弱い風（低いノイズのゆっくりした揺れ）と、遠い街のざわめき（低いこもった音）。24 秒ループ、ステレオ
#     AMB_RainLight.wav … 細い雨: 高いさらさらしたノイズと、まばらな雨粒の音。20 秒ループ、ステレオ
#     AMB_HallHum.wav   … 時報機の間: 止まった歯車の低いうなり（わずかにうなる 2 つの音）と、空気の音。20 秒ループ、ステレオ
#     SFX_KakeraChime.wav … カケラが一度だけ小さく鳴る（澄んだ鐘のような音。倍音は鐘の比）。3 秒、モノ
#     SFX_LightScatter.wav … 光が欠片になって散る（細かいきらめきの粒）。3.5 秒、ステレオ
# 使い方: python tools/audio/make_ambience.py
import os
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Art", "Audio", "Ambience")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261203)


def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def brown(n):
    w = rng.standard_normal(n)
    b = np.cumsum(w)
    b -= lp(b, 2.0)          # ずれていくのを止める
    return b / (np.abs(b).max() + 1e-9)


def slow_lfo(n, f, depth):
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    return 1.0 - depth + depth * (0.5 + 0.5 * np.sin(2 * np.pi * f * t + ph)) * (0.7 + 0.3 * np.sin(2 * np.pi * f * 0.37 * t + ph * 2))


def loopify(x, fade_s=2.0):
    """終わりの fade_s 秒を始めに重ねて、つなぎ目なくループさせる（長さは fade_s 短くなる）"""
    f = int(fade_s * SR)
    head, body, tail = x[:f], x[f:-f] if x.ndim == 1 else x[f:-f], x[-f:]
    ramp = np.linspace(0, 1, f)
    if x.ndim == 2:
        ramp = ramp[:, None]
    mix = tail * (1 - ramp) + head * ramp
    return np.concatenate([mix, x[f:-f]])


def norm(x, peak=0.5):
    return x / (np.abs(x).max() + 1e-9) * peak


def write(name, x):
    y = np.clip(x, -1, 1)
    ch = 1 if y.ndim == 1 else y.shape[1]
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((y * 32767).astype(np.int16).tobytes())
    print(name, "%.1fs" % (len(y) / SR))


# ---- 冬の明け方の街
n = int(26 * SR)
st = []
for c in range(2):
    wind = lp(brown(n), 380) * slow_lfo(n, 0.11, 0.6)
    city = bp(rng.standard_normal(n), 70, 420) * 0.25 * slow_lfo(n, 0.05, 0.3)
    # 遠くの車（こもった音が、ときどきゆっくりふくらむ）
    cars = np.zeros(n)
    for k in range(4):
        c0 = int(rng.uniform(1, 23) * SR)
        L = int(rng.uniform(3.5, 6) * SR)
        env = np.sin(np.linspace(0, np.pi, L)) ** 2
        seg = bp(rng.standard_normal(L), 90, 700) * env * 0.35
        cars[c0:c0 + L] += seg[:max(0, min(L, n - c0))]
    st.append(norm(wind, 0.5) + norm(city, 0.18) + cars * 0.5)
write("AMB_Dawn.wav", norm(loopify(np.stack(st, 1)), 0.32))

# ---- 細い雨
n = int(22 * SR)
st = []
for c in range(2):
    hiss = hp(bp(rng.standard_normal(n), 1800, 11000), 1500) * slow_lfo(n, 0.07, 0.25)
    drops = np.zeros(n)
    for k in range(int(22 * 26)):
        p = int(rng.uniform(0, n - 600))
        L = int(rng.uniform(80, 400))
        f0 = rng.uniform(2500, 7000)
        t = np.arange(L) / SR
        drops[p:p + L] += np.sin(2 * np.pi * f0 * t) * np.exp(-t * rng.uniform(250, 600)) * rng.uniform(0.2, 1.0)
    st.append(norm(hiss, 0.4) + norm(drops, 0.25))
write("AMB_RainLight.wav", norm(loopify(np.stack(st, 1)), 0.3))

# ---- 時報機の間のうなり
n = int(22 * SR)
t = np.arange(n) / SR
st = []
for c in range(2):
    det = 0.35 if c == 0 else 0.5
    hum = (np.sin(2 * np.pi * 55 * t) * 0.6 + np.sin(2 * np.pi * (82.5 + det) * t) * 0.35 + np.sin(2 * np.pi * 110.3 * t) * 0.12) * slow_lfo(n, 0.06, 0.25)
    air = lp(bp(rng.standard_normal(n), 200, 2400), 1800) * 0.08 * slow_lfo(n, 0.09, 0.5)
    ring = np.sin(2 * np.pi * 1318.5 * t) * 0.012 * slow_lfo(n, 0.03, 0.8)    # 金属のかすかな鳴り
    st.append(hum * 0.6 + air + ring)
write("AMB_HallHum.wav", norm(loopify(np.stack(st, 1)), 0.3))

# ---- カケラが一度だけ鳴る
n = int(3.0 * SR)
t = np.arange(n) / SR
f0 = 1046.5
x = np.zeros(n)
for ratio, amp, dec in ((1.0, 1.0, 1.6), (2.76, 0.45, 2.4), (5.40, 0.25, 3.5), (8.93, 0.12, 5.0), (0.5, 0.18, 1.2)):
    x += np.sin(2 * np.pi * f0 * ratio * t + rng.random()) * amp * np.exp(-t * dec)
x *= np.minimum(1.0, t / 0.004)
write("SFX_KakeraChime.wav", norm(x, 0.45))

# ---- 光が散る（細かいきらめき）
n = int(3.5 * SR)
st = []
for c in range(2):
    x = np.zeros(n)
    for k in range(140):
        p = int((rng.random() ** 1.6) * (n - 8000))
        L = 8000
        tt = np.arange(L) / SR
        f = rng.uniform(2200, 6500)
        x[p:p + L] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(18, 40)) * rng.uniform(0.2, 1.0) * (1 - p / n)
    swell = bp(rng.standard_normal(n), 3000, 9000) * np.exp(-np.arange(n) / SR * 1.4) * 0.15
    st.append(x + swell)
write("SFX_LightScatter.wav", norm(np.stack(st, 1), 0.35))
