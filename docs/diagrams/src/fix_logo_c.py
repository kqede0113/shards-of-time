# -*- coding: utf-8 -*-
"""縦長ロゴCの針を5時59分に合わせ、下の蓮を結晶に差し替える。ほかは触らない。

入力は、修正前の logo_c_vertical.jpg（commit 9ff41c1）を使う。すでに直した画像に重ねて走らせない。
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw
import cv2

SRC = Path("/workspace/ue-game/docs/concept/logo_c_vertical.jpg")
OUT = SRC
DBG = Path("/tmp/logo_fix")

CX, CY = 431.5, 152.5
HOUR_DEG = 5 * 30 + 59 / 60 * 30  # 179.5
MIN_DEG = 59 * 6                  # 354
SEC_DEG = 59 * 6

FACE_NAVY = np.array([4, 17, 33], dtype=np.int16)
BG_NAVY = np.array([5, 18, 34], dtype=np.int16)

GOLD = (214, 186, 142, 255)
GOLD_HI = (238, 216, 178, 255)
GOLD_LO = (164, 132, 92, 255)
GOLD_EDGE = (150, 118, 80, 255)
GOLD_LINE = (204, 176, 132, 255)


def deg_to_vec(deg):
    rad = math.radians(deg)
    return math.sin(rad), -math.cos(rad)


def ang_diff(a, b):
    return abs((a - b + 180) % 360 - 180)


def clear_clock_face(a):
    h, w, _ = a.shape
    yy, xx = np.ogrid[:h, :w]
    dx = xx - CX
    dy = yy - CY
    r = np.sqrt(dx * dx + dy * dy)
    ang = (np.degrees(np.arctan2(dx, -dy)) + 360) % 360

    interior = (r >= 7.2) & (r <= 47.5)
    old = (
        (ang_diff(ang, 0) < 8) & (r <= 58)
        | (ang_diff(ang, 152) < 9) & (r <= 53)
        | (ang_diff(ang, 212) < 9) & (r <= 53)
    )
    roots = (r >= 6.0) & (r < 7.2) & (
        (ang_diff(ang, 0) < 15)
        | (ang_diff(ang, 152) < 20)
        | (ang_diff(ang, 212) < 20)
    )
    fill = interior | ((r >= 7.2) & old) | roots

    rng = np.random.default_rng(59)
    noise = rng.integers(-2, 3, size=(h, w, 3), dtype=np.int16)
    painted = np.clip(FACE_NAVY + noise, 0, 255).astype(np.uint8)

    out = a.copy()
    ys, xs = np.where(fill)
    for y, x in zip(ys, xs):
        rr = r[y, x]
        if old[y, x] or roots[y, x] or rr <= 46:
            alpha = 1.0
        else:
            alpha = float(np.clip((50.5 - rr) / 4.0, 0, 1))
        if alpha >= 0.99:
            out[y, x] = painted[y, x]
        elif alpha > 0:
            out[y, x] = np.clip(
                (1 - alpha) * a[y, x].astype(np.float32) + alpha * painted[y, x], 0, 255
            ).astype(np.uint8)
    return out


def clear_lotus(a):
    h, w, _ = a.shape
    mask = np.zeros((h, w), np.uint8)
    poly = np.array([
        [432, 956],
        [418, 970],
        [400, 982],
        [378, 990],
        [368, 996],
        [360, 1000],
        [370, 1008],
        [390, 1014],
        [418, 1018],
        [432, 1021],
        [446, 1018],
        [474, 1014],
        [494, 1008],
        [504, 1000],
        [496, 996],
        [486, 990],
        [464, 982],
        [446, 970],
    ], dtype=np.int32)
    cv2.fillPoly(mask, [poly], 255)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    mask = cv2.dilate(mask, k, iterations=1)
    mask[1023:, :] = 0

    rng = np.random.default_rng(59)
    noise = rng.integers(-2, 3, size=(h, w, 3), dtype=np.int16)
    painted = np.clip(BG_NAVY + noise, 0, 255).astype(np.uint8)

    out = a.copy()
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    ys, xs = np.where(mask > 0)
    for y, x in zip(ys, xs):
        alpha = float(np.clip(dist[y, x] / 3.0, 0, 1))
        if alpha >= 0.99:
            out[y, x] = painted[y, x]
        else:
            out[y, x] = np.clip(
                (1 - alpha) * a[y, x].astype(np.float32) + alpha * painted[y, x], 0, 255
            ).astype(np.uint8)

    # leftover petal tips
    gold = (
        (out[:, :, 0] > 120)
        & (out[:, :, 1] > 80)
        & (out[:, :, 0].astype(int) - out[:, :, 2].astype(int) > 25)
    )
    ys, xs = np.where(gold[956:1022, 355:510])
    rng2 = np.random.default_rng(60)
    for y, x in zip(ys + 956, xs + 355):
        out[y, x] = np.clip(BG_NAVY + rng2.integers(-2, 3, size=3, dtype=np.int16), 0, 255).astype(np.uint8)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            ny, nx = y + dy, x + dx
            if 956 <= ny < 1022 and 355 <= nx < 510:
                p = out[ny, nx]
                if int(p[0]) - int(p[2]) > 15 and p[0] > 80:
                    out[ny, nx] = np.clip(BG_NAVY + rng2.integers(-2, 3, size=3, dtype=np.int16), 0, 255).astype(np.uint8)
    return out


def draw_tapered_hand(draw, cx, cy, deg, length, half_w_base, half_w_tip, fill, tip="round"):
    ux, uy = deg_to_vec(deg)
    px, py = -uy, ux
    x0, y0 = cx + ux * 6.2, cy + uy * 6.2
    tip_len = 7 if tip == "arrow" else 0
    x1, y1 = cx + ux * (length - tip_len), cy + uy * (length - tip_len)
    pts = [
        (x0 + px * half_w_base, y0 + py * half_w_base),
        (x1 + px * half_w_tip, y1 + py * half_w_tip),
        (x1 - px * half_w_tip, y1 - py * half_w_tip),
        (x0 - px * half_w_base, y0 - py * half_w_base),
    ]
    draw.polygon(pts, fill=fill)
    if tip == "arrow":
        tip_x, tip_y = cx + ux * length, cy + uy * length
        flare = half_w_tip * 3.2
        draw.polygon([
            (tip_x, tip_y),
            (x1 + px * flare, y1 + py * flare),
            (x1 - px * flare, y1 - py * flare),
        ], fill=fill)


def draw_hands_layer(size, scale=5):
    W, H = size[0] * scale, size[1] * scale
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = CX * scale, CY * scale

    draw_tapered_hand(d, cx, cy, HOUR_DEG, 46.5 * scale, 2.15 * scale, 1.05 * scale, GOLD_EDGE, tip="round")
    draw_tapered_hand(d, cx, cy, HOUR_DEG, 45.5 * scale, 1.85 * scale, 0.9 * scale, GOLD, tip="round")
    ux, uy = deg_to_vec(HOUR_DEG)
    px, py = -uy, ux
    x0, y0 = cx + ux * 8 * scale - px * 0.7 * scale, cy + uy * 8 * scale - py * 0.7 * scale
    x1, y1 = cx + ux * 42 * scale - px * 0.35 * scale, cy + uy * 42 * scale - py * 0.35 * scale
    d.line([(x0, y0), (x1, y1)], fill=GOLD_HI, width=max(1, int(0.55 * scale)))

    draw_tapered_hand(d, cx, cy, MIN_DEG, 54.5 * scale, 1.8 * scale, 0.85 * scale, GOLD_EDGE, tip="arrow")
    draw_tapered_hand(d, cx, cy, MIN_DEG, 53.8 * scale, 1.5 * scale, 0.7 * scale, GOLD, tip="arrow")
    ux, uy = deg_to_vec(MIN_DEG)
    px, py = -uy, ux
    x0, y0 = cx + ux * 8 * scale - px * 0.55 * scale, cy + uy * 8 * scale - py * 0.55 * scale
    x1, y1 = cx + ux * 48 * scale - px * 0.25 * scale, cy + uy * 48 * scale - py * 0.25 * scale
    d.line([(x0, y0), (x1, y1)], fill=GOLD_HI, width=max(1, int(0.5 * scale)))

    ux, uy = deg_to_vec(SEC_DEG)
    x0, y0 = cx + ux * 6.5 * scale, cy + uy * 6.5 * scale
    x1, y1 = cx + ux * 56.5 * scale, cy + uy * 56.5 * scale
    d.line([(x0, y0), (x1, y1)], fill=GOLD_LO, width=max(1, int(0.55 * scale)))
    d.ellipse([x1 - 1.1 * scale, y1 - 1.1 * scale, x1 + 1.1 * scale, y1 + 1.1 * scale], fill=GOLD)

    return layer.resize(size, Image.Resampling.LANCZOS)


def draw_crystal_layer(size, scale=5):
    W, H = size[0] * scale, size[1] * scale
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def P(x, y):
        return (x * scale, y * scale)

    lw = max(2, int(1.4 * scale))
    lw2 = max(1, int(1.05 * scale))
    col = GOLD_LINE
    fill = (18, 28, 42, 80)

    A = P(432, 964)
    B = P(416, 984)
    C = P(448, 984)
    D = P(412, 1004)
    E = P(452, 1004)
    F = P(418, 1016)
    G = P(446, 1016)
    H = P(432, 1022)

    outline = [A, C, E, G, H, F, D, B]
    d.polygon(outline, fill=fill)
    d.line(outline + [A], fill=col, width=lw, joint="curve")

    d.line([A, P(432, 1008)], fill=col, width=lw2)
    d.line([P(432, 1008), H], fill=col, width=lw2)
    d.line([B, P(432, 1000)], fill=col, width=lw2)
    d.line([C, P(432, 1000)], fill=col, width=lw2)
    d.line([D, H], fill=col, width=lw2)
    d.line([E, H], fill=col, width=lw2)
    d.line([P(432, 980), P(424, 994), P(432, 1004), P(440, 994), P(432, 980)],
           fill=col, width=lw2, joint="curve")

    a = P(396, 998)
    b = P(388, 1008)
    c = P(396, 1018)
    e = P(406, 1008)
    d.polygon([a, b, c, e], fill=fill)
    d.line([a, b, c, e, a], fill=col, width=lw2, joint="curve")
    d.line([a, c], fill=col, width=max(1, int(0.8 * scale)))

    return layer.resize(size, Image.Resampling.LANCZOS)


def draw_cap_layer(size, scale=6):
    """元の文字盤と同じ、金の輪と穴のキャップ。針の根元を隠すので最後に重ねる。"""
    W, H = size[0] * scale, size[1] * scale
    cx, cy = CX * scale, CY * scale
    under = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(under).ellipse(
        [cx - 7.1 * scale, cy - 7.1 * scale, cx + 7.1 * scale, cy + 7.1 * scale],
        fill=(4, 17, 33, 255),
    )
    cap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cap)
    ro, ri = 6.15 * scale, 2.15 * scale
    d.ellipse([cx - ro - 0.4 * scale, cy - ro - 0.4 * scale, cx + ro + 0.4 * scale, cy + ro + 0.4 * scale], fill=GOLD_EDGE)
    d.ellipse([cx - ro, cy - ro, cx + ro, cy + ro], fill=GOLD)
    hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hi).ellipse(
        [cx - ro * 0.85 - 0.6 * scale, cy - ro * 0.85 - 0.8 * scale, cx + ro * 0.3, cy + ro * 0.15],
        fill=(238, 216, 178, 180),
    )
    cap = Image.alpha_composite(cap, hi)
    hole = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(hole).ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=(4, 17, 33, 255))
    layer = Image.alpha_composite(Image.alpha_composite(under, cap), hole)
    return layer.resize(size, Image.Resampling.LANCZOS)


def main():
    DBG.mkdir(exist_ok=True)
    im = Image.open(SRC).convert("RGB")
    a = np.array(im)
    a = clear_clock_face(a)
    a = clear_lotus(a)
    Image.fromarray(a).save(DBG / "cleared.jpg", quality=95)
    Image.fromarray(a).crop((340, 80, 530, 270)).resize((760, 760), Image.Resampling.LANCZOS).save(DBG / "cleared_clock.jpg", quality=95)
    Image.fromarray(a).crop((330, 840, 540, 1100)).resize((630, 780), Image.Resampling.LANCZOS).save(DBG / "cleared_lotus.jpg", quality=95)

    base = Image.fromarray(a).convert("RGBA")
    base.alpha_composite(draw_hands_layer(im.size))
    base.alpha_composite(draw_crystal_layer(im.size))
    base.alpha_composite(draw_cap_layer(im.size))
    result = base.convert("RGB")
    result.save(OUT, quality=95)
    result.crop((340, 80, 530, 270)).resize((760, 760), Image.Resampling.LANCZOS).save(DBG / "preview_clock.jpg", quality=95)
    result.crop((330, 840, 540, 1100)).resize((630, 780), Image.Resampling.LANCZOS).save(DBG / "preview_crystal.jpg", quality=95)
    result.resize((432, 696), Image.Resampling.LANCZOS).save(DBG / "preview_full.jpg", quality=95)
    print("wrote", OUT, result.size)


if __name__ == "__main__":
    main()
