# ブループリントのグラフの中の文字列（ピンに直接入っている値）だけを置き換える。グラフの形は変えない
#   tools/unreal/text_rewrites.json の {"<グラフのパス>": {"前の文": "後の文", ...}} を使う
#   「前の文」が見つからなかったものは書き出す（打ち間違いに気づけるように）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/replace_graph_strings.py
import json
import os
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

HERE = os.path.dirname(os.path.abspath(__file__))
spec = json.load(open(os.path.join(HERE, "text_rewrites.json"), encoding="utf-8"))
out = []
for gpath, mapping in spec.items():
    if gpath.startswith("_"):
        continue
    g = unreal.load_object(None, gpath)
    found = set()
    for n in B.find_nodes(g, ""):
        info = B._get_node_info(n)
        for p in info.input_pins:
            val = str(p.value)
            if val in mapping:
                B.set_pin_value(p.pin_id, mapping[val])
                found.add(val)
    missing = [k for k in mapping if k not in found]
    out.append("%s: %d replaced, missing %s" % (gpath.split(":")[-1], len(found), missing))
    bp = unreal.load_asset(gpath.split(".")[0])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    unreal.EditorAssetLibrary.save_loaded_asset(bp)
print("\n".join(out))
