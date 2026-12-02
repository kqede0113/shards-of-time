# 広げた土地の「ばらつき」を UE 標準の PCG で作る（World Partition のレベル L_TowerStreet。2026-12-02 改）
#
# 方針（docs/map_craft_plan_20261202.png）: PCG は森・草・岩・瓦礫・街灯のばらつきだけに使う。同じ家を道沿いに並べるのはやめた
#   （前の PCG_WorldLots_<時代> と、そのボリュームは消す）。地区（A〜F）の建物は手で置く
#
#   1. 道のスプライン: Art/Export/World/placements.json の roads（tools/blender/build_world.py）から BP_WorldRoadSpline を置く（タグ WorldRoad）
#   2. PCG グラフ /Game/ShardsOfTime/PCG/PCG_WorldNature_<時代>
#        地面: World Ray Hit Query（地形に下向きのレイ。PCG が作ったものには当たらない）→ Surface Sampler
#        よける場所: 道（スプラインを 8m ごとに、半径 14m）、街の真ん中（塔の広場と通り）、地区の広場、川、を球の点にして、
#                    Distance（球の表面までの距離）→ Filter by Range（0 以上 = 球の外）で外だけ残す
#        大きいもの（木・枯れ木）と小さいもの（シダ・岩・瓦礫・結晶）を別の密度でばらまき、向きと大きさをばらつかせる
#        街灯: 道のスプラインに沿って時代の街灯を置く（街の真ん中と川はよける）
#   3. 時代ごとの PCG ボリューム PCG_WorldNature_<時代>（歩ける範囲 x -700〜+300m、y -500〜+500m）。タグ Era_<時代> で時代ごとに切り替わる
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
CC0 = "/Game/ShardsOfTime/Meshes/CC0/"
TP = "/Game/ShardsOfTime/Meshes/TripoPro/"
# 時代ごと: 大きいもの ([(メッシュ, 重み)], 密度 /m2, (大きさの幅)) / 小さいもの / 街灯 (メッシュ, 間隔 cm)
ERAS = {
    "Past": {"big": ([(CC0 + "SM_CC0_Tree", 1)], 0.0014, (0.40, 0.65)),
             "small": ([(CC0 + "SM_CC0_Fern", 3), (CC0 + "SM_CC0_Boulder", 1)], 0.0040, (0.7, 1.4)),
             "forest": ([(CC0 + "SM_CC0_Tree", 1)], 0.0060, (0.45, 0.80)),
             "lamp": (TP + "SM_TP_Past_Lantern", 4000.0)},
    "Present": {"big": ([(CC0 + "SM_CC0_Tree", 1)], 0.0010, (0.38, 0.60)),
                "small": ([(CC0 + "SM_CC0_Fern", 1), (CC0 + "SM_CC0_Boulder", 1)], 0.0018, (0.7, 1.2)),
                "forest": ([(CC0 + "SM_CC0_Tree", 1)], 0.0045, (0.42, 0.72)),
                "lamp": (TP + "SM_TP_Present_StreetLamp", 3500.0)},
    "Future": {"big": None,
               "small": ([("/Game/ShardsOfTime/Meshes/Future/SM_Future_GreenPod", 1)], 0.0007, (0.8, 1.2)),
               "forest": ([(CC0 + "SM_CC0_Tree", 1)], 0.0025, (0.40, 0.60)),   # 未来は外周に残した緑地帯だけ
               "lamp": ("/Game/ShardsOfTime/Meshes/Future/SM_Future_StreetLamp", 3000.0)},
    "Ruins": {"big": ([(CC0 + "SM_CC0_DeadTrunk", 1)], 0.0012, (0.8, 1.6)),
              "small": ([("/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_RubblePile", 2), ("/Game/ShardsOfTime/Meshes/CrystalSet/SM_CrystalSet_Shards", 2), ("/Game/ShardsOfTime/Meshes/CrystalSet/SM_CrystalSet_Cluster", 1),
                         (CC0 + "SM_CC0_Boulder", 1)], 0.0028, (0.7, 1.3)),
              "forest": ([(CC0 + "SM_CC0_DeadTrunk", 3), (CC0 + "SM_CC0_Tree", 1)], 0.0030, (0.8, 1.5)),   # 枯れた森に、ところどころ生き残った木
              "lamp": ("/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_Pole", 6000.0)},
}
out = []

# ---------------------------------------------------------------- 0. 前の PCG（区画の家）と道のスプラインを消す
n = 0
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if lab.startswith("PCG_WorldLots_") or lab.startswith("PCG_WorldNature_") or str(a.get_folder_path()).startswith(("World/Roads", "WorldPCG/")):
        sub.destroy_actor(a)
        n += 1
for era in ERAS:
    p = "%s/PCG_WorldLots_%s" % (PCG_DIR, era)
    if eal.does_asset_exist(p):
        eal.delete_asset(p)
out.append("removed %d old actors and the lot graphs" % n)

# ---------------------------------------------------------------- 1. 道のスプライン
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_WorldRoadSpline")
for i, r in enumerate(spec["roads"]):
    p0 = r["points"][0]
    a = sub.spawn_actor_from_class(bp.generated_class(), unreal.Vector(p0[0], p0[1], p0[2]), unreal.Rotator(0, 0, 0))
    a.set_actor_label("WorldRoad_%d" % i)
    a.set_folder_path("WorldPCG/Roads")   # "World/" は import_world.py が置き直すたびに消すので、別のフォルダにする（2026-12-02）
    a.tags = [unreal.Name("WorldRoad")]
    sp = a.get_component_by_class(unreal.SplineComponent)
    sp.set_override_construction_script(True)   # 置いたアクタの点が、BP のコンストラクションで元（2点）に戻らないように
    sp.clear_spline_points(False)
    for p in r["points"]:
        sp.add_spline_point(unreal.Vector(p[0], p[1], p[2]), unreal.SplineCoordinateSpace.WORLD, False)
    for k in range(sp.get_number_of_spline_points()):
        sp.set_spline_point_type(k, unreal.SplinePointType.LINEAR, False)
    sp.update_spline()
out.append("road splines %d" % len(spec["roads"]))


# ---------------------------------------------------------------- よける場所（球の点）
def pt(x, y, r, z=0.0):
    p = unreal.PCGPoint()
    p.set_editor_property("transform", unreal.Transform(unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0), unreal.Vector(1, 1, 1)))
    p.set_editor_property("bounds_min", unreal.Vector(-r, -r, -r))
    p.set_editor_property("bounds_max", unreal.Vector(r, r, r))
    p.set_editor_property("density", 1.0)
    return p


CORE = [pt(x * 100, 0, 10000) for x in (-230, -160, -90, -20, 40)] + [pt(0, 0, 19000)]          # 塔の広場と時計塔の通り（r13: 段々の街は半径 190m まで）
RIVER = [pt(x, y, 1800) for x, y in spec["river"]]                                                # 川（半径 18m）
PADS = [pt(v[0], v[1], v[2] + 1000) for v in spec["districts"].values()]
PADS += [pt(x, y, r, z) for x, y, r, z in spec.get("outskirts_exclude", [])]   # r14-2: 畑・郊外の家・集落（tools/blender/world_outskirts.py）                          # 地区の広場（少し広めに）


# ---------------------------------------------------------------- 2. PCG グラフ
def selector_entries(meshes, light=False):
    """light=True: 影を落とさず、距離場の光（Lumen の遠くの GI）に入れない（小物と森。r15 の fps 対策、見た目はほぼ同じ）"""
    entries = []
    for mp, w in meshes:
        d = unreal.PCGSoftISMComponentDescriptor()
        d.set_editor_property("static_mesh", unreal.load_asset(mp))
        if light:
            for prop, val in (("cast_shadow", light == "small" and False or True), ("affect_distance_field_lighting", False),
                              ("affect_dynamic_indirect_lighting", light != "small")):
                try:
                    d.set_editor_property(prop, val)
                except Exception:
                    pass
        e = unreal.PCGMeshSelectorWeightedEntry()
        e.set_editor_property("descriptor", d)
        e.set_editor_property("weight", w)
        entries.append(e)
    return entries


def threshold(value):
    t = unreal.PCGAttributeFilterThresholdSettings()
    t.set_editor_property("use_constant_threshold", True)
    c = t.get_editor_property("attribute_types")
    c.set_editor_property("type", unreal.PCGMetadataTypes.DOUBLE)
    c.set_editor_property("double_value", value)
    t.set_editor_property("attribute_types", c)
    t.set_editor_property("inclusive", True)
    return t


def build_graph(era):
    cfg = ERAS[era]
    path = "%s/PCG_WorldNature_%s" % (PCG_DIR, era)
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    g = at.create_asset("PCG_WorldNature_" + era, PCG_DIR, unreal.PCGGraph, unreal.PCGGraphFactory())
    node = lambda cls: g.add_node_of_type(cls)

    ray_n, ray_s = node(unreal.PCGWorldRayHitSettings)
    qp = ray_s.get_editor_property("query_params")
    qp.set_editor_property("ignore_pcg_hits", True)
    ray_s.set_editor_property("query_params", qp)

    road_n, road_s = node(unreal.PCGGetSplineSettings)
    sel = road_s.get_editor_property("actor_selector")
    sel.set_editor_property("actor_filter", unreal.PCGActorFilter.ALL_WORLD_ACTORS)
    sel.set_editor_property("actor_selection", unreal.PCGActorSelection.BY_TAG)
    sel.set_editor_property("actor_selection_tag", "WorldRoad")
    sel.set_editor_property("select_multiple", True)
    road_s.set_editor_property("actor_selector", sel)

    def spline_sampler(dist):
        n, s = node(unreal.PCGSplineSamplerSettings)
        p = s.get_editor_property("sampler_params")
        p.set_editor_property("dimension", unreal.PCGSplineSamplingDimension.ON_SPLINE)
        p.set_editor_property("mode", unreal.PCGSplineSamplingMode.DISTANCE)
        p.set_editor_property("distance_increment", dist)
        s.set_editor_property("sampler_params", p)
        g.add_edge(road_n, "Out", n, "Spline")
        return n

    rb_n, rb_s = node(unreal.PCGBoundsModifierSettings)
    rb_s.set_editor_property("mode", unreal.PCGBoundsModifierMode.SET)
    rb_s.set_editor_property("bounds_min", unreal.Vector(-2200, -2200, -2200))   # r13: 道沿いの家並みのぶん広く
    rb_s.set_editor_property("bounds_max", unreal.Vector(2200, 2200, 2200))
    g.add_edge(spline_sampler(800.0), "Out", rb_n, "In")

    def create_points(points):
        n, s = node(unreal.PCGCreatePointsSettings)
        s.set_editor_property("points_to_create", points)
        s.set_editor_property("coordinate_space", unreal.PCGCoordinateSpace.WORLD)
        return n

    avoid_all = node(unreal.PCGMergeSettings)[0]
    g.add_edge(rb_n, "Out", avoid_all, "In")
    g.add_edge(create_points(CORE + RIVER + PADS), "Out", avoid_all, "In")
    avoid_lamp = create_points(CORE + RIVER)

    def keep_outside(src, target, pin="Out"):
        dn, ds = node(unreal.PCGDistanceSettings)
        ds.set_editor_property("source_shape", unreal.PCGDistanceShape.CENTER)
        ds.set_editor_property("target_shape", unreal.PCGDistanceShape.SPHERE_BOUNDS)
        ds.set_editor_property("output_to_attribute", True)
        ds.set_editor_property("maximum_distance", 50000.0)
        g.add_edge(src, pin, dn, "Source")
        g.add_edge(target, "Out", dn, "Target")
        fn, fs = node(unreal.PCGAttributeFilteringRangeSettings)
        sel = unreal.PCGAttributePropertyInputSelector()
        sel.import_text("Distance")   # set_attribute_name は効かず $Density のままになる（2026-12-02 に確かめた）
        fs.set_editor_property("target_attribute", sel)
        fs.set_editor_property("min_threshold", threshold(0.0))
        fs.set_editor_property("max_threshold", threshold(1.0e9))
        g.add_edge(dn, "Out", fn, "In")
        return fn

    def spawner(src, pin, meshes, light=False):
        sn, ss = node(unreal.PCGStaticMeshSpawnerSettings)
        ss.set_editor_property("mesh_selector_type", unreal.PCGMeshSelectorWeighted)
        ss.get_editor_property("mesh_selector_parameters").set_editor_property("mesh_entries", selector_entries(meshes, light))
        g.add_edge(src, pin, sn, "In")

    for key, seed in (("big", 11), ("small", 23)):
        if not cfg[key]:
            continue
        meshes, dens, (smin, smax) = cfg[key]
        sn, ss = node(unreal.PCGSurfaceSamplerSettings)
        ss.set_editor_property("points_per_squared_meter", dens)
        ss.set_editor_property("seed", seed)
        g.add_edge(ray_n, "Out", sn, "Surface")
        tn, ts = node(unreal.PCGTransformPointsSettings)
        ts.set_editor_property("rotation_min", unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        ts.set_editor_property("rotation_max", unreal.Rotator(roll=0.0, pitch=0.0, yaw=360.0))
        ts.set_editor_property("uniform_scale", True)
        ts.set_editor_property("scale_min", unreal.Vector(smin, smin, smin))
        ts.set_editor_property("scale_max", unreal.Vector(smax, smax, smax))
        g.add_edge(sn, "Out", tn, "In")
        spawner(keep_outside(tn, avoid_all), "InsideFilter", meshes, "small" if key == "small" else False)

    # r14-2: 森（濃い塊）。位置は Blender で、山すそほど濃く、ノイズで塊にして決めた（world_outskirts.forest_points → placements.json の forest）
    if cfg.get("forest") and spec.get("forest", {}).get(era):
        meshes, _dens, (smin, smax) = cfg["forest"]
        base = (smin + smax) / 2
        fpts = []
        for x, y, z, sc, yw in spec["forest"][era]:
            p = unreal.PCGPoint()
            p.set_editor_property("transform", unreal.Transform(unreal.Vector(x, y, z - 20), unreal.Rotator(roll=0.0, pitch=0.0, yaw=yw),
                                                                unreal.Vector(base * sc, base * sc, base * sc)))
            p.set_editor_property("density", 1.0)
            p.set_editor_property("seed", (x * 31 + y * 17) & 0x7FFFFFFF)
            fpts.append(p)
        spawner(create_points(fpts), "Out", meshes, "forest")
        out.append("forest %s %d trees" % (era, len(fpts)))

    lamp_mesh, lamp_step = cfg["lamp"]
    ln, ls = node(unreal.PCGTransformPointsSettings)
    ls.set_editor_property("offset_min", unreal.Vector(0, 700, 0))
    ls.set_editor_property("offset_max", unreal.Vector(0, 700, 0))
    g.add_edge(spline_sampler(lamp_step), "Out", ln, "In")
    spawner(keep_outside(ln, avoid_lamp), "InsideFilter", [(lamp_mesh, 1)])
    eal.save_loaded_asset(g)
    return g


# ---------------------------------------------------------------- 3. PCG ボリューム
CENTER = unreal.Vector(-20000, 0, 0)
vols = []
for era in ERAS:
    g = build_graph(era)
    v = sub.spawn_actor_from_class(unreal.PCGVolume, CENTER, unreal.Rotator(0, 0, 0))
    v.set_actor_label("PCG_WorldNature_" + era)
    v.set_folder_path("WorldPCG/" + era)
    v.set_actor_scale3d(unreal.Vector(700.0, 700.0, 300.0))   # r14-2: 山すその森まで（x -900〜+500m、y -700〜+700m）
    v.tags = [unreal.Name("Era_" + era)]
    c = v.get_component_by_class(unreal.PCGComponent)
    c.set_graph(g)
    c.generate(True)
    vols.append(era)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
out.append("nature volumes %s" % vols)
print("\n".join(out))
