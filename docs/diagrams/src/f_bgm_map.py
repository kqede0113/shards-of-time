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
fid = ImageFont.truetype(R, 16, index=0)
fcat = ImageFont.truetype(B, 22, index=0)

BG = "#14161f"
GOLD = "#f2d28b"
MUTED = "#cfd3e0"
LINE = "#555b70"
WHITE = "#eeeeee"
HEAD = "#2b3045"

eras = [
    ("過去（ファンタジー）", "#4a3a22", "#ffcf8f"),
    ("現代（現代日本）", "#4a2a35", "#ffb3c7"),
    ("未来（近未来SF）", "#2e2a52", "#b6a8ff"),
    ("廃墟（果て）", "#1f4a3a", "#9ff0d0"),
]

# (category, cat_color, [(title, id, sub), x4])
grid = [
    ("年代", "#8fd3ff", [
        ("鐘楼の朝", "BGM_ERA_PAST", "探索・96BPM"),
        ("雨の交差点", "BGM_ERA_PRESENT", "探索・96BPM"),
        ("時報の回路", "BGM_ERA_FUTURE", "探索・96BPM"),
        ("5時59分の街", "BGM_ERA_RUINS", "探索・96BPM"),
    ]),
    ("敵戦", "#ffcf8f", [
        ("振り子の刃", "BGM_BATTLE_PAST", "雑魚戦・140BPM"),
        ("秒針の銃声", "BGM_BATTLE_PRESENT", "雑魚戦・140BPM"),
        ("環の閃光", "BGM_BATTLE_FUTURE", "雑魚戦・140BPM"),
        ("止まった秒", "BGM_BATTLE_RUINS", "雑魚戦・140BPM"),
    ]),
    ("中ボス", "#e8a0c0", [
        ("残鐘の揺れ", "BGM_MIDBOSS_PAST", "残鐘の大振り子"),
        ("開かない雨", "BGM_MIDBOSS_PRESENT", "雨籠の大傘"),
        ("封じる環", "BGM_MIDBOSS_FUTURE", "環衛の巨機"),
        ("十二の針", "BGM_MIDBOSS_RUINS", "十二刻の巨兵"),
    ]),
    ("番人戦", "#c9b4ff", [
        ("黒針の騎士", "BGM_BOSS_GUARDIAN_PAST", "刻守のテーマ"),
        ("雨止めの影", "BGM_BOSS_GUARDIAN_PRESENT", "刻守のテーマ"),
        ("歯車の執行者", "BGM_BOSS_GUARDIAN_FUTURE", "刻守・完成形"),
        ("再戦しない", "—", "廃墟は止まった時間だけ"),
    ]),
]

# story flow boxes: (label, sub, fill, accent, wide?)
flow = [
    ("タイトル\n刻のカケラ", "BGM_TITLE", "#262a38", GOLD),
    ("序章 負けイベ\n止められない針", "BGM_BOSS_GUARDIAN_OP", "#1f3a4d", "#8fd3ff"),
    ("6時の鐘\n（短い合図）", "BGM_STING_BELL_SIX", "#4a3a22", "#ffcf8f"),
    ("過去 → 現代 → 未来\n探索と敵戦、中ボス", "各時代の曲", "#2b3045", MUTED),
    ("未来の番人戦\n歯車の執行者", "BGM_BOSS_GUARDIAN_FUTURE", "#2e2a52", "#b6a8ff"),
]

flow_after = [
    ("とどめ\n敗北エンド", "BGM_END_DEFEAT", "#3a1f1f", "#ffd0d0"),
    ("見逃す\n廃墟へ", "探索は5時59分の街", "#1f4a3a", "#9ff0d0"),
]

finals = [
    ("最終戦 第1形態\n借りた顔", "BGM_BOSS_STOPPED_1", "#3a2a40", "#e8a0c0"),
    ("最終戦 第2形態\n動かない6時", "BGM_BOSS_STOPPED_2", "#4a3f12", GOLD),
]

ends = [
    ("止めたまま\n二人の5時59分", "BGM_END_STOP", "#2a2f3f", "#8090b0"),
    ("時代エンド\n残された朝", "BGM_END_ERA", "#3a3420", "#c0a050"),
    ("真エンド\n6時の鐘と朝", "BGM_END_TRUE", "#4a3f12", GOLD),
]

W, H = 2280, 1680
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)

def rr(xy, fill, outline=LINE, width=1, radius=14):
    d.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

def center_text(x, y, w, text, font, fill):
    bbox = d.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    d.text((x + (w - tw) / 2, y), text, font=font, fill=fill)

# title
d.text((48, 28), "刻のカケラ　BGMの対応図（仮決め 2026-11-29）", font=ft, fill=GOLD)
d.text((48, 82), "楓さんの指定どおり、年代・敵戦・ボス・第2形態で分ける。同じ旋律を時代ごとに編曲する。第2形態があるのはラスボス「止まった時間」だけ。", font=fs, fill=MUTED)

# legend
leg = [
    ("年代", "#8fd3ff"),
    ("敵戦", "#ffcf8f"),
    ("ボス（中ボス・番人・第1形態）", "#e8a0c0"),
    ("第2形態", GOLD),
]
lx = 48
ly = 122
for name, col in leg:
    rr((lx, ly, lx + 28, ly + 28), fill=col, outline=col, radius=6)
    d.text((lx + 38, ly + 2), name, font=fm, fill=WHITE)
    lx += 28 + 18 + int(d.textbbox((0, 0), name, font=fm)[2]) + 28

# ===== grid =====
left_w = 150
col_w = 480
x0 = 48
y0 = 180
header_h = 56
row_h = 118
cat_h = 44

# section label
d.text((x0, y0 - 8), "4時代の対応（同じ行は同じ旋律の編曲）", font=fb, fill=GOLD)

# header row
y = y0 + 36
rr((x0, y, x0 + left_w, y + header_h), fill=HEAD)
center_text(x0, y + 14, left_w, "区分", fb, GOLD)
x = x0 + left_w
for name, fill, accent in eras:
    rr((x, y, x + col_w, y + header_h), fill=fill, outline=accent, width=2)
    center_text(x, y + 14, col_w, name, fb, accent)
    x += col_w

y += header_h
for cat, cat_col, cells in grid:
    rr((x0, y, x0 + left_w, y + row_h), fill="#1a1d28", outline=cat_col, width=2)
    # vertical center category
    bbox = d.textbbox((0, 0), cat, font=fcat)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text((x0 + (left_w - tw) / 2, y + (row_h - th) / 2 - 2), cat, font=fcat, fill=cat_col)
    x = x0 + left_w
    for i, (title, bid, sub) in enumerate(cells):
        era_fill = eras[i][1]
        empty = (title == "再戦しない")
        fill = "#1a2220" if empty else "#1d2030"
        outline = "#3a8c6e" if empty else LINE
        rr((x, y, x + col_w, y + row_h), fill=fill, outline=outline, width=1)
        d.text((x + 22, y + 16), title, font=fb, fill="#9ff0d0" if empty else WHITE)
        d.text((x + 22, y + 52), bid, font=fid, fill="#9aa3bd")
        d.text((x + 22, y + 78), sub, font=fsmall, fill=MUTED)
        x += col_w
    y += row_h

grid_bottom = y

# motif note under grid
d.text((x0, grid_bottom + 16), "年代は「刻見の街のテーマ」、敵戦は「敵戦のテーマ」、中ボスは「中ボスのテーマ」、番人戦は「刻守のテーマ」。未来の番人戦だけ、刻守のテーマが最後まで鳴る。", font=fs, fill=MUTED)

# ===== story flow =====
fy = grid_bottom + 64
d.text((x0, fy), "物語の流れと曲が切り替わるところ", font=fb, fill=GOLD)
fy += 48

def box(x, y, w, h, title, sub, fill, accent, width=2):
    rr((x, y, x + w, y + h), fill=fill, outline=accent, width=width, radius=16)
    lines = title.split("\n")
    ty = y + 14
    for line in lines:
        center_text(x, ty, w, line, fm, WHITE)
        ty += 26
    center_text(x, y + h - 32, w, sub, fid, accent)

def arrow_h(x1, x2, ymid):
    d.line((x1, ymid, x2 - 10, ymid), fill="#9aa3bd", width=3)
    d.polygon([(x2, ymid), (x2 - 14, ymid - 7), (x2 - 14, ymid + 7)], fill="#9aa3bd")

def arrow_v(y1, y2, xmid):
    d.line((xmid, y1, xmid, y2 - 10), fill="#9aa3bd", width=3)
    d.polygon([(xmid, y2), (xmid - 7, y2 - 14), (xmid + 7, y2 - 14)], fill="#9aa3bd")

bw, bh, gap = 300, 110, 28
fx = x0
row1_y = fy
for i, (title, sub, fill, accent) in enumerate(flow):
    box(fx, row1_y, bw, bh, title, sub, fill, accent)
    if i < len(flow) - 1:
        arrow_h(fx + bw, fx + bw + gap, row1_y + bh // 2)
    fx += bw + gap

# branch from future guardian
branch_x = x0 + 4 * (bw + gap) + bw // 2  # center of last box (執行者)
# actually last box starts at x0 + 4*(bw+gap)
last_x = x0 + 4 * (bw + gap)
branch_x = last_x + bw // 2
arrow_v(row1_y + bh, row1_y + bh + 36, branch_x)

row2_y = row1_y + bh + 44
# two branches
left_w_box = bw
# place とどめ to the left of center, 見逃す to the right
box(branch_x - bw - 20, row2_y, bw, bh, flow_after[0][0], flow_after[0][1], flow_after[0][2], flow_after[0][3])
box(branch_x + 20, row2_y, bw, bh, flow_after[1][0], flow_after[1][1], flow_after[1][2], flow_after[1][3])

# arrows down from 見逃す to finals
spare_cx = branch_x + 20 + bw // 2
arrow_v(row2_y + bh, row2_y + bh + 36, spare_cx)

row3_y = row2_y + bh + 44
# finals side by side under 見逃す, then ends
f1x = spare_cx - bw - 14
f2x = spare_cx + 14
box(f1x, row3_y, bw, bh, finals[0][0], finals[0][1], finals[0][2], finals[0][3])
arrow_h(f1x + bw, f2x, row3_y + bh // 2)
box(f2x, row3_y, bw, bh, finals[1][0], finals[1][1], finals[1][2], finals[1][3], width=3)

# ends to the right of form 2
ex = f2x + bw + gap
ew = 250
eh = 90
d.text((ex, row3_y - 28), "最後の選択", font=fm, fill=GOLD)
for i, (title, sub, fill, accent) in enumerate(ends):
    ey = row3_y + i * (eh + 12)
    if i == 0:
        arrow_h(f2x + bw, ex, row3_y + bh // 2)
    box(ex, ey, ew, eh, title, sub, fill, accent, width=3 if i == 2 else 2)

# リンのテーマ callout on the left of row 2-3
call_x = x0
call_y = row2_y
call_w = 520
call_h = 168
rr((call_x, call_y, call_x + call_w, call_y + call_h), fill="#1d2030", outline=GOLD, width=1, radius=16)
d.text((call_x + 20, call_y + 16), "いつでも差し込む共通モチーフ", font=fm, fill=GOLD)
lines = [
    "リンのテーマ（BGM_LIN）…会話と同行。琥珀の瞳の旋律",
    "時計の鐘…街のどこかで鳴る。ただし6時だけは鳴らない",
    "6時の鐘…オープニングの転送と、真エンドで初めて完走する",
    "止まった秒針…廃墟とHUDの5時59分。カチッ、と止まって進まない",
]
yy = call_y + 52
for line in lines:
    d.text((call_x + 20, yy), line, font=fsmall, fill=MUTED)
    yy += 26

# footer
notes_y = row3_y + bh + 28
# the endings stack may be taller than form boxes
notes_y = max(notes_y, row3_y + 3 * (eh + 12))
d.text((x0, notes_y), "スライスで先に必要な曲: 鐘楼の朝、雨の交差点、振り子の刃、秒針の銃声。できればタイトルと、6時の鐘の短い合図。", font=fs, fill=GOLD)
d.text((x0, notes_y + 32), "時代を切り替えるときは、同じ拍のまま編曲だけが変わる（UEは MetaSounds と Quartz）。第1形態から第2形態も、次の小節の頭で層を足して切り替える。", font=fs, fill=MUTED)
d.text((x0, notes_y + 64), "曲名と番号は仮決め。決定ではない。詳細は docs/BGM一覧.md。", font=fs, fill="#9aa3bd")

out = "/workspace/ue-game/docs/diagrams/f_bgm_map.png"
im.save(out)
print("saved", out, im.size)
