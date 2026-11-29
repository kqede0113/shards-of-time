from PIL import Image, ImageDraw, ImageFont
R="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"; B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
f=ImageFont.truetype(R,22,index=0); fb=ImageFont.truetype(B,24,index=0); ft=ImageFont.truetype(B,36,index=0); fs=ImageFont.truetype(R,20,index=0)
cols=[("時代",170),("戦闘スタイル",230),("武器（入手のしかた）",610),("雑魚敵（特徴／効く武器）",560),("中ボス（守る歪み／戦い方）",520),("強化素材・工房",330)]
rows=[
 ("過去\nファンタジー","#4a3a22","双剣\n近接連撃・回避\nカウンター",
  [("刻針の双剣","初期。長針と短針の二本"),("鐘鉄の双剣","重い。溜め斬りで鐘の衝撃波。鐘つきのリンから"),("月影の双剣","速い。回避直後の反撃が伸びる。黒針の騎士戦のあと")],
  [("錆びた衛兵","鎧に歯車。盾で受けてから斬る"),("振り子コウモリ","揺れる軌道で飛ぶ。近づいたところを迎撃"),("砂時計スライム","斬ると二つに分かれる。古の印で砂を止める")],
  [("残鐘の大振り子","鐘楼の沈黙を守る。\n振り切った瞬間、軸を鐘鉄の双剣で打つ")],
  [("古鉄","鐘楼の鍛冶場で強化")]),
 ("現代\n現代日本","#4a2a35","銃\n弱点の一点狙い\n射程",
  [("刻銃セコンド","初期のハンドガン。秒針の弾。雨の交差点で拾う"),("雨止めのライフル","単発。溜めで弱点を貫く"),("駅時計の散弾","近距離で広がる。群れ向け。時計店の店主から")],
  [("止まり傘","止まった雨の中を漂う影。遠くから撃ち落とす"),("信号の亡霊","赤で止まり、青で突進。止まった瞬間に弱点を撃つ"),("改札ゴーレム","硬い。胸の時刻表示が弱点")],
  [("雨籠の大傘","止まった雨を守る。\n開いた傘の要をライフルで貫く")],
  [("ネジと部品","商店街の時計店で強化")]),
 ("未来\n近未来SF","#2e2a52","魔法\n広範囲・遠距離\n属性（火・氷・雷）",
  [("初炎の環","基本の術式環。火。時計塔AIのRIN-06から習う"),("凍刻の環","氷。敵の時間を遅らせる"),("雷鳴の環","雷。機械に連鎖する。執行者戦の前に入手")],
  [("巡回ドローン","群れで来る。雷が連鎖する"),("シールド・オートマタ","前面に盾。氷で止めて裏へ回る"),("データの幽霊","見えない。探る枝のハッキングで姿を出す")],
  [("環衛の巨機","警備網の暴走を守る。\n氷で止めて、雷を放熱口へ通す")],
  [("回路片","塔の製造室で強化")]),
 ("廃墟\n果て","#1f4a3a","全スタイル\n武器を持ち替える\n合わせ技が本領",
  [("新しい武器なし","双剣・銃・魔法を持ち替えて戦う"),("結晶化強化","廃墟でだけできる最終段階。武器が結晶をまとう")],
  [("止まった秒","小さい時計の飛行物体。双剣で迎撃"),("文字盤の番兵","中型。背中の文字盤を銃で撃つ"),("結晶の残響","3時代の雑魚の結晶版。元の弱点が効く")],
  [("十二刻の巨兵","封じられた文字盤を守る。\n秒を払い、背中の盤を銃で撃つ")],
  [("結晶片","全時代共通の希少素材"),("","時計塔の地下で結晶化強化")]),
]
pad=14; lh=32
def h(t):
    if isinstance(t,list):
        total=0
        for n,desc in t:
            total += (lh if n else 0) + len(desc.split("\n"))*lh + 8
        return total-8
    return len(t.split("\n"))*lh
fg=ImageFont.truetype(B,22,index=0)
W=sum(w for _,w in cols)+80
heights=[max(h(r[0]),h(r[2]),h(r[3]),h(r[4]),h(r[5]),h(r[6]))+2*pad for r in rows]
H=110+56+sum(heights)+190
im=Image.new("RGB",(W,H),"#14161f"); d=ImageDraw.Draw(im)
d.text((40,30),"武器 × 時代 × 雑魚敵 × 中ボス（仮決め 2026-11-29）",font=ft,fill="#f2d28b")
x0=40;y=110;x=x0
for name,w in cols:
    d.rectangle([x,y,x+w,y+56],fill="#2b3045",outline="#555b70"); d.text((x+pad,y+12),name,font=fb,fill="#f2d28b"); x+=w
y+=56
for r,hh in zip(rows,heights):
    x=x0
    cells=[r[0],r[2],r[3],r[4],r[5],r[6]]
    for i,((name,w),t) in enumerate(zip(cols,cells)):
        d.rectangle([x,y,x+w,y+hh],fill=r[1] if i==0 else "#1d2030",outline="#555b70")
        if isinstance(t,list):
            yy=y+pad
            for n,desc in t:
                if n: d.text((x+pad,yy),n,font=fg,fill="#f2d28b"); yy+=lh
                d.multiline_text((x+pad+18,yy),desc,font=f,fill="#e6e6e6",spacing=lh-26)
                yy += len(desc.split("\n"))*lh + 8
        else:
            d.multiline_text((x+pad,y+pad),t,font=fb if i==0 else f,fill="#eeeeee",spacing=lh-26)
        x+=w
    y+=hh
notes=["・お金は全時代共通の「刻砂（ときすな）」。店ではその時代のお金に見える。強化は工房で ＋1〜＋5、素材はその武器の時代のもの＋刻砂",
       "・回復は「時の雫」。見た目は時代ごと（薬草茶／缶コーヒー／ナノ剤）、効果は共通。スキルポイントはお金とは別（スキルツリー.mdのとおり）",
       "・番人戦の前に、その時代の武器を最低1本は必ず手に入る位置に置く",
       "・中ボスは各時代の大きな歪みの1つを守る山場。雑魚より大きく、番人ほどは特別にしない。新しい武器を試す場所にする"]
y+=24
for n in notes: d.text((x0,y),n,font=fs,fill="#cfd3e0"); y+=34
im.save("../d_weapons_enemies.png")
print(im.size)
