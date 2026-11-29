# -*- coding: utf-8 -*-
"""刻のカケラ 時系列と時代のつながり（仮決め）"""
from PIL import Image, ImageDraw, ImageFont

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
# index 0 = Noto Sans CJK JP
fr = ImageFont.truetype(R, 22, index=0)
fb = ImageFont.truetype(B, 24, index=0)
ft = ImageFont.truetype(B, 40, index=0)
fs = ImageFont.truetype(R, 20, index=0)
fm = ImageFont.truetype(B, 20, index=0)
fsmall = ImageFont.truetype(R, 18, index=0)
fmini = ImageFont.truetype(R, 16, index=0)
fclock = ImageFont.truetype(B, 28, index=0)
fsec = ImageFont.truetype(B, 22, index=0)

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

W, H = 2480, 1980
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
        lh = 26 if font in (fr, fs, fsmall) else 30
    yy = y
    for line in lines:
        d.text((x, yy), line, font=font, fill=fill)
        yy += lh
    return yy


def rbox(x, y, w, h, fill, outline=LINE, rad=10, width=2):
    d.rounded_rectangle([x, y, x + w, y + h], radius=rad, fill=fill, outline=outline, width=width)


def arrow(x1, y1, x2, y2, color=GOLD, aw=12):
    d.line([(x1, y1), (x2, y2)], fill=color, width=3)
    # simple triangle
    if x2 != x1 or y2 != y1:
        import math
        ang = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2, y2)
        p2 = (x2 - aw * math.cos(ang - 0.4), y2 - aw * math.sin(ang - 0.4))
        p3 = (x2 - aw * math.cos(ang + 0.4), y2 - aw * math.sin(ang + 0.4))
        d.polygon([p1, p2, p3], fill=color)


def step_box(x, y, w, h, bar, title, body):
    rbox(x, y, w, h, BOX, LINE)
    d.rectangle([x, y, x + 10, y + h], fill=bar)
    t(x + 22, y + 10, title, fm, GOLD)
    mt(x + 22, y + 40, body, fsmall, MUTED, w - 36, 24)


# ----- title -----
t(48, 28, "刻のカケラ　時系列と時代のつながり（仮決め 2026-11-29）", ft, GOLD)
t(48, 84, "核：止まった5時59分が、最初の朝と最後の朝をつないでいる。これは仮決め。決定ではない。", fs, MUTED)

# ----- section 1: flowing time -----
t(48, 130, "1. 時計が流れていたあいだ（番人の何十年）", fb, GOLD)

flow = [
    (PRES, "日常", "現代の刻見で、鈴音と暮らす。「6時の鐘を一緒に聞こうね」"),
    (ACCENT, "最初の朝 5:59", "帳尻が集まる一点。リンが光に包まれて消えかける。手を伸ばすと光が最初のカケラになる"),
    (PAST, "直し続ける", "帳尻を無視して直し、11の歪みを付ける。体が結晶化していく"),
    (RUI, "廃墟へ", "街は先の時代で廃墟に。救えた時期の意識を塔へ。RIN-06"),
    (ACCENT, "最後の朝 5:59", "またリンが消えかける。リン自身が留め具を選ぶ"),
    (PIN, "時計を止める", "世界ごと5時59分で止まる。6時の鐘は鳴らなくなる"),
]
n = len(flow)
gap = 16
x0, y0 = 48, 176
bw = (W - 96 - gap * (n - 1)) // n
bh = 196
for i, (bar, title, body) in enumerate(flow):
    x = x0 + i * (bw + gap)
    step_box(x, y0, bw, bh, bar, title, body)
    if i < n - 1:
        arrow(x + bw + 1, y0 + bh // 2, x + bw + gap - 2, y0 + bh // 2)

# ----- center: the pin -----
t(48, 396, "2. 止まった5時59分（同じ一点）", fb, GOLD)

# clock on the left-center
cx, cy, cr = 280, 640, 118
d.ellipse([cx - cr - 8, cy - cr - 8, cx + cr + 8, cy + cr + 8], outline=PIN, width=5)
d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill="#1a1d2a", outline=GOLD, width=3)
# ticks
import math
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
# hands at 5:59 — hour at ~5.983 * 30 = almost 6, actually 5:59 hour is just before 6
# hour angle: 0.5 deg per minute, 5*30 + 59*0.5 = 150+29.5 = 179.5 deg from 12, i.e. almost 6
# minute at 59: 59*6 = 354 deg from 12, almost 12
# We'll show slightly before 6 for hour, minute almost at 12
hour_ang = math.radians(-90 + 150 + 29.5)  # from 3-o'clock system: -90 is 12
min_ang = math.radians(-90 + 59 * 6)
d.line([cx, cy, cx + 52 * math.cos(hour_ang), cy + 52 * math.sin(hour_ang)], fill=WHITE, width=6)
d.line([cx, cy, cx + 82 * math.cos(min_ang), cy + 82 * math.sin(min_ang)], fill=ACCENT, width=4)
d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=PIN)
t(cx - 54, cy + cr + 16, "5時59分", fclock, GOLD)
t(cx - 70, cy + cr + 50, "秒針は59秒", fsec, MUTED)

# explanation boxes to the right of the clock
ex, ey = 460, 470
rbox(ex, ey, 1960, 370, BOX, PIN, rad=12, width=3)
t(ex + 28, ey + 16, "最初の朝と最後の朝は、同じ一点になる", fb, GOLD)
mt(
    ex + 28,
    ey + 56,
    "時計が流れていたあいだは、最初の朝も6時を過ぎ、リンは消え、カエデは何十年も直し続けた。その時間は本当に起きた。最後の朝、また5時59分にリンが消えかけて、世界の時計が止まった。止まったのは、この世界のすべての5時59分である。すでに過ぎたはずの最初の朝の、あの1分前が、最後の朝と同じ一点として再び開く。",
    fs,
    WHITE,
    1200,
    30,
)
mt(
    ex + 28,
    ey + 206,
    "番人が引いたのは、その最初の朝に立っている自分。何十年分の層（過去・現代・未来・廃墟）は、その一点からぶら下がっている。途中の自分を歴史から抜き出したわけではないので、番人が生まれなくなる、ということにはならない。プレイヤーの旅は、繰り返しではなく初回である。番人には、呼んでくれる人がいなかった。",
    fs,
    MUTED,
    1200,
    30,
)

# four hanging layers on the right of the explanation
layers = [
    (PAST, "過去", "ファンタジーの層。鐘つきのリン。双剣。"),
    (PRES, "現代", "最初の朝の層。鈴音。銃。止まって見える5:59。"),
    (FUT, "未来", "最後の朝の層。RIN-06。魔法。塔の下。"),
    (RUI, "廃墟", "先まで直した層。文字盤は5:59。結晶。"),
]
lx, ly = 1720, ey + 54
lw, lh = 660, 68
t(lx, ey + 16, "一点からぶら下がる層", fm, GOLD)
for i, (bar, title, body) in enumerate(layers):
    yy = ly + i * (lh + 8)
    rbox(lx, yy, lw, lh, BOX, bar, rad=8, width=3)
    d.rectangle([lx, yy, lx + 10, yy + lh], fill=bar)
    t(lx + 24, yy + 8, title, fm, GOLD)
    t(lx + 24, yy + 36, body, fsmall, MUTED)
    # hanging line from a rail
    if i == 0:
        d.line([(lx + 80, ey + 42), (lx + 80, yy)], fill=PIN, width=2)

# rail above layers
d.line([(lx, ey + 42), (lx + lw, ey + 42)], fill=PIN, width=3)

# ----- section 3: player journey -----
t(48, 870, "3. 止まったあと（プレイヤーの旅）", fb, GOLD)

journey = [
    (PRES, "日常パート（決定）", "本編の最初。1〜3分の操作。約束と、針の違和感。凍った水たまりや缶コーヒー。"),
    (ACCENT, "事故（仮決め）", "リンが光に包まれて消えかける。手を伸ばすと光がカケラになり、未来へ引かれる。"),
    (FUT, "未来で目覚め", "記憶はあいまい。刻守に勝てない。過去のリンが6時の鐘を鳴らす。"),
    (PAST, "過去へ", "小さな帳尻の実例。歪みを返し、力が残る。部分的な勝ちで現代へ。"),
    (PRES, "現代", "鈴音と街を守る。帳尻に気づく。部分的な勝ちで未来へ。"),
    (FUT, "未来の番人戦", "RIN-06は6時を待つ。勝って、とどめか見逃すかを選ぶ。"),
    (RUI, "廃墟と頂上", "記録室で真相。止まった時間と最終戦。止めるか、動かすか。"),
]
jn = len(journey)
jgap = 14
jx0, jy0 = 48, 916
jw = (W - 96 - jgap * (jn - 1)) // jn
jh = 220
for i, (bar, title, body) in enumerate(journey):
    x = jx0 + i * (jw + jgap)
    step_box(x, jy0, jw, jh, bar, title, body)
    if i < jn - 1:
        arrow(x + jw + 1, jy0 + jh // 2, x + jw + jgap - 2, jy0 + jh // 2)

# ----- endings -----
t(48, 1164, "4. エンディング分岐", fb, GOLD)

ends = [
    (ACCENT, "とどめ（敗北エンド）", "時計は動く。帳尻を返し切っていないので、リンは消え、隣にいたはずの誰かを思い出せない。結晶片が光る（2周目のヒント）。"),
    (HEAD, "止めたまま", "誰も失わないが、誰も前に進めない。5時59分のまま、塔に残る。止まった世界でリンを抱えて朽ちる道。"),
    (FUT, "時代エンド", "動かしたが、取り戻しが足りない。いちばん多く守った時代と、そこのリンだけが残る。同点なら現代。"),
    (PIN, "真エンド", "全部返しているので、留め具を外してもリンは人として残る。二人で針を進め、6時の鐘が鳴り、朝が来る。"),
]
ew = (W - 96 - 18 * 3) // 4
eh = 188
ey2 = 1210
for i, (bar, title, body) in enumerate(ends):
    x = 48 + i * (ew + 18)
    rbox(x, ey2, ew, eh, BOX, bar if bar != HEAD else LINE, rad=10, width=3)
    d.rectangle([x, ey2, x + 10, ey2 + eh], fill=bar if bar != HEAD else LINE)
    t(x + 22, ey2 + 12, title, fm, GOLD)
    mt(x + 22, ey2 + 46, body, fsmall, MUTED, ew - 36, 26)

# footnote
t(48, 1420, "中心の悩みは隠さない。止まった世界でリンを抱えて朽ちるか、鐘を鳴らして明日を取り戻し、リンを残せるか。残せる条件は、序盤の帳尻の実例で先に見せる。", fs, MUTED)

# ----- key answers strip -----
t(48, 1474, "5. 「なぜ？」への答え（要点）", fb, GOLD)

answers = [
    ("誰を呼んだ？", "最初の朝に立つ自分。途中の自分ではない。初回の旅。"),
    ("何が変わる？", "無理に取り戻す役から、帳尻を返す逆向きの役へ。"),
    ("動かすと消える？", "返し切れば残る。返し切らなければ、動かすことは消えにつながる。"),
    ("事故を防げば？", "5時59分は帳尻の一点で、動かせない。手を伸ばすと光がカケラになる。"),
    ("リンは何回？", "消えかけは最初と最後。止まった今は同じ一点。RIN-06は写し。"),
    ("街を滅ぼした？", "傷は番人の罪。今のカエデは返す側。序盤に小さな実例。"),
    ("敵が動くのは？", "止まって見えるのは現代の5:59。層の中は動ける。澱から敵が湧く。"),
    ("なぜ逃がせる？", "できるのは引くことだけ。引くたび結晶化。部分的な勝ちで次へ。"),
    ("力の出所は？", "失われたものを返すときの残り。11の歪みとつながる。"),
    ("リンは道具？", "留め具は本人の選択。RIN-06は6時を待ち、ときに対立する。"),
    ("なぜ時計台へ？", "6時の鐘を二人で聞く約束。日常パートで先に見せる。"),
]
# 11 items in two rows: 6 + 5
aw = (W - 96 - 14 * 5) // 6
ah = 132
ay = 1520
for i, (title, body) in enumerate(answers):
    col = i if i < 6 else i - 6
    row = 0 if i < 6 else 1
    # second row centered-ish: 5 boxes, start offset
    if row == 1:
        x = 48 + (aw + 14) / 2 + col * (aw + 14)
    else:
        x = 48 + col * (aw + 14)
    y = ay + row * (ah + 12)
    rbox(int(x), y, aw, ah, BOX, LINE, rad=8)
    t(int(x) + 14, y + 10, title, fm, GOLD)
    mt(int(x) + 14, y + 40, body, fmini, MUTED, aw - 26, 22)

t(48, 1930, "出典: docs/ストーリー通し_2026-11-29.md　日常パートから始めることは決定。事故の光とカケラの出自は仮決め。楓さんに要確認なのは、真エンドのリンの残り方だけ。", fmini, "#8b90a0")

out_concept = "/workspace/ue-game/docs/concept/story_timeline.png"
out_diagrams = "/workspace/ue-game/docs/diagrams/i_story_timeline.png"
im.save(out_concept, "PNG", optimize=True)
im.save(out_diagrams, "PNG", optimize=True)
print("saved", out_concept, im.size)
print("saved", out_diagrams, im.size)
