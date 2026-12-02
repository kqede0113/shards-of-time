# 田畑のテクスチャ（自作、1024px、うねは横方向 = U に沿って並ぶ）を、Poly Haven と同じ並び
#   Art/Textures/Fields/<id>/<id>_diff_2k.jpg / _nor_gl_2k.jpg / _arm_2k.jpg で書き出す（import_world.py の tex_set が読む）
#   1 枚 = 8m 四方（UV は 2m で 1。MI の Tiling 0.25）。うねは 10 本 = 80cm 間隔
# 使い方: python tools/textures/make_field_textures.py
import os

import numpy as np
from PIL import Image

N = 1024
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "Textures", "Fields")
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)


def noise(scale, seed):
    """タイルする値ノイズ（周期 N）"""
    r = np.random.default_rng(seed)
    g = max(2, int(N / scale))
    grid = r.random((g, g)).astype(np.float32)
    fx, fy = xx * g / N, yy * g / N
    x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - x0, fy - y0
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    x1, y1 = (x0 + 1) % g, (y0 + 1) % g
    x0, y0 = x0 % g, y0 % g
    a = grid[y0, x0] * (1 - tx) + grid[y0, x1] * tx
    b = grid[y1, x0] * (1 - tx) + grid[y1, x1] * tx
    return a * (1 - ty) + b * ty


def fbm(seed, base=64):
    return sum(noise(base / 2 ** i, seed + i) * 0.5 ** i for i in range(5)) / 1.9375


def rows(period=N / 10):
    """うね: 0（溝）〜1（山）"""
    return 0.5 + 0.5 * np.cos(2 * np.pi * yy / period)


def lerp(a, b, t):
    t = t[..., None] if np.ndim(t) == 2 else t
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t


def save(name, col, height, rough, metal=None, ao=None):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8)).save(os.path.join(d, "%s_diff_2k.jpg" % name), quality=92)
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 4.0
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 4.0
    nz = np.ones_like(gx)
    ln = np.sqrt(gx * gx + gy * gy + nz)
    nrm = np.stack([-gx / ln, gy / ln, nz / ln], -1) * 0.5 + 0.5   # OpenGL（緑が上）
    Image.fromarray((nrm * 255).astype(np.uint8)).save(os.path.join(d, "%s_nor_gl_2k.jpg" % name), quality=92)
    ao = np.clip(0.55 + 0.45 * height, 0, 1) if ao is None else ao
    metal = np.zeros_like(rough) if metal is None else metal
    Image.fromarray((np.stack([ao, rough, metal], -1) * 255).astype(np.uint8)).save(os.path.join(d, "%s_arm_2k.jpg" % name), quality=92)
    print(name)


soil_n = fbm(1, 48)
clods = noise(6, 2)
soil = lerp((0.30, 0.22, 0.15), (0.42, 0.32, 0.22), soil_n * 0.7 + clods * 0.3)
r = rows()

# 耕した土（うねと土くれ）
h = r * 0.8 + clods * 0.2
save("field_soil", lerp(soil * 0.75, soil * 1.15, h), h, np.full((N, N), 0.92, np.float32))

# 麦（金色の穂の筋。溝は土）
stalk = noise(3, 3) * 0.6 + noise(1.5, 4) * 0.4
grain = np.clip(r * 1.4 - 0.2 + (stalk - 0.5) * 0.5, 0, 1)
gold = lerp((0.62, 0.48, 0.20), (0.92, 0.78, 0.42), stalk)
save("field_wheat", lerp(soil * 0.8, gold, grain), grain * 0.8 + stalk * 0.2, np.full((N, N), 0.85, np.float32))

# 野菜（丸い葉の株がうねに並ぶ）
cx = (xx % (N / 12)) - N / 24
cy = (yy % (N / 10)) - N / 20
plant = np.clip(1.0 - np.sqrt(cx * cx + cy * cy) / (N / 26) + (noise(4, 5) - 0.5) * 0.6, 0, 1)
leaf = lerp((0.16, 0.34, 0.10), (0.42, 0.62, 0.22), noise(2, 6))
save("field_veg", lerp(lerp(soil * 0.7, soil, r), leaf, plant ** 0.6), plant * 0.8 + r * 0.2, (0.9 - plant * 0.25).astype(np.float32))

# 田んぼ（水に、稲の株が格子に並ぶ。水はつるつる）
cx = (xx % (N / 30)) - N / 60
cy = (yy % (N / 30)) - N / 60
tuft = np.clip(1.0 - np.sqrt(cx * cx + cy * cy) / (N / 70) + (noise(2, 7) - 0.5) * 0.7, 0, 1)
water = lerp((0.16, 0.20, 0.20), (0.30, 0.36, 0.34), fbm(8, 96))
rice = lerp((0.25, 0.45, 0.12), (0.48, 0.66, 0.24), noise(1.5, 9))
save("field_paddy", lerp(water, rice, tuft), tuft, (0.12 + tuft * 0.7).astype(np.float32))

# 荒れた畑（ひび割れた土と枯れ草）
crack = np.abs(noise(20, 10) - 0.5) < 0.02
crack |= np.abs(noise(9, 11) - 0.5) < 0.015
dead = np.clip(noise(2, 12) * 1.6 - 0.9, 0, 1)
dry = lerp((0.45, 0.38, 0.30), (0.60, 0.52, 0.42), fbm(13, 64))
col = lerp(dry, (0.52, 0.46, 0.30), dead)
col[crack] *= 0.45
h = 0.7 - crack * 0.6 + dead * 0.3
save("field_dead", col, h.astype(np.float32), np.full((N, N), 0.95, np.float32))

# 太陽光パネル（濃い青のセルに銀の枠。うね方向に 1 列）
cellx = (xx % (N / 8)) < 6
celly = (yy % (N / 10)) < 6
frame = cellx | celly
gap = (yy % (N / 5)) > (N / 5 - 30)
cell = lerp((0.03, 0.06, 0.16), (0.07, 0.12, 0.26), noise(8, 14))
col = cell.copy()
col[frame] = (0.55, 0.58, 0.62)
col[gap] = soil[gap] * 0.6
h = np.where(gap, 0.0, np.where(frame, 1.0, 0.8)).astype(np.float32)
rough = np.where(gap, 0.9, np.where(frame, 0.4, 0.12)).astype(np.float32)
metal = np.where(frame & ~gap, 1.0, 0.0).astype(np.float32)
save("field_solar", col, h, rough, metal)

# 水耕のうね（未来: 白い樹脂の溝に、明るい葉）
trough = r > 0.35
leaf = lerp((0.20, 0.50, 0.25), (0.45, 0.80, 0.40), noise(2, 15))
col = lerp((0.70, 0.74, 0.76), leaf, (trough & (noise(1.5, 16) > 0.35)).astype(np.float32))
col[~trough] = (0.30, 0.34, 0.38)
save("field_hydro", col, r.astype(np.float32), np.where(trough, 0.6, 0.3).astype(np.float32))
