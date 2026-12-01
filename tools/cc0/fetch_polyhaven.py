# Poly Haven（CC0、公開 API はキー不要）のモデルを、2k の glTF とテクスチャごと Art/CC0/polyhaven/<id>/ に落とし、
# 作者などの情報を Art/CC0/polyhaven/info.json に足す。出典とライセンスは docs/クレジット.md に書く
# 使い方（リポジトリ直下で）: python tools/cc0/fetch_polyhaven.py <id> [<id> ...]    例: street_lamp_02 metal_trash_can
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Art", "CC0", "polyhaven")
UA = {"User-Agent": "shards-of-time-asset-fetch"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        return r.read()


info_path = os.path.join(OUT, "info.json")
info = json.load(open(info_path, encoding="utf-8")) if os.path.exists(info_path) else {}
for aid in sys.argv[1:]:
    files = json.loads(get("https://api.polyhaven.com/files/%s" % aid))
    g = files["gltf"]["2k"]["gltf"]
    d = os.path.join(OUT, aid)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, os.path.basename(g["url"])), "wb").write(get(g["url"]))
    for rel, inc in g.get("include", {}).items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(get(inc["url"]))
    meta = json.loads(get("https://api.polyhaven.com/info/%s" % aid))
    info[aid] = {"name": meta.get("name"), "authors": list(meta.get("authors", {}).keys()), "license": "CC0",
                 "url": "https://polyhaven.com/a/%s" % aid}
    print(aid, "->", sorted(g.get("include", {}).keys()))
json.dump(info, open(info_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
