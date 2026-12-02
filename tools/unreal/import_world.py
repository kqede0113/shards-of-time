# 広げた土地（tools/blender/build_world.py の出力 Art/Export/World/）を取り込み、L_TowerStreet に時代ごとに置く（2026-12-02）
#   地形 1.4km × 1.4km（歩ける範囲はおよそ 1.0km × 1.0km。外周 200m は山）、道、北の丘の塔・南の給水塔・西の門（時代ごと）、
#   区画 C〜F の建物 SM_Dist_<区画>_<時代>（鐘楼と駅、水車と川、書庫と高校、石の環と公園）、
#   道沿いの建物は UE の PCG で置く（tools/unreal/setup_world_pcg.py。道のスプラインに沿って、時代ごとの PCG ボリューム）
#   同じ土地に4つの時代が重なる: 地形と道の形は共通で、時代ごとにマテリアルを替えた4組を置き、タグ Era_* で切り替える
#   マテリアルは質感のマスター M_SurfaceMaster の子（CC0 のテクスチャ。出典は docs/クレジット.md）
#   置いたものはフォルダ "World/<時代>"。もう一度流すと置き直す
#   廃墟の荒れ地 SM_Ruins_Wasteland（400m 四方の飾り）と、遠景の箱（SM_Ruins_Skyline、SM_Future_Skyline）は、広げた地形と街に重なるので隠す
#   （タグを外し、見えない・当たらないようにする）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_world.py （PIE は止めておく）
import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "World")
TEXSRC = os.path.join(REPO, "Art", "CC0", "polyhaven_tex")
DEST = "/Game/ShardsOfTime/Meshes/World"
TEX = "/Game/ShardsOfTime/Textures/Surfaces"
FIELDSRC = os.path.join(REPO, "Art", "Textures", "Fields")
MAT = "/Game/ShardsOfTime/Materials/World"
SURF = "/Game/ShardsOfTime/Materials/Surfaces/"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
out = []
spec = json.load(open(os.path.join(SRC, "placements.json"), encoding="utf-8"))


def imp(path, dest, opts=None, save=True):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.automated = True
    t.replace_existing = True
    t.save = save
    if opts:
        t.options = opts
    at.import_asset_tasks([t])
    return list(t.imported_object_paths or [])


# ---------------------------------------------------------------- メッシュ
for f in sorted(os.listdir(SRC)):
    if f.endswith(".fbx"):
        ui = unreal.FbxImportUI()
        ui.import_mesh = True
        ui.import_as_skeletal = False
        ui.import_materials = False
        ui.import_textures = False
        ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        ui.static_mesh_import_data.combine_meshes = True
        imp(os.path.join(SRC, f), DEST, ui)
        m = unreal.load_asset("%s/%s" % (DEST, f[:-4]))
        m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
        bs = m.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        eal.save_loaded_asset(m)


# ---------------------------------------------------------------- テクスチャとマテリアル
def tex_set(aid):
    res = {}
    for key, suffix, kind in (("Color", "diff", "c"), ("Normal", "nor_gl", "n"), ("ARM", "arm", "m")):
        p = "%s/T_%s_%s" % (TEX, aid, key)
        if not eal.does_asset_exist(p):
            t = unreal.AssetImportTask()
            src = FIELDSRC if os.path.isdir(os.path.join(FIELDSRC, aid)) else TEXSRC   # 自作の田畑（tools/textures/make_field_textures.py）
            t.filename = os.path.join(src, aid, "%s_%s_2k.jpg" % (aid, suffix))
            t.destination_path = TEX
            t.destination_name = "T_%s_%s" % (aid, key)
            t.automated = True
            t.replace_existing = True
            t.save = False
            at.import_asset_tasks([t])
            tx = unreal.load_asset(p)
            if kind == "n":
                tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tx.set_editor_property("srgb", False)
            elif kind == "m":
                tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                tx.set_editor_property("srgb", False)
            eal.save_loaded_asset(tx)
        res[key] = unreal.load_asset(p)
    return res


def mi(name, parent, tex=None, color=None, tiling=None, weight=None, amount=None, rough=None):
    p = "%s/%s" % (MAT, name)
    m = unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(
        name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(m, unreal.load_asset(parent))
    if tex:
        t = tex_set(tex)
        mel.set_material_instance_texture_parameter_value(m, "ColorTex", t["Color"])
        mel.set_material_instance_texture_parameter_value(m, "NormalTex", t["Normal"])
        mel.set_material_instance_texture_parameter_value(m, "ARMTex", t["ARM"])
    if color:
        mel.set_material_instance_vector_parameter_value(m, "BaseColor", unreal.LinearColor(*color, 1.0))
    for pn, v in (("Tiling", tiling), ("TexWeight", weight), ("ColorAmount", amount), ("Roughness", rough)):
        if v is not None:
            mel.set_material_instance_scalar_parameter_value(m, pn, v)
    mel.update_material_instance(m)
    eal.save_loaded_asset(m)
    return m


MASTER = SURF + "M_SurfaceMaster"
ERA_MATS = {
    # 地形の平地・丘、急な斜面と山、道
    # r14-2: 地面を 草（Ground）/ 乾いた草地（Meadow）/ 土（Dirt）/ 岩（Rock）に塗り分ける（build_world.py の地形）
    "Past": {"Ground": mi("MI_World_Past_Ground", MASTER, "leafy_grass", (0.38, 0.44, 0.27), 3.0, 1.0, 0.6),
             "Meadow": mi("MI_World_Past_Meadow", MASTER, "aerial_grass_rock", (0.6, 0.58, 0.42), 0.8, 1.0, 0.85),
             "Dirt": mi("MI_World_Past_Dirt", MASTER, "dirt", (0.55, 0.48, 0.4), 2.0, 1.0, 0.8),
             "Rock": mi("MI_World_Past_Rock", MASTER, "aerial_rocks_02", (0.62, 0.58, 0.5), 0.15, 1.0, 0.8),
             "Road": mi("MI_World_Past_Road", MASTER, "aerial_mud_1", (0.55, 0.46, 0.36), 0.5, 1.0, 0.8)},
    "Present": {"Ground": mi("MI_World_Present_Ground", MASTER, "leafy_grass", (0.36, 0.42, 0.28), 3.0, 1.0, 0.6),
                "Meadow": mi("MI_World_Present_Meadow", MASTER, "aerial_grass_rock", (0.52, 0.52, 0.42), 0.8, 1.0, 0.8),
                "Dirt": mi("MI_World_Present_Dirt", MASTER, "dirt", (0.5, 0.46, 0.42), 2.0, 1.0, 0.75),
                "Rock": mi("MI_World_Present_Rock", MASTER, "aerial_rocks_02", (0.55, 0.53, 0.5), 0.15, 1.0, 0.7),
                "Road": unreal.load_asset(SURF + "MI_Era_Present_Asphalt")},
    "Future": {"Ground": mi("MI_World_Future_Ground", MASTER, "metal_plate", (0.12, 0.16, 0.24), 1.2, 0.8, 0.3, 0.35),
               "Meadow": mi("MI_World_Future_Meadow", MASTER, "leafy_grass", (0.24, 0.4, 0.3), 3.0, 1.0, 0.7),   # 手入れされた芝の緑地
               "Dirt": mi("MI_World_Future_Dirt", MASTER, "asphalt_02", (0.2, 0.22, 0.26), 1.5, 1.0, 0.4),
               "Rock": mi("MI_World_Future_Rock", MASTER, "aerial_rocks_02", (0.16, 0.19, 0.28), 0.15, 1.0, 0.4),
               "Road": unreal.load_asset(SURF + "MI_Era_Future_WetAsphalt")},
    "Ruins": {"Ground": mi("MI_World_Ruins_Ground", MASTER, "dry_ground_rocks", (0.42, 0.4, 0.36), 0.8, 1.0, 0.8),
              "Meadow": mi("MI_World_Ruins_Meadow", MASTER, "forest_ground_04", (0.45, 0.45, 0.38), 2.0, 1.0, 0.85),   # 苔と枯れ葉
              "Dirt": mi("MI_World_Ruins_Dirt", MASTER, "aerial_mud_1", (0.45, 0.42, 0.38), 0.8, 1.0, 0.8),
              "Rock": mi("MI_World_Ruins_Rock", MASTER, "aerial_rocks_02", (0.36, 0.35, 0.33), 0.15, 1.0, 0.7),
              "Road": unreal.load_asset(SURF + "MI_Era_Ruins_Asphalt")},
}
# 川の水面: 時代ごとの色（廃墟は干上がった運河なので水を置かない）
for era, col, rough in (("Past", (0.05, 0.14, 0.16), 0.06), ("Present", (0.06, 0.1, 0.11), 0.08), ("Future", (0.02, 0.05, 0.09), 0.02)):
    ERA_MATS[era]["Water"] = mi("MI_World_%s_Water" % era, MASTER, "asphalt_02", col, 0.3, 0.08, 0.1, rough)
red = mi("MI_World_SignalRed", MASTER, "metal_plate", (0.55, 0.06, 0.04), 1.0, 0.6, 0.3)
white = mi("MI_World_SignalWhite", MASTER, "metal_plate", (0.85, 0.85, 0.82), 1.0, 0.6, 0.3)
LAND_MATS = {"Stone": SURF + "MI_Era_Past_Stone", "Wood": SURF + "MI_Era_Past_Wood", "RoofRed": "/Game/ShardsOfTime/Materials/Blockout/MI_Past_Roof",
             "Steel": red, "Concrete": white, "SignalRed": red,
             "MetalDark": SURF + "MI_Era_Future_MetalDark", "Glass": "/Game/ShardsOfTime/Materials/Future/MI_FGlassDark", "NeonCyan": "/Game/ShardsOfTime/Materials/Future/MI_FNeonCyan",
             "RustDark": SURF + "MI_Era_Ruins_Rust", "Moss": SURF + "MI_Era_Ruins_MossStone", "CrystalBlue": "/Game/ShardsOfTime/Materials/Ruins/MI_RCrystal"}
# 区画 C〜F の建物（tools/blender/world_districts.py）のスロット
LAND_MATS.update({
    "Plaster": SURF + "MI_Era_Past_Plaster", "Cobble": SURF + "MI_Era_Past_Cobble", "Brass": "/Game/ShardsOfTime/Materials/Blockout/MI_Brass",
    "GlassDark": "/Game/ShardsOfTime/Materials/Future/MI_FGlassDark",
    "PConcrete": SURF + "MI_Era_Present_Concrete", "PGlass": "/Game/ShardsOfTime/Materials/Blockout/MI_Present_Glass",
    "SteelGray": mi("MI_World_SteelGray", MASTER, "metal_plate", (0.42, 0.44, 0.46), 1.0, 0.7, 0.5), "White": white,
    "Asphalt": SURF + "MI_Era_Present_Asphalt",
    "Metal": SURF + "MI_Era_Future_Metal", "FConcrete": SURF + "MI_Era_Future_Concrete",
    "WindowCool": "/Game/ShardsOfTime/Materials/Future/MI_FWindowCool", "GlowWhite": "/Game/ShardsOfTime/Materials/Future/MI_FGlowWhite",
    # 廃墟は Ruins/MI_R* が単色に近く、箱が黒く見えたので、質感のマスターの子をテクスチャ付きで作る（2026-12-02）
    "RConcrete": mi("MI_World_Ruins_Concrete", MASTER, "brushed_concrete", (0.5, 0.49, 0.47), 0.7, 1.0, 0.8),   # 苔の緑が強すぎたので灰色に
    "RStoneDark": mi("MI_World_Ruins_Stone", MASTER, "old_stone_wall", (0.5, 0.48, 0.44), 0.8, 1.0, 0.7),
    "RWood": mi("MI_World_Ruins_Wood", MASTER, "wood_planks", (0.42, 0.36, 0.3), 1.3, 1.0, 0.7),
    "Ivy": mi("MI_World_Ruins_Ivy", MASTER, "aerial_grass_rock", (0.3, 0.42, 0.2), 2.0, 1.0, 0.9),
    "Dirt": SURF + "MI_Era_Ruins_Dirt",
    # 塔の広場と通りの町並み（tools/blender/world_town.py）: 壁や布の色違いは質感のマスターの子で、色だけ変える
    "PlasterOchre": mi("MI_Town_Past_PlasterOchre", MASTER, "clay_plaster", (0.86, 0.72, 0.5), 1.0, 1.0, 0.8),
    "PlasterRose": mi("MI_Town_Past_PlasterRose", MASTER, "clay_plaster", (0.84, 0.66, 0.6), 1.0, 1.0, 0.8),
    "RoofSlate": mi("MI_Town_Past_RoofSlate", MASTER, "old_stone_wall", (0.3, 0.32, 0.36), 3.0, 1.0, 0.8),
    "WoodDark": mi("MI_Town_Past_WoodDark", MASTER, "wood_planks", (0.36, 0.26, 0.18), 1.3, 1.0, 0.8),
    "ClothRed": mi("MI_Town_ClothRed", MASTER, "clay_plaster", (0.62, 0.16, 0.12), 2.0, 0.5, 0.9),
    "ClothCream": mi("MI_Town_ClothCream", MASTER, "clay_plaster", (0.86, 0.8, 0.66), 2.0, 0.5, 0.9),
    "ClothGreen": mi("MI_Town_ClothGreen", MASTER, "clay_plaster", (0.2, 0.4, 0.26), 2.0, 0.5, 0.9),
    "ClothBlue": mi("MI_Town_ClothBlue", MASTER, "clay_plaster", (0.2, 0.3, 0.5), 2.0, 0.5, 0.9),
    "WallBeige": mi("MI_Town_Present_WallBeige", MASTER, "brushed_concrete", (0.8, 0.74, 0.62), 1.0, 1.0, 0.75),
    "WallGrey": mi("MI_Town_Present_WallGrey", MASTER, "brushed_concrete", (0.62, 0.63, 0.64), 1.0, 1.0, 0.7),
    "WallBrown": mi("MI_Town_Present_WallBrown", MASTER, "brushed_concrete", (0.55, 0.44, 0.36), 1.0, 1.0, 0.75),
    "WallPink": mi("MI_Town_Present_WallPink", MASTER, "brushed_concrete", (0.82, 0.66, 0.62), 1.0, 1.0, 0.75),
    "AwnGreen": mi("MI_Town_AwnGreen", MASTER, "clay_plaster", (0.12, 0.36, 0.26), 2.0, 0.4, 0.9),
    "AwnRed": mi("MI_Town_AwnRed", MASTER, "clay_plaster", (0.6, 0.12, 0.1), 2.0, 0.4, 0.9),
    "AwnBlue": mi("MI_Town_AwnBlue", MASTER, "clay_plaster", (0.14, 0.24, 0.48), 2.0, 0.4, 0.9),
    "AwnCream": mi("MI_Town_AwnCream", MASTER, "clay_plaster", (0.82, 0.76, 0.6), 2.0, 0.4, 0.9),
    "RoofTile": mi("MI_Town_Present_RoofTile", MASTER, "metal_plate", (0.2, 0.22, 0.25), 2.0, 0.8, 0.5),
    "SignWhite": mi("MI_Town_Present_SignWhite", MASTER, "metal_plate", (0.9, 0.9, 0.86), 1.0, 0.3, 0.3),   # 光らせると夜明けに眩しすぎた
    "StoneGrey": mi("MI_Town_Present_StoneGrey", MASTER, "old_stone_wall", (0.62, 0.6, 0.56), 0.9, 1.0, 0.7),
    "PTile": mi("MI_Town_Present_Tile", MASTER, "cobblestone_floor_001", (0.55, 0.56, 0.58), 0.6, 1.0, 0.75),
    "NeonAmber": "/Game/ShardsOfTime/Materials/Future/MI_FNeonAmber",
    "WindowWarm": "/Game/ShardsOfTime/Materials/Future/MI_FWindowWarm",
    "Brick": mi("MI_Town_Present_Brick", MASTER, "red_brick_03", (0.8, 0.62, 0.55), 2.5, 1.0, 0.6),   # 時計台の 2 階の部屋
    "ClockFace": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockFace", "ClockHand": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockHand",
    # r14-2: 畑と外の地面
    # 畑の UV は 2m で 1（world_outskirts.field）。自作テクスチャ 1 枚 = 8m（Tiling 0.25）。色はテクスチャのまま（M_SurfaceMaster は BaseColor × テクスチャの色 × 2 なので、ColorAmount 1・BaseColor 0.5）
    "FieldWheat": mi("MI_Out_FieldWheat", MASTER, "field_wheat", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "FieldGreen": mi("MI_Out_FieldGreen", MASTER, "field_veg", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "FieldVeg": mi("MI_Out_FieldVeg", MASTER, "field_veg", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "FieldPaddy": mi("MI_Out_FieldPaddy", MASTER, "field_paddy", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "FieldSoil": mi("MI_Out_FieldSoil", MASTER, "field_soil", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "FieldHydro": mi("MI_Out_FieldHydro", MASTER, "field_hydro", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "SolarPanel": mi("MI_Out_SolarPanel", MASTER, "field_solar", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "FieldDead": mi("MI_Out_FieldDead", MASTER, "field_dead", (0.5, 0.5, 0.5), 0.25, 1.0, 1.0),
    "RockPast": ERA_MATS["Past"]["Rock"], "RockPresent": ERA_MATS["Present"]["Rock"],
    "RockFuture": ERA_MATS["Future"]["Rock"], "RockRuins": ERA_MATS["Ruins"]["Rock"],
    "MeadowPast": ERA_MATS["Past"]["Meadow"], "MeadowPresent": ERA_MATS["Present"]["Meadow"],
    "MeadowFuture": ERA_MATS["Future"]["Meadow"], "MeadowRuins": ERA_MATS["Ruins"]["Meadow"],
    # r19: 遠景の地面（SM_FarLand_<時代>）は航空写真のテクスチャを 400m ごとに（100m だと鳥瞰でひし形のくり返しが見えた）。のっぺりした黄色に見えたので、時代ごとに色と斑を付ける
    "GroundPast": mi("MI_World_Past_Far", MASTER, "aerial_grass_rock", (0.42, 0.5, 0.3), 0.005, 1.0, 0.9, 1.0),
    "GroundPresent": mi("MI_World_Present_Far", MASTER, "aerial_grass_rock", (0.4, 0.46, 0.32), 0.005, 1.0, 0.9, 1.0),
    "GroundFuture": mi("MI_World_Future_Far", MASTER, "aerial_rocks_02", (0.16, 0.2, 0.26), 0.005, 1.0, 0.85, 1.0),
    "GroundRuins": mi("MI_World_Ruins_Far", MASTER, "dry_ground_rocks", (0.55, 0.44, 0.34), 0.005, 1.0, 0.9, 1.0),
    "WaterPast": ERA_MATS["Past"]["Water"], "WaterPresent": ERA_MATS["Present"]["Water"], "WaterFuture": ERA_MATS["Future"]["Water"]})
# r19: 現代の目印（西の門・給水塔・北の塔）は信号の赤白ではなく、錆びた赤い鉄と灰色の鉄でまわりになじませる
PRESENT_LAND = {"SignalRed": mi("MI_World_Present_SteelRed", MASTER, "rusty_metal_02", (0.42, 0.2, 0.16), 1.0, 1.0, 0.55, 0.7),
                "Steel": mi("MI_World_Present_SteelRed", MASTER, "rusty_metal_02", (0.42, 0.2, 0.16), 1.0, 1.0, 0.55, 0.7),
                "SignalWhite": mi("MI_World_Present_SteelGrey", MASTER, "metal_plate", (0.5, 0.51, 0.5), 1.0, 1.0, 0.4, 0.6),
                "Concrete": mi("MI_World_Present_SteelGrey", MASTER, "metal_plate", (0.5, 0.51, 0.5), 1.0, 1.0, 0.4, 0.6)}
for l in spec["landmarks"]:
    m = unreal.load_asset("%s/%s" % (DEST, l["mesh"]))
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
        v = PRESENT_LAND.get(key) if (l["mesh"].startswith("SM_Land_") and l["mesh"].endswith("_Present")) else None
        v = v if v is not None else LAND_MATS.get(key)
        if v is not None:
            m.set_material(i, v if not isinstance(v, str) else unreal.load_asset(v))
    eal.save_loaded_asset(m)

# ---------------------------------------------------------------- 置く
BLD = {"Past": ["/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Past_House_%d" % k for k in range(5)],
       "Present": ["/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Present_Bldg_%d" % k for k in range(5)],
       "Future": ["/Game/ShardsOfTime/Meshes/Future/SM_Future_Bldg_%d" % k for k in range(5)],
       "Ruins": ["/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_Bldg_%d" % k for k in range(5)]}
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in sub.get_all_level_actors():
    if str(a.get_folder_path()).startswith("World/"):
        sub.destroy_actor(a)
    elif isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and             a.static_mesh_component.static_mesh.get_name() in ("SM_Ruins_Wasteland", "SM_Ruins_Skyline", "SM_Future_Skyline"):
        a.tags = []
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        a.set_is_temporarily_hidden_in_editor(True)


def put(mesh, x, y, z, yaw, era, label, mats=None):
    a = sub.spawn_actor_from_object(mesh, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
    a.tags = [unreal.Name("Era_" + era)]
    a.set_actor_label(label)
    a.set_folder_path("World/" + era)
    if mats:
        c = a.static_mesh_component
        for i, sm in enumerate(mesh.get_editor_property("static_materials")):
            key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
            if key in mats:
                c.set_material(i, mats[key])
    return a


terrain = unreal.load_asset(DEST + "/SM_World_Terrain")
roads = unreal.load_asset(DEST + "/SM_World_Roads")
n = 0
for era, mats in ERA_MATS.items():
    put(terrain, 0, 0, 0, 0, era, "World_Terrain_" + era, mats)
    put(roads, 0, 0, 0, 0, era, "World_Roads_" + era, mats)
    if "Water" in mats:
        put(unreal.load_asset(DEST + "/SM_World_River"), 0, 0, 0, 0, era, "World_River_" + era, mats)
for l in spec["landmarks"]:
    put(unreal.load_asset("%s/%s" % (DEST, l["mesh"])), l["x"], l["y"], l["z"], l["yaw"], l["era"], "World_" + l["mesh"][3:])
# r13（段々の街）: 町の芯を高さ 0 で覆っていた平らな地面（SM_Common_Ground と CommonGround_<時代>）は、段を塞ぐので隠す。
# 通り B の南端の先の鐘の丘（過去）と駅の正面（現代）は、坂になった地形の高さへ下ろす
def terrain_z(era, x, y):
    for t in sub.get_all_level_actors():
        if t.get_actor_label() == "World_Terrain_" + era:
            c = t.static_mesh_component
            r = c.line_trace_component(unreal.Vector(x, y, 20000), unreal.Vector(x, y, -20000), True, False, False)
            return r[0].z   # (位置, 法線, 骨, 当たり)
    return 0.0


for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == "SM_Common_Ground" or lab.startswith("CommonGround_"):
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(False)
        a.set_is_temporarily_hidden_in_editor(True)
        a.tags = [t for t in a.tags if not str(t).startswith("Era_")]
    elif lab in ("SM_Past_BellHill", "SM_Present_StationFacade"):
        l = a.get_actor_location()
        a.set_actor_location(unreal.Vector(l.x, l.y, terrain_z("Past" if "Past" in lab else "Present", l.x, l.y)), False, False)
# 通り（B）の家: 種類ごとに一軒だけ残し（town_keep）、繰り返しの家は消す。空いた所は SM_Town_B_<時代> が埋める
drop = set(spec.get("town_houses_all", [])) - set(spec.get("town_keep", []))
nd = 0
for a in sub.get_all_level_actors():
    l = a.get_actor_location()
    if isinstance(a, unreal.StaticMeshActor) and "%d_%d" % (round(l.x), round(l.y)) in drop and a.static_mesh_component.static_mesh and             any(a.static_mesh_component.static_mesh.get_name().startswith(k) for k in ("SM_TP_Past_House_", "SM_TP_Present_Bldg_", "SM_Future_Bldg_", "SM_Ruins_Bldg_")):
        sub.destroy_actor(a)
        nd += 1
out.append("removed repeated street houses %d (kept %d)" % (nd, len(spec.get("town_keep", []))))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
out.append("placed terrain/roads x4, landmarks %d（道沿いの建物は PCG: tools/unreal/setup_world_pcg.py）" % len(spec["landmarks"]))
print("\n".join(out))
