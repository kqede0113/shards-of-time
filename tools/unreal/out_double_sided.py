# r22: 外周（畑・家・森の縁）のメッシュ SM_Out_<時代> の当たり判定（両面を試したが、片面に戻した）。
#   棚田の畑岸の斜面は四隅の高さがそろわない四角形で、三角形に割った片方が下を向くことがあり、片面の当たり判定だとすり抜けて
#   キャラが畑の縁の下に挟まった。import_world.py のあとに流す
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/out_double_sided.py （PIE は止めておく）
import unreal

eal = unreal.EditorAssetLibrary
for era in ("Past", "Present", "Future", "Ruins"):
    m = unreal.load_asset("/Game/ShardsOfTime/Meshes/World/SM_Out_%s" % era)
    bs = m.get_editor_property("body_setup")
    bs.set_editor_property("double_sided_geometry", False)   # 両面にすると下向きの面が壁になって止まったので、片面に戻す（形の側で表を上に）
    bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    print("double sided", m.get_name())
