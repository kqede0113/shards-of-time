# BP のグラフから、イベントから実行のつながりでたどれないノード（書き直しで残った古い島など）を消す（2026-12-03）
#   使い方: Saved/prune_graph_cfg.txt に "<グラフのパス>" を書いて python tools/unreal/run_in_editor.py tools/unreal/prune_graph.py
#   残すもの: イベント、イベントから実行ピンでたどれるノード、それらに値を渡している純粋ノード（さかのぼって全部）
import os

import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

S = unreal.Paths.project_saved_dir()
gpath = open(os.path.join(S, "prune_graph_cfg.txt"), encoding="utf-8").read().strip()
g = unreal.load_object(None, gpath)
nodes = list(B.find_nodes(g))
info = {n.get_name(): B._get_node_info(n) for n in nodes}
byname = {n.get_name(): n for n in nodes}
EXEC = "実行"


def is_exec(p):
    return str(p.type_id) in (EXEC, "exec", "Exec")


keep = set()
stack = [n.get_name() for n in nodes if n.get_class().get_name() in ("K2Node_Event", "K2Node_CustomEvent", "K2Node_ComponentBoundEvent", "K2Node_FunctionEntry")]
# 実行の流れをたどる
while stack:
    k = stack.pop()
    if k in keep:
        continue
    keep.add(k)
    for p in info[k].output_pins:
        if is_exec(p):
            for x in p.connected_pins:
                stack.append(x.node.get_name())
# 値の入力をさかのぼる
stack = list(keep)
seen = set()
while stack:
    k = stack.pop()
    if k in seen:
        continue
    seen.add(k)
    keep.add(k)
    for p in info[k].input_pins:
        if not is_exec(p):
            for x in p.connected_pins:
                stack.append(x.node.get_name())
dele = [k for k in byname if k not in keep]
for k in dele:
    B.delete_node(byname[k])
bp = g.get_typed_outer(unreal.Blueprint)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
open(os.path.join(S, "prune_graph.txt"), "w", encoding="utf-8").write("deleted %d / %d, left %d, status %s" % (len(dele), len(nodes), len(B.find_nodes(g)), bp.get_editor_property("status")))
