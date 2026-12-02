# import_world.py に書いた地面と田畑の MI（MI_World_<時代>_Ground / Meadow / Dirt、MI_Out_*）の値だけを、取り込み直さずに当てる（r14-2）
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/apply_ground_mis.py
import ast
import os
import re
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
src = open(os.path.join(REPO, "tools", "unreal", "import_world.py"), encoding="utf-8").read()
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
done = []
for m in re.finditer(r'mi\("(MI_(?:World_\w+_(?:Ground|Meadow|Dirt)|Out_\w+))", MASTER, "\w+", (\([^)]*\)), ([\d.]+), ([\d.]+), ([\d.]+)\)', src):
    name, col, tiling, weight, amount = m.group(1), ast.literal_eval(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5))
    mi = unreal.load_asset("/Game/ShardsOfTime/Materials/World/" + name)
    if not mi:
        continue
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(*col, 1.0))
    for pn, v in (("Tiling", tiling), ("TexWeight", weight), ("ColorAmount", amount)):
        mel.set_material_instance_scalar_parameter_value(mi, pn, v)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    done.append(name)
print("applied", len(done), done)
