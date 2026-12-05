# 戦闘の手触り（2026-12-05）の入れ物を作る: 回避の入力 IA_Dodge（Shift）と、BP_Kaede / BP_Enemy の変数・関数
#   中身のグラフは tools/unreal/finale_graphs/ の BP_Kaede.UpdateDodge / EndHitStop / ApplyComboHit / TakeHit / UpdateWeapons、
#   BP_Enemy.EnemyHit / EnemyAnim / EndHitStop（write_graphs.py で書く）
#   エフェクトは build_hit_fx.py（NS_HitSpark）、カメラの揺れは setup_hit_shake.py（CS_HitShake）
#   回避の入力はイベントではなく、毎コマ「IA_Dodge のいまの値」を読む（BP_Kaede のイベントグラフは DSL で読み戻すと入力イベントの中身が出ず、
#   書き戻すと既存の入力のつながりが消えるため、イベントグラフには書かない）
# 何度流しても同じ結果
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_combat_feel.py
import os
import sys

import unreal
import toolset_registry
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

bel = unreal.BlueprintEditorLibrary
eal = unreal.EditorAssetLibrary
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sot_save  # noqa: E402  保存の前に読み取り専用を外す
BP = "/Game/ShardsOfTime/Blueprints/"
out = []

# ------------------------------------------------------------------ 入力: IA_Dodge（Shift）
IA = "/Game/ShardsOfTime/Input/IA_Dodge"
if not eal.does_asset_exist(IA):
    ia = unreal.AssetToolsHelpers.get_asset_tools().create_asset("IA_Dodge", "/Game/ShardsOfTime/Input", unreal.InputAction, unreal.InputAction_Factory())
    out.append("created IA_Dodge")
ia = unreal.load_asset(IA)
ia.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
sot_save.save_asset(ia)
imc = unreal.load_asset("/Game/Input/IMC_Default.IMC_Default")
have = []
for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
    a = m.get_editor_property("action")
    have.append((a.get_name() if a else "", str(m.get_editor_property("key").get_editor_property("key_name"))))
for key_name in ("LeftShift", "Gamepad_FaceButton_Right"):
    if ("IA_Dodge", key_name) not in have:
        k = unreal.Key()
        k.set_editor_property("key_name", key_name)
        imc.map_key(ia, k)
        out.append("mapped IA_Dodge %s" % key_name)
imc.modify()   # 印を付けないと保存されない（setup_input.py の 2026-12-03 の件）
out.append("IMC saved %s" % sot_save.save_asset(imc))


def ensure_vars(bp, spec):
    have_v = [str(n) for n in bel.list_member_variable_names(bp)]
    with toolset_registry.tool_raising_exceptions():
        for name, typ in spec:
            if name not in have_v:
                BT.add_variable(bp, name, typ)
                out.append("%s +%s" % (bp.get_name(), name))


def ensure_fn(bp, name):
    with toolset_registry.tool_raising_exceptions():
        BT.add_function_graph(bp, name)


kaede = unreal.load_asset(BP + "BP_Kaede")
ensure_vars(kaede, [("DodgeHeld", "bool"), ("LastDodge", "float"), ("InvulnUntil", "float"), ("HitStopPending", "bool")])
for fn in ("UpdateDodge", "EndHitStop"):
    ensure_fn(kaede, fn)
enemy = unreal.load_asset(BP + "BP_Enemy")
ensure_vars(enemy, [("KnockVel", "Vector")])
ensure_fn(enemy, "EndHitStop")
for bp in (kaede, enemy):
    bel.compile_blueprint(bp)
    out.append("%s saved %s" % (bp.get_name(), sot_save.save_asset(bp)))
open(unreal.Paths.project_saved_dir() + "setup_combat_feel.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
