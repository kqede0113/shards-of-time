# Tripo から変換した FBX を UE に取り込む
#   Art/Export/Tripo/*.fbx        -> /Game/ShardsOfTime/Meshes/Tripo（スタティックメッシュ）
#   Art/Export/TripoRigged/*.fbx  -> /Game/ShardsOfTime/Characters（スケルタルメッシュ）
# エディタのコンソールで: py "<repo>/tools/unreal/import_tripo.py"
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOG = os.path.join(unreal.Paths.project_saved_dir(), "tripo_import_log.txt")
lines = []


def import_dir(src_dir, dest):
    if not os.path.isdir(src_dir):
        return
    tasks = []
    for f in sorted(os.listdir(src_dir)):
        if not f.lower().endswith(".fbx"):
            continue
        t = unreal.AssetImportTask()
        t.filename = os.path.join(src_dir, f)
        t.destination_path = dest
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        lines.append("%s -> %s" % (os.path.basename(t.filename), list(t.imported_object_paths or [])))


import_dir(os.path.join(REPO, "Art", "Export", "Tripo"), "/Game/ShardsOfTime/Meshes/Tripo")
import_dir(os.path.join(REPO, "Art", "Export", "TripoRigged"), "/Game/ShardsOfTime/Characters/Kaede2")
import_dir(os.path.join(REPO, "Art", "Export", "Props"), "/Game/ShardsOfTime/Meshes/Props")
with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
unreal.log("[tripo_import] done %d" % len(lines))
