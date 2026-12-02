# 水晶らしい物（メッシュ名かスロット名に Crystal / Shard / Kakera）のマテリアルが、すべて M_Crystal の子かを調べる（r16）
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/check_crystal_mats.py
import unreal

ar = unreal.AssetRegistryHelpers.get_asset_registry()
f = unreal.ARFilter(package_paths=["/Game/ShardsOfTime"], class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "StaticMesh"),
                    unreal.TopLevelAssetPath("/Script/Engine", "SkeletalMesh")], recursive_paths=True)
KEYS = ("crystal", "shard", "kakera")


def is_crystal_mat(m):
    while m is not None:
        if m.get_name() == "M_Crystal":
            return True
        m = m.get_editor_property("parent") if isinstance(m, unreal.MaterialInstance) else None
    return False


bad, ok = [], 0
for d in ar.get_assets(f):
    m = d.get_asset()
    slots = m.get_editor_property("static_materials") if isinstance(m, unreal.StaticMesh) else m.get_editor_property("materials")
    for s in slots:
        name = str(s.get_editor_property("material_slot_name"))
        mat = s.get_editor_property("material_interface")
        if any(k in name.lower() for k in KEYS) or (any(k in str(d.asset_name).lower() for k in KEYS) and mat and "crystal" in mat.get_name().lower()):
            if is_crystal_mat(mat):
                ok += 1
            else:
                bad.append("%s [%s] %s" % (d.asset_name, name, mat.get_path_name() if mat else None))
print("crystal slots on M_Crystal:", ok)
print("NOT on M_Crystal:", len(bad))
for b in bad:
    print("  ", b)
