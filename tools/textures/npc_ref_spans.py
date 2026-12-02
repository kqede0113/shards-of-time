# 参照画像（正面）の人の輪郭を、行ごとの前景の区間にして JSON に書く（npc_reshape.py 用。r19）
#   座標は人の外接矩形の中で 0〜1（u = 左→右、v = 下→上）。細かい穴（指のすき間など）は埋める
# 使い方: python tools/textures/npc_ref_spans.py <参照.png> <出力.json>
import json
import sys
from PIL import Image, ImageFilter

im = Image.open(sys.argv[1]).convert("RGB")
bg = im.getpixel((4, 4))
W, H = im.size
m = Image.new("L", im.size, 0)
px, mp = im.load(), m.load()
for y in range(H):
    for x in range(W):
        r, g, b = px[x, y]
        if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 45:
            mp[x, y] = 255
m = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))   # 小さな穴を埋める
mp = m.load()
cols = [sum(1 for y in range(H) if mp[x, y]) for x in range(W)]
rows_ = [sum(1 for x in range(W) if mp[x, y]) for y in range(H)]
xs = [x for x in range(W) if cols[x] >= 8]
ys = [y for y in range(H) if rows_[y] >= 8]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
rows = []
N = 200
for k in range(N + 1):
    y = int(y1 - (y1 - y0) * k / N)
    spans, inside, start = [], False, 0
    for x in range(x0, x1 + 2):
        on = x <= x1 and mp[x, y] > 0
        if on and not inside:
            inside, start = True, x
        elif not on and inside:
            inside = False
            if x - start >= 3:
                spans.append([(start - x0) / (x1 - x0), (x - 1 - x0) / (x1 - x0)])
    rows.append(spans)
json.dump({"rows": rows}, open(sys.argv[2], "w"))
print("rows", len(rows), "bbox", x0, y0, x1, y1)
