# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
fr = ImageFont.truetype(R, 20, index=0)
fb = ImageFont.truetype(B, 22, index=0)
ft = ImageFont.truetype(B, 34, index=0)
fs = ImageFont.truetype(R, 18, index=0)
fm = ImageFont.truetype(B, 18, index=0)
fsmall = ImageFont.truetype(R, 16, index=0)

BG = "#14161f"
GOLD = "#f2d28b"
MUTED = "#cfd3e0"
LINE = "#555b70"
WHITE = "#eeeeee"
HEAD = "#2b3045"
BOX = "#1d2030"

ERA_COL = {
    "過去": "#4a3a22",
    "現代": "#4a2a35",
    "未来": "#2e2a52",
    "廃墟": "#1f4a3a",
}

W = 2400
# we'll compute H later; start with a large canvas then crop, or precompute

im = Image.new("RGB", (W, 2200), BG)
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


def text_h(text, font, max_w, lh):
    return len(wrap_text(text, font, max_w)) * lh


def draw_wrapped(x, y, text, font, fill, max_w, lh):
    lines = wrap_text(text, font, max_w)
    yy = y
    for line in lines:
        d.text((x, yy), line, font=font, fill=fill)
        yy += lh
    return yy


d.text((40, 24), "歪みの代償と守護値（仮決め 2026-11-29）", font=ft, fill=GOLD)
d.text((40, 72), "大きな歪み11個を直すとき、「どちらを守るか」を選ぶ。守った側の時代に守護値＋1。いちばん高い時代が、時代エンドで残る。同点なら現代を優先。", font=fs, fill=MUTED)
d.text((40, 98), "失われたものは、廃墟の同じ座標に結晶として落ち、拾い直せば真エンドの全回収に使える。日常の時代またぎ（苗と大木など）に代償は出さない。", font=fs, fill=MUTED)

# choice counts banner
banner_y = 128
d.rounded_rectangle([40, banner_y, 2360, banner_y + 70], radius=8, fill=BOX, outline=LINE, width=2)
d.text((56, banner_y + 10), "選択肢に出る回数（どの時代も勝ちうるように配分）", font=fm, fill=GOLD)
labels = [("過去 6回", "過去"), ("現代 6回", "現代"), ("未来 5回", "未来"), ("廃墟 5回", "廃墟")]
x = 56
for text, era in labels:
    x = 56 + [("過去 6回", "過去"), ("現代 6回", "現代"), ("未来 5回", "未来"), ("廃墟 5回", "廃墟")].index((text, era)) * 280
    d.rounded_rectangle([x, banner_y + 34, x + 160, banner_y + 62], radius=6, fill=ERA_COL[era], outline=LINE)
    d.text((x + 12, banner_y + 38), text, font=fsmall, fill=WHITE)
d.text((1200, banner_y + 36), "中ボスを倒しても、守護値は増えない（守っている歪みを直したときだけ）。量はいつも＋1。", font=fsmall, fill=MUTED)

cols = [
    ("番号", 70),
    ("歪みと場所", 340),
    ("選択肢A（守る／失われるもの）", 940),
    ("選択肢B（守る／失われるもの）", 940),
]
# rows data: num, era, name_place, A_era, A_text, B_era, B_text
rows = [
    ("①", "過去", "鐘楼の沈黙\n過去・C 鐘楼の丘",
     "過去", "鐘楼を守る（過去＋1）。失われるもの: 現代の駅前から「鐘楼まつり」の看板が消え、鈴音の祭りの御守りが無くなる。",
     "現代", "丘の下の暮らしを守る（現代＋1）。失われるもの: 過去の飾り鐘がひび割れ、リンの打ち方帳が白紙になる。"),
    ("②", "過去", "逆巻く水車\n過去・D 運河の水車小屋",
     "過去", "水車を守る（過去＋1）。失われるもの: 現代の川沿いの庭がやせ、鈴音の家の「川の写真」が消える。",
     "現代", "川下の住宅を守る（現代＋1）。失われるもの: 水車は止まり、粉を挽く音が街から失われる。"),
    ("③", "過去", "白紙の年代記\n過去・E 修道院の古書庫",
     "過去", "年代記を守る（過去＋1）。失われるもの: 廃墟の崩れた書庫から、対応する記録の残骸が粉になる。",
     "廃墟", "廃墟に残る記録を守る（廃墟＋1）。失われるもの: 年代記の続きは空白のまま残る。歪みは止まり、これ以上は消えない。"),
    ("④", "現代", "止まった雨\n現代・C 刻見駅前の交差点",
     "現代", "交差点の日常を守る、雨を流す（現代＋1）。失われるもの: 未来の時報が一日分ずれた記録になり、RIN-06の定時の感覚がにぶる。",
     "未来", "時報の正しさを守る（未来＋1）。失われるもの: 交差点の雨宿りの屋根と、鈴音のよく持っていた折り畳み傘が消える。"),
    ("⑤", "現代", "巻き戻る放課後\n現代・E 刻見高校",
     "現代", "放課後の時間を進める（現代＋1）。失われるもの: 同じ丘の古書庫から、生徒の名の頁が消える。",
     "過去", "古い名簿と記録を守る（過去＋1）。失われるもの: 放課後の部室の記憶が薄れ、鈴音の部活のバッジが消える。"),
    ("⑥", "現代", "散らない桜\n現代・F 刻見公園",
     "現代", "公園の季節を進める（現代＋1）。失われるもの: 廃墟の結晶の森にある、桜の形の結晶が崩れる。",
     "廃墟", "止まった季節の層を守る（廃墟＋1）。失われるもの: 桜は散る。鈴音と撮った満開の写真がアルバムから消える。"),
    ("⑦", "未来", "警備網の暴走\n未来・C 環状線ターミナル",
     "未来", "人の出入りと安全を守る（未来＋1）。失われるもの: 塔の古い通行記録が結晶に閉じる。記録室への本編ルートは残す。",
     "廃墟", "塔の記録を守る（廃墟＋1）。失われるもの: 警備は穏やかになるが、RIN-06の管理室の声のログが欠ける。"),
    ("⑧", "未来", "凍りついた水路\n未来・D 冷却水路",
     "未来", "塔の冷却を守る（未来＋1）。失われるもの: 運河の水かさが減り、水車小屋の水路が干る。",
     "過去", "運河の流れを守る（過去＋1）。失われるもの: 冷却は別回路で足りるが、浄水区の庭園が枯れる。"),
    ("⑨", "未来", "枯れ続ける温室\n未来・F 緑化ドーム",
     "未来", "ドームの植物を守る（未来＋1）。失われるもの: 現代の公園の苗床が空き地になり、植樹の記録が消える。",
     "現代", "公園の緑と苗の記憶を守る（現代＋1）。失われるもの: ドームは種の保管だけになり、花は咲かなくなる。"),
    ("⑩", "廃墟", "封じられた文字盤\n廃墟・A 文字盤の間",
     "廃墟", "文字盤の記録を開く（廃墟＋1）。失われるもの: 未来の管理室から、文字盤の監視ログが消える。",
     "未来", "RIN-06の管理ログを守る（未来＋1）。失われるもの: 文字盤は必要分だけ開き、奥の痛みの記録は結晶の奥へ。記録室の本編は読める。"),
    ("⑪", "廃墟", "落ちてこない瓦礫\n廃墟・B 崩れた大通り",
     "廃墟", "大通りを開く（廃墟＋1）。失われるもの: 過去の職人通りの看板と屋台の跡が、最初からなかったことになる。",
     "過去", "通りの古い姿を守る（過去＋1）。失われるもの: 脇道で塔へ行ける。大通りの「止まった崩壊」の光景は失われ、空の瓦礫は落ちて消える。"),
]

pad = 10
lh = 24
x0, y = 40, 220
# header
hx = x0
header_h = 44
for name, cw in cols:
    d.rectangle([hx, y, hx + cw, y + header_h], fill=HEAD, outline=LINE)
    d.text((hx + pad, y + 10), name, font=fb, fill=GOLD)
    hx += cw
y += header_h

row_heights = []
for rec in rows:
    num, era, place, a_era, a_text, b_era, b_text = rec
    h_place = text_h(place, fs, cols[1][1] - 2 * pad, lh)
    h_a = text_h(a_text, fs, cols[2][1] - 2 * pad - 8, lh)
    h_b = text_h(b_text, fs, cols[3][1] - 2 * pad - 8, lh)
    hh = max(h_place, h_a, h_b) + 2 * pad + 4
    row_heights.append(max(hh, 70))

for rec, hh in zip(rows, row_heights):
    num, era, place, a_era, a_text, b_era, b_text = rec
    hx = x0
    # num
    d.rectangle([hx, y, hx + cols[0][1], y + hh], fill=ERA_COL[era], outline=LINE)
    d.text((hx + 16, y + hh // 2 - 12), num, font=fb, fill=GOLD)
    hx += cols[0][1]
    # place
    d.rectangle([hx, y, hx + cols[1][1], y + hh], fill=BOX, outline=LINE)
    draw_wrapped(hx + pad, y + pad, place, fs, WHITE, cols[1][1] - 2 * pad, lh)
    hx += cols[1][1]
    # A
    d.rectangle([hx, y, hx + cols[2][1], y + hh], fill=BOX, outline=LINE)
    d.rectangle([hx, y, hx + 8, y + hh], fill=ERA_COL[a_era])
    draw_wrapped(hx + pad + 8, y + pad, a_text, fs, WHITE, cols[2][1] - 2 * pad - 8, lh)
    hx += cols[2][1]
    # B
    d.rectangle([hx, y, hx + cols[3][1], y + hh], fill=BOX, outline=LINE)
    d.rectangle([hx, y, hx + 8, y + hh], fill=ERA_COL[b_era])
    draw_wrapped(hx + pad + 8, y + pad, b_text, fs, WHITE, cols[3][1] - 2 * pad - 8, lh)
    y += hh

# notes
y += 24
d.text((40, y), "守護値の出方と、画面での扱い", font=fb, fill=GOLD)
y += 36
notes = [
    "どちらを選んでも、その場の歪みは直り、物語は先に進む。失われるのは別の時代の具体的な物や記憶で、進行そのものを止めない。",
    "守護値は、選んだ瞬間にその場で＋1される。結果は、対になる時代の同じ土地に見える（看板が消える、水路が干る、など）。記録帳でも、守りの偏りを4つの紋章の光り方で見せる。数字そのものは、終盤の番人の記録室で確認できる。",
    "鈴音（リン）の持ち物や思い出が消えるのは、現代を守らなかったときのいくつか（御守り、川の写真、傘、部活のバッジ、満開の写真）。全部の選択がリンに当たるわけではない。",
    "真エンドの条件は、結晶11個と伏線の全回収。守護値は時代エンドのときだけ効く。だから、好きな方を守っても、結晶を拾い直せば真エンドには届く。",
    "6時の鐘が鳴らないこと（FS_009）は、どの選択でも変えない。真エンドまで、街のどの鐘も6時を打たない。",
    "代わりの案: 守護値をプレイヤーに一切見せない（物語の感触は残るが、時代エンドの理由が分かりにくい）。1つの歪みで＋2にする（点差がつきすぎる）。",
]
for n in notes:
    y = draw_wrapped(40, y, "・" + n, fs, MUTED, 2320, 26)
    y += 8

# crop to content
final = im.crop((0, 0, W, y + 32))
final.save("/workspace/ue-game/docs/diagrams/h_distortion_loss.png")
print("h_distortion_loss", final.size)
