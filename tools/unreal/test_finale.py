# 試作の後半をプレイ中に自動で進めて確かめる（開発用。test_flow.py の後半版）
#   py "<repo>/tools/unreal/test_finale.py" <step>
# step:
#   finale   … 前半を飛ばして、未来の塔広場で目覚めたところから始める
#   side     … 時報機の間で、番人を横から見る位置へ
#   rin      … RIN-06 の前へ
#   crystal  … 結晶壁の前へ行き、E を押したことにする
#   door     … 塔の扉の前へ
#   hit N    … 番人に N ダメージ
#   kill     … 番人を倒す
#   die      … カエデに 999 ダメージ（番人戦で倒れたときのやり直しを確かめる）
#   state    … 状態を書くだけ
# 結果は Saved/test_finale.txt に足していく
import os
import sys
import unreal

argv = sys.argv[1:]
if not argv:  # run_in_editor.py から流すときは Saved/test_finale_step.txt に手順を書いておく
    _p = os.path.join(unreal.Paths.project_saved_dir(), "test_finale_step.txt")
    argv = open(_p, encoding="utf-8").read().split() if os.path.exists(_p) else []
step = argv[0] if argv else "state"
world = unreal.EditorLevelLibrary.get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": world})  # オープニングを飛ばす
out = ["step=" + " ".join(argv)]


def one(path):
    cls = unreal.load_class(None, path)
    r = unreal.GameplayStatics.get_all_actors_of_class(world, cls)
    return r[0] if r else None


pc = unreal.GameplayStatics.get_player_character(world, 0)
em = one("/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C")
sd = one("/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C")
fd = one("/Game/ShardsOfTime/Blueprints/BP_FinaleDirector.BP_FinaleDirector_C")
boss = one("/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C")

if False:
    pass
elif step == "finale":  # 前半を飛ばして、未来の塔広場で目覚めたところ（Stage 2）から
    sd.set_actor_tick_enabled(False)
    em.call_method("SetEra", (2,))
    em.set_editor_property("bCanSwitchEra", True)
    pc.set_actor_location(unreal.Vector(-2600, 0, 120), False, True)
    fd.set_editor_property("Stage", 2)
    fd.set_editor_property("StageTime", 0.0)
elif step == "side":  # 時報機の間で、番人を横から見る位置へ
    import math
    bl = boss.get_actor_location()
    px, py = bl.x + 520.0, bl.y + 520.0
    pc.set_actor_location(unreal.Vector(px, py, -19900), False, True)
    yaw = math.degrees(math.atan2(bl.y - py, bl.x - px))
    unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=yaw + 18.0))  # 真ん中だとカエデに隠れる
elif step == "choice":  # 番人に勝ったあとの選択の場面へ飛ぶ（finale のあとに使う）
    fd.set_editor_property("Stage", 8)
    fd.set_editor_property("StageTime", 0.0)
elif step == "spare":  # 選択で E（見逃す）
    em.call_method("TryInteract", (pc.get_actor_location(),))
elif step == "finish":  # 選択で左クリック（とどめ）
    pc.call_method("DoAttack")
elif step == "voice":  # 廃墟: 声の結晶（塔の前 -15m, -7m。マップ設計.md）の横へ行き、E で調べる
    pc.set_actor_location(unreal.Vector(-1300, -700, 120), False, True)
    em.call_method("TryInteract", (unreal.Vector(-1300, -700, 120),))
elif step == "q":  # Q（時代を渡る）
    em.call_method("SwitchEra")
elif step == "look":  # 廃墟の通りを、塔を背にして南へ見る位置
    pc.set_actor_location(unreal.Vector(-2900, 250, 120), False, True)
    unreal.GameplayStatics.get_player_controller(world, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-4.0, yaw=float(argv[1]) if len(argv) > 1 else 180.0))
elif step == "rin":
    pc.set_actor_location(unreal.Vector(-1950, 300, 120), False, True)
elif step == "crystal":
    pc.set_actor_location(unreal.Vector(-1450, 0, 120), False, True)
    em.call_method("TryInteract", (unreal.Vector(-1450, 0, 120),))
elif step == "door":
    pc.set_actor_location(unreal.Vector(-1100, 0, 120), False, True)
elif step == "hit":
    unreal.GameplayStatics.apply_damage(boss, float(argv[1]) if len(argv) > 1 else 100.0, None, pc, None)
elif step == "kill":
    unreal.GameplayStatics.apply_damage(boss, 5000.0, None, pc, None)
elif step == "die":
    unreal.GameplayStatics.apply_damage(pc, 999.0, None, None, None)

out.append("slice stage=%s t=%.1f tick=%s" % (sd.get_editor_property("Stage"), sd.get_editor_property("StageTime"), sd.is_actor_tick_enabled()))
out.append("finale stage=%s t=%.1f interact=%s/%s" % (fd.get_editor_property("Stage"), fd.get_editor_property("StageTime"),
                                                    em.get_editor_property("InteractCount"), fd.get_editor_property("LastInteract")))
out.append("era=%s can=%s ruins=%s attack=%s/%s" % (em.get_editor_property("CurrentEra"), em.get_editor_property("bCanSwitchEra"),
                                                   em.get_editor_property("RuinsUnlocked"), em.get_editor_property("AttackCount"), fd.get_editor_property("LastAttack")))
if boss:
    out.append("boss active=%s dead=%s hp=%.0f state=%s loc=%s" % (boss.get_editor_property("Active"), boss.get_editor_property("Dead"),
                                                                 boss.get_editor_property("HP"), boss.get_editor_property("State"), boss.get_actor_location()))
hud = sd.get_editor_property("HUD")
if hud:
    out.append("obj: %s" % hud.get_editor_property("ObjectiveText").get_text())
    out.append("sub: %s" % hud.get_editor_property("SubtitleText").get_text())
    out.append("era: %s" % hud.get_editor_property("EraText").get_text())
out.append("player %s hp=%s" % (pc.get_actor_location(), pc.get_editor_property("HP")))
with open(os.path.join(unreal.Paths.project_saved_dir(), "test_finale.txt"), "a", encoding="utf-8") as f:
    f.write("\n".join(str(x) for x in out) + "\n---\n")
print("\n".join(str(x) for x in out))
