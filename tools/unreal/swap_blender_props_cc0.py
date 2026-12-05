# 2026-12-05: Blender の箱で作った小物を、CC0（Poly Haven）の拾い物に差し替える（Tripo のクレジットが無いため。docs/tripo置き換え候補.md）
#   1. 廃墟の電柱 SM_Ruins_Pole（10 本）→ SM_CC0_ElecPoleA / B / C（組み上がった電柱 3 種、6m を 1.4 倍）。場所・向き・タグはそのまま、少し傾ける
#   2. 廃墟の箱の車 SM_Ruins_Car（1 台）→ SM_CC0_CoveredCar（覆いを掛けた車。ほかの廃墟の車と同じ）
#   3. 現代の通りの西の端の工事の柵 SM_Present_Fence（板の柵 17m）→ SM_CC0_RoadBarrier（コンクリートの車止め）を同じ線に並べる
#   メッシュは tools/blender/convert_cc0_multi.sh で作る（Art/Export/CC0/）。出典とライセンスは docs/クレジット.md
#   何度流しても同じ結果（2 回目からは差し替え済みのものを数えるだけ）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/swap_blender_props_cc0.py
import json
import os
import random
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sot_save  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "CC0")
DEST = "/Game/ShardsOfTime/Meshes/CC0"
TEX = "/Game/ShardsOfTime/Textures/CC0"
MAT = "/Game/ShardsOfTime/Materials/CC0"
NEW = ["SM_CC0_ElecPoleA", "SM_CC0_ElecPoleB", "SM_CC0_ElecPoleC"]
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []


def import_tex(path, kind):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = TEX
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    tex = unreal.load_asset(list(t.imported_object_paths)[0])
    if kind == "NormalGL":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind == "ORM":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    sot_save.save_asset(tex)
    return tex


# ---- 取り込み（import_cc0_props.py と同じ作り。スロットごとに M_TripoMaster の MI）----
master = unreal.load_asset("/Game/ShardsOfTime/Materials/M_TripoMaster")
for name in NEW:
    if eal.does_asset_exist("%s/%s" % (DEST, name)):
        continue
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = DEST
    t.automated = True
    t.replace_existing = True
    t.save = False
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.combine_meshes = True
    t.options = ui
    at.import_asset_tasks([t])
    td = os.path.join(SRC, name + "_tex")
    m = unreal.load_asset("%s/%s" % (DEST, name))
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
        mi_name = "MI_%s_%s" % (name, key)
        mi = unreal.load_asset("%s/%s" % (MAT, mi_name)) if eal.does_asset_exist("%s/%s" % (MAT, mi_name)) else at.create_asset(
            mi_name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, master)
        for k, param in (("Color", "BaseColor"), ("NormalGL", "Normal"), ("ORM", "ORM")):
            f = next((os.path.join(td, "%s_%s_%s%s" % (name, key, k, e)) for e in (".jpg", ".png")
                      if os.path.exists(os.path.join(td, "%s_%s_%s%s" % (name, key, k, e)))), "")
            if f:
                mel.set_material_instance_texture_parameter_value(mi, param, import_tex(f, k))
        mel.update_material_instance(mi)
        sot_save.save_asset(mi)
        m.set_material(i, mi)
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    sot_save.save_asset(m)
    out.append("imported %s (%d slots)" % (name, len(m.get_editor_property("static_materials"))))


def swap(actor, comp, mesh):
    actor.modify()
    comp.modify()
    comp.set_static_mesh(mesh)
    comp.set_editor_property("override_materials", [])


rng = random.Random(1205)
poles = [unreal.load_asset("%s/%s" % (DEST, n)) for n in NEW]
car = unreal.load_asset(DEST + "/SM_CC0_CoveredCar")
barrier = unreal.load_asset(DEST + "/SM_CC0_RoadBarrier")
n_pole = n_car = 0
fence = None
for a in sorted(sub.get_all_level_actors(), key=lambda x: x.get_actor_label()):
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    c = a.static_mesh_component
    m = c.static_mesh
    if not m:
        continue
    nm = m.get_name()
    if nm == "SM_Ruins_Pole":
        swap(a, c, poles[n_pole % 3])
        r = a.get_actor_rotation()
        # 廃墟なので少し傾ける（3〜7 度、向きはばらばら）。大きさは 6m → 8.4m（前の箱の電柱は 9m）
        a.set_actor_rotation(unreal.Rotator(roll=rng.uniform(-1, 1) * rng.uniform(3, 7), pitch=rng.uniform(-1, 1) * rng.uniform(3, 7), yaw=r.yaw), False)
        a.set_actor_scale3d(unreal.Vector(1.4, 1.4, 1.4))
        n_pole += 1
    elif nm == "SM_Ruins_Car":
        swap(a, c, car)
        r = a.get_actor_rotation()
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=r.yaw + 90.0), False)   # 箱の車は x が前後、覆いの車は y が前後
        n_car += 1
    elif nm == "SM_Present_Fence":
        fence = a
    elif nm in NEW:
        n_pole += 1
out.append("poles %d, car %d" % (n_pole, n_car))

if fence is not None:
    loc, rot = fence.get_actor_location(), fence.get_actor_rotation()
    tags, folder = list(fence.tags), fence.get_folder_path()
    bb = barrier.get_bounding_box()
    along_x = (bb.max.x - bb.min.x) >= (bb.max.y - bb.min.y)   # 車止めの長い向き
    seg = (bb.max.x - bb.min.x) if along_x else (bb.max.y - bb.min.y)
    n = max(1, int(1700 // (seg + 20)))
    start = -(n - 1) * (seg + 20) / 2
    for i in range(n):
        y = start + i * (seg + 20)
        b = sub.spawn_actor_from_object(barrier, unreal.Vector(loc.x + rng.uniform(-12, 12), loc.y + y, loc.z), unreal.Rotator(0, 0, 0))
        # 柵は y の向きに 17m。車止めの長い向きを y にそろえ、少しずつずらす
        b.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=rot.yaw + (90.0 if along_x else 0.0) + rng.uniform(-4, 4)), False)
        b.tags = tags
        b.set_folder_path(folder)
        b.set_actor_label("SM_CC0_RoadBarrier_Fence_%d" % i)
    sub.destroy_actor(fence)
    out.append("fence -> %d road barriers (seg %.0fcm)" % (n, seg))

out.append("saved %s" % sot_save.save_dirty())
open(os.path.join(unreal.Paths.project_saved_dir(), "swap_blender_props_cc0.txt"), "w", encoding="utf-8").write("\n".join(str(x) for x in out))
print("\n".join(str(x) for x in out))
