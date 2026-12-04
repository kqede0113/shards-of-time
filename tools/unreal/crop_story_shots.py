# 刻のカケラ: test_story.py が撮ったスクショ（エディタの画面ごと、Shot showui）から、ゲームの画面の所だけを切り出して JPEG にする
#   エディタのパネルの色（21,21,21 と 36,36,36）が 3 画素続く所を、ゲームの画面の端とみなす
#   ふつうの python で（PIL が要る）: python tools/unreal/crop_story_shots.py Saved/Screenshots/story_20261205/true
#   元の PNG は消す（--keep で残す）。一覧の contact.jpg も作る
import os
import sys

from PIL import Image

PANEL = ((21, 21, 21), (36, 36, 36))


def panel(c):
    return c[:3] in PANEL


def viewport_box(im):
    W, H = im.size
    px = im.load()
    y = H // 2
    left = 0
    while left < W // 3 and panel(px[left, y]):
        left += 1
    right = W // 2
    while right < W - 3 and not (panel(px[right, y]) and panel(px[right + 1, y]) and panel(px[right + 2, y])):
        right += 1
    x = (left + right) // 2
    top = H // 2
    while top > 3 and not (panel(px[x, top]) and panel(px[x, top - 1]) and panel(px[x, top - 2])):
        top -= 1
    bot = H // 2
    while bot < H - 3 and not (panel(px[x, bot]) and panel(px[x, bot + 1]) and panel(px[x, bot + 2])):
        bot += 1
    if right - left < W * 0.4 or bot - top < H * 0.4:
        return (0, 0, W, H)
    return (left, top + 3, right, bot)


def main():
    keep = "--keep" in sys.argv
    dirs = [a for a in sys.argv[1:] if not a.startswith("--")]
    for d in dirs:
        out = []
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith(".png"):
                continue
            src = os.path.join(d, f)
            im = Image.open(src).convert("RGB")
            box = viewport_box(im)
            dst = os.path.join(d, f[:-4] + ".jpg")
            im.crop(box).save(dst, quality=88)
            if not keep:
                os.remove(src)
            out.append(dst)
            print(dst, box)
        # 一覧（4 列）
        jpgs = sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".jpg") and f != "contact.jpg")
        if jpgs:
            tw, th = 480, 300
            cols = 4
            rows = (len(jpgs) + cols - 1) // cols
            sheet = Image.new("RGB", (tw * cols, (th + 22) * rows), (16, 16, 16))
            from PIL import ImageDraw
            dr = ImageDraw.Draw(sheet)
            for i, p in enumerate(jpgs):
                im = Image.open(p)
                im.thumbnail((tw, th))
                x, y = (i % cols) * tw, (i // cols) * (th + 22)
                sheet.paste(im, (x, y + 22))
                dr.text((x + 4, y + 4), os.path.basename(p)[:-4], fill=(230, 230, 230))
            sheet.save(os.path.join(d, "contact.jpg"), quality=85)


if __name__ == "__main__":
    main()
