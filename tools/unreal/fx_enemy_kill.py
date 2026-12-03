# r23: 撃破の分解を撮る用（プレイ中）。Saved/fx_enemy.txt の "敵の名前の一部 x y z" の敵を地上 (x, y, z) へ出して EnemyHit(9999) を呼ぶ
#   tools/unreal/fx_enemy_shot.sh から使う
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
key, x, y, z = open(os.path.join(unreal.Paths.project_saved_dir(), "fx_enemy.txt")).read().split()[:4]
cls = unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Enemy.BP_Enemy_C")
step = open(os.path.join(unreal.Paths.project_saved_dir(), "fx_enemy_step.txt")).read().strip()
if step == "place":
    # 撮るあいだは、始まりの演出（白いフェード）や進行を止める（walk_slope_bot.py と同じ）
    for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        n = d.get_class().get_name()
        if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector") or "Director" in [str(t) for t in d.tags]:
            d.set_actor_tick_enabled(False)
    unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
for a in unreal.GameplayStatics.get_all_actors_of_class(w, cls):
    if key in a.get_name():
        if step == "place":
            a.set_actor_location(unreal.Vector(float(x), float(y), float(z)), False, True)
            a.set_actor_tick_enabled(False)   # 撮るあいだは動かさない
        else:
            a.call_method("EnemyHit", (9999.0,))
        break
