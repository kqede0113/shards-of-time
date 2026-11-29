# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
fr = ImageFont.truetype(R, 22, index=0)
fb = ImageFont.truetype(B, 24, index=0)
ft = ImageFont.truetype(B, 36, index=0)
fs = ImageFont.truetype(R, 20, index=0)
fm = ImageFont.truetype(B, 20, index=0)
fsmall = ImageFont.truetype(R, 18, index=0)
fmini = ImageFont.truetype(R, 16, index=0)

BG = "#14161f"
GOLD = "#f2d28b"
MUTED = "#cfd3e0"
LINE = "#555b70"
WHITE = "#eeeeee"
HEAD = "#2b3045"
BOX = "#1d2030"
PAST = "#4a3a22"
PRES = "#4a2a35"
FUT = "#2e2a52"
RUI = "#1f4a3a"

W, H = 2000, 1680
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


def box(x, y, w, h, fill, outline=LINE, r=8):
    d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=fill, outline=outline, width=2)


def t(x, y, text, font=fr, fill=WHITE):
    d.text((x, y), text, font=font, fill=fill)


def mt(x, y, text, font, fill, width, lh=None):
    lines = wrap_text(text, font, width) if "\n" not in text else text.split("\n")
    if lh is None:
        lh = 28 if font == fr or font == fs else 32
    yy = y
    for line in lines:
        d.text((x, yy), line, font=font, fill=fill)
        yy += lh
    return yy


# title
t(48, 28, "成長と習熟度（仮決め 2026-11-29）", ft, GOLD)
t(48, 80, "キャラ全体のレベルは置かない。成長はスキルツリーと武器の強化の2本。画面に出す数字は、時代ごとの習熟度。", fs, MUTED)

# ---- 1. two tracks ----
t(48, 126, "1. 成長の2本立て", fb, GOLD)
tracks = [
    (PAST, "スキルツリー", "過去・現代・未来の各時代に、戦う枝と探る枝。前の時代で覚えたスキルはそのまま持っていける。新しい時代の枝は0から育つ。"),
    (FUT, "武器の強化", "各武器を工房で＋1〜＋5。素材はその武器の時代のもの＋刻砂。廃墟だけで結晶化（最終段階）。習熟度とは別。"),
]
x = 48
for fill, title, desc in tracks:
    box(x, 168, 930, 130, BOX)
    d.rectangle([x, 168, x + 12, 298], fill=fill)
    t(x + 28, 180, title, fb, GOLD)
    mt(x + 28, 216, desc, fs, WHITE, 880, 28)
    x += 954

# ---- 2. flow ----
t(48, 320, "2. 経験から習熟度までの流れ", fb, GOLD)
flow = [
    ("#3a3220", "今いる時代の行動"),
    ("#4a2a28", "戦う枝／探る枝の経験"),
    ("#3a3048", "60経験で\nスキルポイント1"),
    ("#2a3a48", "共通のスキルポイント\nどの枝にも使える"),
    ("#3a3a20", "その時代から得た\nポイントで習熟度"),
]
fw, fh = 300, 100
gap = 36
fx0 = 48
fy = 364
arrow_w = 36
for i, (fill, label) in enumerate(flow):
    x = fx0 + i * (fw + gap)
    box(x, fy, fw, fh, fill)
    lines = label.split("\n")
    ty = fy + (fh - 28 * len(lines)) // 2
    for line in lines:
        bb = d.textbbox((0, 0), line, font=fm)
        tw = bb[2] - bb[0]
        d.text((x + (fw - tw) / 2, ty), line, font=fm, fill=WHITE)
        ty += 28
    if i < len(flow) - 1:
        ax = x + fw + 6
        ay = fy + fh // 2
        d.polygon([(ax, ay - 8), (ax + 24, ay), (ax, ay + 8)], fill=GOLD)

t(48, 480, "大きな歪みを直す、番人戦を乗り越える、結晶を回収すると、多めに入る。その時代にいるほど、その枝の経験は貯まりやすい。", fsmall, MUTED)

# ---- 3. ranks ----
t(48, 520, "3. 習熟度の段階（過去・現代・未来の3時代だけ。廃墟にはバーを置かない）", fb, GOLD)
ranks = [
    ("未踏", "0（未入場）", "#1a1c24"),
    ("I 入門", "1", "#3a3220"),
    ("II 慣れ", "6", "#4a3a22"),
    ("III 習熟", "12", "#3a3040"),
    ("IV 達者", "18", "#2e3a30"),
    ("V 極み", "24", "#4a3f12"),
]
rw = 300
rh = 88
for i, (name, need, fill) in enumerate(ranks):
    x = 48 + i * (rw + 16)
    box(x, 564, rw, rh, fill, GOLD if i == 5 else LINE)
    t(x + 16, 576, name, fb, GOLD)
    t(x + 16, 612, "その時代から得たPt  " + need, fsmall, MUTED)

t(48, 664, "本編を一通り進めると、その時代はだいたい「達者」（18前後）になる。「極み」は戻って封印スキルを取ったり、廃墟でそのスタイルを使ったりした先。", fsmall, MUTED)

# ---- 4. exp table + era yield side by side ----
t(48, 704, "4. 経験の入り方（60経験＝スキルポイント1）", fb, GOLD)

exp_rows = [
    ("行動", "入る枝", "経験"),
    ("雑魚を倒す", "戦う", "10"),
    ("上手い回避・弱点", "戦う", "3"),
    ("中ボスを倒す", "戦う", "60"),
    ("番人戦を乗り越える", "戦う", "80"),
    ("謎を解く・新しい場所を開く", "探る", "20"),
    ("話を聞く・伏線を見つける", "探る", "15"),
    ("大きな歪みを直す", "両方に40ずつ", "80"),
    ("消えたものの結晶を回収", "探る", "40"),
    ("リンの声の結晶を拾う", "探る", "20"),
]
cols = [("行動", 420), ("入る枝", 220), ("経験", 120)]
tx, ty = 48, 748
# header
hx = tx
for name, cw in cols:
    d.rectangle([hx, ty, hx + cw, ty + 36], fill=HEAD, outline=LINE)
    t(hx + 10, ty + 6, name, fm, GOLD)
    hx += cw
ty += 36
for i, row in enumerate(exp_rows[1:]):
    hx = tx
    fill = "#1a1d28" if i % 2 == 0 else "#222532"
    for (name, cw), val in zip(cols, row):
        d.rectangle([hx, ty, hx + cw, ty + 32], fill=fill, outline=LINE)
        t(hx + 10, ty + 5, val, fsmall, WHITE)
        hx += cw
    ty += 32

# era yield box
box(860, 748, 1092, 324, BOX)
t(880, 762, "5. 1時代あたりの目安と、合わせ技", fb, GOLD)
bullets = [
    "過去の本編でおよそ20、現代で21、未来で22ポイント。廃墟でおよそ15（使ったスタイルの枝へ入る）。",
    "スキルを全部買うと88ポイント。本編だけだと時代の枝はほぼ埋まり、合わせ技はいくつか残る。寄り道と結晶をしっかり拾うと、初周でも88に届く。",
    "合わせ技の必要ポイントは、今の2〜3のまま。三重の型も3のまま。高くすると、最終戦の型が届きにくくなる。",
    "2周目はスキルと武器の強化を持ち越す（仮決めその1のとおり）。真エンドに2周目は必須にしない。",
]
yy = 804
for b in bullets:
    yy = mt(880, yy, "・" + b, fs, WHITE, 1050, 28)
    yy += 8

# ---- 6. ruins exp + HUD ----
t(48, 1090, "6. 廃墟での経験と、画面での見せ方", fb, GOLD)
box(48, 1134, 930, 280, BOX)
t(68, 1148, "廃墟での経験", fb, GOLD)
ruins = [
    "廃墟にはスキルツリーの区画も、習熟度のバーも置かない。",
    "経験は、使ったスタイルの枝に入る。双剣は過去の戦う枝、銃は現代の戦う枝、魔法は未来の戦う枝。",
    "探る行動は、使った探る技の時代へ。技を使わなければ、開放済みの3時代に分けて入る。",
    "これで「これまで育てた技を全部使う場所」と、「行き来するほど育つ」がつながる。",
]
yy = 1188
for b in ruins:
    yy = mt(68, yy, "・" + b, fs, WHITE, 890, 28)
    yy += 4

box(1002, 1134, 950, 280, BOX)
t(1022, 1148, "HUD とメニュー", fb, GOLD)
hud = [
    "探索中のHUDには、習熟度のバーを常時出さない（景色を優先する）。",
    "段階が上がったときだけ、短い通知（「現代の習熟度が『慣れ』になった」）。",
    "スキルツリー画面の、各時代の区画にローマ数字と名前（I 入門〜V 極み）。上には残りのスキルポイント（従来どおり）。",
    "メニューを開いたときの上段に、3時代の紋章と習熟度を小さく並べる。武器の＋値はインベントリ側。",
]
yy = 1188
for b in hud:
    yy = mt(1022, yy, "・" + b, fs, WHITE, 910, 28)
    yy += 4

# footer notes
t(48, 1436, "理由と、代わりの案", fb, GOLD)
notes = [
    "理由: 全体レベルを足すと、新しい時代で弱くなった感じが出て、時代を行き来する遊びと合わない。習熟度は「その時代の枝をどれだけ育てたか」を、レベルと呼ばずに見せるためのもの。",
    "代わりの案: 経験100で1ポイントにする（数字は丸いが、時計の世界観とは結びつきにくい）。習熟度をHUDの時代ダイヤルの外周に常時出す（数字は分かりやすいが、探索中の画面が忙しくなる）。",
    "数字は仮置き。スライスのあとに、1時代の長さと照らし合わせて直す。",
]
yy = 1476
for n in notes:
    yy = mt(48, yy, "・" + n, fs, MUTED, 1900, 28)
    yy += 4

# 余白を切る
import numpy as np
arr = np.array(im)
bgv = (0x14, 0x16, 0x1f)
diff = abs(arr.astype(int) - bgv).sum(axis=2)
last = int((diff > 8).any(axis=1).nonzero()[0][-1])
im = im.crop((0, 0, W, min(H, last + 40)))
im.save("/workspace/ue-game/docs/diagrams/g_growth.png")
print("g_growth", im.size)
