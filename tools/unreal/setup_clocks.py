# 時計の針を動かせるようにする（設定まとめ §2「止まって見えるのは、現代と廃墟の塔の文字盤だけ」に合わせる）
#
#   1. 針を焼き込んでいたメッシュを、針なしで取り込み直す（マテリアルはスロット名で引き継ぐ）
#        SM_Future_TowerHall（時報機の間の床）、SM_Present_ClockTower（現代の時計台の南の文字盤）
#   2. 時計の部品 SM_Clock_Face / HandHour / HandMinute / HandSecond（tools/blender/build_clock_parts.py）を取り込む
#   3. BP_ClockHands（文字盤と針3本。グラフは tools/unreal/finale_graphs/BP_ClockHands.*.lisp）
#        Seconds  … 時計の時刻（0時からの秒）。Running が真なら毎秒進む（秒針は1秒ずつ刻む）
#        Delay    … Running になってから動き出すまでの秒
#        アクタの -X が文字盤の表。針は 12 時が +Z、ロールを足すと見る人から時計回り
#   4. 置く
#        過去の塔（Tripo の塔の文字盤の上に、文字盤ごと重ねる）… 動いている（昼下がりの 14時50分から）
#        未来の塔（Tripo の塔の文字盤の上に、光る文字盤ごと重ねる）… 動いている（夜 22時10分から）
#        時報機の間の床 … 動いている（文字盤は床のものを使う）
#        現代の時計台 … ふだんは 5時59分59秒で止まっている。敗北エンド（段階 14）で動き出す（タグ PresentClock）
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_clocks.py   （PIE は止めておく）
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
bel = unreal.BlueprintEditorLibrary
CLOCK = "/Game/ShardsOfTime/Meshes/Clock"
BPP = "/Game/ShardsOfTime/Blueprints/BP_ClockHands"
out = []


def fbx_task(path, dest):
    t = unreal.AssetImportTask()
    t.filename = path
    t.destination_path = dest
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
    return t


def slot_key(sm):
    return str(sm.get_editor_property("material_slot_name")).split(".")[0].replace("_skin", "")


# ---------------------------------------------------------------- 1. 針なしで取り込み直す
for fbx, asset in (("Art/Export/Future/SM_Future_TowerHall.fbx", "/Game/ShardsOfTime/Meshes/Future/SM_Future_TowerHall"),
                   ("Art/Export/Slice/SM_Present_ClockTower.fbx", "/Game/ShardsOfTime/Meshes/Slice/SM_Present_ClockTower")):
    m = unreal.load_asset(asset)
    before = {slot_key(sm): sm.get_editor_property("material_interface") for sm in m.get_editor_property("static_materials")}
    nanite = m.get_editor_property("nanite_settings")
    at.import_asset_tasks([fbx_task(os.path.join(REPO, fbx), asset.rsplit("/", 1)[0])])
    m = unreal.load_asset(asset)
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        mi = before.get(slot_key(sm))
        if mi:
            m.set_material(i, mi)
    m.set_editor_property("nanite_settings", nanite)
    bs = m.get_editor_property("body_setup")
    if bs:
        bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    out.append("reimported %s slots %s" % (asset, [slot_key(s) for s in m.get_editor_property("static_materials")]))

# ---------------------------------------------------------------- 2. 時計の部品
src = os.path.join(REPO, "Art", "Export", "Clock")
at.import_asset_tasks([fbx_task(os.path.join(src, f), CLOCK) for f in sorted(os.listdir(src)) if f.endswith(".fbx")])

# 秒針の色（ふだんの時計用。未来では置いたアクタの側で光る色に替える）
SEC = "/Game/ShardsOfTime/Materials/Blockout/MI_ClockSecond"
if not eal.does_asset_exist(SEC):
    eal.duplicate_asset("/Game/ShardsOfTime/Materials/Blockout/MI_ClockHand", SEC)
sec_mi = unreal.load_asset(SEC)
unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(sec_mi, "Base Color", unreal.LinearColor(0.35, 0.03, 0.02, 1))
eal.save_loaded_asset(sec_mi)
# 未来の塔の文字盤: 光る白（MI_FGlowWhite）を弱めたもの。強いと針が光に溶ける
FACE_F = "/Game/ShardsOfTime/Materials/Future/MI_FClockFace"
if not eal.does_asset_exist(FACE_F):
    eal.duplicate_asset("/Game/ShardsOfTime/Materials/Future/MI_FGlowWhite", FACE_F)
ff = unreal.load_asset(FACE_F)
unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(ff, "Emissive", 1.6)
unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(ff, "BaseColor", unreal.LinearColor(0.75, 0.86, 1.0, 1))
eal.save_loaded_asset(ff)
MATS = {"ClockFace": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockFace",
        "ClockRim": "/Game/ShardsOfTime/Materials/Blockout/MI_Brass",
        "ClockMark": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockHand",
        "ClockHand": "/Game/ShardsOfTime/Materials/Blockout/MI_ClockHand",
        "ClockSecond": SEC}
for n in ("SM_Clock_Face", "SM_Clock_HandHour", "SM_Clock_HandMinute", "SM_Clock_HandSecond"):
    m = unreal.load_asset("%s/%s" % (CLOCK, n))
    m.set_editor_property("nanite_settings", unreal.MeshNaniteSettings(enabled=False))
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        p = MATS.get(slot_key(sm))
        if p:
            m.set_material(i, unreal.load_asset(p))
    eal.save_loaded_asset(m)
out.append("clock parts imported")

# ---------------------------------------------------------------- 3. BP_ClockHands
if eal.does_asset_exist(BPP):
    bp = unreal.load_asset(BPP)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    bp = at.create_asset("BP_ClockHands", "/Game/ShardsOfTime/Blueprints", unreal.Blueprint, f)

sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def comp_obj(h):
    d = lib.get_data(h)
    return lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)


handles = sub.k2_gather_subobject_data_for_blueprint(bp)
have = {comp_obj(h).get_name().replace("_GEN_VARIABLE", ""): h for h in handles if comp_obj(h)}
for name, mesh in (("Face", "SM_Clock_Face"), ("Hour", "SM_Clock_HandHour"), ("Minute", "SM_Clock_HandMinute"), ("Second", "SM_Clock_HandSecond")):
    if name not in have:
        h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.StaticMeshComponent, blueprint_context=bp))
        sub.rename_subobject(h, name)
        have[name] = h
    c = comp_obj(have[name])
    c.set_editor_property("static_mesh", unreal.load_asset("%s/%s" % (CLOCK, mesh)))
    c.set_collision_profile_name("NoCollision")
    c.set_editor_property("cast_shadow", name == "Face")

names = [str(n) for n in bel.list_member_variable_names(bp)]
for name, typ in (("Seconds", "float"), ("Running", "bool"), ("Delay", "float")):
    if name not in names:
        bel.add_member_variable(bp, name, bel.get_basic_type_by_name("real" if typ == "float" else typ))
    bel.set_blueprint_variable_instance_editable(bp, name, True)
if "UpdateHands" not in [str(g) for g in bel.list_graph_names(bp)]:
    bel.add_function_graph(bp, "UpdateHands")
bel.compile_blueprint(bp)
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("Seconds", 21599.0)   # 5時59分59秒
eal.save_loaded_asset(bp)
out.append("BP_ClockHands components %s" % sorted(have))
print("\n".join(out))

# ---------------------------------------------------------------- 4. 置く
F = "/Game/ShardsOfTime/Materials/Future/"
CLOCKS = [
    # ラベル, 位置, 回転(roll, pitch, yaw), 拡大, タグ, 時刻(秒), 動く, 遅れ, 文字盤を出す, マテリアル（スロット名 → MI）
    ("Clock_FutureTower", (-388.0, 0.0, 2395.0), (0, 0, 0), (1.0, 1.75, 1.75), ["Era_Future", "FutureClock"],
     22 * 3600 + 10 * 60, True, 0.0, True,
     {"ClockFace": F + "MI_FClockFace", "ClockRim": F + "MI_FMetalDark", "ClockMark": F + "MI_FClockHand",
      "ClockHand": F + "MI_FClockHand", "ClockSecond": F + "MI_FNeonCyan"}),
    # 時報機の間の床。上から見て 12 時が +X（入口は 6 時）。床の文字盤はメッシュのものを使う
    ("Clock_TowerHallFloor", (0.0, 0.0, -19997.0), (0, -90, 0), (2.0, 15.0, 15.0), ["TowerHall", "FutureClock"],
     22 * 3600 + 10 * 60, True, 0.0, False,
     {"ClockHand": F + "MI_FClockHand", "ClockSecond": F + "MI_FNeonCyan"}),
    # 過去の塔（Tripo）: 壊れた針が焼き込まれた文字盤の上に、古い漆喰の文字盤ごと重ねる。昼下がりの 2時50分から動いている。秒針は出さない（古い塔時計なので）
    ("Clock_PastTower", (-500.0, -60.0, 1977.0), (0, 0, 0), (1.0, 1.65, 1.65), ["Era_Past", "PastClock"],
     14 * 3600 + 50 * 60, True, 0.0, True,
     {"ClockFace": "/Game/ShardsOfTime/Materials/Surfaces/MI_Era_Past_Plaster",
      "ClockMark": "/Game/ShardsOfTime/Materials/Surfaces/MI_Era_Past_Plaster",
      "ClockRim": "/Game/ShardsOfTime/Materials/Blockout/MI_Brass", "hide": ["Second"]}),
    # 現代の時計台の南の文字盤。ふだんは 5時59分59秒で止まり、敗北エンドで動き出す
    ("Clock_PresentTower", (-617.0, 0.0, 2000.0), (0, 0, 0), (3.0, 3.0, 3.0), ["Era_Present", "PresentClock"],
     21599, False, 4.0, False, {}),
]
asub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls = bp.generated_class()
for a in asub.get_all_level_actors():
    if a.get_actor_label().startswith("Clock_") and a.get_class() == cls:
        asub.destroy_actor(a)
for label, loc, rot, scl, tags, secs, run, delay, face, mats in CLOCKS:
    a = asub.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]))
    a.set_actor_label(label)
    a.set_folder_path("Slice/Clock")
    a.set_actor_scale3d(unreal.Vector(*scl))
    a.tags = [unreal.Name(t) for t in tags]
    a.set_editor_property("Seconds", float(secs))
    a.set_editor_property("Running", run)
    a.set_editor_property("Delay", delay)
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        if (c.get_name() == "Face" and not face) or c.get_name() in mats.get("hide", []):
            c.set_editor_property("visible", False)
        for i, sm in enumerate(c.static_mesh.get_editor_property("static_materials") if c.static_mesh else []):
            p = mats.get(slot_key(sm))
            if isinstance(p, str):
                c.set_material(i, unreal.load_asset(p))
    print("placed", label)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
