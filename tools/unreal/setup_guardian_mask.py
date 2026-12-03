# 番人の仮面（2026-12-03 仮決め: 6時を鳴らせなかった時計盤のガラスで作った仮面。過去の自分に正体を気づかれないため、顔だけは見せない）
#   1. 取り込み: Art/Export/Guardian/SM_Guardian_Mask.fbx（tools/blender/make_guardian_mask.py）と
#      Art/Textures/Guardian/T_GuardianMask_Etch.png（tools/textures/make_guardian_mask_texture.py）
#   2. マテリアル M_GuardianMask: 不透明（顔は透けない）のクリアコート。暗い色ガラスに、すりガラスの目盛り・ローマ数字。
#      ガラスの奥にもう一枚、同じ模様がかすかに光る（BumpOffset で奥にずらす）。VI のひびは青白くかすかに光る（CrackGlow）
#   3. BP_Boss_Guardian に Mask（StaticMesh）を足す。頭の骨 head に、顔の前（あごから額まで）を覆う位置で付ける（BeginPlay で head に付け直す）
#   4. ムービー用の番人 BP_GuardianCinematic（AI なし）: 体（待機のアニメ）＋ 仮面 ＋ 二本の剣（BP_Boss_Guardian と同じ握り）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_guardian_mask.py
import os

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEST = "/Game/ShardsOfTime/Meshes/Guardian"
TEX = "/Game/ShardsOfTime/Textures/Guardian"
MAT = "/Game/ShardsOfTime/Materials/Guardian"
BPD = "/Game/ShardsOfTime/Blueprints"
SK = "/Game/ShardsOfTime/Characters/NPC/SK_Guardian_Future"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
out = []


def imp(path, dest, name, opts=None):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = True
    if opts:
        t.options = opts
    at.import_asset_tasks([t])
    return unreal.load_asset(dest + "/" + name)


# ---------------------------------------------------------------- 1. 取り込み
o = unreal.FbxImportUI()
o.import_mesh = True
o.import_as_skeletal = False
o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
o.import_materials = False
o.import_textures = False
o.static_mesh_import_data.set_editor_property("combine_meshes", True)
o.static_mesh_import_data.set_editor_property("auto_generate_collision", False)
mesh = imp(os.path.join(REPO, "Art", "Export", "Guardian", "SM_Guardian_Mask.fbx"), DEST, "SM_Guardian_Mask", o)
tex = imp(os.path.join(REPO, "Art", "Textures", "Guardian", "T_GuardianMask_Etch.png"), TEX, "T_GuardianMask_Etch")
tex.set_editor_property("srgb", False)
tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
eal.save_loaded_asset(tex)
bb = mesh.get_bounding_box()
out.append("mask bounds min %s max %s" % (bb.min, bb.max))

# ---------------------------------------------------------------- 2. マテリアル
MP = MAT + "/M_GuardianMask"
m = unreal.load_asset(MP) if eal.does_asset_exist(MP) else at.create_asset("M_GuardianMask", MAT, unreal.Material, unreal.MaterialFactoryNew())
mel.delete_all_material_expressions(m)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLEAR_COAT)


def E(cls, x, y):
    return mel.create_material_expression(m, cls, x, y)


def sp(name, x, y, v):
    e = E(unreal.MaterialExpressionScalarParameter, x, y)
    e.set_editor_property("parameter_name", name)
    e.set_editor_property("default_value", v)
    return e


def c3(x, y, r, g, b):
    e = E(unreal.MaterialExpressionConstant3Vector, x, y)
    e.set_editor_property("constant", unreal.LinearColor(r, g, b, 1))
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


def lerp(x, y, a, b, al, ao="", bo="", lo=""):
    e = E(unreal.MaterialExpressionLinearInterpolate, x, y)
    mel.connect_material_expressions(a, ao, e, "A")
    mel.connect_material_expressions(b, bo, e, "B")
    mel.connect_material_expressions(al, lo, e, "Alpha")
    return e


def tsamp(x, y, uv=None):
    e = E(unreal.MaterialExpressionTextureSample, x, y)
    e.set_editor_property("texture", tex)
    e.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    if uv is not None:
        mel.connect_material_expressions(uv, "", e, "UVs")
    return e


t0 = tsamp(-900, 0)
bo = E(unreal.MaterialExpressionBumpOffset, -1150, 400)
bo.set_editor_property("height_ratio", 0.035)
bo.set_editor_property("reference_plane", 0.5)
mel.connect_material_expressions(sc(-1350, 450, 0.0), "", bo, "Height")
t1 = tsamp(-900, 400, bo)
col = lerp(-500, -200, c3(-700, -300, 0.012, 0.016, 0.024), c3(-700, -200, 0.62, 0.68, 0.75), op(unreal.MaterialExpressionMultiply, -700, -100, t0, sc(-850, -100, 0.8), "R"))
mel.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
rough = op(unreal.MaterialExpressionAdd, -300, 150, lerp(-500, 150, sc(-700, 120, 0.05), sc(-700, 180, 0.42), t0, "", "", "R"),
           op(unreal.MaterialExpressionMultiply, -500, 250, t0, sc(-700, 260, 0.04), "B"))
mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
mel.connect_material_property(sc(-300, 300, 0.5), "", unreal.MaterialProperty.MP_SPECULAR)
# クリアコートの強さ・粗さのピンは UE 5.8 には無い（既定の 1 と 0.1 のまま）
inner = op(unreal.MaterialExpressionMultiply, -300, 500, op(unreal.MaterialExpressionMultiply, -500, 500, t1, c3(-700, 520, 0.05, 0.12, 0.2), "R"), sp("InnerGlow", -500, 600, 0.8))
crack = op(unreal.MaterialExpressionMultiply, -300, 650, op(unreal.MaterialExpressionMultiply, -500, 680, t0, c3(-700, 700, 0.25, 0.9, 1.6), "G"), sp("CrackGlow", -500, 780, 1.5))
mel.connect_material_property(op(unreal.MaterialExpressionAdd, -100, 600, inner, crack), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m)
eal.save_loaded_asset(m)
mesh.set_material(0, m)
eal.save_loaded_asset(mesh)
out.append("material ok")

# ---------------------------------------------------------------- 3. 顔の前の位置（頭の骨に対して）
#   番人の体は +Y が正面（顔の前面は y ≈ 19、z 158〜166。tools/blender/dump_mesh_verts.py で読んだ）。
#   仮面の正面: 取り込んだメッシュの奥行き（y）が負の側へ伸びていれば、正面は +Y
front_plus_y = bb.max.y < 0.5
mask_comp = unreal.Transform(unreal.Vector(1.0, 20.8, 162.8), unreal.Rotator(pitch=0.0, yaw=0.0 if front_plus_y else 180.0, roll=0.0), unreal.Vector(0.92, 0.92, 0.92))
sk = unreal.load_asset(SK)
tmp = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0, 0, -60000))
tmp.skeletal_mesh_component.set_skeletal_mesh_asset(sk)
head = tmp.skeletal_mesh_component.get_socket_transform("head", unreal.RelativeTransformSpace.RTS_COMPONENT)
tmp.destroy_actor()
rel = unreal.MathLibrary.make_relative_transform(mask_comp, head)
out.append("front +Y: %s  rel loc %s rot %s" % (front_plus_y, rel.translation, rel.rotation.rotator()))

sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def comp_obj(h):
    d = lib.get_data(h)
    return lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)


def ensure_comp(bp, name, cls, parent=None):
    handles = sub.k2_gather_subobject_data_for_blueprint(bp)
    have = {comp_obj(h).get_name().replace("_GEN_VARIABLE", ""): h for h in handles if comp_obj(h)}
    if name not in have:
        h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=parent or handles[0], new_class=cls, blueprint_context=bp))
        sub.rename_subobject(h, name)
        have[name] = h
    return comp_obj(have[name]), have


def set_mask(c):
    c.set_editor_property("static_mesh", mesh)
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("relative_location", rel.translation)
    c.set_editor_property("relative_rotation", rel.rotation.rotator())
    c.set_editor_property("relative_scale3d", rel.scale3d)


boss = unreal.load_asset(BPD + "/BP_Boss_Guardian")
mc, have = ensure_comp(boss, "Mask", unreal.StaticMeshComponent)
set_mask(mc)
blades = {}
for nm in ("BladeR", "BladeL"):
    if nm in have:
        b = comp_obj(have[nm])
        blades[nm] = (b.get_editor_property("static_mesh"), b.get_editor_property("relative_location"), b.get_editor_property("relative_rotation"), b.get_editor_property("relative_scale3d"))
unreal.BlueprintEditorLibrary.compile_blueprint(boss)
eal.save_loaded_asset(boss)
out.append("BP_Boss_Guardian Mask ok, blades %s" % list(blades))

# ---------------------------------------------------------------- 4. ムービー用の番人
CP = BPD + "/BP_GuardianCinematic"
if not eal.does_asset_exist(CP):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    at.create_asset("BP_GuardianCinematic", BPD, unreal.Blueprint, f)
cin = unreal.load_asset(CP)
body, have = ensure_comp(cin, "Body", unreal.SkeletalMeshComponent)
body.set_skeletal_mesh_asset(sk)
body.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
ad = unreal.SingleAnimationPlayData()
ad.set_editor_property("anim_to_play", unreal.load_asset("/Game/ShardsOfTime/Characters/Boss/Anims/MM_Idle_Guardian"))
ad.set_editor_property("saved_looping", True)
ad.set_editor_property("saved_playing", True)
ad.set_editor_property("saved_play_rate", 0.6)       # 止まった時間の中の、ゆっくりした息
body.set_editor_property("animation_data", ad)
body.set_editor_property("relative_rotation", unreal.Rotator(pitch=0.0, yaw=-90.0, roll=0.0))   # 体の +Y を、アクタの前（+X）へ（Rotator の位置引数は roll, pitch, yaw）
for nm in ("Mask", "BladeR", "BladeL"):
    c, have = ensure_comp(cin, nm, unreal.StaticMeshComponent)
    if nm == "Mask":
        set_mask(c)
    elif nm in blades:
        c.set_editor_property("static_mesh", blades[nm][0])
        c.set_collision_profile_name("NoCollision")
        c.set_editor_property("relative_location", blades[nm][1])
        c.set_editor_property("relative_rotation", blades[nm][2])
        c.set_editor_property("relative_scale3d", blades[nm][3])
unreal.BlueprintEditorLibrary.compile_blueprint(cin)
eal.save_loaded_asset(cin)
out.append("BP_GuardianCinematic ok")
open(unreal.Paths.project_saved_dir() + "setup_guardian_mask.txt", "w", encoding="utf-8").write("\n".join(str(x) for x in out))
