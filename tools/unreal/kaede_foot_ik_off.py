# カエデの足がねじれる直し（2026-12-03）
#   RTG_ABP_Unarmed は、マネキンの ABP_Unarmed をリターゲットで複製したもの。中の Control Rig（足の IK）はマネキンの骨の軸の向きで作られていて、
#   Tripo の人型（骨の軸が違う）にかけると、足首から先が左右外向きに 90 度ねじれる（待ちで、つま先が体の横を向き、ブーツが潰れて見えた）。
#   アニメそのもの（RTG_MM_Idle など）は正しく、つま先は前を向いている。カエデ用の ABP だけ、この Control Rig のノードの効き（Alpha）を 0 にする
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/kaede_foot_ik_off.py
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools

P = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/RTG_ABP_Unarmed"
bp = unreal.load_asset(P)
g = unreal.find_object(None, P + ".RTG_ABP_Unarmed:AnimGraph.AnimGraphNode_ControlRig_0")
# ノードの構造体（node.alpha）を書き換えても、グラフの Alpha ピンの既定値 1.0 が勝つ。ピンの値を 0 にする
pin = [p for p in BlueprintTools._get_node_info(g).input_pins if str(p.name) == "Alpha"][0]
BlueprintTools.set_pin_value(pin.pin_id, "0.0")
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(P, False)
print("alpha pin", [p.value for p in BlueprintTools._get_node_info(g).input_pins if str(p.name) == "Alpha"])
