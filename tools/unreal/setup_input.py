# 試作の入力: IMC_Default にキーを割り当てる
#   Q = 時代の切り替え / V = 視点の切り替え / E = 調べる / 左クリック = 攻撃
import unreal

imc = unreal.load_asset("/Game/Input/IMC_Default.IMC_Default")
pairs = [("IA_SwitchEra", "Q"), ("IA_ToggleView", "V"), ("IA_Interact", "E"), ("IA_Attack", "LeftMouseButton")]
existing = []
for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
    a = m.get_editor_property("action")
    existing.append((a.get_name() if a else "", str(m.get_editor_property("key").get_editor_property("key_name"))))
for ia_name, key_name in pairs:
    ia = unreal.load_asset("/Game/ShardsOfTime/Input/%s.%s" % (ia_name, ia_name))
    key = unreal.Key()
    key.set_editor_property("key_name", key_name)
    if (ia_name, key_name) not in existing:
        imc.map_key(ia, key)
unreal.EditorAssetLibrary.save_loaded_asset(imc)
unreal.log("[setup_input] mapped %d" % len(pairs))
