# 天気用のテクスチャを数式で作る（自作、2026-12-03）。出力は Art/Textures/Weather/
#   T_RainRipple_Atlas.png … 雨の波紋のノーマル。4×4 コマ（1024px、1 コマ 256px）。くり返せる（タイル）。
#                            ランダムな位置に落ちた雨粒の輪が広がって消える。コマを順に流すと、水たまりに雨が落ちて見える
#   T_PuddleNoise.png      … 水たまりの形のもとになる、ゆるいまだらの濃淡（512px、くり返せる）
# 使い方: python tools/textures/make_weather_textures.py
import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Art", "Textures", "Weather")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261203)

# ---- 波紋 ----
F, S = 16, 256             # コマ数、1 コマの大きさ
N = 26                     # 雨粒の数（1 タイル）
cx, cy = rng.random(N), rng.random(N)
phase = rng.random(N)      # いつ落ちるか（0〜1 のループの中の位置）
amp = 0.6 + 0.4 * rng.random(N)
yy, xx = np.mgrid[0:S, 0:S] / S
atlas = np.zeros((S * 4, S * 4, 3), np.uint8)
for f in range(F):
    t = f / F
    h = np.zeros((S, S))
    for i in range(N):
        age = (t - phase[i]) % 1.0                # 0〜1
        if age > 0.55:
            continue
        r_front = 0.012 + age * 0.17              # 輪の半径（タイルの割合）
        dx = (xx - cx[i] + 0.5) % 1.0 - 0.5       # くり返しを考えた距離
        dy = (yy - cy[i] + 0.5) % 1.0 - 0.5
        r = np.sqrt(dx * dx + dy * dy)
        d = r - r_front
        ring = np.cos(d * 2 * np.pi / 0.018) * np.exp(-(d / 0.016) ** 2)   # 輪の山と谷
        ring *= (r < r_front + 0.03)
        h += amp[i] * ring * (1.0 - age / 0.55) ** 1.5
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    k = 2.2
    n = np.dstack([-gx * k, -gy * k, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    img = ((n * 0.5 + 0.5) * 255).astype(np.uint8)
    row, col = divmod(f, 4)
    atlas[row * S:(row + 1) * S, col * S:(col + 1) * S] = img
Image.fromarray(atlas).save(os.path.join(OUT, "T_RainRipple_Atlas.png"))

# ---- 水たまりのまだら（周波数の低いほど強いノイズ。FFT なので、そのままくり返せる）----
M = 512
w = rng.standard_normal((M, M))
fy = np.fft.fftfreq(M)[:, None]
fx = np.fft.fftfreq(M)[None, :]
f = np.sqrt(fx * fx + fy * fy)
f[0, 0] = 1.0
spec = np.fft.fft2(w) * np.exp(-(f * M / 9.0) ** 2) * (1.0 - np.exp(-(f * M / 3.0) ** 2))   # 1 タイルに 3〜9 周期くらいの、なめらかな塊
spec[0, 0] = 0
v = np.real(np.fft.ifft2(spec))
v = (v - v.min()) / (v.max() - v.min())
v = np.clip((v - 0.5) * 1.3 + 0.5, 0, 1)           # 少しコントラストを上げる
Image.fromarray((v * 255).astype(np.uint8), "L").save(os.path.join(OUT, "T_PuddleNoise.png"))
print("ok", OUT)
