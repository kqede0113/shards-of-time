# E02「リンが消える」（docs/イベントムービー.md の絵コンテ）の素材（2026-12-03）
#   1. M_CharVanish: 人物の「透けていく」マテリアル（M_TripoMaster を写して、マスク＋発光を足す）
#      - 透ける場所は、手（バインドポーズでの hand_r の位置 VanishOrigin）からの距離で決める（PreSkinnedLocalPosition。歩いても模様が体に付いたまま）
#      - Spread（cm）より内側が透ける。ディザで半透明に見せる（TSR で混ざる）。境目と透けた所が、カケラの色で光る
#      - MI_SK_Suzune_Vanish（鈴音のテクスチャ）
#   2. カエデの転ぶ動き: マネキンの MM_Death_Front_01 をカエデへリターゲット（RTG_MM_Death_Front_01）。起き上がりは、これを逆に流す（仮）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_e02_assets.py
import unreal

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
CIN = "/Game/ShardsOfTime/Materials/Cinematic"
out = []

# ---------------------------------------------------------------- 1. 透けるマテリアル
MP = CIN + "/M_CharVanish"
if eal.does_asset_exist(MP):
    eal.delete_asset(MP)
eal.duplicate_asset("/Game/ShardsOfTime/Materials/M_TripoMaster", MP)
m = unreal.load_asset(MP)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
m.set_editor_property("opacity_mask_clip_value", 0.5)
m.set_editor_property("used_with_skeletal_mesh", True)


def E(cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def sp(name, x, y, v):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def vp(name, x, y, v):
    e = E(unreal.MaterialExpressionVectorParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def sc(x, y, v):
    e = E(unreal.MaterialExpressionConstant, x, y)
    e.set_editor_property("r", v)
    return e


def op(cls, x, y, a, b, ao="", bo=""):
    e = E(cls, x, y)
    mel.connect_material_expressions(a, ao, e, "A")
    mel.connect_material_expressions(b, bo, e, "B")
    return e


def one(cls, x, y, a, ao=""):
    e = E(cls, x, y)
    mel.connect_material_expressions(a, ao, e, "")
    return e


# シーケンスから動かす値は、マテリアルパラメータコレクション MPC_Cinematic（VanishSpread / VanishGlow）で渡す（インスタンスの値に足す）
MPCP = "/Game/ShardsOfTime/Materials/Cinematic/MPC_Cinematic"
if not eal.does_asset_exist(MPCP):
    at.create_asset("MPC_Cinematic", CIN, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
mpc = unreal.load_asset(MPCP)
params = list(mpc.get_editor_property("scalar_parameters"))
have = [str(x.get_editor_property("parameter_name")) for x in params]
for nm in ("VanishSpread", "VanishGlow"):
    if nm not in have:
        sp_ = unreal.CollectionScalarParameter()
        sp_.set_editor_property("parameter_name", nm)
        sp_.set_editor_property("default_value", 0.0)
        params.append(sp_)
mpc.set_editor_property("scalar_parameters", params)
eal.save_loaded_asset(mpc)


def mpcp(name, x, y):
    e = E(unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property("collection", mpc)
    e.set_editor_property("parameter_name", name)
    return e


X, Y = -1600, 1400
pos0 = E(unreal.MaterialExpressionPreSkinnedPosition, X - 250, Y)
# 頂点シェーダーでしか読めないので、補間して画素へ渡す（UE 5.8）
pos = E(unreal.MaterialExpressionVertexInterpolator, X, Y)
mel.connect_material_expressions(pos0, "", pos, "")
origin = vp("VanishOrigin", X, Y + 120, unreal.LinearColor(0, 0, 100, 0))
d = E(unreal.MaterialExpressionDistance, X + 250, Y + 60)
mel.connect_material_expressions(pos, "", d, "A")
mel.connect_material_expressions(origin, "", d, "B")
nz = E(unreal.MaterialExpressionNoise, X + 250, Y + 220)
nz.set_editor_property("scale", 0.08)
nz.set_editor_property("levels", 3)
nz.set_editor_property("output_min", -1.0)
nz.set_editor_property("output_max", 1.0)
mel.connect_material_expressions(pos, "", nz, "Position")
dn = op(unreal.MaterialExpressionAdd, X + 500, Y + 120, d, op(unreal.MaterialExpressionMultiply, X + 400, Y + 220, nz, sp("NoiseAmp", X + 250, Y + 360, 12.0)))
# trans: 0 = そのまま、1 = いちばん透けた（Spread の内側へ Soft cm で上がる）
front = op(unreal.MaterialExpressionSubtract, X + 700, Y + 120, op(unreal.MaterialExpressionAdd, X + 600, Y + 20, sp("Spread", X + 450, Y - 40, 0.0), mpcp("VanishSpread", X + 450, Y + 40)), dn)
trans = one(unreal.MaterialExpressionSaturate, X + 1000, Y + 120, op(unreal.MaterialExpressionDivide, X + 850, Y + 120, front, sp("Soft", X + 700, Y + 260, 18.0)))
# 境目の光: front が 0〜EdgeWidth のあいだ
edge0 = one(unreal.MaterialExpressionSaturate, X + 1000, Y + 300, op(unreal.MaterialExpressionDivide, X + 850, Y + 300, front, sp("EdgeWidth", X + 700, Y + 380, 6.0)))
edge = op(unreal.MaterialExpressionMultiply, X + 1150, Y + 300, edge0, one(unreal.MaterialExpressionOneMinus, X + 1000, Y + 420, trans))
# 見えている割合 = 1 - trans × MaxTrans を、ディザで混ぜてクリップ
cover = op(unreal.MaterialExpressionSubtract, X + 1300, Y + 120, sc(X + 1150, Y + 60, 1.0), op(unreal.MaterialExpressionMultiply, X + 1150, Y + 140, trans, sp("MaxTrans", X + 1000, Y + 220, 0.92)))
# エンジンの関数 DitherTemporalAA（見えている割合 → 0/1 のディザ。TSR でなめらかに混ざる）
dither = E(unreal.MaterialExpressionMaterialFunctionCall, X + 1500, Y + 180)
dither.set_editor_property("material_function", unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions02/Utility/DitherTemporalAA"))
ok = False
for pin in ("Alpha Threshold", "AlphaThreshold", "Alpha"):
    if mel.connect_material_expressions(cover, "", dither, pin):
        ok = True
        out.append("dither input: %s" % pin)
        break
if not ok:
    out.append("dither input NOT connected")
mel.connect_material_property(dither, "", unreal.MaterialProperty.MP_OPACITY_MASK)
# 発光: 透けた所と境目が、カケラの光の色で。Glow で体全体もうっすら
gc = vp("GlowColor", X + 1300, Y + 500, unreal.LinearColor(1.0, 0.78, 0.45, 1))
g = op(unreal.MaterialExpressionAdd, X + 1500, Y + 420, op(unreal.MaterialExpressionMultiply, X + 1400, Y + 380, trans, sc(X + 1300, Y + 440, 2.0)),
       op(unreal.MaterialExpressionMultiply, X + 1400, Y + 460, edge, sc(X + 1300, Y + 560, 9.0)))
g2 = op(unreal.MaterialExpressionAdd, X + 1650, Y + 460, g, op(unreal.MaterialExpressionAdd, X + 1550, Y + 600, sp("Glow", X + 1400, Y + 560, 0.0), mpcp("VanishGlow", X + 1400, Y + 640)))
emis = op(unreal.MaterialExpressionMultiply, X + 1800, Y + 480, gc, g2)
prev = mel.get_material_property_input_node(m, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
if prev:
    emis = op(unreal.MaterialExpressionAdd, X + 1950, Y + 480, emis, prev)
mel.connect_material_property(emis, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m)
eal.save_loaded_asset(m)

# 鈴音の手の、バインドポーズでの位置
sk = unreal.load_asset("/Game/ShardsOfTime/Characters/NPC/SK_Suzune")
tmp = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -60000))
c = tmp.skeletal_mesh_component
c.set_skeletal_mesh_asset(sk)
hand = c.get_socket_transform("hand_r", unreal.RelativeTransformSpace.RTS_COMPONENT).translation
mid = c.get_socket_transform("middle_02_r", unreal.RelativeTransformSpace.RTS_COMPONENT).translation
tmp.destroy_actor()
palm = (hand + mid) * 0.5
out.append("suzune hand_r bind %s palm %s" % (hand, palm))
MIP = CIN + "/MI_SK_Suzune_Vanish"
mi = unreal.load_asset(MIP) if eal.does_asset_exist(MIP) else at.create_asset("MI_SK_Suzune_Vanish", CIN, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
mel.set_material_instance_parent(mi, m)
src = unreal.load_asset("/Game/ShardsOfTime/Materials/TripoPro/MI_SK_Suzune")
for tp in src.get_editor_property("texture_parameter_values"):
    mel.set_material_instance_texture_parameter_value(mi, tp.parameter_info.name, tp.parameter_value)
mel.set_material_instance_vector_parameter_value(mi, "VanishOrigin", unreal.LinearColor(palm.x, palm.y, palm.z, 0))
mel.update_material_instance(mi)
eal.save_loaded_asset(mi)
out.append("vanish material ok")

# ---------------------------------------------------------------- 2. カエデの転ぶ動き
DIR = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims"
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
kaede = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede")
rtg = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/Retarget/RTG_Manny_to_Kaede")
src = "/Game/Characters/Mannequins/Anims/Death/MM_Death_Front_01"
unreal.IKRetargetBatchOperation.duplicate_and_retarget(
    [eal.find_asset_data(src)], manny, kaede, rtg, search="", replace="", prefix="RTG_", suffix="",
    target_path=DIR, use_source_path=False, include_referenced_assets=False, overwrite_existing_files=True)
seq = unreal.load_asset(DIR + "/RTG_MM_Death_Front_01")
eal.save_loaded_asset(seq)
out.append("RTG_MM_Death_Front_01 len %.2f" % seq.get_play_length())
open(unreal.Paths.project_saved_dir() + "setup_e02_assets.txt", "w", encoding="utf-8").write("\n".join(str(x) for x in out))


# ---------------------------------------------------------------- 3. 音（E02 の声と、環境音・効果音。tools/audio/make_ambience.py）
import os  # noqa: E402
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sounds = [(os.path.join(REPO, "Art", "Audio", "Voice", "VO_suzune_05.wav"), "/Game/ShardsOfTime/Audio/Voice", "VO_suzune_05", False)]
for nm, loop in (("AMB_Dawn", True), ("AMB_RainLight", True), ("AMB_HallHum", True), ("SFX_KakeraChime", False), ("SFX_LightScatter", False)):
    sounds.append((os.path.join(REPO, "Art", "Audio", "Ambience", nm + ".wav"), "/Game/ShardsOfTime/Audio/Ambience", nm, loop))
for path, dest, nm, loop in sounds:
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.destination_name = nm
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    sw = unreal.load_asset(dest + "/" + nm)
    sw.set_editor_property("looping", loop)
    eal.save_loaded_asset(sw)
    out.append("sound %s %.1fs loop=%s" % (nm, sw.get_editor_property("duration"), loop))
open(unreal.Paths.project_saved_dir() + "setup_e02_assets.txt", "w", encoding="utf-8").write("\n".join(str(x) for x in out))
