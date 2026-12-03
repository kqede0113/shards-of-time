# r23: 時代切り替えで、代表の物を分解して作り直す（NS_PolyDecompose）
#   代表 = 広場のまわりで、時代ごとにほぼ同じ場所に立っている灯り（過去の油灯・現代の街灯・未来の光る街灯）と、廃墟の結晶の塊
#   これらにタグ Showcase を付け、BP_EraShowcase（tools/unreal/finale_graphs/BP_EraShowcase.*.lisp）を 1 つ置く。
#   BP_EraShowcase は時代の変わり目を見張り、前の時代の Showcase を分解（Mode 0）、新しい時代の Showcase を隠して復元（Mode 1）し、1 秒後に見せる
#   時代の切り替えそのもの（BP_EraManager.ApplyEra）は変えない
#   カケラの結晶（タグ CrystalWall / VoiceCrystal）も Movable にする（BP_EraShowcase が、消えた瞬間に分解を出す）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_era_showcase.py
import math

import unreal

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
PICK = {"SM_Past_Lantern": 2400, "SM_Present_StreetLamp": 2400, "SM_Future_StreetLamp": 2400, "Crystal_Cluster_1737": 2000}
out = []
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    if any(str(t) in ("CrystalWall", "VoiceCrystal") for t in a.tags):
        # カケラの結晶（結晶壁・声の結晶）。進行役が地下へ移して消すが、Static だとプレイ中に動かず、その場に残っていた。
        # Movable にして消えるようにし、BP_EraShowcase が消えた瞬間に分解を出す
        a.modify()
        a.get_components_by_class(unreal.StaticMeshComponent)[0].set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
        out.append("kakera movable: %s" % lab)
    if lab == "EraShowcase":
        sub.destroy_actor(a)
        continue
    if lab in PICK and isinstance(a, unreal.StaticMeshActor):
        o, e = a.get_actor_bounds(False)
        if math.hypot(o.x, o.y) < PICK[lab]:
            a.modify()
            tags = list(a.tags)
            if unreal.Name("Showcase") not in tags:
                tags.append(unreal.Name("Showcase"))
                a.tags = tags
            a.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
            out.append("%s %s %s" % (lab, [str(t) for t in a.tags if str(t).startswith("Era_")], o))
s = sub.spawn_actor_from_class(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_EraShowcase.BP_EraShowcase_C"), unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
s.set_actor_label("EraShowcase")
s.set_folder_path("Slice")
unreal.EditorAssetLibrary.save_asset("/Game/ShardsOfTime/Blueprints/BP_EraShowcase", False)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
open(unreal.Paths.project_saved_dir() + "setup_era_showcase.txt", "w", encoding="utf-8").write("\n".join(out))
