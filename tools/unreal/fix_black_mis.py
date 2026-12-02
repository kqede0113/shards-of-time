# BaseColor が (0,0,0) のまま残っていた MI（廃墟・未来の古い MI を M_SurfaceMaster の子に付け替えたときの残り）を直す（r14-5）
#   上書きを外して親（MI_Era_<時代>_<質感>）の色を継ぐ。名前に Dark が付くものは、親の色を 0.6 倍にして暗くする
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/fix_black_mis.py （PIE は止めておく）
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()
f = unreal.ARFilter(package_paths=["/Game/ShardsOfTime"], class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "MaterialInstanceConstant")], recursive_paths=True)
done = []
for d in ar.get_assets(f):
    m = d.get_asset()
    vals = list(m.get_editor_property("vector_parameter_values"))
    black = [v for v in vals if str(v.parameter_info.name) == "BaseColor" and v.parameter_value.r + v.parameter_value.g + v.parameter_value.b < 0.02]
    if not black:
        continue
    m.set_editor_property("vector_parameter_values", [v for v in vals if v not in black])
    if "Dark" in m.get_name():
        pc = mel.get_material_instance_vector_parameter_value(m.get_editor_property("parent"), "BaseColor")
        mel.set_material_instance_vector_parameter_value(m, "BaseColor", unreal.LinearColor(pc.r * 0.6, pc.g * 0.6, pc.b * 0.6, 1.0))
    mel.update_material_instance(m)
    eal.save_loaded_asset(m)
    done.append(m.get_name())
# r16: 親が苔の石（緑）の MI は、継ぐと緑に見えた（宙の瓦礫）。石とコンクリートの色を決めて付ける
FIX = {"MI_RConcrete": (0.42, 0.41, 0.39), "MI_RStone": (0.46, 0.43, 0.39), "MI_RStoneDark": (0.27, 0.26, 0.25),
       "MI_RAsphalt": (0.25, 0.25, 0.26), "MI_RDirt": (0.4, 0.34, 0.27)}
for n, c in FIX.items():
    m = unreal.load_asset("/Game/ShardsOfTime/Materials/Ruins/" + n)
    if m:
        mel.set_material_instance_vector_parameter_value(m, "BaseColor", unreal.LinearColor(*c, 1.0))
        mel.set_material_instance_scalar_parameter_value(m, "ColorAmount", 0.2)   # 苔のテクスチャの緑を抜いて、明暗だけ使う
        mel.update_material_instance(m)
        eal.save_loaded_asset(m)
        done.append(n + "(color)")
print("fixed %d: %s" % (len(done), done))
