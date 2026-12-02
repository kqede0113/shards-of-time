# 水晶の MI の色と発光だけを直す（M_Crystal は作り直さない）。値は setup_crystal_material.py と同じ
import unreal
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/Game/ShardsOfTime/Materials/Crystal/M_Crystal")
# r17 調整: 寄りで中の文字盤とふちの光が分かるよう、発光・ふち・模様を上げた（r15: 色を濃く、不透明度 根元 0.55・先 0.14）（Tint, GlowBase, GlowTip, 発光, ふち, 模様）
MIS = {"/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal": ((0.06, 0.3, 0.85), (0.005, 0.02, 0.1), (0.2, 0.75, 1.0), 0.9, 2.0, 1.6),
       "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep": ((0.04, 0.12, 0.65), (0.005, 0.015, 0.08), (0.2, 0.45, 1.0), 0.8, 1.8, 1.5),
       "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalClear": ((0.25, 0.55, 1.0), (0.01, 0.04, 0.12), (0.4, 0.85, 1.0), 0.8, 1.8, 1.5),
       "/Game/ShardsOfTime/Materials/Future/MI_FCrystal": ((0.08, 0.5, 1.0), (0.01, 0.05, 0.15), (0.3, 0.9, 1.0), 1.3, 2.0, 2.0)}
out = []
for p, (tc, gb, gt, gi, ri, pi) in MIS.items():
    mi = unreal.load_asset(p)
    mel.set_material_instance_parent(mi, m)
    mel.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(*tc, 1))
    mel.set_material_instance_vector_parameter_value(mi, "GlowBase", unreal.LinearColor(*gb, 1))
    mel.set_material_instance_vector_parameter_value(mi, "GlowTip", unreal.LinearColor(*gt, 1))
    mel.set_material_instance_scalar_parameter_value(mi, "GlowIntensity", gi)
    mel.set_material_instance_scalar_parameter_value(mi, "RimIntensity", ri)
    mel.set_material_instance_scalar_parameter_value(mi, "PatternIntensity", pi)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    out.append(p.split("/")[-1])
print("tuned", out)
