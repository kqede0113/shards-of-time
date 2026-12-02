# r22: 田畑の作物を、畑のます目ごとに HISM（同じ形をまとめて並べる）で並べる。平板に見えないように、株の列を本物の間隔で
#   畑の場所・向き・ます目の高さ・種類は Blender の placements.json の "fields"（world_outskirts.field が書く）
#   作物の列のメッシュは Art/Export/Crops/SM_Crop_*（tools/blender/make_crops.py、自作）。色は頂点の色（M_CropVC、両面）
#   時代ごとにアクタ Crops_<時代>（タグ Era_<時代>・NoCollision、フォルダ WorldDetail/Crops）。当たり判定はなし（歩いて畑に入れる）
#   稲 = 30cm ごとの列、麦 = 25cm ごと、葉物 = うねの上、水耕 = 槽の上、廃墟 = 枯れた茎（ところどころ抜け）、土だけの畑と太陽光は置かない
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/place_crops.py （PIE は止めておく。あとで setup_era_layers.py）
import json
import math
import os
import random

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "Crops")
DEST = "/Game/ShardsOfTime/Meshes/Crops"
MAT_PATH = "/Game/ShardsOfTime/Materials/World/M_CropVC"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []

# ------------------------------------------------------------ 1. 頂点の色の両面マテリアル
# r22: 色は頂点の色ではなく、マテリアルの高さのグラデーション（根もと → 先）と、株ごとの明るさの違い（PerInstanceRandom）で付ける
#   （FBX の頂点の色が UE に入らなかったため）。M_CropGrad（両面）から、作物の種類ごとに MI_Crop_<種類>
GRAD = "/Game/ShardsOfTime/Materials/World/M_CropGrad"
mat = unreal.load_asset(GRAD) if eal.does_asset_exist(GRAD) else     at.create_asset("M_CropGrad", os.path.dirname(GRAD), unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(mat)
mat.set_editor_property("two_sided", True)
mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
E = lambda cls, x, y: mel.create_material_expression(mat, cls, x, y)
lp = E(unreal.MaterialExpressionLocalPosition, -1200, 0)
mask = E(unreal.MaterialExpressionComponentMask, -1000, 0)
mask.set_editor_property("r", False); mask.set_editor_property("g", False); mask.set_editor_property("b", True); mask.set_editor_property("a", False)
mel.connect_material_expressions(lp, "", mask, "")
hp = E(unreal.MaterialExpressionScalarParameter, -1000, 150)
hp.set_editor_property("parameter_name", "Height"); hp.set_editor_property("default_value", 60.0)
dv = E(unreal.MaterialExpressionDivide, -850, 0)
mel.connect_material_expressions(mask, "", dv, "A"); mel.connect_material_expressions(hp, "", dv, "B")
sat = E(unreal.MaterialExpressionSaturate, -700, 0)
mel.connect_material_expressions(dv, "", sat, "")
c0 = E(unreal.MaterialExpressionVectorParameter, -850, 250)
c0.set_editor_property("parameter_name", "BaseColor"); c0.set_editor_property("default_value", unreal.LinearColor(0.05, 0.15, 0.03, 1))
c1 = E(unreal.MaterialExpressionVectorParameter, -850, 450)
c1.set_editor_property("parameter_name", "TipColor"); c1.set_editor_property("default_value", unreal.LinearColor(0.3, 0.5, 0.12, 1))
lr = E(unreal.MaterialExpressionLinearInterpolate, -550, 200)
mel.connect_material_expressions(c0, "", lr, "A"); mel.connect_material_expressions(c1, "", lr, "B"); mel.connect_material_expressions(sat, "", lr, "Alpha")
pr = E(unreal.MaterialExpressionPerInstanceRandom, -850, 650)
v0 = E(unreal.MaterialExpressionConstant, -700, 600); v0.set_editor_property("r", 0.78)
v1 = E(unreal.MaterialExpressionConstant, -700, 700); v1.set_editor_property("r", 1.18)
lv = E(unreal.MaterialExpressionLinearInterpolate, -550, 600)
mel.connect_material_expressions(v0, "", lv, "A"); mel.connect_material_expressions(v1, "", lv, "B"); mel.connect_material_expressions(pr, "", lv, "Alpha")
mul = E(unreal.MaterialExpressionMultiply, -350, 300)
mel.connect_material_expressions(lr, "", mul, "A"); mel.connect_material_expressions(lv, "", mul, "B")
mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
rough = E(unreal.MaterialExpressionConstant, -350, 500); rough.set_editor_property("r", 0.8)
mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
spec = E(unreal.MaterialExpressionConstant, -350, 600); spec.set_editor_property("r", 0.3)
mel.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
mel.recompile_material(mat)
eal.save_loaded_asset(mat)
# 種類ごとの色（反射率、線形）と高さ（cm）
CROPCOL = {"Rice": ((0.035, 0.11, 0.02), (0.22, 0.42, 0.08), 70), "Wheat": ((0.30, 0.22, 0.07), (0.78, 0.60, 0.24), 100),
           "Veg": ((0.05, 0.16, 0.04), (0.28, 0.48, 0.20), 35), "Hydro": ((0.08, 0.24, 0.05), (0.40, 0.64, 0.20), 22),
           "Dry": ((0.18, 0.13, 0.08), (0.48, 0.42, 0.32), 60), "Grass": ((0.05, 0.14, 0.03), (0.30, 0.46, 0.12), 50),
           "Flower": ((0.06, 0.16, 0.04), (0.85, 0.80, 0.62), 55), "TDry": ((0.22, 0.17, 0.10), (0.58, 0.50, 0.34), 50)}
MIS = {}
for kind, (b0, b1, hh) in CROPCOL.items():
    pth = "/Game/ShardsOfTime/Materials/World/MI_Crop_%s" % kind
    mi = unreal.load_asset(pth) if eal.does_asset_exist(pth) else at.create_asset(
        "MI_Crop_%s" % kind, "/Game/ShardsOfTime/Materials/World", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, mat)
    mel.set_material_instance_vector_parameter_value(mi, "BaseColor", unreal.LinearColor(b0[0], b0[1], b0[2], 1))
    mel.set_material_instance_vector_parameter_value(mi, "TipColor", unreal.LinearColor(b1[0], b1[1], b1[2], 1))
    mel.set_material_instance_scalar_parameter_value(mi, "Height", float(hh))
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi)
    MIS[kind] = mi


def mi_for(name):
    k = name.replace("SM_Crop_", "").replace("SM_Tuft_", "")[:-1]
    if name.startswith("SM_Tuft_"):
        k = {"Grass": "Grass", "Flower": "Flower", "Dry": "TDry"}[k]
    return MIS[k]


# ------------------------------------------------------------ 2. 作物の列のメッシュ
NAMES = ["SM_Crop_%s%s" % (k, v) for k in ("Rice", "Wheat", "Veg", "Dry", "Hydro") for v in ("A", "B")]
NAMES += ["SM_Tuft_%s%s" % (k, v) for k in ("Grass", "Flower", "Dry") for v in ("A", "B")]   # r22: 草地の株（ground_cover.py が並べる）
for name in NAMES:
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".fbx")
    t.destination_path = DEST
    t.automated = True
    t.replace_existing = True
    t.save = True
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.combine_meshes = True
    ui.static_mesh_import_data.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.REPLACE)
    t.options = ui
    at.import_asset_tasks([t])
    m = unreal.load_asset("%s/%s" % (DEST, name))
    m.set_material(0, mi_for(name))
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=True))
    eal.save_loaded_asset(m)
meshes = {n: unreal.load_asset("%s/%s" % (DEST, n)) for n in NAMES}
NAMES = [n for n in NAMES if n.startswith("SM_Crop_")]

# ------------------------------------------------------------ 3. 畑ごとの並べ方
#   種類: (メッシュの頭, 列の間隔 m, ます目の縁から空ける m, 高さの足し m（うね・槽の上）, 抜ける割合)
RULE = {"FieldPaddy": ("Rice", 0.30, 0.35, 0.0, 0.0),
        "FieldWheat": ("Wheat", 0.25, 0.25, 0.0, 0.0),
        "FieldVeg": ("Veg", None, 0.3, 0.22, 0.0),      # うねの上（0.9m ごと）
        "FieldHydro": ("Hydro", None, 0.3, 0.5, 0.0),   # 槽の上（1.6m ごと）
        "FieldDead": ("Dry", 0.5, 0.3, 0.0, 0.25)}
spec = json.load(open(os.path.join(REPO, "Art", "Export", "World", "placements.json"), encoding="utf-8"))
fields = spec.get("fields", [])


def L(x, y, yaw, lx, ly):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x + lx * c - ly * s, y + lx * s + ly * c


# 前の作物のアクタを消す
for a in sub.get_all_level_actors():
    if a.get_actor_label().startswith("Crops_"):
        sub.destroy_actor(a)

so = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def add_hism(actor, mesh):
    root = so.k2_gather_subobject_data_for_instance(actor)[0]
    h, fail = so.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    d = lib.get_data(h)
    c = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
    c.set_static_mesh(mesh)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("cast_shadow", True)
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    return c


for era in ("Past", "Present", "Future", "Ruins"):
    r = random.Random(sum(map(ord, era)) * 13)
    xf = {n: [] for n in NAMES}
    nf = 0
    for f in fields:
        if f["era"] != era or f["slot"] not in RULE:
            continue
        stem, gap, edge, dz, miss = RULE[f["slot"]]
        cx, cy = f["c"][0] / 100.0, f["c"][1] / 100.0
        sx, sy = f["s"][0] / 100.0, f["s"][1] / 100.0
        ang, n, m = f["ang"], f["n"], f["m"]
        cw, ch = sx / n, sy / m
        if gap is None:   # うね・槽の上の列（world_outskirts の row_boxes と同じ並び）
            step = 0.9 if stem == "Veg" else 1.6
            lys = [-sy / 2 + 0.6 + (i + 0.5) * step for i in range(int((sy - 1.2) / step))]
        else:
            lys = []
            y = -sy / 2 + edge
            while y < sy / 2 - edge:
                lys.append(y)
                y += gap
        nf += 1
        for ly in lys:
            jj = min(m - 1, max(0, int((ly + sy / 2) / ch)))
            # 列のます目の端に近い（畑岸の斜面の上）列は外す
            yin = (ly + sy / 2) - jj * ch
            if gap is not None and (yin < edge or yin > ch - edge):
                continue
            for ii in range(n):
                if miss and r.random() < miss:
                    continue
                lx = -sx / 2 + (ii + 0.5) * cw
                x, y = L(cx, cy, ang, lx, ly)
                z = f["z"][ii][jj] / 100.0 + dz
                length = (cw - 2 * edge) / 5.0
                yaw = ang + (180.0 if r.random() < 0.5 else 0.0)
                sc = r.uniform(0.85, 1.15)
                name = "SM_Crop_%s%s" % (stem, r.choice("AB"))
                # UE は cm。Blender の設計座標の y は UE の y と同じ（地形・建物と同じ扱い）
                xf[name].append(unreal.Transform(unreal.Vector(x * 100 + r.uniform(-4, 4), y * 100 + r.uniform(-4, 4), z * 100 - 2),
                                                 unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), unreal.Vector(length, r.uniform(0.9, 1.1), sc)))
    total = sum(len(v) for v in xf.values())
    if not total:
        out.append("%s: no crop fields" % era)
        continue
    a = sub.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    a.set_actor_label("Crops_%s" % era)
    a.set_folder_path("WorldDetail/Crops")
    a.tags = [unreal.Name("Era_%s" % era), unreal.Name("NoCollision")]
    for name, lst in xf.items():
        if lst:
            c = add_hism(a, meshes[name])
            c.add_instances(lst, False, True)
    out.append("%s: %d fields, %d crop rows" % (era, nf, total))

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("\n".join(out))
