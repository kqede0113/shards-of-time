# r23: 動きの短い動画を撮る（プレイ中）。ゲームの時間を 1/10 にして、毎コマ画面（Shot）を保存する。
#   ゲームの時計で何秒ぶん撮れたかを Saved/fx_record.txt に書き、tools/unreal/fx_record.sh が ffmpeg で実時間の速さの mp4 にする
#   Saved/fx_record_cfg.txt: "<場面> <撮る秒数（ゲームの時計）>"。場面:
#     kill   … fx_enemy.txt の敵（fx_enemy_kill.py で地上に出しておく）を 0.4 秒で撃破（分解）
#     combo  … カエデを歩かせ、0.4 / 1.05 / 1.7 秒に攻撃（3 段コンボ）。カメラは横から
#     rin06  … そのまま撮る（カメラは cam.py で RIN-06 に向けておく）
#     vanish<タグ> … 0.3 秒に、そのタグの物を地下（z -90000）へ移す（進行役がカケラを取らせるときと同じ消し方。BP_EraShowcase の分解を撮る）
#     guard  … 過去の時代で、衛兵を 7m 先からカエデへ歩かせ（間合いで攻撃）、4.0 秒に被弾（30）、5.2 秒にやられ（とどめ）。カメラは斜め横から
#     umb / bat … 傘（現代）/ コウモリ（過去）を 6m 先からカエデへ進ませ、2.4 秒に被弾（10）。骨なしの敵の手続き的な動き（跳ね / 揺れ）を撮る
#     cloth … カエデを走らせて止め、逆へ走らせて止め、攻撃（Chiffon の髪とジャケットの裾の揺れを撮る）。カメラは斜め後ろから近く
#     feel … 戦闘の手触り（2026-12-05）: 過去で、衛兵をカエデの 1.6m 前に置き、0.4 / 1.05 / 1.7 秒に攻撃（当たりの光・ヒットストップ・揺れ・のけぞり）、
#              2.6 秒に左後ろへ回避（IA_Dodge を注入）。敵とカエデの位置、カエデの時間の伸び縮みを Saved/fx_feel.txt に書く。カメラは横から
#     idle … カエデの待機の見回し（AM_Kaede_IdleLook を 0.2 秒に流す）とまばたき（2026-12-05、見た目の確認）。カメラは先に kaede_cam.py で置いておく
#     era<N> … 0.3 秒に時代を N（0 過去 / 1 現代 / 2 未来 / 3 廃墟）へ切り替える（BP_EraShowcase の分解と作り直しを撮る）
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
import os as _os  # noqa: E402
exec(open(_os.path.join(_os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})  # オープニングを飛ばす
S = unreal.Paths.project_saved_dir()
scene, dur = open(os.path.join(S, "fx_record_cfg.txt")).read().split()[:2]
dur = float(dur)
pc = unreal.GameplayStatics.get_player_character(w, 0)
for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    n = d.get_class().get_name()
    if n.startswith("BP_FinaleDirector") or n.startswith("BP_SliceDirector") or "Director" in [str(t) for t in d.tags]:
        d.set_actor_tick_enabled(False)
unreal.GameplayStatics.get_player_camera_manager(w, 0).stop_camera_fade()
enemy = None
if scene == "kill":
    key = open(os.path.join(S, "fx_enemy.txt")).read().split()[0]
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Enemy.BP_Enemy_C")):
        if key in a.get_name():
            enemy = a
if scene == "guard":
    for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        if d.get_class().get_name().startswith("BP_EraManager"):
            d.call_method("SetEra", (0,))
    pc.set_actor_location(unreal.Vector(-2400, 0, 100), False, True)
    enemy = [a for a in unreal.GameplayStatics.get_all_actors_with_tag(w, "EnemyPast") if "Guard" in a.get_name()][0]
    enemy.set_actor_location(unreal.Vector(-1700, 0, 5), False, True)
    enemy.set_actor_hidden_in_game(False)
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=55.0))
if scene in ("umb", "bat"):
    era_i, tag, key = (1, "EnemyPresent", "Umbrella") if scene == "umb" else (0, "EnemyPast", "Bat")
    for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        if d.get_class().get_name().startswith("BP_EraManager"):
            d.call_method("SetEra", (era_i,))
    pc.set_actor_location(unreal.Vector(-2400, 0, 100), False, True)
    enemy = [a for a in unreal.GameplayStatics.get_all_actors_with_tag(w, tag) if key in a.get_name()][0]
    enemy.set_actor_location(unreal.Vector(-1800, 0, 15 if scene == "umb" else 5), False, True)
    enemy.set_actor_hidden_in_game(False)
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=55.0))
if scene == "cloth":
    for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        if d.get_class().get_name().startswith("BP_EraManager"):
            d.call_method("SetEra", (0,))   # 過去の広場（日なた）
    pc.set_actor_location(unreal.Vector(-2400, 0, 100), False, True)
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-6.0, yaw=100.0))
    for c in pc.get_components_by_class(unreal.SpringArmComponent):
        c.set_editor_property("target_arm_length", 230.0)
if scene == "feel":
    for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        if d.get_class().get_name().startswith("BP_EraManager"):
            d.call_method("SetEra", (0,))
    pc.set_actor_location(unreal.Vector(-2400, 0, 100), False, True)
    pc.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0), False)
    enemy = [a for a in unreal.GameplayStatics.get_all_actors_with_tag(w, "EnemyPast") if "Guard" in a.get_name()][0]
    enemy.set_actor_location(unreal.Vector(-2240, 0, 5), False, True)
    enemy.set_actor_hidden_in_game(False)
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-10.0, yaw=0.0))
    # カエデはカメラの向きに体を合わせるので、カメラの腕をコントローラーの向きから外し、横（カエデの右）から撮る。変更通知は出さない
    _NEVER = unreal.PropertyAccessChangeNotifyMode.NEVER
    for c in pc.get_components_by_class(unreal.SpringArmComponent):
        c.set_editor_property("use_pawn_control_rotation", False, _NEVER)
        c.set_editor_property("target_arm_length", 420.0, _NEVER)
        c.set_relative_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=90.0), False, True)
    iss = None
    for s_ in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        if isinstance(s_.get_outer(), unreal.LocalPlayer):
            iss = s_
    IA_DODGE = unreal.load_asset("/Game/ShardsOfTime/Input/IA_Dodge")
    FEEL = []
if scene == "combo":
    unreal.GameplayStatics.get_player_controller(w, 0).set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=125.0))
unreal.SystemLibrary.execute_console_command(w, "slomo 0.1")
st = {"t0": unreal.GameplayStatics.get_time_seconds(w), "n": 0, "hits": 0, "done": False}
HITS = [0.4, 1.05, 1.7]


def tick(dt):
    try:
        t = unreal.GameplayStatics.get_time_seconds(w) - st["t0"]
        if scene == "kill" and st["hits"] == 0 and t >= 0.4 and enemy:
            enemy.call_method("EnemyHit", (9999.0,))
            st["hits"] = 1
        if scene.startswith("era") and st["hits"] == 0 and t >= 0.3:
            for d in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
                if d.get_class().get_name().startswith("BP_EraManager"):
                    d.call_method("SetEra", (int(scene[3:]),))
            st["hits"] = 1
        if scene.startswith("vanish") and st["hits"] == 0 and t >= 0.3:
            for a in unreal.GameplayStatics.get_all_actors_with_tag(w, scene[6:]):
                a.set_actor_location(unreal.Vector(0, 0, -90000), False, True)
            st["hits"] = 1
        if scene in ("umb", "bat") and enemy and st["hits"] == 0 and t >= 2.4:
            enemy.call_method("EnemyHit", (10.0,))
            st["hits"] = 1
        if scene == "guard" and enemy:
            if st["hits"] == 0 and t >= 4.0:
                enemy.call_method("EnemyHit", (30.0,))
                st["hits"] = 1
            if st["hits"] == 1 and t >= 5.2:
                enemy.call_method("EnemyHit", (999.0,))
                st["hits"] = 2
        if scene == "combo":
            pc.add_movement_input(unreal.Vector(1, 0, 0), 0.45, False)
            if st["hits"] < 3 and t >= HITS[st["hits"]]:
                pc.call_method("DoAttack")
                st["hits"] += 1
        if scene == "feel":
            if st["hits"] < 3 and t >= HITS[st["hits"]]:
                pc.call_method("DoAttack")
                st["hits"] += 1
            if 2.55 < t < 2.9:
                pc.add_movement_input(unreal.Vector(-0.5, -1.0, 0), 1.0, False)
            if 2.6 <= t < 2.68 and iss is not None:
                iss.inject_input_vector_for_action(IA_DODGE, unreal.Vector(1, 0, 0), [], [])
            el, kl = enemy.get_actor_location(), pc.get_actor_location()
            FEEL.append("t %.3f enemy %.1f %.1f kaede %.1f %.1f kdil %.2f edil %.2f hp %.0f" % (t, el.x, el.y, kl.x, kl.y, pc.get_editor_property("custom_time_dilation"), enemy.get_editor_property("custom_time_dilation"), enemy.get_editor_property("HP")))
            if t >= dur:
                open(os.path.join(S, "fx_feel.txt"), "w").write(chr(10).join(FEEL))
        if scene == "idle" and st["hits"] == 0 and t >= 0.2:
            km = [c for c in pc.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "KaedeMesh"][0]
            km.get_anim_instance().montage_play(unreal.load_asset("/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/AM_Kaede_IdleLook"))
            st["hits"] = 1
        if scene == "cloth":
            if t < 1.4:
                pc.add_movement_input(unreal.Vector(1, 0, 0), 1.0, False)
            elif 2.3 < t < 3.5:
                pc.add_movement_input(unreal.Vector(-1, 0.3, 0), 1.0, False)
            if st["hits"] == 0 and t >= 4.3:
                pc.call_method("DoAttack")
                st["hits"] = 1
        unreal.SystemLibrary.execute_console_command(w, "Shot")
        st["n"] += 1
        if t >= dur:
            unreal.SystemLibrary.execute_console_command(w, "slomo 1")
            open(os.path.join(S, "fx_record.txt"), "w").write("%d %.3f" % (st["n"], t))
            unreal.unregister_slate_post_tick_callback(st["h"])
    except Exception as e:
        unreal.SystemLibrary.execute_console_command(w, "slomo 1")
        open(os.path.join(S, "fx_record.txt"), "w").write("ERR %r" % e)
        unreal.unregister_slate_post_tick_callback(st["h"])


st["h"] = unreal.register_slate_post_tick_callback(tick)
