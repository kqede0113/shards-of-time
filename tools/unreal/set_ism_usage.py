# プロジェクトのマテリアル（親）に「インスタンス化されたスタティックメッシュで使う」を付けてコンパイルし直す
#   PCG の Static Mesh Spawner は建物をインスタンス（ISM）で置くので、この印が無いマテリアルはプレイ中に市松模様（既定マテリアル）になる（2026-12-02）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/set_ism_usage.py
import unreal
eal = unreal.EditorAssetLibrary
n = 0
for p in eal.list_assets("/Game/ShardsOfTime", True, False):
    a = eal.find_asset_data(p)
    if str(a.asset_class_path.asset_name) != "Material":
        continue
    m = unreal.load_asset(p)
    if not m.get_editor_property("used_with_instanced_static_meshes"):
        m.set_editor_property("used_with_instanced_static_meshes", True)
        unreal.MaterialEditingLibrary.recompile_material(m)
        eal.save_loaded_asset(m)
        n += 1
        print("set", m.get_name())
print("materials updated", n)
