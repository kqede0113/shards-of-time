# 地形と遠景の地面の MI（MI_World_<時代>_Ground / Rock / Dirt / Meadow）を両面にする（r17）
#   鳥瞰で、縁の山のくぼみの所に空が細く見えていた（地形の内側の斜面がカメラと逆を向いて、裏が描かれなかった）
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/terrain_two_sided.py
import unreal
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
import os
TWO = os.environ.get("SOT_TWO_SIDED", "0") == "1"   # r17: 両面にしても隙間は消えなかったので、既定は片面に戻す
done = []
for era in ("Past", "Present", "Future", "Ruins"):
    for k in ("Ground", "Rock", "Dirt", "Meadow"):
        p = "/Game/ShardsOfTime/Materials/World/MI_World_%s_%s" % (era, k)
        mi = unreal.load_asset(p)
        if not mi:
            continue
        o = mi.get_editor_property("base_property_overrides")
        o.set_editor_property("override_two_sided", TWO)
        o.set_editor_property("two_sided", TWO)
        mi.set_editor_property("base_property_overrides", o)
        mel.update_material_instance(mi)
        eal.save_loaded_asset(mi)
        done.append(mi.get_name())
print("two-sided", len(done))
