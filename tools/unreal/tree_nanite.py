# 木（SM_CC0_Tree、シダ）の Nanite の形の保ち方を標準（None）にする。Voxelize は森で GPU が重く（36ms → 31ms に下がった）、
# 遠くで枯れ木に見えたのは葉の板の Decimate が原因だったので、標準でよい（2026-12-02）（2026-12-02）。遠くで葉の板が間引かれて、枯れ木のように見えていたため
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/tree_nanite.py （PIE は止めておく）
import unreal
for p in ("/Game/ShardsOfTime/Meshes/CC0/SM_CC0_Tree", "/Game/ShardsOfTime/Meshes/CC0/SM_CC0_Fern"):
    m = unreal.load_asset(p)
    ns = m.get_editor_property("nanite_settings")
    t = ns.export_text().replace("ShapePreservation=Voxelize", "ShapePreservation=None").replace("ShapePreservation=PreserveArea", "ShapePreservation=None")   # UE 5.8 は列挙。葉の板は Voxelize（Nanite の木の葉向け）
    ns.import_text(t)
    m.set_editor_property("nanite_settings", ns)
    unreal.EditorAssetLibrary.save_loaded_asset(m)
    print(p, "ShapePreservation=None" in m.get_editor_property("nanite_settings").export_text())
