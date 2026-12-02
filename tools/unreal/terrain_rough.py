# 地形と遠景の地面の MI のラフネスを 1 にする（r17: 鳥瞰で縁の外の急な面が空を映して白い筋に見えた）
import unreal
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
n = 0
for era in ("Past", "Present", "Future", "Ruins"):
    for k in ("Ground", "Rock", "Dirt", "Meadow"):
        mi = unreal.load_asset("/Game/ShardsOfTime/Materials/World/MI_World_%s_%s" % (era, k))
        if mi and not (era == "Future" and k == "Ground"):   # 未来の金属の床はつやを残す
            mel.set_material_instance_scalar_parameter_value(mi, "Roughness", 1.0)
            mel.update_material_instance(mi)
            eal.save_loaded_asset(mi)
            n += 1
print("rough set", n)
