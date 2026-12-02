# 参照画像（正面、灰色の背景）の背景を透明にし、人の外接矩形を出す（npc_reference_bake.py の前処理。r19）
# 使い方: python tools/textures/npc_ref_alpha.py <参照.png> <出力.png>  → "x0 y0 x1 y1 W H" を表示
import sys
from PIL import Image, ImageFilter

im = Image.open(sys.argv[1]).convert("RGB")
bg = im.getpixel((4, 4))
W, H = im.size
a = Image.new("L", im.size, 0)
px, ap = im.load(), a.load()
cols = [0] * W
rows = [0] * H
for y in range(H):
    for x in range(W):
        r, g, b = px[x, y]
        lb = im.getpixel((min(W - 1, max(0, x)), 4)) if False else bg
        if abs(r - lb[0]) + abs(g - lb[1]) + abs(b - lb[2]) > 45:
            ap[x, y] = 255
            cols[x] += 1
            rows[y] += 1
# 背景のむら（縁が少し暗い）を拾わないよう、前景の点が 8 つ以上ある列・行だけで外接矩形を決める（r19: 透・咲がずれた）
xs = [x for x in range(W) if cols[x] >= 8]
ys = [y for y in range(H) if rows[y] >= 8]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
a = a.filter(ImageFilter.MinFilter(5))   # 縁の背景色を少し削る
# r19: 背景を近くの服の色で埋める（未来の体の方が服の幅が広い所でも、参照の色が届くように）
fill = im.copy()
mask = a.copy()
for rad in (6, 12, 24, 48, 96):
    grown = fill.filter(ImageFilter.GaussianBlur(rad))
    mgrown = mask.filter(ImageFilter.GaussianBlur(rad)).point(lambda v: 255 if v > 8 else 0)
    norm = mask.filter(ImageFilter.GaussianBlur(rad))
    # 背景の色が混ざらないよう、前景だけの平均（色 × 前景 ÷ 前景）
    prem = Image.composite(fill, Image.new("RGB", fill.size, (0, 0, 0)), mask).filter(ImageFilter.GaussianBlur(rad))
    pp, nn, gg = prem.load(), norm.load(), grown.load()
    for y in range(H):
        for x in range(W):
            k = nn[x, y]
            if k > 3:
                r, g, b = pp[x, y]
                gg[x, y] = (min(255, r * 255 // k), min(255, g * 255 // k), min(255, b * 255 // k))
    fill = Image.composite(fill, grown, mask)
    mask = Image.composite(mask, mgrown, mask)
out = fill.convert("RGBA")
out.putalpha(255)
out.save(sys.argv[2])
# 後ろ用: 色だけ（ぼかして、顔などの細部を消す）。透明の所は周りの色で埋めてからぼかす
blur = fill.filter(ImageFilter.GaussianBlur(8)).convert("RGBA")   # r19: 服の色と大きな柄は残し、正面だけの細部（シャツの合わせ・ペンダント）は消える程度
blur.putalpha(255)
blur.save(sys.argv[2].replace(".png", "_blur.png"))
print(x0, y0, x1, y1, W, H)
