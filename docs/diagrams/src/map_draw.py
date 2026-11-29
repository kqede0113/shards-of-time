# 刻のカケラ マップ俯瞰図（仮決め 2026-11-29）。python3 map_draw.py で docs/diagrams/map_*.png を出力
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Circle, Ellipse, Rectangle, FancyBboxPatch, Polygon
import numpy as np

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
fm.fontManager.addfont(R); fm.fontManager.addfont(B)
plt.rcParams["font.family"] = "Noto Sans CJK JP"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BG = "#14161f"; GOLD = "#f2d28b"; TXT = "#e6e6e6"; SUB = "#aab0c4"

# 地区の形（メートル。時計塔が原点、北が上）
DIST = {
    "A": ("circle", (0, 0), 72),
    "B": ("rect", (-48, -200, 96, 138)),
    "C": ("ellipse", (0, -268), 210, 140),
    "D": ("ellipse", (-215, -10), 160, 230),
    "E": ("ellipse", (0, 218), 230, 150),
    "F": ("ellipse", (218, 40), 160, 220),
}
DLABEL_POS = {"A": (0, 52), "B": (0, -78), "C": (0, -352), "D": (-215, 95), "E": (0, 275), "F": (218, 140)}

ERAS = {
 "past": dict(
  title="過去（ファンタジー）", fill="#3b2f1c", edge="#c9a35a", accent="#ffcf8f", road="#7a6646", water="#3d6a8a",
  names={"A":"塔前の石畳広場","B":"職人通り","C":"鐘楼の丘","D":"運河と水車小屋","E":"修道院の古書庫","F":"古い森と石の環"},
  marks=[("dist",1,(-5,-265),"鐘楼の沈黙"),("dist",2,(-205,25),"逆巻く水車"),("dist",3,(-30,232),"白紙の年代記"),
         ("mid",(55,-282),"残鐘の大振り子"),("guard",(0,-30),"黒針の騎士"),
         ("shop",(-30,-110),"市場"),("work",(55,-225),"鐘楼の鍛冶場"),("rin",(-65,-282),"鐘つきの小屋"),
         ("sapling",(-38,8),"苗"),
         ("clock",(55,-5),""),("clock",(28,-170),""),("clock",(-60,-240),""),("clock",(-180,-90),""),("clock",(60,190),""),("clock",(200,-40),"")],
  tower="石と木の時計塔。時計の機械室",
  slice=True, g1=None,
  notes=["G1で全域が開く（チュートリアル）","日時計が移動とセーブの点","鐘楼の鐘が、のちの3つの鐘の1つ"]),
 "present": dict(
  title="現代（現代日本）", fill="#3a2230", edge="#d0708a", accent="#ffb3c7", road="#7d5866", water="#3f6f95",
  names={"A":"時計台前広場","B":"時計台通り商店街","C":"刻見駅前","D":"川沿いの住宅地","E":"刻見高校と図書館","F":"刻見公園"},
  marks=[("dist",4,(0,-222),"止まった雨"),("dist",5,(25,215),"巻き戻る放課後"),("dist",6,(225,55),"散らない桜"),
         ("mid",(-45,-228),"雨籠の大傘"),("guard",(45,-232),"雨止めの影"),
         ("shop",(-30,-150),"コンビニ"),("work",(30,-115),"時計店 刻見堂"),("rin",(-232,-70),"鈴音の家"),
         ("sapling",(-38,8),"大木"),("bell",(0,-300),"駅時計"),("wake",(-32,-42),"敗北エンドの目覚め"),
         ("clock",(55,-5),""),("clock",(28,-170),""),("clock",(-80,-292),""),("clock",(-180,-90),""),("clock",(60,190),""),("clock",(200,-40),"")],
  tower="街の時計台。2階の窓の奥に止まった時計",
  slice=True, g1="present",
  notes=["G1では塔の広場と通りだけ（点線内）","G2（過去の番人戦）のあと全域が開く","中ボスは昼の止まった雨、番人は夜の雨で同じ交差点"]),
 "future": dict(
  title="未来（近未来SF）", fill="#232042", edge="#8f86ff", accent="#c8c2ff", road="#5a5690", water="#3aa3c9",
  names={"A":"塔広場","B":"高架プロムナード","C":"環状線ターミナル","D":"冷却水路と浄水区","E":"記録アーカイブ","F":"緑化ドーム"},
  marks=[("dist",7,(-10,-250),"警備網の暴走"),("dist",8,(-215,-35),"凍りついた水路"),("dist",9,(215,55),"枯れ続ける温室"),
         ("mid",(55,-280),"環衛の巨機"),("guard",(0,-32),"歯車の執行者"),
         ("shop",(-30,-110),"自販スタンド"),("work",(115,55),"塔の製造室",1),("rin",(-115,55),"RIN-06 塔の管理室",1),
         ("sapling",(-38,8),""),("bell",(115,-15),"塔の時報",1),("wake",(-30,-45),"オープニング"),
         ("clock",(55,-5),""),("clock",(28,-170),""),("clock",(-60,-260),""),("clock",(-180,-90),""),("clock",(60,190),""),("clock",(200,-40),"")],
  tower="塔AIの管理塔。管理室、製造室、時報機",
  slice=False, g1="future", wall=True,
  notes=["G1では塔の広場と通りだけ（点線内）","G3（現代の番人戦）のあと全域が開く","塔広場の結晶壁は初炎の環で壊す"]),
 "ruins": dict(
  title="廃墟（果て）", fill="#16302a", edge="#5fc4a0", accent="#a8f0d4", road="#3f6a5e", water="#2a3a36",
  names={"A":"塔の根元","B":"崩れた大通り","C":"駅舎跡と鐘楼跡","D":"干上がった運河","E":"崩れた書庫","F":"結晶の森"},
  marks=[("dist",10,(-40,-40),"封じられた文字盤"),("dist",11,(0,-135),"落ちてこない瓦礫"),
         ("mid",(42,-40),"十二刻の巨兵"),("final",(115,-15),"頂上 最終戦",1),
         ("work",(-115,55),"地下の結晶炉",1),("record",(115,55),"中層 番人の記録室",1),
         ("bell",(45,-280),"鐘楼の鐘"),("bell",(-35,-232),"駅時計"),("bell",(-115,-15),"塔の時報",1),
         ("sapling",(-38,8),""),
         ("voice",(-20,-165),""),("voice",(-70,-300),""),("voice",(-230,40),""),("voice",(-25,205),""),("voice",(235,10),""),("voice",(50,30),""),
         ("clock",(55,-5),""),("clock",(28,-170),""),("clock",(-60,-260),""),("clock",(-180,-90),""),("clock",(60,190),""),("clock",(200,-40),"")],
  tower="5時59分で止まった塔。地下に結晶炉、下層に文字盤の間、中層に番人の記録室、頂上で最終戦",
  slice=False, g1=None,
  notes=["G5（未来で番人を見逃す）で開く","3つの鐘を鳴らすと頂上の扉が開く（G6）","店はない。補給はほかの時代へ戻る"]),
}

ICON = {  # 種類: (形, 色, 中の字, 大きさ)
 "dist": ("D", "#f2a93b", None, 330), "mid": ("h", "#d9534f", "中", 420), "guard": ("o", "#6b3fa0", "番", 460),
 "final": ("*", "#ff5e7a", None, 900), "shop": ("s", "#3fa36b", "店", 300), "work": ("s", "#3f7fd0", "工", 300),
 "rin": ("o", "#c9ccd6", "リ", 330), "clock": ("o", "#f4f4f4", "時", 200), "bell": ("p", "#e8c547", "鐘", 380),
 "sapling": ("^", "#6fcf6f", None, 160), "wake": ("*", "#ffffff", None, 340), "record": ("s", "#8a6fd0", "記", 300),
 "voice": ("d", "#bfefff", None, 120),
}
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪"

def draw_base(ax, e, small=False):
    ax.set_facecolor(BG)
    # 外周の環状路と放射路
    ax.add_patch(Circle((0, 0), 150, fill=False, ec=e["road"], lw=5 if not small else 3, alpha=.8, zorder=1))
    for ang in (90, 180, 270, 0):
        a = np.radians(ang); ax.plot([62*np.cos(a), 330*np.cos(a)], [62*np.sin(a), 330*np.sin(a)], color=e["road"], lw=6 if not small else 3, alpha=.8, zorder=1)
    # 川筋（西）
    ys = np.linspace(-340, 340, 60); xs = -150 - 40*np.sin(ys/90)
    if e is ERAS["ruins"]:
        ax.plot(xs, ys, color=e["water"], lw=10, ls=(0, (2, 2)), zorder=1)
    elif e is ERAS["future"]:
        ax.plot([-150]*2, [-340, 340], color=e["water"], lw=10, zorder=1)
    else:
        ax.plot(xs, ys, color=e["water"], lw=12, zorder=1, alpha=.9)
    for k, d in DIST.items():
        if d[0] == "circle": p = Circle(d[1], d[2])
        elif d[0] == "rect": p = Rectangle(d[1][:2], d[1][2], d[1][3])
        else: p = Ellipse(d[1], d[2], d[3])
        p.set(fc=e["fill"], ec=e["edge"], lw=2.2, alpha=.92, zorder=2); ax.add_patch(p)
    rng = np.random.default_rng(7)
    for k, d in DIST.items():
        if k == "A": continue
        for _ in range(70 if not small else 50):
            if d[0] == "rect":
                x = rng.uniform(d[1][0]+6, d[1][0]+d[1][2]-14); y = rng.uniform(d[1][1]+6, d[1][1]+d[1][3]-14)
            else:
                t = rng.uniform(0, 2*np.pi); r = np.sqrt(rng.uniform(0, 1))*.9
                x = d[1][0] + r*d[2]/2*np.cos(t) - 5; y = d[1][1] + r*d[3]/2*np.sin(t) - 5
            ax.add_patch(Rectangle((x, y), rng.uniform(6, 14), rng.uniform(6, 14), fc=e["edge"], ec="none", alpha=.13, zorder=3))
    # 時計塔
    ax.add_patch(Circle((0, 0), 16, fc="#0d0f16", ec=GOLD, lw=2.5, zorder=6))
    ax.text(0, 0, "塔", ha="center", va="center", color=GOLD, fontsize=13 if not small else 8, fontweight="bold", zorder=7)

def draw_map(key, ax, small=False):
    e = ERAS[key]; draw_base(ax, e, small)
    fs = 1 if not small else .6
    for k, (x, y) in DLABEL_POS.items():
        ax.text(x, y, f"{k}  {e['names'][k]}", ha="center", va="center", color=e["accent"], fontsize=12.5*fs, fontweight="bold", zorder=8,
                bbox=dict(boxstyle="round,pad=0.25", fc="#0d0f16cc", ec="none"))
    if e.get("g1"):
        ax.add_patch(Polygon([(-80, 80), (80, 80), (80, -60), (60, -215), (-60, -215), (-80, -60)], closed=True, fill=False,
                             ec="#7fe7ff", lw=2, ls=(0, (6, 4)), zorder=9))
    if e.get("slice"):
        ax.add_patch(Rectangle((-58, -135), 116, 200, fill=False, ec="#ffffff", lw=2.2, ls=(0, (2, 3)), zorder=9))
        ax.text(62, -132, "スライス", color="#ffffff", fontsize=9.5*fs, zorder=9, ha="left", va="bottom")
    if e.get("wall"):
        ax.add_patch(Circle((0, -18), 40, fill=False, ec="#7fe7ff", lw=3, ls=(0, (1, 2)), zorder=9))
        ax.text(42, -64, "結晶壁", color="#7fe7ff", fontsize=9.5*fs, zorder=9, ha="left")
    for m in e["marks"]:
        kind = m[0]
        call = False
        if kind == "dist":
            _, n, (x, y), name = m[:4]
        else:
            _, (x, y), name = m[:3]; call = len(m) > 3
        if call:
            ax.plot([x, 0], [y, 0], color=GOLD, lw=1, ls=(0, (2, 2)), alpha=.7, zorder=5)
        shp, col, ch, sz = ICON[kind]
        sz = sz*(.45 if small else 1)
        ax.scatter([x], [y], marker=shp, s=sz, c=col, edgecolors="#111111", linewidths=1, zorder=10)
        if kind == "dist":
            ax.text(x, y, CIRC[n-1], ha="center", va="center", color="#1a1205", fontsize=11*fs, fontweight="bold", zorder=11)
        elif ch:
            ax.text(x, y, ch, ha="center", va="center", color="#111111" if kind in ("rin", "clock", "bell") else "#ffffff",
                    fontsize=(8 if kind == "clock" else 9.5)*fs, fontweight="bold", zorder=11)
        if name and not small:
            ax.text(x, y-15, name, ha="center", va="top", color=TXT, fontsize=8.8, zorder=11,
                    bbox=dict(boxstyle="round,pad=0.15", fc="#0d0f16aa", ec="none"))
    ax.set_xlim(-340, 340); ax.set_ylim(-372, 340); ax.set_aspect("equal"); ax.axis("off")
    if not small:
        ax.plot([-320, -220], [-362, -362], color=TXT, lw=3); ax.text(-270, -354, "100m", color=TXT, ha="center", fontsize=9)
        ax.annotate("", xy=(310, 330), xytext=(310, 285), arrowprops=dict(arrowstyle="-|>", color=TXT, lw=2)); ax.text(310, 270, "北", color=TXT, ha="center", fontsize=10)

LEG = [("dist", "大きな歪み（番号）"), ("mid", "中ボス"), ("guard", "番人戦"), ("final", "最終戦（塔の頂上）"), ("bell", "3つの鐘"),
       ("work", "工房（強化）"), ("shop", "店"), ("rin", "リン"), ("clock", "時計（移動とセーブ）"), ("sapling", "苗の場所"),
       ("record", "番人の記録室"), ("voice", "リンの声の結晶"), ("wake", "目覚めの場所")]

def legend(ax, key):
    e = ERAS[key]; ax.set_facecolor(BG); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    y = .97
    ax.text(0, y, "凡例", color=GOLD, fontsize=13, fontweight="bold", va="top"); y -= .05
    used = {m[0] for m in e["marks"]}
    for k, lab in LEG:
        if k not in used: continue
        shp, col, ch, sz = ICON[k]
        ax.scatter([.04], [y], marker=shp, s=sz*.55, c=col, edgecolors="#111", zorder=3)
        if ch: ax.text(.04, y, ch, ha="center", va="center", fontsize=7.5, color="#111" if k in ("rin","clock","bell") else "#fff", fontweight="bold", zorder=4)
        ax.text(.1, y, lab, color=TXT, fontsize=10.5, va="center"); y -= .035
    if e.get("g1"):
        ax.plot([.0, .08], [y, y], color="#7fe7ff", ls=(0, (6, 4)), lw=2); ax.text(.1, y, "G1 で入れる範囲", color=TXT, fontsize=10.5, va="center"); y -= .035
    if e.get("slice"):
        ax.plot([.0, .08], [y, y], color="#fff", ls=(0, (2, 3)), lw=2); ax.text(.1, y, "バーティカルスライスの区画", color=TXT, fontsize=10.5, va="center"); y -= .03
    y -= .015
    ax.text(0, y, "大きな歪み", color=GOLD, fontsize=13, fontweight="bold", va="top"); y -= .05
    for m in e["marks"]:
        if m[0] == "dist":
            dk = [k for k,(x,yy) in DLABEL_POS.items()]
            ax.text(0, y, f"{CIRC[m[1]-1]} {m[3]}", color=e["accent"], fontsize=11, va="center"); y -= .034
    y -= .02
    ax.text(0, y, "時計塔の中", color=GOLD, fontsize=13, fontweight="bold", va="top"); y -= .045
    import textwrap
    for line in textwrap.wrap(e["tower"], 19):
        ax.text(0, y, line, color=TXT, fontsize=10.5, va="top"); y -= .03
    y -= .015
    ax.text(0, y, "この時代のポイント", color=GOLD, fontsize=13, fontweight="bold", va="top"); y -= .045
    for n in e["notes"]:
        for i, line in enumerate(textwrap.wrap(n, 19)):
            ax.text(0, y, ("・" if i == 0 else "　") + line, color=TXT, fontsize=10.5, va="top"); y -= .032

if __name__ == "__main__":
    for i, key in enumerate(["past", "present", "future", "ruins"], 1):
        fig = plt.figure(figsize=(16, 11), dpi=110, facecolor=BG)
        fig.text(.03, .955, f"刻見の街　{ERAS[key]['title']}", color=ERAS[key]["accent"], fontsize=24, fontweight="bold")
        fig.text(.03, .925, "マップ俯瞰図（仮決め 2026-11-29）。同じ土地を4時代で同じ座標に重ねる。街は約600m四方、時計塔が中心", color=SUB, fontsize=12)
        ax = fig.add_axes([.02, .02, .66, .89]); draw_map(key, ax)
        lg = fig.add_axes([.70, .03, .28, .88]); legend(lg, key)
        fig.savefig(os.path.join(OUT, f"map_{i}_{key}.png"), facecolor=BG); plt.close(fig)
    # 4時代まとめ
    fig = plt.figure(figsize=(16, 16), dpi=100, facecolor=BG)
    fig.text(.03, .965, "刻見の街　4時代の重ね合わせ（仮決め 2026-11-29）", color=GOLD, fontsize=24, fontweight="bold")
    for j, key in enumerate(["past", "present", "future", "ruins"]):
        ax = fig.add_axes([.02 + (j % 2)*.49, .48 - (j//2)*.47, .47, .43]); draw_map(key, ax, small=True)
        ax.set_title(ERAS[key]["title"], color=ERAS[key]["accent"], fontsize=17, fontweight="bold")
    fig.savefig(os.path.join(OUT, "map_0_all_eras.png"), facecolor=BG); plt.close(fig)
    print("ok")
