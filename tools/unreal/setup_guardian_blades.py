# 番人「歯車の執行者」に時計の針の二刀流（右手＝長針、左手＝短針）を持たせる
#   1. Art/Export/Guardian/SM_Guardian_Hand*.fbx（tools/blender/build_guardian_blades.py）を取り込む
#   2. 握り方を、番人のアニメ（A_Guardian_Slash の最初のコマ）の手の骨から計算する
#        刃（メッシュの +Z）は、人差し指の付け根から小指の付け根へ向かう向き（逆手寄りに握る。振り下ろしで刃が前へ出る）
#        刃の幅（メッシュの +Y）は、手首から中指の付け根への向き。握りの中ほどは手のひらの真ん中
#   3. BP_Boss_Guardian に BladeR / BladeL を足し、手の骨に対する位置と向きを入れる
#      手に付けるのは BeginPlay（tools/unreal/finale_graphs/BP_Boss_Guardian.EventGraph.lisp、相対位置を保ったまま付ける）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_guardian_blades.py （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEST = "/Game/ShardsOfTime/Meshes/Guardian"
BPP = "/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
out = []

tasks = []
src = os.path.join(REPO, "Art", "Export", "Guardian")
for f in sorted(os.listdir(src)):
    if f.endswith(".fbx"):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(src, f)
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
        t.options = ui
        tasks.append(t)
at.import_asset_tasks(tasks)
MATS = {"BladeIron": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockHand",
        "BladeGrip": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockHand",
        "BladeBrass": "/Game/ShardsOfTime/Materials/Blockout/MI_Brass",
        "BladeCrystal": "/Game/ShardsOfTime/Materials/Future/MI_FCrystal"}
for n in ("SM_Guardian_HandMinute", "SM_Guardian_HandHour"):
    m = unreal.load_asset("%s/%s" % (DEST, n))
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        key = str(sm.get_editor_property("material_slot_name")).split(".")[0]
        if key in MATS:
            m.set_material(i, unreal.load_asset(MATS[key]))
    eal.save_loaded_asset(m)

# ---------------------------------------------------------------- 握り方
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
    rot = unreal.MathLibrary.make_rot_from_zy(blade, fingers)
    want = unreal.Transform(palm, rot, unreal.Vector(1, 1, 1))
    rel = want.multiply(H.inverse())   # 手の骨の座標での変換（World = Rel * Hand）
    return rel


bp = unreal.load_asset(BPP)
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def comp_obj(h):
    d = lib.get_data(h)
    return lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)


handles = sub.k2_gather_subobject_data_for_blueprint(bp)
have = {comp_obj(h).get_name().replace("_GEN_VARIABLE", ""): h for h in handles if comp_obj(h)}
for name, mesh, side in (("BladeR", "SM_Guardian_HandMinute", "r"), ("BladeL", "SM_Guardian_HandHour", "l")):
    if name not in have:
        h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.StaticMeshComponent, blueprint_context=bp))
        sub.rename_subobject(h, name)
        have[name] = h
    c = comp_obj(have[name])
    c.set_editor_property("static_mesh", unreal.load_asset("%s/%s" % (DEST, mesh)))
    c.set_collision_profile_name("NoCollision")
    rel = grip(side)
    c.set_editor_property("relative_location", rel.translation)
    c.set_editor_property("relative_rotation", rel.rotation.rotator())
    out.append("%s rel t=%s r=%s" % (name, rel.translation, rel.rotation.rotator()))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp)
print("\n".join(out))
