# tools/unreal/finale_graphs/<BP名>.<グラフ名>.lisp を、開いているエディタのブループリントに書き込んでコンパイルする
#   MCP の BlueprintTools.write_graph_dsl と同じもの（エディタの Python から直接呼ぶ）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/write_graphs.py
#   特定のファイルだけ: 環境変数ではなく、下の ONLY を書き換えるか、ファイル名を finale_graphs/only.txt に書く
import os
import sys
import traceback
import unreal
import toolset_registry
from editor_toolset.toolsets import blueprint_dsl
from editor_toolset.toolsets.blueprint import BlueprintTools

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "finale_graphs")
sys.path.insert(0, HERE)
import sot_save  # noqa: E402  保存の前に読み取り専用（git-lfs の lockable）を外す
BP = "/Game/ShardsOfTime/Blueprints/"
only_file = os.path.join(DIR, "only.txt")
only = None
if os.path.exists(only_file):
    only = [l.strip() for l in open(only_file, encoding="utf-8") if l.strip()]
out = []
done = set()


def create_node(graph, type_id, pos, declaring_class=None):
    """2026-12-05: 同じ名前のノードが 2 つあるとき、DSL に「名前@クラス」と書くと、そのクラスのほうを作る
    （例: レンダリング|マテリアル|CreateDynamicMaterialInstance@KismetMaterialLibrary。名前だけだとプリミティブ用が選ばれる）"""
    if "@" in type_id:
        type_id, cls = type_id.rsplit("@", 1)
        declaring_class = unreal.load_class(None, "/Script/Engine." + cls)
    return BlueprintTools.create_node(graph, type_id, pos, declaring_class)

for fn in sorted(os.listdir(DIR)):
    if not fn.endswith(".lisp") or (only and fn not in only):
        continue
    bp_name, graph, _ = fn.split(".")
    code = open(os.path.join(DIR, fn), encoding="utf-8").read()
    # 1 行目が ";; path: /Game/..." なら、Blueprints フォルダの外の BP（アニメ BP など）に書く
    first = code.splitlines()[0] if code else ""
    base = first.split("path:", 1)[1].strip().rstrip("/") + "/" if first.startswith(";; path:") else BP
    gpath = "%s%s.%s:%s" % (base, bp_name, bp_name, graph)
    try:
        g = unreal.load_object(None, gpath)
        # write_graph_dsl と同じ処理を、例外がそのまま上がる形で呼ぶ（ツール呼び出しの外だと失敗が握りつぶされるため）
        with toolset_registry.tool_raising_exceptions():
            blueprint_dsl.Transpiler(
                g, create_node, BlueprintTools.connect_pins, BlueprintTools._get_node_info,
                BlueprintTools.set_pin_value, lambda gg: BlueprintTools.find_nodes(gg),
                delete_node_fn=BlueprintTools.delete_node,
                find_node_types_fn=lambda f, gg=g: BlueprintTools.find_node_types(gg, f),
            ).transpile(code)
        back = str(BlueprintTools.read_graph_dsl(g))
        if len(back) < len(code) * 0.4:
            raise RuntimeError("書き込み後のグラフが短すぎる（%d / %d 文字）。DSL のノード名を見直す" % (len(back), len(code)))
        out.append("OK   %s (%d chars)" % (fn, len(back)))
        done.add(base + bp_name)
    except Exception as e:
        out.append("FAIL %s: %s" % (fn, str(e)[:600]))
for b in sorted(done):
    bp = unreal.load_asset(b)
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    try:
        sot_save.save_asset(bp)
        saved = "saved"
    except Exception as e:
        saved = "NOT SAVED: %s" % e
    out.append("compiled %s status=%s %s" % (b, bp.get_editor_property("status"), saved))
print("\n".join(out))
