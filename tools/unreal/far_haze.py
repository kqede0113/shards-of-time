# 遠景の霞（r14-2）: 高さフォグの 2 枚目（SecondFogData）を、薄く高くまで届くようにして、外周の山並みの向こうをぼかす
# 1 枚目の濃さと色は時代ごとに BP_EraManager.ApplyEra が変える。2 枚目はここで決めて、4 時代で共通
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/far_haze.py （PIE は止めておく）
import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
n = 0
for a in sub.get_all_level_actors():
    if isinstance(a, unreal.ExponentialHeightFog):
        c = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        d = c.get_editor_property("second_fog_data")
        d.set_editor_property("fog_density", 0.0004)
        d.set_editor_property("fog_height_falloff", 0.05)
        d.set_editor_property("fog_height_offset", 0.0)
        c.set_editor_property("second_fog_data", d)
        c.set_editor_property("fog_cutoff_distance", 0.0)
        n += 1
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("haze set on %d fog actors" % n)
