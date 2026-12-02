# 水晶のマテリアル（M_Crystal）用の模様を自前で作る（2026-12-02 r14-4。外部の素材を使わない）
#   T_Crystal_Dial: 時計の文字盤（60 の目盛り、12 の太い目盛り、二重の輪、5時59分の針）。黒地に白
#   T_Crystal_Cracks: 枝分かれするひび。黒地に白
# 使い方（リポジトリ直下で）: python tools/textures/make_crystal_textures.py → Art/Textures/Crystal/*.png
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "Art", "Textures", "Crystal")
os.makedirs(OUT, exist_ok=True)
S = 1024
c = S / 2
im = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(im)
for r, w in ((470, 10), (440, 4), (300, 3)):
    d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=w)
for i in range(60):
    a = math.radians(i * 6)
    r0 = 395 if i % 5 else 360
    d.line((c + math.sin(a) * r0, c - math.cos(a) * r0, c + math.sin(a) * 432, c - math.cos(a) * 432), fill=255, width=12 if i % 5 == 0 else 4)
for ang, ln, w in ((5 * 30 + 29.5, 230, 18), (59 * 6, 380, 10)):   # 5時59分
    a = math.radians(ang)
    d.line((c, c, c + math.sin(a) * ln, c - math.cos(a) * ln), fill=255, width=w)
d.ellipse((c - 22, c - 22, c + 22, c + 22), fill=255)
im.filter(ImageFilter.GaussianBlur(1.2)).save(os.path.join(OUT, "T_Crystal_Dial.png"))

rng = random.Random(7)
im = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(im)


def crack(x, y, ang, ln, w, depth):
    if depth > 5 or ln < 8:
        return
    steps = int(ln / 6)
    for _ in range(steps):
        ang += rng.uniform(-0.35, 0.35)
        nx, ny = x + math.cos(ang) * 6, y + math.sin(ang) * 6
        d.line((x, y, nx, ny), fill=255, width=max(1, int(w)))
        x, y = nx, ny
        w *= 0.985
        if rng.random() < 0.06:
            crack(x, y, ang + rng.choice((-1, 1)) * rng.uniform(0.5, 1.1), ln * 0.55, w * 0.7, depth + 1)


for i in range(26):
    crack(rng.uniform(0, S), rng.uniform(0, S), rng.uniform(0, 2 * math.pi), rng.uniform(150, 420), rng.uniform(3, 6), 0)
im.filter(ImageFilter.GaussianBlur(0.8)).save(os.path.join(OUT, "T_Crystal_Cracks.png"))
print("textures", os.listdir(OUT))

# r17: 水晶の中の文字盤は、細い線だとミップで消えて寄っても見えなかったので、線を太らせてぼかす（輪と針が影として透けるように）
from PIL import Image as _I, ImageFilter as _F  # noqa: E402
_p = os.path.join(OUT, "T_Crystal_Dial.png")
_d = _I.open(_p).convert("L").filter(_F.MaxFilter(17)).filter(_F.GaussianBlur(3))
_d.save(_p)
print("dial bolded")
