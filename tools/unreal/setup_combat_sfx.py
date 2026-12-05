# 2026-12-05 効果音: BP_Kaede に足音の入れ物（変数 StepAcc / StepPick と関数 UpdateSteps）を足す
#   音は tools/audio/make_combat_sfx.py → tools/unreal/import_combat_sfx.py。鳴らすところは finale_graphs の
#   BP_Kaede.DoAttack / ApplyComboHit / UpdateDodge / TakeHit / UpdateSteps / UpdateWeapons、BP_Enemy.ShatterNow、BP_EraManager.SwitchEra_Mid（write_graphs.py で書く）
# 何度流しても同じ結果
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_combat_sfx.py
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
    for name, typ in (("StepAcc", "float"), ("StepPick", "int")):
        if name not in have:
            BT.add_variable(bp, name, typ)
            out.append("+%s" % name)
    try:
        BT.add_function_graph(bp, "UpdateSteps")
        out.append("+UpdateSteps")
    except Exception as e:   # すでにある
        out.append("UpdateSteps: %s" % str(e)[:80])
bel.compile_blueprint(bp)
out.append("BP_Kaede saved %s" % sot_save.save_asset(bp))
open(os.path.join(unreal.Paths.project_saved_dir(), "setup_combat_sfx.txt"), "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
