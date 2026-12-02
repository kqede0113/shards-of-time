# 広げた土地の道沿いの街を、UE 標準の PCG（Procedural Content Generation）で作る（World Partition のレベル L_TowerStreet。2026-12-02）
#
#   1. 道のスプライン: Art/Export/World/placements.json の roads（tools/blender/build_world.py が書く、高さ付きの折れ線）から、
#      BP_WorldRoadSpline（SplineComponent だけのアクタ）を道の数だけ置く（タグ WorldRoad、フォルダ World/Roads）
#   2. PCG グラフ /Game/ShardsOfTime/PCG/PCG_WorldLots_<時代>（4つ。違うのは置く建物だけ）
#        スプラインデータを取得（タグ WorldRoad）→ Spline Sampler（34m ごと、両端 18m あける。PCG ボリュームの中だけ）
#        → Transform Points で道の左右へ 22m ずらす（右側はそのまま、左側は 180 度回す。建物の正面＝メッシュの -Y が道を向く）
#        → Merge → Bounds Modifier（区画の大きさ 22m 四方）→ Self Pruning（重なる区画を間引く）
#        → Static Mesh Spawner（時代の建物 5 種から重み付きで選ぶ）
#   3. PCG ボリューム PCG_WorldLots_<時代> を置く（範囲 x -670〜+270m、y -470〜+470m。外周の山には置かない）。タグ Era_<時代> を付けるので、
#      時代の切り替え（BP_EraManager.ApplyEra）でボリュームごと隠れ、当たり判定も切れる。生成はエディタで行い、レベルに保存する
#   前に Python で置いていた区画の建物（World_<時代>_Lot_*）は消す
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_world_pcg.py （PIE は止めておく）
import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
spec = json.load(open(os.path.join(REPO, "Art", "Export", "World", "placements.json"), encoding="utf-8"))
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
PCG_DIR = "/Game/ShardsOfTime/PCG"
BLD = {"Past": ["/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Past_House_%d" % k for k in range(5)],
       "Present": ["/Game/ShardsOfTime/Meshes/TripoPro/SM_TP_Present_Bldg_%d" % k for k in range(5)],
       "Future": ["/Game/ShardsOfTime/Meshes/Future/SM_Future_Bldg_%d" % k for k in range(5)],
       "Ruins": ["/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_Bldg_%d" % k for k in range(5)]}
out = []

# ---------------------------------------------------------------- 0. 前の区画の建物を消す
n = 0
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if ("_Lot_" in lab and lab.startswith("World_")) or str(a.get_folder_path()).startswith("World/Roads") or lab.startswith("PCG_WorldLots_"):
        sub.destroy_actor(a)
        n += 1
out.append("removed %d old actors" % n)

# ---------------------------------------------------------------- 1. 道のスプライン
BPP = "/Game/ShardsOfTime/Blueprints/BP_WorldRoadSpline"
if eal.does_asset_exist(BPP):
    bp = unreal.load_asset(BPP)
else:
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    bp = at.create_asset("BP_WorldRoadSpline", "/Game/ShardsOfTime/Blueprints", unreal.Blueprint, f)
    ssub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    handles = ssub.k2_gather_subobject_data_for_blueprint(bp)
    h, fail = ssub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.SplineComponent, blueprint_context=bp))
    ssub.rename_subobject(h, "Road")
    unreal.BlueprintEditorLibrary.compile_blueprint(bp)
    eal.save_loaded_asset(bp)
for i, r in enumerate(spec["roads"]):
    p0 = r["points"][0]
    a = sub.spawn_actor_from_class(bp.generated_class(), unreal.Vector(p0[0], p0[1], p0[2]), unreal.Rotator(0, 0, 0))
    a.set_actor_label("WorldRoad_%d" % i)
    a.set_folder_path("World/Roads")
    a.tags = [unreal.Name("WorldRoad")]
    sp = a.get_component_by_class(unreal.SplineComponent)
    # 置いたアクタのスプラインの点が、BP のコンストラクションで元（2点）に戻らないようにする
    try:
        sp.set_override_construction_script(True)
    except Exception:
        pass
    try:
        sp.set_editor_property("spline_has_been_edited", True)
    except Exception:
        pass
    sp.clear_spline_points(False)
    for p in r["points"]:
        sp.add_spline_point(unreal.Vector(p[0], p[1], p[2]), unreal.SplineCoordinateSpace.WORLD, False)
    for k in range(sp.get_number_of_spline_points()):
        sp.set_spline_point_type(k, unreal.SplinePointType.LINEAR, False)
    sp.update_spline()
    out.append("road %d points %d" % (i, sp.get_number_of_spline_points()))
out.append("road splines %d" % len(spec["roads"]))


# ---------------------------------------------------------------- 2. PCG グラフ
def build_graph(era):
    path = "%s/PCG_WorldLots_%s" % (PCG_DIR, era)
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    g = at.create_asset("PCG_WorldLots_" + era, PCG_DIR, unreal.PCGGraph, unreal.PCGGraphFactory())
    node = lambda cls: g.add_node_of_type(cls)

    get_n, get_s = node(unreal.PCGGetSplineSettings)
    sel = get_s.get_editor_property("actor_selector")
    sel.set_editor_property("actor_filter", unreal.PCGActorFilter.ALL_WORLD_ACTORS)
    sel.set_editor_property("actor_selection", unreal.PCGActorSelection.BY_TAG)
    sel.set_editor_property("actor_selection_tag", "WorldRoad")
    sel.set_editor_property("select_multiple", True)
    get_s.set_editor_property("actor_selector", sel)

    smp_n, smp_s = node(unreal.PCGSplineSamplerSettings)
    sp = smp_s.get_editor_property("sampler_params")
    sp.set_editor_property("dimension", unreal.PCGSplineSamplingDimension.ON_SPLINE)
    sp.set_editor_property("mode", unreal.PCGSplineSamplingMode.DISTANCE)
    sp.set_editor_property("distance_increment", 3400.0)
    sp.set_editor_property("start_offset", 1800.0)
    sp.set_editor_property("end_offset", 1800.0)
    smp_s.set_editor_property("sampler_params", sp)

    sides = []
    for k, (dy, yaw) in enumerate(((2200.0, 0.0), (-2200.0, 180.0))):
        tn, ts = node(unreal.PCGTransformPointsSettings)
        ts.set_editor_property("offset_min", unreal.Vector(0, dy, 0))
        ts.set_editor_property("offset_max", unreal.Vector(0, dy, 0))
        ts.set_editor_property("rotation_min", unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        ts.set_editor_property("rotation_max", unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
        sides.append(tn)
    mg_n, mg_s = node(unreal.PCGMergeSettings)
    bd_n, bd_s = node(unreal.PCGBoundsModifierSettings)
    bd_s.set_editor_property("mode", unreal.PCGBoundsModifierMode.SET)
    bd_s.set_editor_property("bounds_min", unreal.Vector(-1100, -1100, 0))
    bd_s.set_editor_property("bounds_max", unreal.Vector(1100, 1100, 1500))
    pr_n, pr_s = node(unreal.PCGSelfPruningSettings)

    sm_n, sm_s = node(unreal.PCGStaticMeshSpawnerSettings)
    sm_s.set_editor_property("mesh_selector_type", unreal.PCGMeshSelectorWeighted)
    selp = sm_s.get_editor_property("mesh_selector_parameters")
    entries = []
    for mp in BLD[era]:
        d = unreal.PCGSoftISMComponentDescriptor()
        d.set_editor_property("static_mesh", unreal.load_asset(mp))
        e = unreal.PCGMeshSelectorWeightedEntry()
        e.set_editor_property("descriptor", d)
        e.set_editor_property("weight", 1)
        entries.append(e)
    selp.set_editor_property("mesh_entries", entries)

    g.add_edge(get_n, "Out", smp_n, "Spline")
    for tn in sides:
        g.add_edge(smp_n, "Out", tn, "In")
        g.add_edge(tn, "Out", mg_n, "In")
    g.add_edge(mg_n, "Out", bd_n, "In")
    g.add_edge(bd_n, "Out", pr_n, "In")
    g.add_edge(pr_n, "Out", sm_n, "In")
    eal.save_loaded_asset(g)
    return g


# ---------------------------------------------------------------- 3. PCG ボリューム
CENTER = unreal.Vector(-20000, 0, 0)
HALF_M = (470.0, 470.0, 200.0)
vols = []
for era in BLD:
    g = build_graph(era)
    v = sub.spawn_actor_from_class(unreal.PCGVolume, CENTER, unreal.Rotator(0, 0, 0))
    v.set_actor_label("PCG_WorldLots_" + era)
    v.set_folder_path("World/" + era)
    v.set_actor_scale3d(unreal.Vector(*HALF_M))   # ブラシは 1 で半径 1m
    v.tags = [unreal.Name("Era_" + era)]
    c = v.get_component_by_class(unreal.PCGComponent)
    c.set_graph(g)
    out.append("%s partitioned=%s trigger=%s" % (era, c.get_editor_property("is_component_partitioned"), c.get_editor_property("generation_trigger")))
    c.generate(True)
    vols.append(v.get_actor_label())
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
out.append("pcg volumes %s" % vols)
print("\n".join(out))
