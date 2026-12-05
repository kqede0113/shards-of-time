# r24（2026-12-05）: 塔の広場（A）の環と通り（B）の建物の一軒ずつの場所を、町並みの生成（tools/blender/world_town.py）を Blender なしで流し直して取り出し、
#   「どこがどの家か」の表のテクスチャ T_HouseLUT を作る（PNG。UE への取り込みは setup_surfaces.py、MI の値は setup_house_variation.py）
#   生成の乱数の種と順番は同じなので、Blender で作った SM_Town_A / B_<時代> と同じ家の並びになる（メッシュは作らない。箱を作る関数は空にする）
#   表（Art/Textures/Town/T_HouseLUT.png）: 1024 × 16。行 = 時代 × 4 + 0 通りの +y 側 / 1 通りの -y 側（x -172〜-36m を 1024 に）/ 2 広場の環（角度 0〜360 度）。
#       各画素 R = その家の乱数 1、G = 乱数 2（1〜255）。家のない所は 0。M_SurfaceMaster の HouseVar / HouseHue / HouseEra が読む
# リポジトリ直下で（Blender も UE も要らない）: python tools/unreal/town_houses_lut.py
import json
import math
import os
import random
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender"))

# Blender のモジュールの代わり（読み込めるだけでよい）
for name in ("bpy", "bmesh", "mathutils"):
    m = types.ModuleType(name)
    sys.modules[name] = m
sys.modules["mathutils"].Vector = lambda *a, **k: None
sys.modules["mathutils"].Euler = lambda *a, **k: None
sys.modules["bmesh"].ops = types.SimpleNamespace()
sys.modules["bmesh"].new = lambda: None

import world_districts as WD  # noqa: E402
import world_town as WT  # noqa: E402


class NullKit:
    def __getattr__(self, name):
        return lambda *a, **k: None


WT.Kit = NullKit
WD.Kit = NullKit
PLACES = []
_orig_place = WT.place


def rec_place(k, era, ox, oy, yaw, w, d, r, shop=False):
    PLACES.append({"era": era, "x": ox, "y": oy, "yaw": yaw, "w": w, "d": d})
    return _orig_place(k, era, ox, oy, yaw, w, d, r, shop)


WT.place = rec_place

# 通り B の空け方（build_world.py と同じ: Tripo の家・未来/廃墟の Tripo の建物・階段の口）
houses = json.load(open(os.path.join(REPO, "Art", "Export", "World", "street_houses.json"), encoding="utf-8"))
RIDGE_STAIRS = (-95.0, -135.0)   # world_terraces.RIDGE_STAIRS（読み込むと地形の計算まで走るので写す）
out = {}
for era in ("Past", "Present", "Future", "Ruins"):
    keep = []
    if era in ("Past", "Present"):
        seen = set()
        for hh in sorted((h for h in houses if h["era"] == era), key=lambda h: -h["x"]):
            if hh["mesh"] in seen:
                continue
            seen.add(hh["mesh"])
            keep.append((1 if hh["y"] > 0 else -1, hh["x"] / 100 - hh["half_w"] / 100 - 0.4, hh["x"] / 100 + hh["half_w"] / 100 + 0.4))
    for _m, side, fx, fw, _d in WT.FEATURES.get(era, []):
        keep.append((side, fx - fw / 2 - 0.4, fx + fw / 2 + 0.4))
    for sx in RIDGE_STAIRS:
        for side in (1, -1):
            keep.append((side, sx - 2.2, sx + 2.2))
    PLACES.clear()
    WT.town_A(era)
    ring = list(PLACES)
    PLACES.clear()
    WT.town_B(era, keep)
    street = list(PLACES)
    out[era] = {"A": ring, "B": street}
    print(era, "ring", len(ring), "street", len(street))

json.dump(out, open(os.path.join(REPO, "Saved", "town_houses.json"), "w"), indent=0)

# 表のテクスチャ: 1024 × 16 の 1 枚。行 = 時代の番号 × 4 + （0 通りの +y 側 / 1 通りの -y 側 / 2 広場の環）。時代の番号 0 過去 / 1 現代 / 2 未来 / 3 廃墟
from PIL import Image  # noqa: E402
W = 1024
X0, X1 = -172.0, -36.0
im = Image.new("RGB", (W, 16), (0, 0, 0))
for ei, era in enumerate(("Past", "Present", "Future", "Ruins")):
    d = out[era]
    rnd = random.Random(1234 + sum(map(ord, era)))
    for h in d["B"]:
        row = ei * 4 + (0 if h["y"] > 0 else 1)
        r1, r2 = rnd.randint(1, 255), rnd.randint(1, 255)
        a = int(round((h["x"] - h["w"] / 2 - X0) / (X1 - X0) * W))
        b = int(round((h["x"] + h["w"] / 2 - X0) / (X1 - X0) * W))
        for i in range(max(0, a), min(W, b)):
            im.putpixel((i, row), (r1, r2, 0))
    for h in d["A"]:
        ang = math.degrees(math.atan2(h["y"], h["x"])) % 360
        r = math.hypot(h["x"], h["y"])
        half = math.degrees((h["w"] / 2) / max(r, 1.0))
        r1, r2 = rnd.randint(1, 255), rnd.randint(1, 255)
        for i in range(int(round((ang - half) / 360 * W)), int(round((ang + half) / 360 * W))):
            im.putpixel((i % W, ei * 4 + 2), (r1, r2, 0))
dst = os.path.join(REPO, "Art", "Textures", "Town")
os.makedirs(dst, exist_ok=True)
im.save(os.path.join(dst, "T_HouseLUT.png"))
print("wrote Art/Textures/Town/T_HouseLUT.png")
