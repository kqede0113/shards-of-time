# -*- coding: utf-8 -*-
"""真エンドの理屈：番人が最後の一点を払う（仮決め 2026-11-30）"""
import math
from PIL import Image, ImageDraw, ImageFont

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
# index 0 = Noto Sans CJK JP
fr = ImageFont.truetype(R, 24, index=0)
fb = ImageFont.truetype(B, 26, index=0)
ft = ImageFont.truetype(B, 42, index=0)
fs = ImageFont.truetype(R, 22, index=0)
fm = ImageFont.truetype(B, 22, index=0)
fsmall = ImageFont.truetype(R, 20, index=0)
fmini = ImageFont.truetype(R, 18, index=0)
fclock = ImageFont.truetype(B, 30, index=0)
fnum = ImageFont.truetype(B, 36, index=0)
fbig = ImageFont.truetype(B, 28, index=0)

BG = "#14161f"
GOLD = "#f2d28b"
MUTED = "#cfd3e0"
LINE = "#555b70"
WHITE = "#eeeeee"
HEAD = "#2b3045"
BOX = "#1d2030"
PAST = "#6b542e"
PRES = "#7a3d4e"
FUT = "#3d3a6e"
RUI = "#2a5c4a"
ACCENT = "#d4846a"
PIN = "#e8c56b"
DAWN = "#f0c9a0"
SOFT = "#8fd3ff"

W, H = 2480, 1560
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)


def wrap_text(text, font, max_w):
    lines, cur = [], ""
    for ch in text:
        trial = cur + ch
        bb = d.textbbox((0, 0), trial, font=font)
        if bb[2] - bb[0] <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def t(x, y, text, font=fr, fill=WHITE):
    d.text((x, y), text, font=font, fill=fill)


def mt(x, y, text, font, fill, width, lh=None):
    lines = wrap_text(text, font, width) if "\n" not in text else text.split("\n")
    if lh is None:
        lh = 30
    yy = y
    for line in lines:
        d.text((x, yy), line, font=font, fill=fill)
        yy += lh
    return yy


def rbox(x, y, w, h, fill, outline=LINE, rad=10, width=2):
    d.rounded_rectangle([x, y, x + w, y + h], radius=rad, fill=fill, outline=outline, width=width)


def arrow(x1, y1, x2, y2, color=GOLD, aw=14, width=4):
    d.line([(x1, y1), (x2, y2)], fill=color, width=width)
    if x2 != x1 or y2 != y1:
        ang = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2, y2)
        p2 = (x2 - aw * math.cos(ang - 0.4), y2 - aw * math.sin(ang - 0.4))
        p3 = (x2 - aw * math.cos(ang + 0.4), y2 - aw * math.sin(ang + 0.4))
        d.polygon([p1, p2, p3], fill=color)


def draw_clock(cx, cy, cr, hour_h, minute, second=None, glow=None, face="#1a1d2a"):
    if glow:
        d.ellipse([cx - cr - 16, cy - cr - 16, cx + cr + 16, cy + cr + 16], outline=glow, width=6)
    d.ellipse([cx - cr - 8, cy - cr - 8, cx + cr + 8, cy + cr + 8], outline=PIN, width=4)
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=face, outline=GOLD, width=3)
    for i in range(12):
        ang = math.radians(-90 + i * 30)
        inner = cr - 14 if i % 3 == 0 else cr - 9
        outer = cr - 4
        d.line(
            [
                (cx + inner * math.cos(ang), cy + inner * math.sin(ang)),
                (cx + outer * math.cos(ang), cy + outer * math.sin(ang)),
            ],
            fill=GOLD if i % 3 == 0 else LINE,
            width=3 if i % 3 == 0 else 2,
        )
    # hour_h is hours including minutes, e.g. 5 + 59/60
    hour_ang = math.radians(-90 + (hour_h * 30))
    min_ang = math.radians(-90 + minute * 6)
    d.line([cx, cy, cx + cr * 0.46 * math.cos(hour_ang), cy + cr * 0.46 * math.sin(hour_ang)], fill=WHITE, width=6)
    d.line([cx, cy, cx + cr * 0.72 * math.cos(min_ang), cy + cr * 0.72 * math.sin(min_ang)], fill=ACCENT, width=4)
    if second is not None:
        sec_ang = math.radians(-90 + second * 6)
        d.line([cx, cy, cx + cr * 0.80 * math.cos(sec_ang), cy + cr * 0.80 * math.sin(sec_ang)], fill=SOFT, width=2)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=PIN)


def figure_guardian(cx, cy, fading=False):
    """Simple crystalline silhouette, slightly leaning as if offering."""
    col = "#9aa3bd" if fading else "#cfd3e0"
    outline = "#6a7088" if fading else GOLD
    # body diamond
    body = [(cx, cy - 70), (cx + 32, cy - 10), (cx + 18, cy + 70), (cx - 18, cy + 70), (cx - 32, cy - 10)]
    d.polygon(body, fill="#2a3040" if fading else "#3a4258", outline=outline)
    # cracks
    d.line([(cx - 8, cy - 20), (cx + 10, cy + 18), (cx - 4, cy + 48)], fill=PIN if not fading else "#7a6a40", width=2)
    # head
    d.ellipse([cx - 18, cy - 108, cx + 18, cy - 72], fill="#2a3040" if fading else "#3a4258", outline=outline, width=2)
    # offering arm to the right
    d.line([(cx + 20, cy - 8), (cx + 64, cy - 28)], fill=outline, width=5)
    d.ellipse([cx + 58, cy - 38, cx + 78, cy - 18], outline=PIN, width=2)
    if fading:
        # fade marks
        for i, yy in enumerate(range(cy + 20, cy + 90, 16)):
            d.line([(cx - 40 + i, yy), (cx + 40 - i, yy + 4)], fill="#4a5060", width=2)


def figure_rin(cx, cy):
    """Simple standing person in morning light."""
    d.ellipse([cx - 16, cy - 108, cx + 16, cy - 76], fill="#3a2a30", outline=DAWN, width=2)
    body = [(cx, cy - 74), (cx + 28, cy + 10), (cx + 16, cy + 70), (cx - 16, cy + 70), (cx - 28, cy + 10)]
    d.polygon(body, fill="#4a3038", outline=DAWN)
    d.line([(cx - 20, cy - 8), (cx - 44, cy + 20)], fill=DAWN, width=4)
    d.line([(cx + 20, cy - 8), (cx + 44, cy + 16)], fill=DAWN, width=4)


# ----- title -----
t(48, 28, "真エンドの理屈　番人が最後の一点を払う", ft, GOLD)
t(48, 84, "仮決め 2026-11-30。請求は消せない。変えられるのは、払う人だけ。11を返すだけでは、リンは残らない。", fs, MUTED)

# ----- five steps -----
steps = [
    ("1", GOLD, "11の傷を返し切る", "大きな結晶11個を、止まった今だから返せる。小さな澱や伏線フラグは、条件にしない。"),
    ("2", SOFT, "残る借りは、一点だけ", "残るのは、最初の朝の請求。11の傷より前に発生している借りである。"),
    ("3", ACCENT, "請求は消せない", "5時59分にリンへ来る請求そのものは消せない。変えられるのは、払う人だけ。"),
    ("4", PIN, "番人が、存在で払う", "何十年ぶんの自分の存在で、最後の一点を払う。番人は、止まった1分の中にしかいない。"),
    ("5", DAWN, "リンが、自分を外す", "最後の一押しはリン自身。三人で針を進める。リンの明日（カケラ）も返す。"),
]
n = len(steps)
gap = 20
x0, y0 = 48, 140
bw = (W - 96 - gap * (n - 1)) // n
bh = 280
for i, (num, col, title, body) in enumerate(steps):
    x = x0 + i * (bw + gap)
    rbox(x, y0, bw, bh, BOX, col, rad=12, width=3)
    d.ellipse([x + 16, y0 + 16, x + 62, y0 + 62], fill=HEAD, outline=col, width=3)
    # center the number
    bb = d.textbbox((0, 0), num, font=fnum)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    t(x + 16 + (46 - tw) / 2, y0 + 16 + (46 - th) / 2 - 4, num, fnum, col)
    t(x + 20, y0 + 80, title, fb, GOLD)
    mt(x + 20, y0 + 122, body, fsmall, MUTED, bw - 40, 28)
    if i < n - 1:
        arrow(x + bw + 1, y0 + bh // 2, x + bw + gap - 2, y0 + bh // 2, color=col)

# ----- main result panel -----
ry = 456
rbox(48, ry, W - 96, 700, BOX, PIN, rad=14, width=3)
t(72, ry + 18, "針が進んだあと", fb, GOLD)

# left clock 5:59
cx1, cy1, cr = 280, ry + 280, 110
draw_clock(cx1, cy1, cr, 5 + 59 / 60.0, 59, second=59, glow=None)
t(cx1 - 70, cy1 + cr + 18, "止まった 5時59分", fclock, GOLD)
t(cx1 - 108, cy1 + cr + 56, "番人の居場所は、この1分", fsmall, MUTED)

# payment visual in the middle-left
# guardian offering toward the bill
gx, gy = 620, ry + 300
figure_guardian(gx, gy, fading=True)
t(gx - 70, gy + 86, "番人", fm, MUTED)
t(gx - 130, gy + 116, "存在で、最後の一点を払う", fsmall, GOLD)

# bill mark
bx, by = 880, ry + 250
rbox(bx, by, 280, 160, "#2a1f18", ACCENT, rad=10, width=3)
t(bx + 20, by + 16, "最初の朝の一点", fm, ACCENT)
mt(bx + 20, by + 54, "消せない請求。\n番人が払う。", fs, WHITE, 240, 32)

arrow(gx + 86, gy - 28, bx - 8, by + 80, color=PIN, aw=16, width=5)

# arrow to 6:00
arrow(bx + 290, by + 80, 1320, by + 80, color=GOLD, aw=18, width=5)
t(1180, by + 40, "針が進む", fm, GOLD)

# right clock 6:00 with glow
cx2, cy2 = 1520, ry + 280
# dawn rays
for i in range(10):
    ang = math.radians(-90 + i * 12 - 54)
    d.line(
        [
            (cx2 + 130 * math.cos(ang), cy2 + 130 * math.sin(ang)),
            (cx2 + 200 * math.cos(ang), cy2 + 200 * math.sin(ang)),
        ],
        fill="#5a4a28",
        width=3,
    )
draw_clock(cx2, cy2, cr, 6.0, 0, second=0, glow="#d4b06a", face="#2a2418")
t(cx2 - 86, cy2 + cr + 18, "6時を告げる時報", fclock, GOLD)
t(cx2 - 120, cy2 + cr + 56, "止まってから、初めて鳴る", fsmall, MUTED)

# Rin in the morning
rx, ryy = 1980, ry + 300
# light pool
d.ellipse([rx - 90, ryy + 60, rx + 90, ryy + 90], fill="#2a2418", outline="#5a4a28")
figure_rin(rx, ryy)
t(rx - 40, ryy + 86, "リン", fm, DAWN)
t(rx - 150, ryy + 116, "人として、明日へ戻る", fsmall, DAWN)

# result bullets under the clocks, right of Rin is tight so use a bottom strip in the panel
notes_y = ry + 530
rbox(72, notes_y, W - 144, 150, HEAD, LINE, rad=10, width=1)
bullets = [
    "リンの明日（カケラ、刻針、セコンドの光）も、このとき返す。",
    "番人は、止まった1分の中にしかいない。針が進めば居場所がなくなり、消えて記憶として残る。",
    "写し（RIN-06）は塔の記録に還る。人としてのリンは朝の街に残る。二人にはならない。",
    "返した記録の17番目「6時の鐘」が埋まる。真エンドの条件にはしない。",
]
for i, line in enumerate(bullets):
    t(96, notes_y + 14 + i * 32, "・" + line, fsmall, WHITE)

# ----- contrast: defeat ending -----
dy = 1180
rbox(48, dy, (W - 96) // 2 - 10, 300, BOX, ACCENT, rad=12, width=3)
t(72, dy + 16, "敗北エンドとの違い", fb, ACCENT)
mt(
    72,
    dy + 60,
    "番人は、留め具を握っている手。止まった時間は、留め具そのもの。手を砕くと、留め具は精算なしに落ちて、時計が動く。リンは消え、隣にいたはずの誰かを思い出せない。正しい外し方は、留め具そのものと向き合うこと。",
    fs,
    MUTED,
    (W - 96) // 2 - 60,
    32,
)

rbox(48 + (W - 96) // 2 + 10, dy, (W - 96) // 2 - 10, 300, BOX, SOFT, rad=12, width=3)
t(48 + (W - 96) // 2 + 34, dy + 16, "まだ仮のまま", fb, SOFT)
mt(
    48 + (W - 96) // 2 + 34,
    dy + 60,
    "これは仮決め。決定ではない。日常パートから始めることだけが、楓さんの決定。現代で、鈴音が自分の思い出を代償に差し出す場面を、どの歪みに置くかは、まだ柔らかい。",
    fs,
    MUTED,
    (W - 96) // 2 - 60,
    32,
)

t(48, 1508, "出典: docs/仮決め_2026-11-30.md、docs/ストーリー通し_2026-11-29.md　フォント: Noto Sans CJK JP", fmini, "#8b90a0")

out_concept = "/workspace/ue-game/docs/concept/true_ending_pay.png"
out_diagrams = "/workspace/ue-game/docs/diagrams/j_true_ending_pay.png"
im.save(out_concept, "PNG", optimize=True)
im.save(out_diagrams, "PNG", optimize=True)
print("saved", out_concept, im.size)
print("saved", out_diagrams, im.size)
