# 試作の流れをプレイ中に自動で進めて確かめる（開発用）
#   py "<repo>/tools/unreal/test_flow.py" <step>
# step: street / plaza / rin / killpast / switch / killpresent / plant / climb / state
import os
import sys
import unreal

step = sys.argv[1] if len(sys.argv) > 1 else "state"
world = unreal.EditorLevelLibrary.get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": world})  # オープニングを飛ばす
out = ["step=" + step]


def actors_with_tag(tag):
    return unreal.GameplayStatics.get_all_actors_with_tag(world, tag)


def era_mgr():
    cls = unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C")
    return unreal.GameplayStatics.get_all_actors_of_class(world, cls)[0]


pc = unreal.GameplayStatics.get_player_character(world, 0)
em = era_mgr()

if step == "street":
    pc.set_actor_location(unreal.Vector(-9000, 0, 120), False, True)
elif step == "plaza":
    pc.set_actor_location(unreal.Vector(-3000, 0, 120), False, True)
elif step == "rin":
    pc.set_actor_location(unreal.Vector(-1550, 900, 120), False, True)
elif step == "killpast":
    for e in actors_with_tag("EnemyPast"):
        unreal.GameplayStatics.apply_damage(e, 1000.0, None, None, None)
elif step == "switch":
    em.call_method("SwitchEra")
elif step == "killpresent":
    for e in actors_with_tag("EnemyPresent"):
        unreal.GameplayStatics.apply_damage(e, 1000.0, None, None, None)
elif step == "plant":
    pc.set_actor_location(unreal.Vector(-200, -1300, 120), False, True)
    em.call_method("TryInteract", (unreal.Vector(-200, -1300, 120),))
elif step == "climb":
    pc.set_actor_location(unreal.Vector(0, 0, 620), False, True)

dcls = unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C")
d = unreal.GameplayStatics.get_all_actors_of_class(world, dcls)[0]
out.append("stage=%s t=%.1f era=%s can=%s planted=%s" % (d.get_editor_property("Stage"), d.get_editor_property("StageTime"),
                                                          em.get_editor_property("CurrentEra"), em.get_editor_property("bCanSwitchEra"),
                                                          em.get_editor_property("bSaplingPlanted")))
out.append("enemies past=%d present=%d" % (len(actors_with_tag("EnemyPast")), len(actors_with_tag("EnemyPresent"))))
for e in actors_with_tag("Enemy"):
    out.append("  %s z=%.0f hidden=%s" % (e.get_actor_label() if hasattr(e, "get_actor_label") else e.get_name(), e.get_actor_location().z, e.get_editor_property("bHidden")))
hud = d.get_editor_property("HUD")
if hud:
    out.append("obj: %s" % hud.get_editor_property("ObjectiveText").get_text())
    out.append("sub: %s" % hud.get_editor_property("SubtitleText").get_text())
out.append("player %s" % pc.get_actor_location())
with open(os.path.join(unreal.Paths.project_saved_dir(), "test_flow.txt"), "a", encoding="utf-8") as f:
    f.write("\n".join(str(x) for x in out) + "\n---\n")
