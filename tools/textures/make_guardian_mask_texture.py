# 番人の仮面の模様（2026-12-03、仮決め: 6時を鳴らせなかった時計盤のガラスで作った仮面）。自作（線だけで描く）
#   出力: Art/Textures/Guardian/T_GuardianMask_Etch.png（1024px）
#     R = すりガラスの模様（文字盤の目盛り・ローマ数字。数字の向きは塔の時計と同じく、下側が中心）
#     G = ひび（VI のところから上へ。E08 で割れる前ぶれ）
#     B = ガラスの細かいくもり（まだら）
#   仮面の UV は正面からの投影で、0.24m 四方の文字盤の範囲を 0〜1 に置く（tools/blender/make_guardian_mask.py と同じ）。
#   仮面の幅は ±0.095m なので、III と IX は外に切れ、XI・XII・I（額）と V・VI・VII（あご）が残る
# 使い方: python tools/textures/make_guardian_mask_texture.py
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Art", "Textures", "Guardian")
os.makedirs(OUT, exist_ok=True)
S = 4096                      # 大きく描いて縮める（線のふちをなめらかに）
C = S / 2.0
etch = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(etch)


def uv(r, ang):
    """中心からの距離 r（UV の割合）と、12時からの時計回りの角度 → 画素"""
    return (C + r * S * math.sin(ang), C - r * S * math.cos(ang))


# 目盛り（60）と、時の目盛り（12、太く長く）
for i in range(60):
    a = i / 60.0 * 2 * math.pi
    big = i % 5 == 0
    r0, r1 = (0.445, 0.49) if big else (0.47, 0.49)
    d.line([uv(r0, a), uv(r1, a)], fill=255, width=int(S * (0.006 if big else 0.0028)))
# 外の輪
for rr, w in ((0.495, 0.004), (0.44, 0.0022)):
    d.ellipse([C - rr * S, C - rr * S, C + rr * S, C + rr * S], outline=255, width=int(S * w))

# ローマ数字を線で描く（I, V, X）。字の高さ h、字の下側を中心に向ける
GLYPH = {
    "I": (0.34, [((0.5, 0), (0.5, 1)), ((0.12, 0), (0.88, 0)), ((0.12, 1), (0.88, 1))]),
    "V": (0.8, [((0.05, 1), (0.5, 0)), ((0.5, 0), (0.95, 1)), ((-0.05, 1), (0.25, 1)), ((0.75, 1), (1.05, 1))]),
    "X": (0.8, [((0.05, 1), (0.95, 0)), ((0.05, 0), (0.95, 1)), ((-0.05, 1), (0.3, 1)), ((0.7, 1), (1.05, 1)), ((-0.05, 0), (0.3, 0)), ((0.7, 0), (1.05, 0))]),
}
NUM = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
H = 0.05            # 字の高さ（UV）
R_BASE = 0.36       # 字の下側（中心寄り）の半径
for k, s in enumerate(NUM):
    a = k / 12.0 * 2 * math.pi
    widths = [GLYPH[ch][0] * H for ch in s]
    total = sum(widths) + 0.08 * H * (len(s) - 1)
    x0 = -total / 2
    for ch, wgl in zip(s, widths):
        for (p0, p1) in GLYPH[ch][1]:
            pts = []
            for (gx, gy) in (p0, p1):
                lx = x0 + gx * wgl              # 字の横（円の接線の向き）
                ly = R_BASE + gy * H            # 字の縦（外へ向かう）
                # 角度 a の向きへ回す（接線 = (cos a, sin a)、外向き = (sin a, -cos a) の画素の向き）
                px = C + (ly * math.sin(a) + lx * math.cos(a)) * S
                py = C + (-ly * math.cos(a) + lx * math.sin(a)) * S
                pts.append((px, py))
            d.line(pts, fill=255, width=int(S * 0.0042))
        x0 += wgl + 0.08 * H
etch = etch.filter(ImageFilter.GaussianBlur(S * 0.0006))

# ひび: VI のあたり（下）から上へ、ぎざぎざに。枝を少し
crack = Image.new("L", (S, S), 0)
dc = ImageDraw.Draw(crack)
rng = np.random.default_rng(6)


def jagged(p0, p1, n, amp):
    pts = [p0]
    for i in range(1, n):
        t = i / n
        x = p0[0] + (p1[0] - p0[0]) * t + rng.normal(0, amp)
        y = p0[1] + (p1[1] - p0[1]) * t + rng.normal(0, amp * 0.5)
        pts.append((x, y))
    pts.append(p1)
    return pts


main = jagged((C + 0.02 * S, C + 0.47 * S), (C - 0.09 * S, C + 0.08 * S), 14, S * 0.008)
dc.line(main, fill=255, width=int(S * 0.0026))
for i in (3, 6, 9):
    b0 = main[i]
    b1 = (b0[0] + rng.normal(0, 0.06) * S, b0[1] - abs(rng.normal(0.05, 0.02)) * S)
    dc.line(jagged(b0, b1, 6, S * 0.005), fill=200, width=int(S * 0.0016))
crack = crack.filter(ImageFilter.GaussianBlur(S * 0.0005))

# くもり（細かいまだら）
noise = rng.random((256, 256))
fog = Image.fromarray((noise * 255).astype(np.uint8), "L").resize((S, S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(S * 0.004))

img = Image.merge("RGB", (etch, crack, fog)).resize((1024, 1024), Image.LANCZOS)
img.save(os.path.join(OUT, "T_GuardianMask_Etch.png"))
print("ok", os.path.abspath(OUT))
