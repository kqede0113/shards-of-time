# 地形の高さを変えたとき、手で置いた Slice/* のアクタ（区画や外の古い小物・建物）を、地形の変わった分だけ上下に動かす（r21）
#   1. 地形を変える前に: Saved/snap_mode.txt に "record" → 各アクタの足もとの地形の高さを Saved/snap_slice.json に記録
#   2. 地形を取り込み直したあと: "apply" → 同じ XY の新しい地形の高さとの差だけ、アクタを上下に動かす（0.3m 未満は動かさない）
#   対象外: 取り込みのスクリプトが地形に合わせて置き直すもの（Slice/NPC、Slice/CrystalSet、Slice/TripoR14、Slice/CC0Props）
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/snap_slice.py （PIE は止めておく）
import json
import os

import unreal

SAVED = unreal.Paths.project_saved_dir()
mode = open(os.path.join(SAVED, "snap_mode.txt")).read().strip()
path = os.path.join(SAVED, "snap_slice.json")
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
SKIP = ("Slice/NPC", "Slice/CrystalSet", "Slice/TripoR14", "Slice/CC0Props")
terr = {a.get_actor_label()[len("World_Terrain_"):]: a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("World_Terrain_")}


def ground(era, x, y):
    t = terr.get(era) or terr.get("Present")
    r = t.static_mesh_component.line_trace_component(unreal.Vector(x, y, 30000), unreal.Vector(x, y, -30000), True, False, False)
    return r[0].z if r and r[0] is not None else None


data = json.load(open(path)) if mode == "apply" else {}
moved, rec = 0, 0
for a in sub.get_all_level_actors():
    f = str(a.get_folder_path())
    if not f.startswith("Slice/") or f.startswith(SKIP):
        continue
    p = a.get_actor_location()
    era = next((str(t)[4:] for t in a.tags if str(t).startswith("Era_")), "Present")
    key = a.get_path_name()
    g = ground(era, p.x, p.y)
    if g is None:
        continue
    if mode == "record":
        data[key] = g
        rec += 1
    elif key in data:
        d = g - data[key]
        if abs(d) >= 30.0:
            a.modify()
            a.set_actor_location(unreal.Vector(p.x, p.y, p.z + d), False, True)
            moved += 1
if mode == "record":
    json.dump(data, open(path, "w"))
    print("snap recorded", rec)
else:
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    print("snap moved", moved)
