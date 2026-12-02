# 水晶の MI の色と発光だけを直す（M_Crystal は作り直さない）。値は setup_crystal_material.py と同じ
import unreal
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/Game/ShardsOfTime/Materials/Crystal/M_Crystal")
# r14-4 調整: 昼の廃墟で発光が強すぎて白く飛んだので、発光・ふち・模様を下げ、色を濃くした（Tint, GlowBase, GlowTip, 発光, ふち, 模様）
MIS = {"/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal": ((0.22, 0.5, 0.95), (0.02, 0.07, 0.22), (0.3, 0.72, 1.0), 0.6, 1.2, 0.9),
       "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep": ((0.1, 0.22, 0.75), (0.01, 0.03, 0.16), (0.2, 0.4, 1.0), 0.5, 1.0, 0.8),
       "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalClear": ((0.55, 0.8, 1.0), (0.03, 0.09, 0.22), (0.5, 0.85, 1.0), 0.5, 1.0, 0.8),
       "/Game/ShardsOfTime/Materials/Future/MI_FCrystal": ((0.25, 0.75, 1.0), (0.01, 0.1, 0.25), (0.3, 0.9, 1.0), 1.4, 1.6, 1.0)}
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
