# r22: 草地の株（草・野の花・枯れ草）を、町の外の盆地（半径 150〜720m）の地形の上に、群れにして並べる（地面を平板に見せない）
#   株は tools/blender/make_crops.py の SM_Tuft_*（自作、頂点の色、M_CropVC）。place_crops.py が取り込む
#   2.5m の格子にゆらぎを足した点を、ノイズの濃いところほど多く残す（どこでも 12% は残し、遠くへ向かって濃淡が出る）
#   地形（World_Terrain_*）で、傾きが 32 度より緩い所だけ（畑・道・家・擁壁の上には置かない）。当たり判定なし
#   過去 = 草と野の花、現代 = 草が多め、未来 = 少なめ、廃墟 = 枯れ草。時代ごとにアクタ GroundCover_<時代>（タグ Era_<時代>・NoCollision）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/ground_cover.py （PIE は止めておく。あとで setup_era_layers.py）
import math
import random

import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
DEST = "/Game/ShardsOfTime/Meshes/Crops/"
MIX = {"Past": (("Grass", 0.6), ("Flower", 0.4)), "Present": (("Grass", 0.78), ("Flower", 0.22)),
       "Future": (("Grass", 0.85), ("Flower", 0.15)), "Ruins": (("Dry", 0.85), ("Grass", 0.15))}
AMOUNT = {"Past": 1.0, "Present": 0.9, "Future": 0.45, "Ruins": 0.8}
out = []

for a in sub.get_all_level_actors():
    if a.get_actor_label().startswith("GroundCover_"):
        sub.destroy_actor(a)
IGNORE = [a for a in sub.get_all_level_actors() if a.get_actor_label().startswith(("PCG", "Crops_", "ForestLayer_", "NPC_"))]

so = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def add_hism(actor, mesh):
    root = so.k2_gather_subobject_data_for_instance(actor)[0]
    h, fail = so.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.HierarchicalInstancedStaticMeshComponent))
    d = lib.get_data(h)
    c = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
    c.set_static_mesh(mesh)
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    c.set_editor_property("cast_shadow", False)   # 小さな株の影は細かすぎて重いだけ
    return c


def hnoise(x, y, s):
    """なめらかな値のノイズ（0〜1）"""
    xi, yi = math.floor(x / s), math.floor(y / s)
    fx, fy = x / s - xi, y / s - yi

    def h(i, j):
        n = (i * 374761393 + j * 668265263) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return (n & 0xFFFF) / 65535.0
    u, v = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (h(xi, yi) * (1 - u) + h(xi + 1, yi) * u) * (1 - v) + (h(xi, yi + 1) * (1 - u) + h(xi + 1, yi + 1) * u) * v


for era in ("Past", "Present", "Future", "Ruins"):
    r = random.Random(sum(map(ord, era)) * 29)
    keep = AMOUNT[era]
    pts = {}
    step = 250.0
    y = -72000.0
    while y < 72000.0:
        x = -72000.0
        while x < 72000.0:
            rr = math.hypot(x, y)
            if 15000 < rr < 72000:
                px, py = x + r.uniform(-110, 110), y + r.uniform(-110, 110)
                n = hnoise(px, py, 4000.0) * 0.7 + hnoise(px, py, 1200.0) * 0.3
                p = (0.12 + max(0.0, n - 0.45) * 2.2) * keep
                if r.random() < p:
                    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(px, py, 20000), unreal.Vector(px, py, -20000),
                                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, IGNORE,
                                                                 unreal.DrawDebugTrace.NONE, True)
                    if hit:
                        t = hit.to_tuple()
                        act = t[9]
                        if act and act.get_actor_label().startswith("World_Terrain") and t[7].z > 0.85:
                            kinds, ws = zip(*MIX[era])
                            k = r.choices(kinds, ws)[0]
                            name = "SM_Tuft_%s%s" % (k, r.choice("AB"))
                            s = r.uniform(0.8, 1.6)
                            pts.setdefault(name, []).append(unreal.Transform(unreal.Vector(px, py, t[4].z - 2),
                                                                             unreal.Rotator(roll=r.uniform(-5, 5), pitch=r.uniform(-5, 5), yaw=r.uniform(0, 360)),
                                                                             unreal.Vector(s, s, s * r.uniform(0.85, 1.2))))
            x += step
        y += step
    a = sub.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    a.set_actor_label("GroundCover_%s" % era)
    a.set_folder_path("WorldDetail/GroundCover")
    a.tags = [unreal.Name("Era_%s" % era), unreal.Name("NoCollision")]
    for name, lst in pts.items():
        add_hism(a, unreal.load_asset(DEST + name)).add_instances(lst, False, True)
    out.append("%s: %d tufts %s" % (era, sum(len(v) for v in pts.values()), {k: len(v) for k, v in pts.items()}))

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("\n".join(out))
