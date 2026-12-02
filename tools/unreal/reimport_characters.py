# 人型5体（カエデ・リン・鈴音・RIN-06・番人）のスケルタルメッシュだけを、同じ場所に取り込み直す
#   正面の向きを直した FBX（convert_tripo_rigged.py の最後の引数 -90）を入れるときに使う。docs/人型の動き.md
#   マテリアルは今のものをそのまま付け直す。骨組み（Skeleton）は今のものを使う
#   このあと、アニメのリターゲットをやり直す: retarget_kaede.py → setup_npc_anim.py → setup_finale_assets.py
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/reimport_characters.py
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
CHARS = [("Art/Export/TripoRigged/SK_Kaede.fbx", "/Game/ShardsOfTime/Characters/Kaede2"),
         ("Art/Export/TripoRiggedNPC/SK_Rin.fbx", "/Game/ShardsOfTime/Characters/NPC"),
         ("Art/Export/TripoRiggedNPC/SK_Suzune.fbx", "/Game/ShardsOfTime/Characters/NPC"),
         ("Art/Export/TripoRiggedNPC/SK_Rin06.fbx", "/Game/ShardsOfTime/Characters/NPC"),
         ("Art/Export/TripoRiggedNPC/SK_Guardian_Future.fbx", "/Game/ShardsOfTime/Characters/NPC")]
# Saved/reimport_only.txt に名前（例: SK_Guardian_Future）を書くと、その人だけ取り込み直す。テクスチャ（<名前>_tex/ の Color・NormalGL・ORM）も
# 同じ名前のテクスチャに取り込み直す（今のマテリアルがそのまま新しいテクスチャを使う）。2026-12-02 の番人の体の作り直しで足した
ONLY = None
try:
    ONLY = open(os.path.join(unreal.Paths.project_saved_dir(), "reimport_only.txt"), encoding="utf-8").read().split()
except OSError:
    pass
if ONLY:
    CHARS = [c for c in CHARS if os.path.splitext(os.path.basename(c[0]))[0] in ONLY]
out = []
for rel, dest in CHARS:
    td = os.path.join(REPO, os.path.splitext(rel)[0] + "_tex")
    if ONLY and os.path.isdir(td):
        for f in sorted(os.listdir(td)):
            key = os.path.splitext(f)[0].split("_")[-1]
            if key not in ("Color", "NormalGL", "ORM"):
                continue
            tt = unreal.AssetImportTask()
            tt.filename = os.path.join(td, f)
            tt.destination_path = "/Game/ShardsOfTime/Textures/TripoPro"
            tt.destination_name = os.path.splitext(f)[0]
            tt.automated = True
            tt.replace_existing = True
            tt.save = False
            at.import_asset_tasks([tt])
            tx = unreal.load_asset("/Game/ShardsOfTime/Textures/TripoPro/" + os.path.splitext(f)[0])
            if key == "NormalGL":
                tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tx.set_editor_property("flip_green_channel", True)
                tx.set_editor_property("srgb", False)
            elif key == "ORM":
                tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                tx.set_editor_property("srgb", False)
            eal.save_loaded_asset(tx)
            out.append("texture " + f)
    name = os.path.splitext(os.path.basename(rel))[0]
    path = "%s/%s" % (dest, name)
    old = unreal.load_asset(path)
    mats = [m.get_editor_property("material_interface") for m in old.get_editor_property("materials")] if old else []
    skel = old.get_editor_property("skeleton") if old else None
    t = unreal.AssetImportTask()
    t.filename = os.path.join(REPO, rel)
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = True
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_SKELETAL_MESH
    if skel:
        ui.skeleton = skel
    t.options = ui
    at.import_asset_tasks([t])
    m = unreal.load_asset(path)
    ms = m.get_editor_property("materials")
    for i in range(len(ms)):
        if i < len(mats) and mats[i]:
            s = ms[i]
            s.set_editor_property("material_interface", mats[i])
            ms[i] = s
    m.set_editor_property("materials", ms)
    eal.save_loaded_asset(m)
    e = m.get_bounds().box_extent
    out.append("%s extent x=%.0f y=%.0f z=%.0f（腕が x 方向に広がっていれば +Y 向き）" % (name, e.x, e.y, e.z))
print("\n".join(out))
with open(os.path.join(unreal.Paths.project_saved_dir(), "reimport_characters_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
