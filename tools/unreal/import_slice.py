# 刻のカケラ: Blender / Tripo で作った試作用アセットを UE に取り込み、L_TowerStreet のブロックアウトを差し替える
#
# エディタのコンソール（Cmd）で:
#   py "<repo>/tools/unreal/import_slice.py"
#
# - Art/Export/Slice/*.fbx   -> /Game/ShardsOfTime/Meshes/Slice
# - Tripo Pro の作り直し（/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_*）があれば、そちらを置く
# - placements.json に従って、レベルの "Blockout/..." フォルダのアクタを消し、メッシュを置き直す
#   （"Bounds" フォルダの見えない壁は残す）
# 結果は Saved/slice_import_log.txt に書く

import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SLICE_DIR = os.path.join(REPO, "Art", "Export", "Slice")
TRIPO_DIR = os.path.join(REPO, "Art", "Export", "Tripo")
DEST_SLICE = "/Game/ShardsOfTime/Meshes/Slice"
DEST_TRIPO = "/Game/ShardsOfTime/Meshes/Tripo"
LOG = os.path.join(unreal.Paths.project_saved_dir(), "slice_import_log.txt")
lines = []


def log(s):
    lines.append(str(s))
    unreal.log("[slice_import] " + str(s))


def import_dir(src_dir, dest):
    if not os.path.isdir(src_dir):
        return []
    files = [os.path.join(src_dir, f) for f in sorted(os.listdir(src_dir)) if f.lower().endswith(".fbx")]
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.filename = f
        t.destination_path = dest
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    out = []
    for t in tasks:
        paths = list(t.imported_object_paths or [])
        log("imported %s -> %s" % (os.path.basename(t.filename), paths))
        out.extend(paths)
    return out


def static_mesh(name, dest):
    path = "%s/%s.%s" % (dest, name, name)
    return unreal.load_asset(path)


def set_complex_collision(mesh):
    bs = mesh.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        mesh.modify()
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)


import_dir(SLICE_DIR, DEST_SLICE)
# Tripo のメッシュは import_tripo.py / import_tripo_pro.py で取り込む（ここで取り込み直すとマテリアルが戻るため）

with open(os.path.join(SLICE_DIR, "placements.json"), encoding="utf-8") as f:
    data = json.load(f)

for name in data["assets"]:
    m = static_mesh(name, DEST_SLICE)
    if m is None:
        log("MISSING mesh " + name)
        continue
    set_complex_collision(m)
    b = m.get_bounding_box()
    log("%s bounds %s .. %s" % (name, b.min, b.max))

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

# remove blockout actors
removed = 0
for a in actor_sub.get_all_level_actors():
    fp = str(a.get_folder_path())
    if fp.startswith("Blockout"):
        actor_sub.destroy_actor(a)
        removed += 1
log("removed blockout actors: %d" % removed)

# remove previous slice placements (re-run safe)
for a in actor_sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith("Slice"):
        actor_sub.destroy_actor(a)

placed = 0
DEST_TP = "/Game/ShardsOfTime/Meshes/TripoPro"
for p in data["placements"]:
    # Tripo Pro で作り直したもの（SM_TP_<名前>）があれば、そちらを置く
    m = static_mesh("SM_TP_" + p["mesh"][3:], DEST_TP) if unreal.EditorAssetLibrary.does_asset_exist(DEST_TP + "/SM_TP_" + p["mesh"][3:]) else None
    m = m or static_mesh(p["mesh"], DEST_SLICE)
    if m is None:
        log("skip (no mesh) " + p["mesh"])
        continue
    loc = unreal.Vector(p["x"], p["y"], p["z"])
    rot = unreal.Rotator(0.0, 0.0, p["yaw"])  # (roll, pitch, yaw)
    a = actor_sub.spawn_actor_from_object(m, loc, rot)
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=p["yaw"]), False)
    a.set_actor_label(p["label"])
    a.tags = [unreal.Name(t) for t in p["tags"]]
    era = "Past" if "Era_Past" in p["tags"] else ("Present" if "Era_Present" in p["tags"] else "Common")
    a.set_folder_path("Slice/" + era)
    placed += 1
log("placed: %d" % placed)

unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
with open(LOG, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
log("done")
