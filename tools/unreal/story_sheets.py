# 刻のカケラ: 通しプレイの自動確認（test_story.py）のスクショを、章ごとの一覧の画像にまとめる（docs に入れる用）
#   先に crop_story_shots.py でゲームの所だけ切り出しておく（NN_<ラベル>.jpg）
#   ふつうの python で（PIL が要る）:
#     python tools/unreal/story_sheets.py Saved/Screenshots/story_20261205 trueb docs/通しプレイ
#   2 つ目はルートのフォルダ名（"trueb,erapast" のようにカンマでつなぐと、前のフォルダにないスクショを後ろから足す）
#   エンドだけのフォルダ（defeat / stop / past / present / future）があれば、最後の 1 枚にまとめる
import os
import sys

from PIL import Image, ImageDraw

CHAPTERS = [
    ("01_序章", ["daily_street", "daily_plaza", "e02", "wake", "loss"]),
    ("02_過去", ["past", "past_enemies", "e19", "d1", "d1_choice", "past_boss"]),
    ("03_現代", ["present", "e20", "present_enemies", "d4", "d4_choice", "d5", "d6", "present_boss"]),
    ("04_未来", ["future", "e22", "d7", "wall", "hall", "hall_fight", "e09", "e09_mask", "e09_choice", "spare"]),
    ("05_廃墟", ["ruins", "voice", "d10", "d10_marker", "record", "e12", "d11", "bell1", "bell3"]),
    ("06_最終戦と真エンド", ["top", "final1", "final2", "final_end", "final_choice", "true", "true_bell", "end_true", "restart"]),
]
ENDS = ["defeat", "stop", "past", "present", "future"]


def label_of(f):
    """NN_label.jpg -> label"""
    stem = os.path.splitext(f)[0]
    return stem.split("_", 1)[1] if "_" in stem and stem.split("_", 1)[0].isdigit() else stem


def sheet(paths, out, cols=3, tw=640, th=360):
    rows = (len(paths) + cols - 1) // cols
    im_out = Image.new("RGB", (tw * cols, (th + 22) * rows), (16, 16, 16))
    dr = ImageDraw.Draw(im_out)
    for i, (name, p) in enumerate(paths):
        im = Image.open(p).convert("RGB")
        im.thumbnail((tw, th))
        x, y = (i % cols) * tw, (i // cols) * (th + 22)
        im_out.paste(im, (x, y + 22))
        dr.text((x + 6, y + 5), name, fill=(230, 230, 230))
    im_out.save(out, quality=85)
    print(out, len(paths))


def main():
    base, route, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out_dir, exist_ok=True)
    shots = {}
    for r in route.split(","):
        rdir = os.path.join(base, r)
        for f in sorted(os.listdir(rdir)):
            if f.lower().endswith(".jpg") and f != "contact.jpg":
                shots.setdefault(label_of(f), os.path.join(rdir, f))
    used = set()
    for name, labels in CHAPTERS:
        paths = [(l, shots[l]) for l in labels if l in shots]
        used.update(l for l, _ in paths)
        if paths:
            sheet(paths, os.path.join(out_dir, name + ".jpg"))
    left = sorted(set(shots) - used)
    if left:
        print("章に入れていないスクショ:", left)
    ends = []
    for e in ENDS:
        d = os.path.join(base, e)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if f.lower().endswith(".jpg") and f != "contact.jpg":
                ends.append(("%s/%s" % (e, label_of(f)), os.path.join(d, f)))
    if ends:
        sheet(ends, os.path.join(out_dir, "07_ほかのエンド.jpg"), cols=4, tw=480, th=270)


if __name__ == "__main__":
    main()
