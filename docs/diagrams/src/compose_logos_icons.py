# -*- coding: utf-8 -*-
"""ロゴ案とスキルアイコン仮シートを合成する（文字はフォントで載せる）"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

WORK = Path("/tmp/tripo_logo_work")
OUT = Path("/workspace/ue-game/docs/concept")

MINCHO = "/usr/share/fonts/truetype/sand-box/google/BIZ UDPMincho/BIZUDPMincho-Regular.ttf"
MINCHO_B = "/usr/share/fonts/truetype/sand-box/google/BIZ UDPMincho/BIZUDPMincho-Bold.ttf"
SC_L = "/usr/share/fonts/truetype/sand-box/google/Cormorant SC/CormorantSC-Light.ttf"
SC_R = "/usr/share/fonts/truetype/sand-box/google/Cormorant SC/CormorantSC-Regular.ttf"
SANS_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SANS_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"

GOLD = (242, 210, 139, 255)
GOLD_DIM = (200, 170, 100, 220)
NAVY = (20, 22, 31)


def font(path, size, index=None):
    if path.endswith(".ttc"):
        return ImageFont.truetype(path, size, index=0 if index is None else index)
    return ImageFont.truetype(path, size)


def text_wh(draw, text, fnt):
    b = draw.textbbox((0, 0), text, font=fnt)
    return b[2] - b[0], b[3] - b[1]


def draw_tracked(base, text, fnt, fill, cx, y, tracking, glow=True):
    """中央揃え、字間つき。y は文字の上端ではなく、視覚的な中心ではなくトップ付近。"""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    widths = []
    for ch in text:
        w, h = text_wh(d, ch, fnt)
        widths.append(w)
    total = sum(widths) + tracking * (len(text) - 1)
    x = int(cx - total / 2)
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=fnt, fill=fill)
        x += w + tracking
    if glow:
        glow_img = layer.filter(ImageFilter.GaussianBlur(6))
        # tint glow
        base.alpha_composite(ImageEnhance.Brightness(glow_img).enhance(0.55))
    base.alpha_composite(layer)
    return total


def draw_centered(base, text, fnt, fill, cx, y, glow=False):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = text_wh(d, text, fnt)
    d.text((cx - w / 2, y), text, font=fnt, fill=fill)
    if glow:
        glow_img = layer.filter(ImageFilter.GaussianBlur(5))
        base.alpha_composite(ImageEnhance.Brightness(glow_img).enhance(0.5))
    base.alpha_composite(layer)
    return w, h


def sample_bg(im, n=20):
    px = im.convert("RGB")
    corners = [
        px.getpixel((2, 2)),
        px.getpixel((px.width - 3, 2)),
        px.getpixel((2, px.height - 3)),
        px.getpixel((px.width - 3, px.height - 3)),
    ]
    # most common-ish average of corners
    r = sum(c[0] for c in corners) // 4
    g = sum(c[1] for c in corners) // 4
    b = sum(c[2] for c in corners) // 4
    return (r, g, b)


def thin_line(draw, x0, x1, y, fill, width=1):
    draw.line([(x0, y), (x1, y)], fill=fill, width=width)


# ---------- Logo A: horizontal emblem + title below ----------
def logo_a():
    src = Image.open(WORK / "mark_a.jpg").convert("RGBA")
    bg = sample_bg(src)
    # extend downward
    extra = 220
    canvas = Image.new("RGBA", (src.width, src.height + extra), bg + (255,))
    canvas.paste(src, (0, 0))
    # fade the very bottom of the original into the extension
    d = ImageDraw.Draw(canvas)
    cx = canvas.width // 2
    title_y = src.height + 18
    draw_tracked(canvas, "刻のカケラ", font(MINCHO, 64), GOLD, cx, title_y, tracking=18, glow=True)
    # thin ornaments
    d2 = ImageDraw.Draw(canvas)
    line_y = title_y + 86
    thin_line(d2, cx - 220, cx - 24, line_y, GOLD_DIM, 1)
    thin_line(d2, cx + 24, cx + 220, line_y, GOLD_DIM, 1)
    # tiny diamond
    d2.polygon([(cx, line_y - 3), (cx + 4, line_y), (cx, line_y + 3), (cx - 4, line_y)], fill=GOLD)
    draw_centered(canvas, "SHARDS OF TIME", font(SC_L, 28), GOLD_DIM, cx, line_y + 16, glow=False)
    out = canvas.convert("RGB")
    path = OUT / "logo_a_horizontal.jpg"
    out.save(path, quality=92)
    return path, out.size


# ---------- Logo B: circular crest + title ----------
def logo_b():
    src = Image.open(WORK / "mark_b.jpg").convert("RGBA")
    bg = (0, 0, 0)
    # slightly scale crest, add room below
    side = 1100
    bottom = 280
    canvas = Image.new("RGBA", (side, side + bottom - 40), bg + (255,))
    # center the crest
    scale = 1000 / src.width
    crest = src.resize((int(src.width * scale), int(src.height * scale)), Image.Resampling.LANCZOS)
    cx = side // 2
    canvas.paste(crest, ((side - crest.width) // 2, 10), crest)
    title_y = 1000
    draw_tracked(canvas, "刻のカケラ", font(MINCHO, 72), GOLD, cx, title_y, tracking=20, glow=True)
    d2 = ImageDraw.Draw(canvas)
    line_y = title_y + 98
    thin_line(d2, cx - 200, cx - 22, line_y, GOLD_DIM, 1)
    thin_line(d2, cx + 22, cx + 200, line_y, GOLD_DIM, 1)
    d2.polygon([(cx, line_y - 3), (cx + 4, line_y), (cx, line_y + 3), (cx - 4, line_y)], fill=GOLD)
    draw_centered(canvas, "SHARDS OF TIME", font(SC_L, 30), GOLD_DIM, cx, line_y + 18)
    out = canvas.convert("RGB")
    path = OUT / "logo_b_crest.jpg"
    out.save(path, quality=92)
    return path, out.size


# ---------- Logo C: vertical, title-screen style ----------
def logo_c():
    src = Image.open(WORK / "mark_c.jpg").convert("RGBA")
    navy = src.getpixel((80, 400))
    extra = 240
    canvas = Image.new("RGBA", (src.width, src.height + extra), navy)
    canvas.paste(src, (0, 0))
    grad = Image.new("RGBA", (src.width, 80), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    nr, ng, nb, na = navy if len(navy) == 4 else (*navy, 255)
    for i in range(80):
        a = int(255 * (i / 79) ** 1.2)
        gd.line([(0, i), (src.width, i)], fill=(nr, ng, nb, a))
    canvas.alpha_composite(grad, (0, src.height - 60))
    cx = canvas.width // 2
    title_y = src.height + 20
    draw_tracked(canvas, "刻のカケラ", font(MINCHO, 60), GOLD, cx, title_y, tracking=18, glow=True)
    d2 = ImageDraw.Draw(canvas)
    line_y = title_y + 84
    thin_line(d2, cx - 200, cx - 22, line_y, GOLD_DIM, 1)
    thin_line(d2, cx + 22, cx + 200, line_y, GOLD_DIM, 1)
    d2.polygon([(cx, line_y - 3), (cx + 4, line_y), (cx, line_y + 3), (cx - 4, line_y)], fill=GOLD)
    draw_centered(canvas, "SHARDS OF TIME", font(SC_L, 26), GOLD_DIM, cx, line_y + 16)
    out = canvas.convert("RGB")
    path = OUT / "logo_c_vertical.jpg"
    out.save(path, quality=92)
    return path, out.size


def icon_sheet():
    raw = Image.open(WORK / "icons_raw.jpg").convert("RGB")
    # boxes (y0,x0,y1,x1) already detected, filtered w/h>=80
    rows = [
        ("過去・戦う（赤橙）", [
            (6, 219, 105, 311, "双閃"),
            (6, 366, 105, 459, "残月"),
            (6, 514, 105, 607, "連刃"),
            (5, 661, 105, 754, "十字断"),
            (5, 808, 105, 901, "時裂き"),
            (6, 956, 105, 1049, "魔刃"),
        ]),
        ("過去・探る（青緑）", [
            (108, 219, 207, 311, "識りの印"),
            (108, 367, 207, 458, "結界の印"),
            (108, 514, 207, 606, "炎の印"),
            (108, 662, 207, 754, "解きの印"),
            (108, 809, 207, 901, "精霊語"),
            (108, 956, 207, 1049, "魔力通し"),
        ]),
        ("現代・戦う（赤橙）", [
            (204, 177, 303, 269, "照準"),
            (204, 316, 303, 408, "急所撃ち"),
            (204, 456, 303, 547, "別案"),
            (204, 595, 303, 687, "速射"),
            (204, 735, 303, 827, "遠目"),
            (204, 874, 303, 966, "静止狙い"),
            (204, 1013, 303, 1106, "魔法弾"),
        ]),
        ("現代・探る（青緑）", [
            (301, 219, 400, 311, "鍵開け"),
            (301, 366, 400, 459, "聞き込み"),
            (301, 514, 400, 606, "機械直し"),
            (301, 662, 400, 754, "記録探し"),
            (301, 809, 401, 901, "回路読み"),
            (301, 957, 400, 1050, "魔導修復"),
        ]),
        ("未来・戦う（赤橙）", [
            (396, 172, 495, 264, "初炎"),
            (396, 313, 495, 405, "魔矢"),
            (396, 454, 495, 545, "拡散"),
            (396, 595, 495, 687, "属性環"),
            (396, 738, 495, 830, "遠雷"),
            (396, 880, 495, 972, "霧域"),
            (396, 1019, 495, 1110, "止時計"),
        ]),
        ("未来・探る（青緑）", [
            (489, 219, 589, 311, "ハッキング"),
            (489, 366, 589, 459, "浮遊"),
            (489, 514, 589, 607, "義体強化"),
            (489, 662, 589, 754, "映像復元"),
            (489, 810, 589, 902, "塔の回路"),
            (489, 958, 589, 1051, "魔力制御"),
        ]),
        ("合わせ技（金）", [
            (590, 71, 693, 164, "封印解錠"),
            (590, 200, 693, 294, "別案"),
            (590, 330, 693, 424, "刃の急所"),
            (590, 460, 693, 554, "錆びた鍵"),
            (589, 592, 694, 687, "属性の急所"),
            (590, 724, 693, 817, "重なる声"),
            (590, 851, 693, 945, "三重の型"),
            (590, 976, 693, 1070, "三重の型 別案"),
            (590, 1104, 693, 1198, "塔の針"),
        ]),
    ]

    # Build a new tall sheet
    left = 250
    pad_top = 170
    row_h = 170
    icon_size = 108
    W = 2000
    H = pad_top + row_h * len(rows) + 90
    im = Image.new("RGB", (W, H), "#14161f")
    d = ImageDraw.Draw(im)
    ft = font(SANS_B, 32)
    fb = font(SANS_B, 22)
    fr = font(SANS_R, 18)
    fs = font(SANS_R, 16)

    d.text((48, 28), "スキルアイコン仮シート（結晶色 × シンボル）", font=ft, fill="#f2d28b")
    legend = "戦う枝は赤橙、探る枝は青緑、合わせ技は金。習得済みは琥珀色、習得できるものは縁が光る、未習得は暗い青緑。魔法で開くスキルは、開く前は紫の錠前を重ねる。"
    d.text((48, 78), legend, font=fr, fill="#cfd3e0")
    d.text((48, 108), "仮の見た目。同じ系統で似たアイコンが並んだところは、別案として残してある。", font=fr, fill="#cfd3e0")

    for i, (label, icons) in enumerate(rows):
        y = pad_top + i * row_h
        # row label
        d.text((40, y + 40), label, font=fb, fill="#f2d28b")
        n = len(icons)
        # spread icons across remaining width
        usable = W - left - 40
        gap = usable / n
        for j, (y0, x0, y1, x1, name) in enumerate(icons):
            crop = raw.crop((x0 - 2, y0 - 2, x1 + 2, y1 + 2)).resize((icon_size, icon_size), Image.Resampling.LANCZOS)
            ix = int(left + gap * j + (gap - icon_size) / 2)
            iy = y
            im.paste(crop, (ix, iy))
            # name under icon, centered
            tw = d.textbbox((0, 0), name, font=fs if len(name) <= 6 else font(SANS_R, 14))
            f_use = fs if len(name) <= 6 else font(SANS_R, 14)
            tw, th = text_wh(d, name, f_use)
            color = "#9aa0b0" if "別案" in name else "#eeeeee"
            d.text((ix + icon_size / 2 - tw / 2, iy + icon_size + 8), name, font=f_use, fill=color)

    path = OUT / "skill_icons_sheet.jpg"
    im.save(path, quality=92)
    return path, im.size


if __name__ == "__main__":
    for fn in (logo_a, logo_b, logo_c, icon_sheet):
        p, sz = fn()
        print(fn.__name__, p, sz)
