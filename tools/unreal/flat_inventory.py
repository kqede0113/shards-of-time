# 全マップ・全時代の「単色や仮のままのオブジェクト」を探す（docs/単色オブジェクト一覧.md の元データ）
#   レベルの全アクタのスタティックメッシュ（BP の部品も）について、マテリアルのスロットごとに見分ける
#     質感あり: Tripo のテクスチャ（M_TripoMaster / M_GuardianSword）、質感のマスターでテクスチャを使うもの（M_SurfaceMaster で TexWeight > 0）、
#               テクスチャのパラメータを持つ MI
#     光・ガラス: 名前に Neon / Glow / Line / Window / Glass / Crystal / Telegraph / Bulb / Light / Sign を含む（単色のままでよい）
#     単色: それ以外（M_FlatCol、M_FutureSurface、テクスチャなしの MI など）
#   メッシュごとにまとめて Saved/flat_inventory.json に書く（時代のタグ、数、置き場所の例、大きさ m、単色のスロット）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/flat_inventory.py （PIE は止めておく）
import json
import os
import unreal

GLOW = ("neon", "glow", "line", "window", "glass", "crystal", "telegraph", "bulb", "light", "sign", "clockface", "screen", "holo")


def root_and_textured(mat):
    """(根のマテリアル名, 質感ありか)"""
    if mat is None:
        return ("None", False)
    m = mat
    tex = False
    weight = None
    while isinstance(m, unreal.MaterialInstance):
        for v in m.get_editor_property("texture_parameter_values") or []:
            if v.parameter_value:
                tex = True
        for v in m.get_editor_property("scalar_parameter_values") or []:
            if str(v.parameter_info.name) == "TexWeight" and weight is None:
                weight = v.parameter_value
        m = m.get_editor_property("parent")
    root = m.get_name() if m else "None"
    if root in ("M_TripoMaster", "M_GuardianSword"):
        return (root, True)
    if root == "M_SurfaceMaster":
        return (root, tex and (weight is None or weight > 0.05))
    return (root, tex)


def era_of(tags):
    for t in tags:
        s = str(t)
        if s.startswith("Era_"):
            return s[4:]
    return "Common"


rows = {}
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in sub.get_all_level_actors():
    comps = a.get_components_by_class(unreal.StaticMeshComponent)
    if not comps:
        continue
    era = era_of(list(a.tags))
    if "TowerHall" in [str(t) for t in a.tags]:
        era = "Future(Hall)"
    for c in comps:
        sm = c.static_mesh
        if sm is None or not c.is_visible():
            continue
        key = sm.get_name()
        r = rows.setdefault(key, {"mesh": key, "path": sm.get_path_name().split(".")[0], "eras": set(), "count": 0,
                                  "where": [], "size_m": None, "slots": {}, "folder": set(), "actor": set()})
        r["eras"].add(era)
        r["count"] += 1
        r["folder"].add(str(a.get_folder_path()))
        r["actor"].add(a.get_class().get_name())
        if len(r["where"]) < 3:
            l = a.get_actor_location()
            r["where"].append([round(l.x), round(l.y), round(l.z)])
        b = sm.get_bounding_box()
        s = c.get_component_scale() if hasattr(c, "get_component_scale") else unreal.Vector(1, 1, 1)
        r["size_m"] = [round((b.max.x - b.min.x) * abs(s.x) / 100, 1), round((b.max.y - b.min.y) * abs(s.y) / 100, 1), round((b.max.z - b.min.z) * abs(s.z) / 100, 1)]
        for i, sl in enumerate(sm.get_editor_property("static_materials")):
            mat = c.get_material(i)
            name = mat.get_name() if mat else "None"
            root, tex = root_and_textured(mat)
            kind = "textured" if tex else ("glow" if any(g in name.lower() for g in GLOW) else "flat")
            r["slots"][name] = {"root": root, "kind": kind}

out = []
for r in rows.values():
    kinds = [v["kind"] for v in r["slots"].values()]
    solid = [k for k in kinds if k != "glow"]
    flat = sum(1 for k in solid if k == "flat")
    r["state"] = "flat" if solid and flat == len(solid) else ("mixed" if flat else ("glow_only" if not solid else "textured"))
    sx, sy, sz = r["size_m"] or [0, 0, 0]
    r["score"] = round(max(sx, sy, sz) * (1 + min(r["count"], 20) / 4.0), 1)   # 目立ち具合: 大きさ × 数
    r["eras"] = sorted(r["eras"])
    r["folder"] = sorted(r["folder"])
    r["actor"] = sorted(r["actor"])
    out.append(r)
out.sort(key=lambda r: -r["score"])
p = os.path.join(unreal.Paths.project_saved_dir(), "flat_inventory.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("meshes", len(out), "flat", sum(1 for r in out if r["state"] == "flat"), "mixed", sum(1 for r in out if r["state"] == "mixed"))
