# 番人戦の動きと予告を、毎コマ Saved/boss_anim_log.txt に書く（プレイ中に流す。秒数は Saved/boss_anim_log_secs.txt、無ければ 14 秒）
# 技（State 1 斬る / 2 突進 / 3 時の環）の経過時間、予告の円が出ているか、流れているモンタージュと位置、手の高さ、カエデとの距離
# Saved/boss_anim_freeze.txt に "技 秒"（例: 1 0.6）を書いておくと、その技のその時刻を過ぎた最初のコマで時間をほぼ止める
#   （写真を撮ったら tools/unreal/boss_anim_resume.py で戻す）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/boss_anim_log.py
import os
import unreal
SAVED = unreal.Paths.project_saved_dir()
try:
    secs = float(open(os.path.join(SAVED, "boss_anim_log_secs.txt")).read())
except Exception:
    secs = 14.0
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
boss = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C"))[0]
pl = unreal.GameplayStatics.get_player_character(w, 0)
mesh = boss.get_editor_property("mesh")
tel = [c for c in boss.get_components_by_class(unreal.StaticMeshComponent) if c.get_name().startswith("Telegraph")][0]
f = open(os.path.join(SAVED, "boss_anim_log.txt"), "w", encoding="utf-8")
st = {"t": 0.0, "h": None, "frozen": False}
try:
    fz = [float(v) for v in open(os.path.join(SAVED, "boss_anim_freeze.txt")).read().split()]
except Exception:
    fz = None


def tick(dt):
    st["t"] += dt
    try:
        ai = mesh.get_anim_instance()
    except Exception:   # プレイを止めて番人が消えたら、自分で外れる（r17: 外れずに毎コマ例外を出し、ログが 2GB になっていた）
        unreal.unregister_slate_post_tick_callback(st["h"])
        f.close()
        return
    m = ai.get_current_active_montage() if ai else None
    pos = ai.montage_get_position(m) if m else -1.0
    hr = mesh.get_socket_location("hand_r")
    d = (pl.get_actor_location() - boss.get_actor_location()).length()
    f.write("%.3f state=%d st=%.2f tel=%d mont=%s pos=%.2f handZ=%.0f dist=%.0f hp=%.0f\n" % (
        st["t"], boss.get_editor_property("State"), boss.get_editor_property("StateTime"), int(tel.is_visible()),
        m.get_name() if m else "-", pos, hr.z - boss.get_actor_location().z, d, pl.get_editor_property("HP")))
    if fz and not st["frozen"] and boss.get_editor_property("State") == int(fz[0]) and boss.get_editor_property("StateTime") >= fz[1]:
        unreal.GameplayStatics.set_global_time_dilation(w, 0.0001)
        st["frozen"] = True
        f.write("FROZEN\n")
    f.flush()
    if st["t"] > secs:
        unreal.unregister_slate_post_tick_callback(st["h"])
        f.close()


st["h"] = unreal.register_slate_post_tick_callback(tick)
import builtins
builtins._sot_boss_log = (tick, st)  # 消えないように持っておく
print("logging %.0f s" % secs)
