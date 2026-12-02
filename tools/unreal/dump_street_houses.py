# 時計塔の通り（B）に並ぶ家（key = 場所。ラベルは同じ名前が重なるので使わない）（Tripo の 5 種・未来と廃墟の 5 種）の場所と大きさを Art/Export/World/street_houses.json に書く（2026-12-02）
#   tools/blender/build_town.py が、それぞれの種類を一軒だけ残して、残りの場所を一軒ずつ違う建物で埋めるのに使う
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/dump_street_houses.py （PIE は止めておく）
import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KINDS = {"SM_TP_Past_House_": "Past", "SM_TP_Present_Bldg_": "Present", "SM_Future_Bldg_": "Future", "SM_Ruins_Bldg_": "Ruins"}
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
rows = []
for a in sub.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    sm = a.static_mesh_component.static_mesh
    if not sm:
        continue
    era = next((e for k, e in KINDS.items() if sm.get_name().startswith(k)), None)
    if not era:
        continue
    l = a.get_actor_location()
    if not (-18000 < l.x < -3000 and abs(l.y) < 2500):
        continue
    b = sm.get_bounding_box()
    rows.append({"key": "%d_%d" % (round(l.x), round(l.y)), "label": a.get_actor_label(), "mesh": sm.get_name(), "era": era, "x": l.x, "y": l.y, "yaw": a.get_actor_rotation().yaw,
                 "half_w": max(-b.min.x, b.max.x) * a.get_actor_scale3d().x, "depth": max(-b.min.y, b.max.y) * a.get_actor_scale3d().y})
json.dump(sorted(rows, key=lambda r: (r["era"], r["x"])), open(os.path.join(REPO, "Art", "Export", "World", "street_houses.json"), "w", encoding="utf-8"), indent=1)
print("houses", len(rows))
