# カエデの見た目（2026-12-05）: トゥーン陰影と輪郭線
#   - M_KaedeToon（体。ライトあり）: Tripo の色をそのまま、法線マップを弱め（陰の境目のざらつきを減らす）、つやを抑える
#   - PP_KaedeToon（ポストプロセス、トーンマップの前）: カエデの画素だけ（カスタムステンシル 9 で見分ける）、
#       ライトの当たり方（画面の色 ÷ 素の色）の明るさを 1 段（2 倍）刻みの帯にそろえる。光の色・影・屋内の暗さはそのまま残るので、
#       時代や心情の光（BP_EraManager.ApplyEra / BP_MoodWeather）とずれない。帯の境目は少しだけぼかす
#   - M_KaedeOutline（重ね描きのマテリアル）: 体を法線の向きへ少しふくらませ、裏側だけを暗い色で描く（裏返しの殻）。
#       太さはカメラからの距離で変え、画面の上でほぼ同じ太さに見せる。色は素の色を暗くしたもの（真っ黒にしない）
#   どこかの作品の陰影の作りを写したものではない。帯の数と境目のぼかしは、ここの値で決めた
#   BP_Kaede の KaedeMesh に、体のマテリアルの差し替え・重ね描き・カスタムデプス（ステンシル 9）を設定し、
#   ポストプロセス PPToon（範囲なし）を足す。カメラがムービーのものに替わっても、カエデのいる所では効く
#   プロジェクトの設定: r.CustomDepth=3（ステンシルあり）を Config/DefaultEngine.ini に書く
# 何度流しても同じ結果（マテリアルは作り直す）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_kaede_toon.py
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sot_save  # noqa: E402

mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
DIR = "/Game/ShardsOfTime/Characters/Kaede2/Toon"
TEX_C = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede_Color")
TEX_N = unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede_NormalGL")
STENCIL = 9
MP = unreal.MaterialProperty
out = []


def new_material(name):
    path = DIR + "/" + name
    if eal.does_asset_exist(path):
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
        return m
    return at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())


def ex(m, cls, x, y, **props):
    e = mel.create_material_expression(m, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e


def scalar(m, name, val, x, y, group="Toon"):
    return ex(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=val, group=group)


def custom(m, code, inputs, x, y, out_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3, desc="Toon"):
    e = ex(m, unreal.MaterialExpressionCustom, x, y, code=code, output_type=out_type, description=desc)
    ins = []
    for n, _ in inputs:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    e.set_editor_property("inputs", ins)
    for n, (src, pin) in inputs:
        assert mel.connect_material_expressions(src, pin, e, n), "connect %s" % n
    return e


def tex(m, t, x, y, st=None):
    e = ex(m, unreal.MaterialExpressionTextureSample, x, y, texture=t)
    if st is not None:
        e.set_editor_property("sampler_type", st)
    return e


def finish(m):
    mel.layout_material_expressions(m)
    mel.recompile_material(m)
    out.append("%s saved %s" % (m.get_name(), sot_save.save_asset(m)))


# ------------------------------------------------------------------ 体: M_KaedeToon
m = new_material("M_KaedeToon")
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
tc = tex(m, TEX_C, -900, -200)
tn = tex(m, TEX_N, -900, 150, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
ns = scalar(m, "NormalStrength", 0.3, -900, 450)
# 法線マップを弱める: xy だけ縮めて、z はそのまま（normalize はエンジンがする）
nf = custom(m, "return float3(N.xy * K, N.z);", [("N", (tn, "")), ("K", (ns, ""))], -500, 150)
rough = scalar(m, "Roughness", 0.78, -500, 350)
spec = scalar(m, "Specular", 0.25, -500, 450)
# まばたき: テクスチャの目は動かせない（骨もモーフもない）ので、目の形の楕円の中を、上から肌の色のまぶたで覆い、縁にまつ毛の線を描く
#   目の位置は、メッシュの元の形（スキン前の位置。Art/Export/TripoRigged/SK_Kaede.fbx の目の UV に当たる頂点から読んだ）で決める。
#   体が動いても目についてくる。閉じ具合は KaedeMesh の Custom Primitive Data 0（BP_Kaede.UpdateFace が毎コマ書く）
psp = ex(m, unreal.MaterialExpressionPreSkinnedPosition, -1300, -500)
vi = ex(m, unreal.MaterialExpressionVertexInterpolator, -1100, -500)
mel.connect_material_expressions(psp, "", vi, "")
blink = scalar(m, "Blink", 0.0, -1100, -400, "Face")
blink.set_editor_property("use_custom_primitive_data", True)
blink.set_editor_property("primitive_data_index", 0)
skin = ex(m, unreal.MaterialExpressionVectorParameter, -1100, -300, parameter_name="LidColor", group="Face",
          default_value=unreal.LinearColor(0.22, 0.175, 0.155, 1.0))
dbg = scalar(m, "EyeDebug", 0.0, -1100, -200, "Face")
EYE = """
float3 col = T;
const float2 E[2] = { float2(EX0, EZ0), float2(EX1, EZ1) };
for (int i = 0; i < 2; i++) {
    if (P.y < 7.5 || P.y > 11.0) continue;            // 目の面の深さだけ（前髪は y 11.7 より前にあるので塗らない）
    float dx = P.x - E[i].x, dz = P.z - E[i].y;
    float s = sqrt(saturate(1.0 - (dx / EA) * (dx / EA)));
    if (s <= 0.0) continue;
    float top = EB * s, bottom = -0.5 * EB * s;
    float k = saturate(Blink);
    float edge = lerp(top, bottom, k);
    if (Dbg > 0.5 && dz < top && dz > bottom) col = float3(1, 0, 0);
    if (k > 0.04) {
        // まぶた: 縁から上を肌の色に。目の上の元のまつ毛も、閉じるほど薄くする（上へはぼかして元の肌へつなぐ）
        float lid = (dz > edge) ? (1.0 - smoothstep(top, top + 0.45, dz) * (1.0 - k)) : 0.0;
        float3 skin = Skin.rgb * lerp(0.92, 1.0, saturate((dz - edge) / 0.6));   // 縁の近くは少し暗く（まぶたの丸み）
        col = lerp(col, skin, lid * (dz < top + 0.45 ? 1.0 : 0.0) * smoothstep(0.0, 0.35, s));   // 目尻・目頭はぼかす
        float lw = 0.12 * (0.55 + 0.45 * s);
        col = lerp(col, float3(0.03, 0.022, 0.026), (1.0 - smoothstep(lw * 0.6, lw, abs(dz - edge))) * smoothstep(0.0, 0.25, s));   // まつ毛の線
    }
}
return col;
"""
EYE = EYE.replace("EX0", "3.2").replace("EZ0", "148.25").replace("EX1", "-3.1").replace("EZ1", "148.45").replace("EA", "1.85").replace("EB", "1.2")
eye = custom(m, EYE, [("P", (vi, "")), ("T", (tc, "RGB")), ("Blink", (blink, "")), ("Skin", (skin, "")), ("Dbg", (dbg, ""))], -500, -300)
mel.connect_material_property(eye, "", MP.MP_BASE_COLOR)
mel.connect_material_property(nf, "", MP.MP_NORMAL)
mel.connect_material_property(rough, "", MP.MP_ROUGHNESS)
mel.connect_material_property(spec, "", MP.MP_SPECULAR)
finish(m)
body = m

# ------------------------------------------------------------------ 輪郭線: M_KaedeOutline（重ね描き）
m = new_material("M_KaedeOutline")
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
m.set_editor_property("two_sided", True)
m.set_editor_property("opacity_mask_clip_value", 0.5)
nrm = ex(m, unreal.MaterialExpressionVertexNormalWS, -900, 300)
cam = ex(m, unreal.MaterialExpressionCameraPositionWS, -900, 400)
wpos = ex(m, unreal.MaterialExpressionWorldPosition, -900, 500)
width = scalar(m, "Width", 0.22, -900, 600, "Outline")
wpo = custom(m, "float d = length(Cam - P);\nreturn N * W * clamp(d / 250.0, 0.6, 4.0);",
             [("N", (nrm, "")), ("Cam", (cam, "")), ("P", (wpos, "")), ("W", (width, ""))], -500, 450)
mel.connect_material_property(wpo, "", MP.MP_WORLD_POSITION_OFFSET)
# 裏側だけ（TwoSidedSign が -1）を描く
tss = ex(m, unreal.MaterialExpressionTwoSidedSign, -900, 0)
mask = custom(m, "return saturate(-S);", [("S", (tss, ""))], -500, 0, unreal.CustomMaterialOutputType.CMOT_FLOAT1)
mel.connect_material_property(mask, "", MP.MP_OPACITY_MASK)
tc = tex(m, TEX_C, -900, -300)
dark = scalar(m, "Darken", 0.18, -900, -100, "Outline")
col = custom(m, "return C * K + float3(0.004, 0.003, 0.006);", [("C", (tc, "RGB")), ("K", (dark, ""))], -500, -250)
mel.connect_material_property(col, "", MP.MP_EMISSIVE_COLOR)
finish(m)
outline = m

# ------------------------------------------------------------------ 陰影の帯: PP_KaedeToon
m = new_material("PP_KaedeToon")
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_BEFORE_BLOOM)


def st(idx, x, y):
    return ex(m, unreal.MaterialExpressionSceneTexture, x, y, scene_texture_id=idx)


STI = unreal.SceneTextureId
c0 = st(STI.PPI_POST_PROCESS_INPUT0, -900, -300)
dif = st(STI.PPI_DIFFUSE_COLOR, -900, -150)
sten = st(STI.PPI_CUSTOM_STENCIL, -900, 0)
sd = st(STI.PPI_SCENE_DEPTH, -900, 150)
cd = st(STI.PPI_CUSTOM_DEPTH, -900, 300)
step = scalar(m, "BandStops", 1.15, -900, 450)
soft = scalar(m, "BandSoft", 0.08, -900, 550)
lift = scalar(m, "ShadowLift", 0.3, -900, 650)
pivot = scalar(m, "PivotStops", -1.5, -900, 850)
sid = scalar(m, "StencilId", float(STENCIL), -900, 750)
CODE = """
float3 c = C.rgb;
if (abs(S.r - Id) > 0.5 || CD.r > SD.r + 3.0) return c;   // カエデの画素だけ（前に何かあるときは触らない）
float3 d = max(D.rgb, 0.025);
float3 L = c / d;                                           // ライトの当たり方（素の色で割る）
float l = max(dot(L, float3(0.2126, 0.7152, 0.0722)), 1e-5);
float q = log2(l) / Step;
float f = floor(q);
float qq = f + smoothstep(0.5 - Soft, 0.5 + Soft, q - f);   // 1 段刻みの帯にそろえる（境目だけ少しぼかす）
float lg = qq * Step;
// 陰の側（Pivot より暗い帯）だけ、Pivot との差を (1 - Lift) に縮める（陰を真っ黒にしない。明るい側と暗い環境はそのまま）
lg = lg < Pivot ? Pivot + (lg - Pivot) * (1.0 - Lift) : lg;
// 素の色の縁（にじみ）で割り算が暴れるので、変える量は 0.6〜1.7 倍まで
return c * clamp(exp2(lg) / l, 0.6, 1.7);
"""
pp = custom(m, CODE, [("C", (c0, "Color")), ("D", (dif, "Color")), ("S", (sten, "Color")), ("SD", (sd, "Color")), ("CD", (cd, "Color")),
                      ("Step", (step, "")), ("Soft", (soft, "")), ("Lift", (lift, "")), ("Pivot", (pivot, "")), ("Id", (sid, ""))], -400, 0)
mel.connect_material_property(pp, "", MP.MP_EMISSIVE_COLOR)
finish(m)
ppm = m

# ------------------------------------------------------------------ BP_Kaede へ
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
so = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def comps():
    res = {}
    for h in so.k2_gather_subobject_data_for_blueprint(bp):
        o = lib.get_associated_object(lib.get_data(h))
        if o:
            res[o.get_name().replace("_GEN_VARIABLE", "")] = (h, o)
    return res


km = comps()["KaedeMesh"][1]
n_slots = len(km.get_editor_property("skeletal_mesh_asset").get_editor_property("materials"))
km.set_editor_property("override_materials", [body] * n_slots)
km.set_editor_property("overlay_material", outline)
km.set_editor_property("overlay_material_max_draw_distance", 4000.0)
km.set_editor_property("render_custom_depth", True)
km.set_editor_property("custom_depth_stencil_value", STENCIL)
if "PPToon" not in comps():
    root = so.k2_gather_subobject_data_for_blueprint(bp)[0]
    h, fail = so.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.PostProcessComponent, blueprint_context=bp))
    so.rename_subobject(h, "PPToon")
    out.append("+comp PPToon")
ppc = comps()["PPToon"][1]
ppc.set_editor_property("unbound", True)
ppc.set_editor_property("priority", 5.0)
s = ppc.get_editor_property("settings")
wb = unreal.WeightedBlendables()
wb.set_editor_property("array", [unreal.WeightedBlendable(weight=1.0, object=ppm)])
s.set_editor_property("weighted_blendables", wb)
ppc.set_editor_property("settings", s)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
out.append("BP_Kaede saved %s" % sot_save.save_asset(bp))

# ------------------------------------------------------------------ r.CustomDepth=3
ini = os.path.join(unreal.Paths.project_config_dir(), "DefaultEngine.ini")
txt = open(ini, encoding="utf-8").read()
if "r.CustomDepth=" not in txt:
    txt = txt.replace("r.Substrate=True", "r.Substrate=True\nr.CustomDepth=3", 1)
    open(ini, "w", encoding="utf-8").write(txt)
    out.append("ini r.CustomDepth=3")
unreal.SystemLibrary.execute_console_command(None, "r.CustomDepth 3")
open(unreal.Paths.project_saved_dir() + "setup_kaede_toon.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
