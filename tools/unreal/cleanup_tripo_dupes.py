# FBX の取り込みで一緒に入ってくる重複テクスチャと仮マテリアル（MI は Textures/TripoPro の方を使う）を消す
import unreal
eal = unreal.EditorAssetLibrary
n = 0
for folder in ("/Game/ShardsOfTime/Meshes/TripoPro", "/Game/ShardsOfTime/Characters/NPC"):
    for p in eal.list_assets(folder, recursive=False):
        name = p.split("/")[-1].split(".")[0]
        if name.endswith("_Color") or name.endswith("_NormalGL") or name.endswith("_ORM") or name.startswith("tripo_material_"):
            if eal.delete_asset(p):
                n += 1
unreal.log("[cleanup] deleted %d" % n)
