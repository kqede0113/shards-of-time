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
out = im.convert("RGBA")
out.putalpha(a)
out.save(sys.argv[2])
# 後ろ用: 色だけ（ぼかして、顔などの細部を消す）。透明の所は周りの色で埋めてからぼかす
fill = im.copy()
fill.paste(im.filter(ImageFilter.BoxBlur(25)), mask=Image.eval(a, lambda v: 255 - v))
blur = fill.filter(ImageFilter.GaussianBlur(14)).convert("RGBA")
blur.putalpha(a.filter(ImageFilter.MinFilter(9)))
blur.save(sys.argv[2].replace(".png", "_blur.png"))
print(x0, y0, x1, y1, W, H)
