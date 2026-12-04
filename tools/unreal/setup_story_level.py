# 刻のカケラ: 通しプレイ（BP_StoryDirector）で使うアクタを L_TowerStreet に置く（2026-12-05、仮置き）
#   位置とタグは tools/unreal/story_steps.py に合わせる。何度流しても同じ結果（前に置いた物はタグ StoryProp で消してから置き直す）
#   置く物:
#     - 進行役 BP_StoryDirector
#     - 大きな歪みの印 D1〜D11（カケラの塊と光の柱。仮）、その場の敵（E2 など）と中ボス MB1 / MB4 / MB7 / MB10（いまの敵を大きくした仮）
#     - 番人の影と最終戦の番人（BP_Boss_Guardian の色違い。仮）。出番までは置き場の部屋にいる
#     - 廃墟の大きな結晶 11 個（BigCrystal）、三つの鐘の印、頂上の足場（Arena）
#     - 仮の部屋: 文字盤の間（⑩）、番人の記録室（E12。E02 の 3 コマを記録の画にする）、番人の置き場（地下 300m、遠く東）
#   しまう物は本来の位置の 100000 下に置く（進行役が出すときに上げる）。いまの敵（EnemyPast / EnemyPresent）もしまい直す
#   見た目はすべて仮。モデルは既存のものと UE の基本形だけ（Blender で新しく作らない）。単色の建物・地面はマスターの MI を使う
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_story_level.py
import importlib
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import story_steps as SS  # noqa: E402
import sot_save  # noqa: E402  保存の前に読み取り専用を外す
importlib.reload(SS)

EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
out = []
Z = SS.STORE_Z

CUBE = "/Engine/BasicShapes/Cube.Cube"
CYL = "/Engine/BasicShapes/Cylinder.Cylinder"
KAKERA = "/Game/ShardsOfTime/Meshes/Props/SM_Kakera.SM_Kakera"
PILLAR = "/Game/ShardsOfTime/Meshes/CrystalSet/SM_CrystalSet_Pillar.SM_CrystalSet_Pillar"
CLUSTER = "/Game/ShardsOfTime/Meshes/CrystalSet/SM_CrystalSet_Cluster.SM_CrystalSet_Cluster"
CLOCK = "/Game/ShardsOfTime/Meshes/Clock/SM_Clock_Face.SM_Clock_Face"
HAND = "/Game/ShardsOfTime/Meshes/Clock/SM_Clock_HandMinute.SM_Clock_HandMinute"
GLOW = "/Game/ShardsOfTime/Materials/Future/MI_FGlowWhite.MI_FGlowWhite"
GLOW_BLUE = "/Game/ShardsOfTime/Materials/Hall/MI_Hall_GlowBlue.MI_Hall_GlowBlue"
CRYSTAL = "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep.MI_RCrystalDeep"
STONE = "/Game/ShardsOfTime/Materials/Surfaces/MI_Era_Ruins_MossStone.MI_Era_Ruins_MossStone"
RUST = "/Game/ShardsOfTime/Materials/Surfaces/MI_Era_Ruins_Rust.MI_Era_Ruins_Rust"
CLOCKFACE = "/Game/ShardsOfTime/Materials/Ruins/MI_RClockFace.MI_RClockFace"
BP = "/Game/ShardsOfTime/Blueprints/"
ERA_TAG = {0: "Era_Past", 1: "Era_Present", 2: "Era_Future", 3: "Era_Ruins"}


def V(t):
    return unreal.Vector(float(t[0]), float(t[1]), float(t[2]))


def stored(t):
    return (t[0], t[1], t[2] + Z)


def finish(a, label, tags, folder):
    a.set_actor_label(label)
    a.set_editor_property("tags", [unreal.Name(t) for t in list(tags) + ["StoryProp"]])
    a.set_folder_path("Story/" + folder)
    try:
        a.set_editor_property("is_spatially_loaded", False)
    except Exception:
        pass
    return a


def sm(label, mesh, loc, scale=(1, 1, 1), yaw=0.0, pitch=0.0, roll=0.0, mat=None, tags=(), folder="Props",
       collide=True, shadow=True):
    a = EAS.spawn_actor_from_class(unreal.StaticMeshActor, V(loc), unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
    c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_static_mesh(unreal.load_asset(mesh))
    a.set_actor_scale3d(V(scale))
    if mat:
        m = unreal.load_asset(mat)
        for i in range(max(1, c.get_num_materials())):
            c.set_material(i, m)
    if not collide:
        c.set_collision_profile_name("NoCollision")
    c.set_cast_shadow(shadow)
    return finish(a, label, tags, folder)


def light(label, loc, lumens=6000.0, radius=2600.0, color=(1.0, 0.85, 0.7), tags=(), folder="Rooms"):
    a = EAS.spawn_actor_from_class(unreal.PointLight, V(loc))
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    c.set_intensity(lumens)
    c.set_attenuation_radius(radius)
    c.set_light_color(unreal.LinearColor(color[0], color[1], color[2], 1.0))
    return finish(a, label, tags, folder)


def mesh_height(path):
    b = unreal.load_asset(path).get_bounds()
    return max(1.0, b.box_extent.z * 2.0)


def marker(label, loc, tags, glow=GLOW, beam=True):
    """歪みや鐘の印（仮）: カケラの塊が浮き、光の柱が立つ。当たりなし"""
    h = mesh_height(KAKERA)
    k = 110.0 / h
    acts = []
    for i, (dx, dy, dz, yw) in enumerate([(0, 0, 70, 0), (45, 20, 30, 70), (-40, -25, 40, 150), (10, -45, 15, 230)]):
        s = k * (1.0 if i == 0 else 0.55)
        acts.append(sm("%s_Shard%d" % (label, i), KAKERA, (loc[0] + dx, loc[1] + dy, loc[2] + dz), (s, s, s), yaw=yw, roll=20 * i,
                       mat=glow, tags=tags, folder="Markers", collide=False, shadow=False))
    if beam:
        acts.append(sm(label + "_Beam", CYL, (loc[0], loc[1], loc[2] + 1200.0), (0.35, 0.35, 24.0), mat=glow, tags=tags,
                       folder="Markers", collide=False, shadow=False))
    return acts


def room(label, center, sx, sy, h, mat=STONE):
    """仮の部屋（床・天井・壁 4 枚）。床の上面が center の z"""
    cx, cy, cz = center
    parts = [("Floor", (cx, cy, cz - 50), (sx / 100.0, sy / 100.0, 1.0)),
             ("Ceil", (cx, cy, cz + h + 50), (sx / 100.0, sy / 100.0, 1.0)),
             ("WallE", (cx + sx / 2 + 50, cy, cz + h / 2), (1.0, sy / 100.0 + 2, h / 100.0)),
             ("WallW", (cx - sx / 2 - 50, cy, cz + h / 2), (1.0, sy / 100.0 + 2, h / 100.0)),
             ("WallN", (cx, cy + sy / 2 + 50, cz + h / 2), (sx / 100.0, 1.0, h / 100.0)),
             ("WallS", (cx, cy - sy / 2 - 50, cz + h / 2), (sx / 100.0, 1.0, h / 100.0))]
    for nm, loc, sc in parts:
        sm("%s_%s" % (label, nm), CUBE, loc, sc, mat=mat, tags=["StoryRoom"], folder="Rooms")


# ------------------------------------------------------------------ 前に置いた物を消す
gone = 0
for a in EAS.get_all_level_actors():
    if a.actor_has_tag("StoryProp"):
        EAS.destroy_actor(a)
        gone += 1
out.append("removed %d old story actors" % gone)

# ------------------------------------------------------------------ 記録の画（E02 の 3 コマ）と、光るパネルのマテリアル
REC = "/Game/ShardsOfTime/Story/Record"
tasks = []
for i in (1, 2, 3):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(REPO, "Art", "Textures", "Record", "T_Record_%02d.png" % i))
    t.set_editor_property("destination_path", REC)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    tasks.append(t)
at.import_asset_tasks(tasks)
texs = [unreal.load_asset("%s/T_Record_%02d" % (REC, i)) for i in (1, 2, 3)]
if not eal.does_asset_exist(REC + "/M_RecordPanel"):
    m = at.create_asset("M_RecordPanel", REC, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    tx = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
    tx.set_editor_property("parameter_name", "Image")
    tx.set_editor_property("texture", texs[0])
    gl = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 260)
    gl.set_editor_property("parameter_name", "Glow")
    gl.set_editor_property("default_value", 1.4)
    mu = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -220, 60)
    mel.connect_material_expressions(tx, "RGB", mu, "A")
    mel.connect_material_expressions(gl, "", mu, "B")
    mel.connect_material_property(mu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    sot_save.save_asset(m)
    out.append("created M_RecordPanel")
base = unreal.load_asset(REC + "/M_RecordPanel")
rec_mis = []
for i, tx in enumerate(texs, 1):
    p = "%s/MI_RecordPanel_%02d" % (REC, i)
    mi = unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset("MI_RecordPanel_%02d" % i, REC, unreal.MaterialInstanceConstant,
                                                                              unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, base)
    mel.set_material_instance_texture_parameter_value(mi, "Image", tx)
    sot_save.save_asset(mi)
    rec_mis.append(mi.get_path_name())

# ------------------------------------------------------------------ 進行役
d = EAS.spawn_actor_from_class(unreal.load_class(None, BP + "BP_StoryDirector.BP_StoryDirector_C"), V((-2600.0, 0.0, 400.0)))
finish(d, "StoryDirector", ["StoryDirector"], "Logic")

# ------------------------------------------------------------------ 大きな歪みの印と、その場の敵
ENEMY = {"Bat": BP + "BP_Enemy_Bat.BP_Enemy_Bat_C", "Guard": BP + "BP_Enemy_Guard.BP_Enemy_Guard_C",
         "Umbrella": BP + "BP_Enemy_Umbrella.BP_Enemy_Umbrella_C"}
FIGHT = {  # タグ: (種類, 数, 大きさ, 体力)
    "MB1": ("Bat", 3, 2.2, 220.0), "E2": ("Guard", 2, 1.0, 60.0), "E3": ("Bat", 2, 1.0, 60.0),
    "MB4": ("Umbrella", 3, 2.2, 200.0), "E5": ("Umbrella", 2, 1.0, 60.0), "E6": ("Umbrella", 2, 1.0, 60.0),
    "MB7": ("Guard", 3, 2.2, 240.0), "E8": ("Guard", 2, 1.0, 70.0), "E9": ("Guard", 2, 1.0, 70.0),
    "MB10": ("Guard", 3, 2.6, 300.0),
}


def enemies(tag, era, near, toward):
    kind, n, scale, hp = FIGHT[tag]
    dx, dy = toward[0] - near[0], toward[1] - near[1]
    ln = max(1.0, math.hypot(dx, dy))
    ux, uy = dx / ln, dy / ln
    cx, cy = near[0] + ux * ln * 0.4, near[1] + uy * ln * 0.4
    for i in range(n):
        side = (i - (n - 1) / 2.0) * 320.0
        loc = (cx - uy * side, cy + ux * side, near[2])
        a = EAS.spawn_actor_from_class(unreal.load_class(None, ENEMY[kind]), V(stored(loc)), unreal.Rotator(yaw=math.degrees(math.atan2(-uy, -ux))))
        a.set_actor_scale3d(V((scale, scale, scale)))
        a.set_editor_property("HP", hp)
        finish(a, "%s_%s_%d" % (tag, kind, i), ["Enemy", ERA_TAG[era], tag], "Enemies")


for n, dd in SS.DIST.items():
    marker("D%d" % n, stored(dd["marker"]), ["D%d" % n, ERA_TAG[dd["era"]], "NoCollision"])
    enemies(dd["fight"], dd["era"], dd["marker"], dd["tele"])
marker("D10", stored(SS.D10_MARKER), ["D10", "Era_Ruins", "NoCollision"], glow=GLOW_BLUE)
enemies("MB10", 3, SS.D10_MARKER, SS.D10_PLAYER)
marker("D11", stored(SS.D11_MARKER), ["D11", "Era_Ruins", "NoCollision"])

# ------------------------------------------------------------------ 廃墟の大きな結晶（11 個）と三つの鐘の印
ph = mesh_height(PILLAR)
for i, loc in enumerate(SS.RUINS_CRYSTALS, 1):
    s = 260.0 / ph
    sm("CrystalA_%d" % i, PILLAR, stored(loc), (s, s, s), yaw=37.0 * i, mat=CRYSTAL,
       tags=["BigCrystal", "CrystalA", "Era_Ruins", "NoCollision"], folder="Crystals", collide=False)
s = 260.0 / ph
sm("Crystal10", PILLAR, stored(SS.CRYSTAL10), (s, s, s), mat=CRYSTAL, tags=["BigCrystal", "Crystal10", "Era_Ruins", "NoCollision"],
   folder="Crystals", collide=False)
sm("Crystal11", PILLAR, stored(SS.CRYSTAL11), (s, s, s), yaw=60.0, mat=CRYSTAL, tags=["BigCrystal", "Crystal11", "Era_Ruins", "NoCollision"],
   folder="Crystals", collide=False)
for i, (bell, _at, _obj) in enumerate(SS.BELLS, 1):
    marker("Bell%d" % i, stored(bell), ["Bell%d" % i, "Era_Ruins", "NoCollision"], glow=GLOW)

# ------------------------------------------------------------------ 頂上の足場（廃墟の時計塔の上。仮）
tx, ty, tz = SS.TOP
sm("Arena_Floor", CYL, stored((tx, ty, tz - 50.0)), (30.0, 30.0, 1.0), mat=STONE, tags=["Arena", "Era_Ruins"], folder="Arena")
for i in range(16):
    ang = 2 * math.pi * i / 16.0
    sm("Arena_Wall%d" % i, CUBE, stored((tx + 1480.0 * math.cos(ang), ty + 1480.0 * math.sin(ang), tz + 60.0)), (0.6, 5.9, 1.2),
       yaw=math.degrees(ang), mat=STONE, tags=["Arena", "Era_Ruins"], folder="Arena")

# ------------------------------------------------------------------ 仮の部屋
# 文字盤の間（⑩）: 奥の壁に大きな止まった文字盤
dx_, dy_, dz_ = SS.ROOM_DIAL
room("RoomDial", SS.ROOM_DIAL, 3000.0, 2400.0, 900.0)
cb = unreal.load_asset(CLOCK).get_bounds().box_extent
sm("RoomDial_Clock", CLOCK, (dx_ + 1440.0, dy_, dz_ + 450.0), (700.0 / max(cb.y * 2, 1.0),) * 3, mat=CLOCKFACE, tags=["StoryRoom"],
   folder="Rooms", collide=False)
light("RoomDial_Light0", (dx_ - 600.0, dy_, dz_ + 700.0), 9000.0, 2600.0, (1.0, 0.82, 0.62))
light("RoomDial_Light1", (dx_ + 700.0, dy_, dz_ + 600.0), 7000.0, 2200.0, (0.65, 0.8, 1.0))
sm("RoomDial_Exit", CUBE, (dx_ - 1495.0, dy_, dz_ + 200.0), (0.1, 2.2, 4.0), mat=GLOW, tags=["StoryRoom"], folder="Rooms", collide=False,
   shadow=False)
# 番人の記録室（E12）: 奥の壁に E02 の 3 コマ
rx, ry, rz = SS.ROOM_RECORD
room("RoomRecord", SS.ROOM_RECORD, 2600.0, 2200.0, 700.0)
for i, mi in enumerate(rec_mis):
    sm("RoomRecord_Panel%d" % (i + 1), CUBE, (rx + 1240.0, ry + (i - 1) * 640.0, rz + 330.0), (0.06, 5.6, 3.15), mat=mi,
       tags=["StoryRoom"], folder="Rooms", collide=False, shadow=False)
sm("RoomRecord_Desk", CUBE, (SS.RECORD_PANEL[0], SS.RECORD_PANEL[1], rz + 45.0), (1.2, 3.0, 0.9), mat=RUST, tags=["StoryRoom"], folder="Rooms")
light("RoomRecord_Light0", (rx - 300.0, ry, rz + 550.0), 7000.0, 2400.0, (0.6, 0.72, 0.95))
light("RoomRecord_Light1", (rx + 800.0, ry, rz + 500.0), 3000.0, 1600.0, (1.0, 0.85, 0.65))
# 番人の置き場（出番の前と後）
px_, py_, pz_ = (60000.0, -6000.0, -30000.0)
room("RoomPark", (px_, py_, pz_), 4200.0, 1400.0, 800.0)
light("RoomPark_Light", (px_, py_, pz_ + 600.0), 4000.0, 3000.0, (0.8, 0.8, 0.8))

# ------------------------------------------------------------------ 番人（BP_Boss_Guardian の色違い）
BOSS_MI = {"BossPast": "/Game/ShardsOfTime/Materials/Ruins/MI_RIron.MI_RIron",
           "BossPresent": "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalDeep.MI_RCrystalDeep",
           "BossFinal1": "/Game/ShardsOfTime/Materials/Ruins/MI_RSilver.MI_RSilver",
           "BossFinal2": "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystalClear.MI_RCrystalClear"}
BOSS_HP = {"BossPast": 540.0, "BossPresent": 520.0, "BossFinal1": 540.0, "BossFinal2": 800.0}
for i, (tag, mi) in enumerate(BOSS_MI.items()):
    loc = (px_ - 1500.0 + i * 1000.0, py_, pz_ + 110.0)
    b = EAS.spawn_actor_from_class(unreal.load_class(None, BP + "BP_Boss_Guardian.BP_Boss_Guardian_C"), V(loc), unreal.Rotator(yaw=180.0))
    if tag == "BossFinal2":
        b.set_actor_scale3d(V((2.4, 2.4, 2.4)))
    b.set_editor_property("MaxHP", BOSS_HP[tag])   # 体力は BeginPlay の ResetBoss で MaxHP になる
    mesh = b.get_component_by_class(unreal.SkeletalMeshComponent)
    m = unreal.load_asset(mi)
    for k in range(mesh.get_num_materials()):
        mesh.set_material(k, m)
    finish(b, "Boss_" + tag[4:], ["Enemy", "Boss", tag], "Bosses")

# ------------------------------------------------------------------ いまある物の手直し
for a in EAS.get_all_level_actors():
    tags = [str(t) for t in a.tags]
    lab = a.get_actor_label()
    # いまの敵: 3000 下 → 本来の位置の 100000 下へ（敵は z -60000 より上で動くようにしたため）
    if ("EnemyPast" in tags or "EnemyPresent" in tags) and "StoryProp" not in tags:
        l = a.get_actor_location()
        if -20000.0 < l.z < -1000.0:
            a.modify()   # 呼ばないと汚れた扱いにならず、保存されない
            a.set_actor_location(unreal.Vector(l.x, l.y, l.z + 3000.0 + Z), False, True)
            out.append("restored %s z %.0f -> %.0f" % (lab, l.z, l.z + 3000.0 + Z))
    # 時報機の間の番人: 呼ぶためのタグ
    if lab == "Boss_Guardian_Future" and "BossHall" not in tags:
        a.set_editor_property("tags", [unreal.Name(t) for t in tags + ["BossHall"]])
        out.append("tagged Boss_Guardian_Future BossHall")
    # 過去のリン: 近づく先のタグ
    if lab == "NPC_Rin" and "NPC_Rin" not in tags:
        a.set_editor_property("tags", [unreal.Name(t) for t in tags + ["NPC_Rin"]])
        out.append("tagged NPC_Rin")
    # 結晶の壁と声の結晶は動かす（しまう）ので Movable に
    if "CrystalWall" in tags or "VoiceCrystal" in tags:
        rc = a.root_component
        if rc and rc.get_editor_property("mobility") != unreal.ComponentMobility.MOVABLE:
            rc.set_mobility(unreal.ComponentMobility.MOVABLE)
            out.append("movable %s" % lab)

n = len([a for a in EAS.get_all_level_actors() if a.actor_has_tag("StoryProp")])
out.append("placed %d story actors" % n)
sot_save.save_dirty()
with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_story_level_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("\n".join(out))
