# 時代で変わる場所の対応表（仮決め 2026-11-29）。python3 map_table.py で docs/diagrams/map_5_correspondence.png
import os
from PIL import Image, ImageDraw, ImageFont
R="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"; B="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
f=ImageFont.truetype(R,21,index=0); fb=ImageFont.truetype(B,23,index=0); ft=ImageFont.truetype(B,36,index=0); fs=ImageFont.truetype(R,19,index=0)
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","map_5_correspondence.png")
cols=[("場所",230,"#2b3045"),("過去",340,"#4a3a22"),("現代",340,"#4a2a35"),("未来",340,"#2e2a52"),("廃墟",340,"#1f4a3a")]
rows=[
 ("A 塔の広場",["塔前の石畳広場\n黒針の騎士と戦う","時計台前広場\n敗北エンドで目覚める","塔広場\nオープニング、結晶壁の奥で\n歯車の執行者","塔の根元\n⑩封じられた文字盤\n十二刻の巨兵"]),
 ("時計塔",["石と木の時計塔\n時計の機械室","街の時計台\n2階の窓の奥に止まった時計","塔AIの管理塔\nRIN-06の管理室、製造室、時報機","5時59分で止まった塔\n地下 結晶炉、中層 記録室\n頂上 最終戦"]),
 ("苗と大木",["広場の端の苗","塔に届く大木\n登って2階の窓へ","ガラスの環で守られた保存樹","結晶になった大木の幹"]),
 ("B 時計塔の通り",["職人通り\n市場","時計台通り商店街\n時計店 刻見堂（工房）、コンビニ","高架プロムナード\n自販スタンド","崩れた大通り\n⑪落ちてこない瓦礫"]),
 ("C 鐘と駅",["鐘楼の丘\n①鐘楼の沈黙、残鐘の大振り子\n鐘楼の鍛冶場、鐘つきの小屋","刻見駅前\n④止まった雨、雨籠の大傘\n雨止めの影（夜の交差点）","環状線ターミナル\n⑦警備網の暴走、環衛の巨機","駅舎跡と鐘楼跡\n3つの鐘のうち2つ"]),
 ("6時の鐘",["鐘楼の鐘\nオープニングでただ一度鳴る","駅時計\n6時だけ鳴らない","塔の時報\n時報が狂っている","3つの鐘を廃墟から鳴らす\n頂上の扉が開く"]),
 ("D 水路",["運河と水車小屋\n②逆巻く水車","川沿いの住宅地\n鈴音の家","冷却水路と浄水区\n⑧凍りついた水路","干上がった運河"]),
 ("E 書庫の丘",["修道院の古書庫\n③白紙の年代記","刻見高校と図書館\n⑤巻き戻る放課後","記録アーカイブ\n番人の失敗の記録の写し","崩れた書庫"]),
 ("F 外れの森",["古い森と石の環","刻見公園\n⑥散らない桜","緑化ドーム\n⑨枯れ続ける温室","結晶の森"]),
 ("移動とセーブ",["日時計","街頭時計","時報ポール","止まった時計"]),
 ("リン",["鐘つきのリン\n鐘楼の丘","鈴音\n家は川沿い、ふだんは同行","RIN-06\n塔の管理室","リンの声の結晶\n各地区に1つずつ"]),
]
pad=12; lh=30
W=sum(c[1] for c in cols)+80
def hh(t): return len(t.split("\n"))*lh
heights=[max(hh(c) for c in r[1])+2*pad for r in rows]
H=100+54+sum(heights)+150
im=Image.new("RGB",(W,H),"#14161f"); d=ImageDraw.Draw(im)
d.text((40,28),"時代で変わる場所の対応表（仮決め 2026-11-29）",font=ft,fill="#f2d28b")
x0=40;y=100;x=x0
for name,w,c in cols:
    d.rectangle([x,y,x+w,y+54],fill=c,outline="#555b70"); d.text((x+pad,y+12),name,font=fb,fill="#f2d28b"); x+=w
y+=54
for (name,cells),h in zip(rows,heights):
    x=x0; d.rectangle([x,y,x+cols[0][1],y+h],fill="#2b3045",outline="#555b70"); d.text((x+pad,y+pad),name,font=fb,fill="#eeeeee"); x+=cols[0][1]
    for (cn,w,c),t in zip(cols[1:],cells):
        d.rectangle([x,y,x+w,y+h],fill="#1d2030",outline="#555b70")
        lines=t.split("\n")
        d.text((x+pad,y+pad),lines[0],font=fb,fill="#f2d28b")
        for i,l in enumerate(lines[1:],1): d.text((x+pad,y+pad+i*lh),l,font=f,fill="#e6e6e6")
        x+=w
    y+=h
notes=["・丸数字は大きな歪み（過去①〜③、現代④〜⑥、未来⑦〜⑨、廃墟⑩⑪）。11個は消えたものの結晶11個と1対1",
       "・歪みで失われたものは、廃墟の同じ座標に結晶として落ちている。地形と道の骨格は4時代共通で、建物と小物だけが変わる",
       "・工房は時代ごとに場所が変わる（鐘楼の鍛冶場、時計店 刻見堂、塔の製造室、塔の地下の結晶炉）"]
y+=22
for n in notes: d.text((x0,y),n,font=fs,fill="#cfd3e0"); y+=36
im.save(OUT); print(im.size)
