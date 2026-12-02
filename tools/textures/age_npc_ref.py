# 未来の綴 文・萩 咲の参照画像の髪を白髪交じりの灰色に寄せる（2026-12-02 r14-5。楓さんの「未来の文と咲は加齢感を強める」）
#   頭のあたり（人物の上 14%）の、肌でない暗い色の画素を、明るい灰色へ寄せる。元の画像はそのまま、Art/Reference/npc/tripo_aged/ に書く
# 使い方: python tools/textures/age_npc_ref.py
import os

import numpy as np
from PIL import Image

SRC = "Art/Reference/npc/tripo"
DST = "Art/Reference/npc/tripo_aged"
os.makedirs(DST, exist_ok=True)
for name, amount in (("future_tsuzuri_aya.png", 0.85), ("future_hagi_saki.png", 0.9)):
    im = np.asarray(Image.open(os.path.join(SRC, name)).convert("RGB")).astype(np.float32) / 255.0
    bg = im[5:40, 5:40].reshape(-1, 3).mean(0)
    fg = np.abs(im - bg).sum(-1) > 0.12
    ys, xs = np.where(fg)
    top, bot, left, right = ys.min(), ys.max(), xs.min(), xs.max()
    h = bot - top
    y1 = int(top + h * 0.24)                        # 肩までの長い髪も入る高さ
    cols = np.where(fg[top:int(top + h * 0.12)].any(0))[0]   # 頭の行にある人物の幅
    x0, x1 = int(cols.min()) - 30, int(cols.max()) + 30
    reg = im[top:y1, x0:x1]
    r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    sat = reg.max(-1) - reg.min(-1)
    skin = (r > 0.42) & (r > b + 0.07) & (lum > 0.38)
    hair = fg[top:y1, x0:x1] & (lum < 0.46) & ~skin & (sat < 0.25)
    sy, sx = np.where(skin)                            # 顔（目・眉・口）は外す: 肌の範囲の内側 80%
    if len(sy):
        fy0, fy1 = np.percentile(sy, 5), np.percentile(sy, 75)
        fx0, fx1 = np.percentile(sx, 10), np.percentile(sx, 90)
        yy, xx = np.mgrid[0:reg.shape[0], 0:reg.shape[1]]
        face = (yy > fy0 + (fy1 - fy0) * 0.22) & (yy < fy1) & (xx > fx0 + (fx1 - fx0) * 0.1) & (xx < fx1 - (fx1 - fx0) * 0.1)
        hair &= ~face
    fade = np.clip((y1 - top - np.arange(reg.shape[0]))[:, None] / (h * 0.06), 0, 1)   # 下の端はぼかす
    w = hair.astype(np.float32) * amount * fade
    grey = np.clip(0.5 + lum * 0.7, 0, 1)[..., None] * np.array([0.97, 0.97, 1.0])
    reg[:] = reg * (1 - w[..., None]) + grey * w[..., None]
    im[top:y1, x0:x1] = reg
    Image.fromarray((im * 255).astype(np.uint8)).save(os.path.join(DST, name))
    print(name, "hair px", int(hair.sum()))
