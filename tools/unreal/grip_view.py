# プレイ中に、カメラをカエデの正面斜め前に回して、手に持った武器を見やすくする（開発用。Director は止める）
#   py "<repo>/tools/unreal/grip_view.py" <カメラの向き(度)> [past]
import sys, unreal
world = unreal.EditorLevelLibrary.get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": world})  # オープニングを飛ばす
pc = unreal.GameplayStatics.get_player_controller(world, 0)
pawn = unreal.GameplayStatics.get_player_character(world, 0)
yaw = float(sys.argv[1]) if len(sys.argv) > 1 else 150.0
past = len(sys.argv) > 2 and sys.argv[2] == "past"
for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
    n = a.get_class().get_name()
    if n.startswith("BP_SliceDirector"):
        a.set_actor_tick_enabled(False)
    if n.startswith("BP_EraManager"):
        a.call_method("SetEra", (0 if past else 1,))
r = pawn.get_actor_rotation()
pc.set_control_rotation(unreal.Rotator(roll=0, pitch=-10, yaw=r.yaw + yaw))
# 近くから見る
# 変更通知は出さない（出すとプレイ中でもブループリントの組み立て直しが走り、武器が手から外れて EraMgr も空になる）
NEVER = unreal.PropertyAccessChangeNotifyMode.NEVER
for arm in pawn.get_components_by_class(unreal.SpringArmComponent):
    arm.set_editor_property("target_arm_length", 110.0, NEVER)
    arm.set_editor_property("socket_offset", unreal.Vector(0, 0, -40), NEVER)
