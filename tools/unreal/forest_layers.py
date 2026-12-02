# r22: 森の層。高木（PCG の森、placements.json の forest）のまわりに、下草・低木・林縁の低木・まばらな外れの木・林床の物を足す
#   - 下草（イラクサ・雑草・シダ）: 木ごとに 2〜3 株、根もと 1.5〜5m
#   - 低木（中）: 木の 35% に 1 株、3〜6m
#   - 林縁: 15m 以内のほかの木が 3 本以下の木 = 森の縁。外向き（まわりの木の重心と逆）4〜10m に低木 2〜3 株
#   - まばらな外れ: 林縁の木の 30% で、外向き 12〜28m に若い木 1 本と低木（森から畑や草地へ、だんだん疎らに）
#   - 林床: 切り株と枯れ枝（ところどころ）
#   廃墟は生きた低木を減らし、枯れ枝・切り株・雑草に。未来（外周の緑地帯）は少なめ
#   高さは地面へのレイで測る（斜面でも浮かない・埋まらない）。当たり判定はなし（藪の中も歩ける）。時代ごとにアクタ ForestLayer_<時代>
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/forest_layers.py （PIE は止めておく。あとで setup_era_layers.py）
import json
import math
import os
import random

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CC0 = "/Game/ShardsOfTime/Meshes/CC0/"
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
spec = json.load(open(os.path.join(REPO, "Art", "Export", "World", "placements.json"), encoding="utf-8"))
out = []

# 種類: メッシュと大きさの幅（実寸に掛ける）
KIND = {"nettle": ("SM_CC0_Nettle", (3.0, 5.0)), "weed": ("SM_CC0_Weed", (2.5, 4.0)), "fern": ("SM_CC0_Fern", (0.7, 1.3)),
        "shrubM": ("SM_CC0_Shrub2B", (0.7, 1.2)), "shrubT": ("SM_CC0_Shrub2", (0.8, 1.3)), "shrubW": ("SM_CC0_Shrub2W", (0.8, 1.2)),
        "young": ("SM_CC0_Tree", (0.22, 0.38)), "stump": ("SM_CC0_Stump", (0.7, 1.1)), "branch": ("SM_CC0_DryBranches", (0.8, 1.3)),
        "dead": ("SM_CC0_DeadTrunk", (0.5, 0.9))}
# 時代ごとの量（倍率）。廃墟は生きた低木を減らす
ERA = {"Past": {"under": 1.0, "shrub": 1.0, "edge": 1.0, "out": 1.0, "floor": 1.0, "live": 1.0},
       "Present": {"under": 0.9, "shrub": 0.9, "edge": 1.0, "out": 0.8, "floor": 0.7, "live": 1.0},
       "Future": {"under": 0.6, "shrub": 0.6, "edge": 0.8, "out": 0.4, "floor": 0.4, "live": 1.0},
       "Ruins": {"under": 0.7, "shrub": 0.4, "edge": 0.6, "out": 0.5, "floor": 1.8, "live": 0.25}}

for a in sub.get_all_level_actors():
    if a.get_actor_label().startswith("ForestLayer_"):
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
    c.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    return c


# 森の木（PCG）や草むらに当たると根もとに置けないので、PCG の自然のアクタは無視する
IGNORE = [a for a in sub.get_all_level_actors() if a.get_actor_label().startswith(("PCG_WorldNature", "Crops_"))]


def ground(x, y, z_hint):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z_hint + 3000), unreal.Vector(x, y, z_hint - 5000),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, IGNORE, unreal.DrawDebugTrace.NONE, True)
    if not hit:
        return None
    t = hit.to_tuple()
    act = t[9]
    lab = act.get_actor_label() if act else ""
    if not lab.startswith("World_Terrain"):   # 地形の上だけ（家・畑・道の上には置かない）
        return None
    return t[4].z


for era, trees in spec.get("forest", {}).items():
    q = ERA[era]
    r = random.Random(sum(map(ord, era)) * 7)
    # 近いほかの木の数（15m）を、10m の升目で数える
    grid = {}
    for i, (x, y, z, sc, yw) in enumerate(trees):
        grid.setdefault((int(x // 1000), int(y // 1000)), []).append(i)
    pts = {k: [] for k in KIND}

    def put(kind, x, y, zh):
        z = ground(x, y, zh)
        if z is None:
            return
        lo, hi = KIND[kind][1]
        s = r.uniform(lo, hi)
        tilt = r.uniform(-4, 4) if kind not in ("stump",) else 0.0
        pts[kind].append(unreal.Transform(unreal.Vector(x, y, z - (8 if kind in ("stump", "dead") else 3)),
                                          unreal.Rotator(roll=tilt, pitch=r.uniform(-4, 4), yaw=r.uniform(0, 360)), unreal.Vector(s, s, s)))

    def around(x, y, r0, r1):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(r0, r1) * 100
        return x + math.cos(a) * d, y + math.sin(a) * d

    live = lambda: r.random() < q["live"]
    for i, (x, y, z, sc, yw) in enumerate(trees):
        gx, gy = int(x // 1000), int(y // 1000)
        nb = []
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                for j in grid.get((gx + dx, gy + dy), []):
                    if j != i:
                        ox, oy = trees[j][0], trees[j][1]
                        if (ox - x) ** 2 + (oy - y) ** 2 < 2000 ** 2:
                            nb.append((ox, oy))
        # 下草
        for _ in range(int(q["under"] * 6.0 + r.random())):   # r22 写真で疎らだったので 2.4 → 6
            px, py = around(x, y, 1.0, 7.0)
            put(r.choice(("nettle", "nettle", "weed", "fern")) if era != "Ruins" else r.choice(("weed", "weed", "nettle")), px, py, z)
        # 中くらいの低木
        if r.random() < 0.8 * q["shrub"] and live():
            px, py = around(x, y, 2.5, 7.0)
            put("shrubM", px, py, z)
        if r.random() < 0.25 * q["shrub"] and live():
            px, py = around(x, y, 3.0, 8.0)
            put("shrubT", px, py, z)
        # 林縁
        # 林縁: まわり 20m の木の重心が 6m 以上ずれている（片側にしか木がない）か、木が少ない
        if nb:
            mx, my = sum(p[0] for p in nb) / len(nb), sum(p[1] for p in nb) / len(nb)
            oa = math.atan2(y - my, x - mx)
            edge_ = math.hypot(x - mx, y - my) > 600 or len(nb) <= 4
        else:
            oa = r.uniform(0, 2 * math.pi)
            edge_ = True
        if edge_:
            for _ in range(int(q["edge"] * 3.0 + r.random())):
                a_ = oa + r.uniform(-0.9, 0.9)
                d = r.uniform(4, 10) * 100
                k = r.choice(("shrubT", "shrubW", "shrubM")) if live() else "branch"
                put(k, x + math.cos(a_) * d, y + math.sin(a_) * d, z)
            # まばらな外れの若い木（森から外へだんだん疎らに）
            if r.random() < 0.45 * q["out"]:
                a_ = oa + r.uniform(-0.6, 0.6)
                d = r.uniform(12, 28) * 100
                px, py = x + math.cos(a_) * d, y + math.sin(a_) * d
                put("young" if live() else "dead", px, py, z)
                if r.random() < 0.6:
                    put("shrubM" if live() else "weed", px + r.uniform(-250, 250), py + r.uniform(-250, 250), z)
        # 林床
        if r.random() < 0.06 * q["floor"]:
            px, py = around(x, y, 2.0, 6.0)
            put("stump", px, py, z)
        if r.random() < 0.10 * q["floor"]:
            px, py = around(x, y, 1.0, 5.0)
            put("branch", px, py, z)
    total = sum(len(v) for v in pts.values())
    a = sub.spawn_actor_from_class(unreal.Actor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    a.set_actor_label("ForestLayer_%s" % era)
    a.set_folder_path("WorldDetail/ForestLayer")
    a.tags = [unreal.Name("Era_%s" % era), unreal.Name("NoCollision")]
    for kind, lst in pts.items():
        if lst:
            add_hism(a, unreal.load_asset(CC0 + KIND[kind][0])).add_instances(lst, False, True)
    out.append("%s: %d trees -> %d layer instances %s" % (era, len(trees), total, {k: len(v) for k, v in pts.items() if v}))

unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
print("\n".join(out))
