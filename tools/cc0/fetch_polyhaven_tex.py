# Poly Haven（CC0、公開 API はキー不要）のテクスチャ（2k の色・法線 GL・ARM）を Art/CC0/polyhaven_tex/<id>/ に落とし、
# 作者を Art/CC0/polyhaven_tex/info.json に足す。tools/unreal/setup_surfaces.py と同じ並び。出典は docs/クレジット.md に書く
# 使い方（リポジトリ直下で）: python tools/cc0/fetch_polyhaven_tex.py <id> [<id> ...]
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "CC0", "polyhaven_tex")
UA = {"User-Agent": "shards-of-time-asset-fetch"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        return r.read()


info_path = os.path.join(OUT, "info.json")
info = json.load(open(info_path, encoding="utf-8")) if os.path.exists(info_path) else {}
for aid in sys.argv[1:]:
    files = json.loads(get("https://api.polyhaven.com/files/%s" % aid))
    d = os.path.join(OUT, aid)
    os.makedirs(d, exist_ok=True)
    for key, name in (("Diffuse", "diff"), ("nor_gl", "nor_gl"), ("arm", "arm")):
        f = files[key]["2k"]["jpg"]
        open(os.path.join(d, "%s_%s_2k.jpg" % (aid, name)), "wb").write(get(f["url"]))
    meta = json.loads(get("https://api.polyhaven.com/info/%s" % aid))
    info[aid] = {"name": meta.get("name"), "authors": list(meta.get("authors", {}).keys())}
    print(aid, "ok", info[aid])
json.dump(info, open(info_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
