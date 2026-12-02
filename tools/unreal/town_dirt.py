# r14-3: 生成の町並み（tools/blender/world_town.py / world_terraces.py / world_outskirts.py）の壁・屋根・敷石の MI に、
# 質感のマスター（M_SurfaceMaster）の汚れ（Dirt / DirtContrast）を時代ごとに足す（2026-12-02）
#   過去 0.35・現代 0.3・未来 0.12・廃墟 0.55。MI_World_* / MI_Town_* / MI_Out_* が対象（光る物・ガラスはマスターが違うので入らない）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/town_dirt.py
import unreal

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
master = unreal.load_asset("/Game/ShardsOfTime/Materials/Surfaces/M_SurfaceMaster")
DIRT = {"Past": (0.35, 2.5), "Present": (0.3, 2.5), "Future": (0.12, 3.0), "Ruins": (0.55, 2.0)}
n = 0
ar = unreal.AssetRegistryHelpers.get_asset_registry()
for ad in ar.get_assets_by_path("/Game/ShardsOfTime/Materials/World", recursive=True):
    name = str(ad.asset_name)
    path = str(ad.package_name)
    if not name.startswith(("MI_World_", "MI_Town_", "MI_Out_")):
        continue
    mi = unreal.load_asset(path)
    par = mi.get_editor_property("parent") if isinstance(mi, unreal.MaterialInstanceConstant) else None
    if par is None or par.get_path_name() != master.get_path_name():
        continue
    era = next((e for e in DIRT if e in name), "Present")
    d, c = DIRT[era]
    if name.endswith(("_Ground", "_Meadow", "_Dirt", "_Far")) or name.startswith("MI_Out_Field") or name == "MI_Out_SolarPanel":
        d, c = 0.0, 1.0   # 地面と田畑は塗り分けとテクスチャで見せる（汚れを足すと全体が同じ黄土色になった。r14-2）
    mel.set_material_instance_scalar_parameter_value(mi, "Dirt", d)
    mel.set_material_instance_scalar_parameter_value(mi, "DirtContrast", c)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    n += 1
print("dirt set on", n)
