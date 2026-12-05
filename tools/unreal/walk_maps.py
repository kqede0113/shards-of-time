# 刻のカケラ: 歩き確認（walk_story.py）の、歩いた跡の地図と動画（2026-12-05）
#   ふつうの python で（numpy と PIL、動画は ffmpeg）:
#     python tools/unreal/walk_maps.py Saved/Screenshots/story_20261205/walk/walk1 [--video]
#   下地は walk_survey.py が作った Saved/walk_survey/（上から見た床の高さ。上 = +x、右 = +y）
#   出力（<run>/maps/）: 00_全体.png、章ごとの NN_<章>.png（場所ごとに切り出す）、summary.md / summary.json（章ごとの距離と時間）、
#     <run>/walk_trail.mp4（--video のとき）
#     線の色: 白 = 歩く、赤 = 戦い、水色 = 結晶を拾いに、灰 = 待ち。印: 黄 = 詰まった所、桃 = NG、赤の × = 倒れた所、橙 = テストのワープ
import csv
import json
import math
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SURVEY = os.path.join(ROOT, "Saved", "walk_survey")
FF = r"C:\Program Files\ffmpeg-8.1.2-essentials_build\ffmpeg-8.1.2-essentials_build\bin\ffmpeg.exe"
CH_ERA = {"日常パート": 1, "E02": 1, "序章": 2, "過去": 0, "現代": 1, "未来": 2, "見逃す": 2, "廃墟": 3, "記録室": 3,
          "三つの鐘": 3, "最終戦": 3, "真エンド": 1, "途中から": 3}
MODE_COL = {"walk": (255, 255, 255), "fight": (255, 70, 60), "crystal": (90, 230, 255), "idle": (150, 150, 150)}


def font(sz):
    for f in ("C:/Windows/Fonts/meiryo.ttc", "C:/Windows/Fonts/msgothic.ttc", "C:/Windows/Fonts/YuGothM.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


F14, F18, F24 = font(14), font(18), font(24)


def area(x, y, z):
    if z < -25000.0 and x > 50000.0:
        return "rooms"
    if z < -15000.0:
        return "hall"
    if z > 2200.0 and abs(x) < 4000.0 and abs(y) < 4000.0:
        return "top"
    return "town"


class Survey:
    def __init__(self, name):
        meta = json.load(open(os.path.join(SURVEY, name + ".json")))
        self.x0, self.y0, self.x1, self.y1, self.step = meta["box"]
        self.nx, self.ny = meta["nx"], meta["ny"]
        a = np.frombuffer(open(os.path.join(SURVEY, name + ".bin"), "rb").read(), dtype="<f4").reshape(self.ny, self.nx, 2)
        self.z, self.nz = a[:, :, 0], a[:, :, 1]

    def render(self, bx0, by0, bx1, by1, scale):
        """範囲 (x0..x1, y0..y1) を、1 マス = scale ピクセルで。上 = +x、右 = +y"""
        i0 = max(0, int((by0 - self.y0) / self.step))
        i1 = min(self.nx, int(math.ceil((by1 - self.y0) / self.step)) + 1)
        j0 = max(0, int((bx0 - self.x0) / self.step))
        j1 = min(self.ny, int(math.ceil((bx1 - self.x0) / self.step)) + 1)
        z = self.z[j0:j1, i0:i1]
        nz = self.nz[j0:j1, i0:i1]
        valid = ~np.isnan(z)
        if valid.any():
            lo, hi = np.nanpercentile(z, 2), np.nanpercentile(z, 98)
        else:
            lo, hi = 0.0, 1.0
        zn = np.clip((np.nan_to_num(z, nan=lo) - lo) / max(hi - lo, 1.0), 0, 1)
        shade = np.clip(0.55 + 0.45 * nz, 0, 1)
        r = (30 + 150 * zn) * shade
        g = (45 + 140 * zn) * shade
        b = (70 + 70 * (1 - zn)) * shade
        img = np.stack([r, g, b], -1).astype(np.uint8)
        img[valid & (nz < 0.7)] = [120, 50, 50]
        img[~valid] = [8, 8, 8]
        img = img[::-1, :, :]        # 行 0 = x の大きい側（上）
        im = Image.fromarray(img).resize((max(1, img.shape[1] * scale), max(1, img.shape[0] * scale)), Image.NEAREST)
        # 範囲の左上の座標（ピクセルにする関数で使う）
        ox = self.x0 + (j1 - 1) * self.step + self.step * 0.5
        oy = self.y0 + i0 * self.step - self.step * 0.5
        k = scale / self.step

        def px(x, y):
            return ((y - oy) * k, (ox - x) * k)
        return im, px


def load_run(run):
    pts = []
    with open(os.path.join(run, "trail.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                pts.append({"t": float(row["t"]), "label": row["label"], "ch": row["chapter"], "x": float(row["x"]), "y": float(row["y"]),
                            "z": float(row["z"]), "era": int(float(row["era"])), "mode": row["mode"]})
            except (ValueError, KeyError):
                pass
    ev = json.load(open(os.path.join(run, "events.json"), encoding="utf-8")) if os.path.exists(os.path.join(run, "events.json")) else {}
    rescues = []
    lp = os.path.join(run, "log.txt")
    if os.path.exists(lp):
        for line in open(lp, encoding="utf-8"):
            if "RESCUE" in line and "→ (" in line:
                try:
                    xyz = line.split("→ (")[1].split(")")[0].split(",")
                    rescues.append(tuple(float(v) for v in xyz))
                except (ValueError, IndexError):
                    pass
    return pts, ev, rescues


def draw_marks(dr, px, ev, rescues, ar, box, ch=None, ch_of=None):
    """印を描く。ch を渡すと、その章のものだけ（ch_of: ラベル → 章。章を持たない古い記録用）"""
    def inside(x, y, z):
        return area(x, y, z) == ar and box[0] <= x <= box[2] and box[1] <= y <= box[3]

    def mine(e):
        if ch is None:
            return True
        c = e.get("chapter") or (ch_of or {}).get(e.get("label"))
        return c == ch
    for s in ev.get("stuck", []):
        x, y, z = s["loc"]
        if inside(x, y, z) and mine(s):
            u, v = px(x, y)
            dr.ellipse([u - 6, v - 6, u + 6, v + 6], outline=(255, 230, 0), width=3)
    for e in ev.get("ng", []):
        if e.get("loc") and mine(e):
            x, y, z = e["loc"]
            if inside(x, y, z):
                u, v = px(x, y)
                dr.rectangle([u - 8, v - 8, u + 8, v + 8], outline=(255, 60, 255), width=3)
                dr.text((u + 10, v - 9), e["kind"], fill=(255, 120, 255), font=F14)
    for e in ev.get("death_list", []):
        x, y, z = e["loc"]
        if inside(x, y, z) and mine(e):
            u, v = px(x, y)
            dr.line([u - 7, v - 7, u + 7, v + 7], fill=(255, 40, 40), width=3)
            dr.line([u - 7, v + 7, u + 7, v - 7], fill=(255, 40, 40), width=3)
    for x, y, z in rescues:
        if inside(x, y, z):
            u, v = px(x, y)
            dr.ellipse([u - 9, v - 9, u + 9, v + 9], outline=(255, 150, 0), width=4)


def draw_trail(dr, px, pts, width=3):
    for a, b in zip(pts, pts[1:]):
        if math.hypot(a["x"] - b["x"], a["y"] - b["y"]) > 900.0:
            continue     # 進行役の移動・倒れて戻った所は線でつながない
        dr.line([px(a["x"], a["y"]), px(b["x"], b["y"])], fill=MODE_COL.get(b["mode"], (255, 255, 255)), width=width)


def survey_for(ar, era):
    name = {"town": "town_%d" % era, "hall": "hall", "rooms": "rooms", "top": "top"}[ar]
    p = os.path.join(SURVEY, name + ".json")
    return Survey(name) if os.path.exists(p) else None


def chapter_map(pts, ev, rescues, ch, out_png):
    groups = {}
    for p in pts:
        groups.setdefault(area(p["x"], p["y"], p["z"]), []).append(p)
    tiles = []
    for ar in ("town", "hall", "rooms", "top"):
        g = groups.get(ar)
        if not g or len(g) < 2:
            continue
        era = CH_ERA.get(ch, g[0]["era"] if g[0]["era"] >= 0 else 1)
        sv = survey_for(ar, era)
        xs, ys = [p["x"] for p in g], [p["y"] for p in g]
        # 場所が離れていれば（歪みの地区ごと）、かたまりに分けて切り出す
        clusters = []
        for p in g:
            for c in clusters:
                if abs(p["x"] - c["cx"]) < 9000 and abs(p["y"] - c["cy"]) < 9000:
                    c["pts"].append(p)
                    break
            else:
                clusters.append({"cx": p["x"], "cy": p["y"], "pts": [p]})
        if ar == "town" and (max(xs) - min(xs) > 40000 or max(ys) - min(ys) > 40000) and len(clusters) > 6:
            clusters = [{"cx": 0, "cy": 0, "pts": g}]
        for c in clusters:
            cp = c["pts"]
            if len(cp) < 2:
                continue
            m = 1500.0
            bx0, bx1 = min(p["x"] for p in cp) - m, max(p["x"] for p in cp) + m * 2.5     # 上は題の帯のぶん広く
            by0, by1 = min(p["y"] for p in cp) - m, max(p["y"] for p in cp) + m
            span = max(bx1 - bx0, by1 - by0)
            if sv is None:
                scale_px = 700.0 / span
                im = Image.new("RGB", (int((by1 - by0) * scale_px) + 1, int((bx1 - bx0) * scale_px) + 1), (20, 20, 24))

                def px(x, y, by0=by0, bx1=bx1, k=scale_px):
                    return ((y - by0) * k, (bx1 - x) * k)
            else:
                cells = span / sv.step
                scale = max(1, int(round(700.0 / cells)))
                im, px = sv.render(bx0, by0, bx1, by1, scale)
            dr = ImageDraw.Draw(im)
            draw_trail(dr, px, cp)
            draw_marks(dr, px, ev, rescues, ar, (bx0, by0, bx1, by1), ch, ev.get("_ch_of"))
            seen = set()
            for p in cp:
                if p["label"] not in seen and "+" not in p["label"]:
                    seen.add(p["label"])
                    u, v = px(p["x"], p["y"])
                    dr.ellipse([u - 4, v - 4, u + 4, v + 4], fill=(255, 255, 0))
                    dr.text((u + 6, v + 2), p["label"], fill=(255, 255, 160), font=F14)
            ttl = "%s / %s（%.0f, %.0f）" % (ch, {"town": "街", "hall": "時報機の間", "rooms": "仮の部屋", "top": "頂上"}[ar], c["cx"], c["cy"])
            dr.rectangle([0, 0, im.size[0], 26], fill=(0, 0, 0))
            dr.text((6, 3), ttl, fill=(255, 255, 255), font=F18)
            tiles.append(im)
    if not tiles:
        return False
    # 横に並べる（高さをそろえる）
    H = 720
    tiles = [t.resize((max(1, int(t.size[0] * H / t.size[1])), H)) if t.size[1] != H else t for t in tiles]
    W = sum(t.size[0] for t in tiles) + 6 * (len(tiles) - 1)
    out = Image.new("RGB", (W, H), (0, 0, 0))
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.size[0] + 6
    if out.size[0] > 3200:
        out = out.resize((3200, int(H * 3200 / out.size[0])))
    out.save(out_png)
    return True


def overview(pts, ev, rescues, out_png, video=None):
    sv = survey_for("town", 3)
    if sv is None:
        return
    town = [p for p in pts if area(p["x"], p["y"], p["z"]) == "town"]
    im, px = sv.render(-36000, -36000, 36000, 36000, 3)
    base = im.copy()
    dr = ImageDraw.Draw(im)
    cols = {}
    pal = [(255, 255, 255), (255, 200, 80), (120, 220, 255), (255, 120, 120), (160, 255, 140), (220, 140, 255), (255, 160, 220),
           (140, 180, 255), (255, 255, 120), (120, 255, 220), (255, 140, 60), (200, 200, 200)]
    for p in town:
        cols.setdefault(p["ch"], pal[len(cols) % len(pal)])
    for a, b in zip(town, town[1:]):
        if math.hypot(a["x"] - b["x"], a["y"] - b["y"]) > 900.0:
            continue
        dr.line([px(a["x"], a["y"]), px(b["x"], b["y"])], fill=cols[b["ch"]], width=3)
    draw_marks(dr, px, ev, rescues, "town", (-36000, -36000, 36000, 36000))
    y = 8
    for ch, c in cols.items():
        dr.rectangle([8, y + 4, 26, y + 18], fill=c)
        dr.text((32, y), ch, fill=(255, 255, 255), font=F18)
        y += 24
    im.save(out_png)
    if video:
        frames = os.path.join(os.path.dirname(out_png), "_frames")
        shutil.rmtree(frames, ignore_errors=True)
        os.makedirs(frames)
        # 1 コマ = 跡の 2 秒ぶん（実時間）。街の外（地下の部屋など）にいるあいだは止まる
        t_end = pts[-1]["t"] if pts else 0
        k = 0
        img = base.copy()
        d2_ = ImageDraw.Draw(img)
        idx = 1
        t = 0.0
        while t <= t_end + 2.0:
            while idx < len(town) and town[idx]["t"] <= t:
                a, b = town[idx - 1], town[idx]
                if math.hypot(a["x"] - b["x"], a["y"] - b["y"]) <= 900.0:
                    d2_.line([px(a["x"], a["y"]), px(b["x"], b["y"])], fill=cols[b["ch"]], width=3)
                idx += 1
            fr = img.copy()
            dd = ImageDraw.Draw(fr)
            cur = None
            for p in pts:
                if p["t"] <= t:
                    cur = p
                else:
                    break
            if cur:
                if area(cur["x"], cur["y"], cur["z"]) == "town":
                    u, v = px(cur["x"], cur["y"])
                    dd.ellipse([u - 7, v - 7, u + 7, v + 7], fill=(255, 0, 80))
                dd.rectangle([0, fr.size[1] - 34, fr.size[0], fr.size[1]], fill=(0, 0, 0))
                dd.text((8, fr.size[1] - 30), "%5.0f 秒  %s  %s" % (t, cur["ch"], cur["label"]), fill=(255, 255, 255), font=F24)
            fr.save(os.path.join(frames, "%05d.png" % k))
            k += 1
            t += 2.0
        subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(frames, "%05d.png"),
                        "-vf", "scale=1050:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", video], check=True)
        shutil.rmtree(frames, ignore_errors=True)


def summary(pts, ev, out_dir):
    """章ごとの、歩いた距離（進行役の移動・倒れて戻ったぶんは入れない）と、していたことの時間。summary.json と表（md）"""
    rows = {}
    for a, b in zip(pts, pts[1:]):
        r = rows.setdefault(b["ch"], {"m": 0.0, "walk": 0.0, "fight": 0.0, "crystal": 0.0, "idle": 0.0})
        dt = b["t"] - a["t"]
        if dt <= 0 or dt > 2.0:
            continue
        r[b["mode"] if b["mode"] in r else "idle"] += dt
        dd = math.dist((a["x"], a["y"], a["z"]), (b["x"], b["y"], b["z"]))
        if dd <= 900.0:
            r["m"] += dd / 100.0
    real = {c["name"]: c for c in ev.get("chapters", [])}
    lines = ["| 章 | 実時間（秒） | 道探しの立ち止まり | 歩いた距離（m） | 歩く | 戦い | 結晶 | 待ち（字幕・ムービー・選ぶ） |",
             "|----|----|----|----|----|----|----|----|"]
    tot = {"real": 0.0, "plan": 0.0, "m": 0.0, "walk": 0.0, "fight": 0.0, "crystal": 0.0, "idle": 0.0}
    for ch, c in real.items():
        r = rows.get(ch, {"m": 0.0, "walk": 0.0, "fight": 0.0, "crystal": 0.0, "idle": 0.0})
        lines.append("| %s | %.1f | %.1f | %.0f | %.0f | %.0f | %.0f | %.0f |" % (
            ch, c["real"], c.get("plan_wait", 0.0), r["m"], r["walk"], r["fight"], r["crystal"], r["idle"]))
        for k, v in (("real", c["real"]), ("plan", c.get("plan_wait", 0.0)), ("m", r["m"]), ("walk", r["walk"]), ("fight", r["fight"]),
                     ("crystal", r["crystal"]), ("idle", r["idle"])):
            tot[k] += v
    lines.append("| 合計 | %.1f | %.1f | %.0f | %.0f | %.0f | %.0f | %.0f |" % (
        tot["real"], tot["plan"], tot["m"], tot["walk"], tot["fight"], tot["crystal"], tot["idle"]))
    with open(os.path.join(out_dir, "summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"chapters": rows, "total": tot}, fh, ensure_ascii=False, indent=1)
    print("\n".join(lines))


def main():
    run = sys.argv[1]
    video = "--video" in sys.argv
    pts, ev, rescues = load_run(run)
    ev["_ch_of"] = {}
    for p in pts:
        ev["_ch_of"].setdefault(p["label"], p["ch"])
    out = os.path.join(run, "maps")
    os.makedirs(out, exist_ok=True)
    summary(pts, ev, out)
    order = []
    for p in pts:
        if p["ch"] not in order:
            order.append(p["ch"])
    n = 0
    for ch in order:
        cp = [p for p in pts if p["ch"] == ch]
        if len(cp) < 2:
            continue
        n += 1
        if chapter_map(cp, ev, rescues, ch, os.path.join(out, "%02d_%s.png" % (n, ch))):
            print("map", ch, len(cp))
    overview(pts, ev, rescues, os.path.join(out, "00_全体.png"), os.path.join(run, "walk_trail.mp4") if video else None)
    print("done", out)


if __name__ == "__main__":
    main()
