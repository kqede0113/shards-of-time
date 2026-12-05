# カエデの見た目（2026-12-05）: まばたき・目の表情・待機の小さな動きの入れ物（BP_Kaede の変数と関数 UpdateFace）
#   中身のグラフは tools/unreal/finale_graphs/BP_Kaede.UpdateFace / UpdateWeapons / TakeHit（write_graphs.py で書く）
#   まぶたの描き方は setup_kaede_toon.py（M_KaedeToon）、待機の動きは build_kaede_idles.py
# 何度流しても同じ結果
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_kaede_face.py
import os
import sys

import unreal
import toolset_registry
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sot_save  # noqa: E402

bel = unreal.BlueprintEditorLibrary
out = []
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
have = [str(n) for n in bel.list_member_variable_names(bp)]
with toolset_registry.tool_raising_exceptions():
    for name, typ in (("NextBlink", "float"), ("BlinkStart", "float"), ("HurtUntil", "float"), ("IdleSince", "float"),
                      ("IdleWait", "float"), ("IdlePlaying", "bool"), ("IdlePick", "int")):
        if name not in have:
            BT.add_variable(bp, name, typ)
            out.append("+%s" % name)
    BT.add_function_graph(bp, "UpdateFace")
bel.compile_blueprint(bp)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("IdleWait", 9.0)
cdo.set_editor_property("BlinkStart", -10.0)
cdo.set_editor_property("HurtUntil", -10.0)
bel.compile_blueprint(bp)
out.append("BP_Kaede saved %s" % sot_save.save_asset(bp))
print("\n".join(out))
