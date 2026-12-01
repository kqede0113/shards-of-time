# 番人「歯車の執行者」の剣を、Tripo の画像から3Dで作った二本（長針・短針）に替える
#   参照画像: Art/Reference/guardian_swords/long_hand.png, short_hand.png
#   Tripo → Art/Tripo/guardian_sword_long.glb / guardian_sword_short.glb
#   → tools/blender/convert_tripo_blade.py → Art/Export/Guardian/SM_Guardian_SwordMinute.fbx / SM_Guardian_SwordHour.fbx（+ _tex）
#
#   1. メッシュとテクスチャを取り込む
#   2. マテリアル M_GuardianSword（Tripo のテクスチャそのまま ＋ 時の光の発光ライン）。
#      発光は、色のテクスチャの「青緑が強いところ」（刃の中の光の筋と結晶）だけを光らせる: GlowMask = saturate((B - R - Threshold) * 6)
#   3. BP_Boss_Guardian の BladeR / BladeL のメッシュを替え、握りを手の骨から計算し直す（setup_guardian_blades.py と同じ決まり）
#      刃先が床にめり込まないかは、このあと tools/unreal/blade_floor_check.py で確かめて直す
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_guardian_swords.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Export", "Guardian")
DEST = "/Game/ShardsOfTime/Meshes/Guardian"
TEX = "/Game/ShardsOfTime/Textures/Guardian"
MAT = "/Game/ShardsOfTime/Materials/Guardian"
MASTER = MAT + "/M_GuardianSword"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
SWORDS = (("BladeR", "SM_Guardian_SwordMinute", "r"), ("BladeL", "SM_Guardian_SwordHour", "l"))
out = []


def task(path, dest, opts=None, save=True):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.automated = True
    t.replace_existing = True
    t.save = save
    if opts:
        t.options = opts
    return t


# ---------------------------------------------------------------- 1. メッシュとテクスチャ
fbx = []
for _, name, _ in SWORDS:
    ui = unreal.FbxImportUI()
    ui.import_mesh = True
    ui.import_as_skeletal = False
    ui.import_materials = False
    ui.import_textures = False
    ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    ui.static_mesh_import_data.combine_meshes = True
    fbx.append(task(os.path.join(SRC, name + ".fbx"), DEST, ui))
at.import_asset_tasks(fbx)


def tex(name, key):
    d = os.path.join(SRC, name + "_tex")
    f = [x for x in os.listdir(d) if x.split(".")[0].endswith("_" + key)][0]
    t = task(os.path.join(d, f), TEX, save=False)
    at.import_asset_tasks([t])
    tx = unreal.load_asset(list(t.imported_object_paths)[0])
    if key == "NormalGL":
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tx.set_editor_property("flip_green_channel", True)
        tx.set_editor_property("srgb", False)
    elif key == "ORM":
        tx.set_editor_property("srgb", False)
        tx.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    eal.save_loaded_asset(tx)
    return tx


# ---------------------------------------------------------------- 2. マテリアル
def build_master():
    if eal.does_asset_exist(MASTER):
        eal.delete_asset(MASTER)
    m = at.create_asset("M_GuardianSword", MAT, unreal.Material, unreal.MaterialFactoryNew())
    E = lambda cls, x, y: mel.create_material_expression(m, cls, x, y)
    sample_defaults = {"ColorTex": ("/Engine/EngineMaterials/DefaultDiffuse", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR),
                       "NormalTex": ("/Engine/EngineMaterials/DefaultNormal", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL),
                       # ORM は「マスク」の読み方で、初期値も同じ種類のテクスチャにする（ちがうとコンパイルできず、灰色の既定マテリアルになる）
                       "ORMTex": (TEX + "/SM_Guardian_SwordMinute_ORM", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)}
    s = {}
    for i, (pn, (dflt, st)) in enumerate(sample_defaults.items()):
        n = E(unreal.MaterialExpressionTextureSampleParameter2D, -900, -300 + i * 300)
        n.set_editor_property("parameter_name", pn)
        n.set_editor_property("texture", unreal.load_asset(dflt))
        n.set_editor_property("sampler_type", st)
        s[pn] = n

    def scalar(name, v, x, y):
        n = E(unreal.MaterialExpressionScalarParameter, x, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", v)
        return n

    def vec(name, v, x, y):
        n = E(unreal.MaterialExpressionVectorParameter, x, y)
        n.set_editor_property("parameter_name", name)
        n.set_editor_property("default_value", v)
        return n

    col = s["ColorTex"]
    mel.connect_material_property(col, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(s["NormalTex"], "RGB", unreal.MaterialProperty.MP_NORMAL)
    # ORM: R=AO, G=ラフネス, B=メタリック。ラフネスは少し締めて、金属の照り返しを出す
    rough = E(unreal.MaterialExpressionMultiply, -300, 150)
    mel.connect_material_expressions(s["ORMTex"], "G", rough, "A")
    mel.connect_material_expressions(scalar("RoughnessScale", 0.85, -500, 200), "", rough, "B")
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.connect_material_property(s["ORMTex"], "B", unreal.MaterialProperty.MP_METALLIC)
    mel.connect_material_property(s["ORMTex"], "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    # 発光: (B - R - Threshold) * 6 を 0〜1 に。光の筋の色 × 強さ × ゆっくり脈打つ
    sub1 = E(unreal.MaterialExpressionSubtract, -500, 450)
    mel.connect_material_expressions(col, "B", sub1, "A")
    mel.connect_material_expressions(col, "R", sub1, "B")
    sub2 = E(unreal.MaterialExpressionSubtract, -350, 450)
    mel.connect_material_expressions(sub1, "", sub2, "A")
    mel.connect_material_expressions(scalar("GlowThreshold", 0.18, -500, 550), "", sub2, "B")
    mul6 = E(unreal.MaterialExpressionMultiply, -200, 450)
    mel.connect_material_expressions(sub2, "", mul6, "A")
    mel.connect_material_expressions(scalar("GlowSharpness", 6.0, -350, 560), "", mul6, "B")
    sat = E(unreal.MaterialExpressionSaturate, -60, 450)
    mel.connect_material_expressions(mul6, "", sat, "")
    t = E(unreal.MaterialExpressionTime, -500, 700)
    sp = E(unreal.MaterialExpressionMultiply, -350, 700)
    mel.connect_material_expressions(t, "", sp, "A")
    mel.connect_material_expressions(scalar("PulseSpeed", 2.2, -500, 780), "", sp, "B")
    sn = E(unreal.MaterialExpressionSine, -200, 700)
    mel.connect_material_expressions(sp, "", sn, "")
    pulse = E(unreal.MaterialExpressionLinearInterpolate, -60, 700)
    mel.connect_material_expressions(scalar("PulseMin", 0.7, -200, 780), "", pulse, "A")
    one = E(unreal.MaterialExpressionConstant, -200, 840)
    one.set_editor_property("r", 1.0)
    mel.connect_material_expressions(one, "", pulse, "B")
    half = E(unreal.MaterialExpressionMultiply, -120, 900)
    mel.connect_material_expressions(sn, "", half, "A")
    hc = E(unreal.MaterialExpressionConstant, -260, 920)
    hc.set_editor_property("r", 0.5)
    mel.connect_material_expressions(hc, "", half, "B")
    add = E(unreal.MaterialExpressionAdd, -40, 900)
    mel.connect_material_expressions(half, "", add, "A")
    mel.connect_material_expressions(hc, "", add, "B")
    mel.connect_material_expressions(add, "", pulse, "Alpha")
    g1 = E(unreal.MaterialExpressionMultiply, 100, 450)
    mel.connect_material_expressions(sat, "", g1, "A")
    mel.connect_material_expressions(vec("GlowColor", unreal.LinearColor(0.25, 0.85, 1.0, 1.0), -60, 560), "", g1, "B")
    g2 = E(unreal.MaterialExpressionMultiply, 250, 500)
    mel.connect_material_expressions(g1, "", g2, "A")
    mel.connect_material_expressions(scalar("GlowStrength", 8.0, 100, 600), "", g2, "B")
    g3 = E(unreal.MaterialExpressionMultiply, 400, 550)
    mel.connect_material_expressions(g2, "", g3, "A")
    mel.connect_material_expressions(pulse, "", g3, "B")
    mel.connect_material_property(g3, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


texs = {name: {key: tex(name, key) for key in ("Color", "NormalGL", "ORM")} for _, name, _ in SWORDS}
master = build_master()
meshes = {}
for comp, name, _ in SWORDS:
    mi_path = "%s/MI_%s" % (MAT, name)
    mi = unreal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else at.create_asset(
        "MI_" + name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, master)
    for key, param in (("Color", "ColorTex"), ("NormalGL", "NormalTex"), ("ORM", "ORMTex")):
        mel.set_material_instance_texture_parameter_value(mi, param, texs[name][key])
    eal.save_loaded_asset(mi)
    m = unreal.load_asset("%s/%s" % (DEST, name))
    for i in range(len(m.get_editor_property("static_materials"))):
        m.set_material(i, mi)
    eal.save_loaded_asset(m)
    meshes[comp] = m
    b = m.get_bounding_box()
    out.append("%s bounds z %.1f..%.1f" % (name, b.min.z, b.max.z))

# ---------------------------------------------------------------- 3. 番人の手に付ける
seq = unreal.load_asset("/Game/ShardsOfTime/Characters/Boss/Anims/A_Guardian_Slash")
APE = unreal.AnimPoseExtensions
pose = APE.get_anim_pose_at_time(seq, 0.0, unreal.AnimPoseEvaluationOptions())
W = unreal.AnimPoseSpaces.WORLD


def grip(side):
    H = APE.get_bone_pose(pose, "hand_" + side, W)
    p = lambda b: APE.get_bone_pose(pose, "%s_%s" % (b, side), W).translation
    hand = H.translation
    blade = (p("pinky_01") - p("index_01")).normal()
    fingers = (p("middle_01") - hand).normal()
    palm = hand + (p("middle_01") - hand) * 0.5
    want = unreal.Transform(palm, unreal.MathLibrary.make_rot_from_zy(blade, fingers), unreal.Vector(1, 1, 1))
    return want.multiply(H.inverse())


bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    d = lib.get_data(h)
    o = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
    if not o:
        continue
    nm = o.get_name().replace("_GEN_VARIABLE", "")
    for comp, name, side in SWORDS:
        if nm == comp:
            o.set_editor_property("static_mesh", meshes[comp])
            o.set_collision_profile_name("NoCollision")
            rel = grip(side)
            o.set_editor_property("relative_location", rel.translation)
            o.set_editor_property("relative_rotation", rel.rotation.rotator())
            out.append("%s -> %s" % (comp, name))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp)
print("\n".join(out))
