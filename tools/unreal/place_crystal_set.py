# 水晶の形違いのセット（tools/blender/build_crystal_set.py）を取り込み、廃墟の水晶を置き換えて群れにする（r16）
#   1. SM_CrystalSet_*（柱・群生・欠片・横倒し・大きな群れ）を取り込み、スロットに M_Crystal の MI（MI_RCrystal / Deep）と瓦礫（MI_RStone）
#   2. 今の SM_Ruins_Crystal（同じ形の単純な結晶）を、場所ごとに違う形に差し替える
#   3. 塔の根元に大きな群れ 4 つと群生 3 つ、廃墟の通り B の両側に 16m ごとに群れ（形を順に変える）
#   置いたものは Slice/CrystalSet、タグ Era_Ruins、Data Layer DL_Era_Ruins
# 使い方: python tools/unreal/run_in_editor.py tools/unreal/place_crystal_set.py （PIE は止めておく）
import math
import os
import random

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
DEST = "/Game/ShardsOfTime/Meshes/CrystalSet"
FOLDER = "Slice/CrystalSet"
NAMES = ["SM_CrystalSet_Pillar", "SM_CrystalSet_Cluster", "SM_CrystalSet_Shards", "SM_CrystalSet_Fallen", "SM_CrystalSet_Mound"]
MATS = {"CrystalDialDisc": "/Game/ShardsOfTime/Materials/Crystal/M_CrystalDial", "CrystalBlue": "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal", "CrystalDeep": "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep",
        "Rubble": "/Game/ShardsOfTime/Materials/Ruins/MI_RStone"}
out = []
rng = random.Random(16)

meshes = {}
for n in NAMES:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(REPO, "Art", "Export", "CrystalSet", n + ".fbx")
    t.destination_path = DEST
    t.destination_name = n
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
    m = unreal.load_asset("%s/%s" % (DEST, n))
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
        for k, p in MATS.items():
            if key.startswith(k):
                m.set_material(i, unreal.load_asset(p))
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=False))   # 半透明は Nanite で描けない
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    meshes[n] = m


def ground(x, y):
    for t in sub.get_all_level_actors():
        if t.get_actor_label() == "World_Terrain_Ruins":
            return t.static_mesh_component.line_trace_component(unreal.Vector(x, y, 20000), unreal.Vector(x, y, -20000), True, False, False)[0].z
    return 0.0


dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
layers = {d.get_data_layer_short_name(): d for d in dls.get_all_data_layers()}
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()) == FOLDER:
        sub.destroy_actor(a)


def put(n, x, y, yaw, s, z=None):
    a = sub.spawn_actor_from_object(meshes[n], unreal.Vector(x, y, ground(x, y) if z is None else z), unreal.Rotator(0, 0, 0))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    a.set_folder_path(FOLDER)
    a.set_actor_label("%s_%d" % (n.replace("SM_CrystalSet_", "Crystal_"), int(abs(x) + abs(y))))
    a.tags = [unreal.Name("Era_Ruins")]
    if "DL_Era_Ruins" in layers:
        dls.add_actor_to_data_layer(a, layers["DL_Era_Ruins"])
    return a


# 2. 単純な結晶を形違いに差し替える
swap = ["SM_CrystalSet_Cluster", "SM_CrystalSet_Pillar", "SM_CrystalSet_Fallen", "SM_CrystalSet_Shards"]
k = 0
for a in sub.get_all_level_actors():
    if isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and \
            a.static_mesh_component.static_mesh.get_name() == "SM_Ruins_Crystal":
        n = swap[k % len(swap)]
        a.modify()
        a.static_mesh_component.modify()
        a.static_mesh_component.set_static_mesh(meshes[n])
        s = 2.2 if n.endswith("Shards") else rng.uniform(0.8, 1.15)
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=rng.uniform(0, 360)), False)
        k += 1
out.append("swapped SM_Ruins_Crystal -> set: %d" % k)

# 3. 塔の根元（塔は ±9.5m）。声の結晶 (-15, -7m) と結晶の大木 (0, -13m) の前はあける
n = 0
for ang in (45, 135, 225, 315):
    r = 1150
    put("SM_CrystalSet_Mound", r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)), ang + rng.uniform(-20, 20), rng.uniform(0.9, 1.2))
    n += 1
for ang in (10, 100, 280):
    r = 1500
    put("SM_CrystalSet_Cluster", r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)), rng.uniform(0, 360), rng.uniform(0.9, 1.3))
    n += 1
# 廃墟の通り B（x -20〜-170m）の両側
cyc = ["SM_CrystalSet_Shards", "SM_CrystalSet_Cluster", "SM_CrystalSet_Fallen", "SM_CrystalSet_Shards", "SM_CrystalSet_Pillar"]
i = 0
x = -2200.0
while x > -17000.0:
    for side in (1, -1):
        nm = cyc[i % len(cyc)]
        y = side * rng.uniform(620, 800)
        put(nm, x + rng.uniform(-300, 300), y, rng.uniform(0, 360), 2.2 if nm.endswith("Shards") else rng.uniform(0.7, 1.0))
        i += 1
        n += 1
    x -= 1600.0
out.append("placed %d crystal groups" % n)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()   # r19: 外部アクタも確実に保存（再起動で戻っていた）
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print(chr(10).join(out))
