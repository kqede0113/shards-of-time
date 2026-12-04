# 刻のカケラ: 通しプレイの自動確認（開発用、2026-12-05）
#   プレイ中（PIE）に、日常パートからエンディングまでを、プレイヤーの代わりに進める。
#   進行役 BP_StoryDirector の配列（SWait / SNum / STag ...）と今の状態を毎コマ読み、ステップの待ち方ごとに動く:
#     0 時間       … fast なら 1.2 秒（スクショを撮るなら撮ったあと）で先へ（StepTime を進める）
#     1 着く       … 目的地の近くの地面へ移す（地面は下向きのレイで探す。見つからなければ WARN）
#     2 調べる     … 近くへ移して E（EraManager.TryInteract）
#     3 倒す / 4 番人 / 8 番人の体力 … 敵の前へ移して左クリック（BP_Kaede.DoAttack）。倒せなければ時間切れでダメージを直接入れて WARN
#     5 選ぶ       … 設定の choices（ラベルごとに "E" か "click"、なければ default_choice）
#     6 ムービー   … fast なら 7 秒見てから最後へ飛ばす
#     7 負ける戦い … fast なら 8 秒戦ったあと体力を 30 に
#     廃墟では、出ている結晶（BigCrystal）を先に拾う（crystals が true のとき）
#   体力は負ける戦い以外では 50 を切ったら 100 に戻す（進み方を見るための確認なので）
#   最後のステップ（restart）で OpenLevel が掛かったら、最初（日常パート）に戻ったかを見て終わる
#
# 使い方（リポジトリ直下。エディタを 1 つだけ開き、プレイを始めてから）:
#   python tools/unreal/run_in_editor.py tools/unreal/test_story.py
#   設定は Saved/test_story_cfg.json（なければ既定 = 日常パートから真エンドまで）。例:
#     {"name": "defeat", "start": "e09_choice", "choices": {"e09_choice": "click"}}
#     {"name": "past", "start": "final_choice", "state": {"Crystals": 3, "GuardPast": 5, "GuardPresent": 2, "GuardFuture": 2}}
#   止める: {"stop": true} を書いて流し直す（PIE を止めても止まる）
#   ログ: Saved/test_story_<name>.txt（WARN と最後のまとめ）、スクショ: Saved/Screenshots/story_<日付>/<name>/
#     スクショはエディタの画面ごと（Shot showui、HUD も入る）。ゲームの所だけの切り出しは crop_story_shots.py（ふつうの python で）
#   エディタが後ろにあると 8fps に落ちるので、確認の間は「バックグラウンドで CPU を抑える」を切っておく（tmp の throttle.py）
import datetime
import json
import math
import os
import shutil
import sys
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib  # noqa: E402

import story_steps as SS  # noqa: E402
importlib.reload(SS)

SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
CFG_PATH = os.path.join(SAVED, "test_story_cfg.json")
DEFAULTS = {
    "name": "true",
    "start": None,
    "state": {},
    "choices": {"e09_choice": "E", "final_choice": "click"},
    "default_choice": "E",
    "fast": True,
    "shots": True,
    "crystals": True,
    "stop_at": None,
    "restart": True,
    "timeout": 1500.0,
}
BP = "/Game/ShardsOfTime/Blueprints/"
STORE_LIMIT = -60000.0   # これより下はしまってある物

# 撮るステップ（ラベル → 撮るまでの秒）
SHOTS = {
    "e02": 7.0, "wake": 1.2, "loss": 3.0, "past": 2.0, "e19": 1.5, "d1": 2.0, "past_boss": 3.5, "present": 2.0,
    "e20": 1.5, "d4": 2.0, "d4_choice": 1.5, "d5": 2.0, "d6": 2.0, "present_boss": 3.5, "future": 2.0, "e22": 1.5, "d7": 2.0, "wall": 2.0, "hall": 1.5,
    "hall_fight": 3.5, "e09": 1.5, "e09_choice": 1.5, "spare": 1.2, "ruins": 2.0, "voice": 1.5, "d10": 2.0,
    "record": 2.0, "e12": 1.5, "d11": 2.0, "bell1": 2.0, "bell3": 2.0, "top": 1.8, "final1": 3.5, "final2": 3.5,
    "final_end": 1.5, "final_choice": 1.5, "stop": 1.5, "true": 1.5, "defeat": 1.5, "era_past": 2.0,
    "era_present": 2.0, "era_future": 2.0, "end_defeat": 4.0, "end_stop": 4.0, "end_past": 4.0, "end_present": 4.0,
    "end_future": 4.0, "end_true": 4.0,
}
# ラベルのないステップで撮りたいもの（番号のずれに強いよう、ラベル + 何番目かで書く）
SHOTS_REL = {("past", 2): ("past_enemies", 1.5), ("d1", 3): ("d1_choice", 1.5), ("true", 1): ("true_bell", 2.5),
             ("present", 2): ("present_enemies", 1.5),
             ("e09", 1): ("e09_mask", 1.2), ("d10", 1): ("d10_marker", 1.5), ("e19", 0): None}


def load_cfg():
    c = dict(DEFAULTS)
    if os.path.exists(CFG_PATH):
        with open(CFG_PATH, encoding="utf-8") as fh:
            c.update(json.load(fh))
    return c


# ------------------------------------------------------------------ 前の実行を止める
old = getattr(unreal, "_story_test", None)
if old and old.get("h") is not None:
    try:
        unreal.unregister_slate_post_tick_callback(old["h"])
    except Exception:
        pass
    unreal._story_test = None

CFG = load_cfg()
if CFG.get("stop"):
    print("stopped")
    raise SystemExit

ROWS, IDX = SS.resolve()
LABEL = {v: k for k, v in IDX.items()}
SHOT_AT = {}
for k, sec in SHOTS.items():
    if k in IDX:
        SHOT_AT[IDX[k]] = (k, sec)
for (k, off), v in SHOTS_REL.items():
    if v and k in IDX:
        SHOT_AT[IDX[k] + off] = v

DAY = datetime.date.today().strftime("%Y%m%d")
SHOT_DIR = os.path.join(SAVED, "Screenshots", "story_%s" % DAY, CFG["name"])
if CFG["shots"] and os.path.isdir(SHOT_DIR):
    shutil.rmtree(SHOT_DIR)
os.makedirs(SHOT_DIR, exist_ok=True)
LOG_PATH = os.path.join(SAVED, "test_story_%s.txt" % CFG["name"])
SRC_DIRS = [os.path.join(SAVED, "Screenshots", "WindowsEditor"), os.path.join(SAVED, "Screenshots", "Windows")]

S = {
    "h": None, "phase": "boot", "t0": time.time(), "world": None, "phase_t": time.time(),
    "step": None, "entered_at": 0.0, "acted": {}, "last_atk": 0.0, "last_e": 0.0, "last_place": 0.0,
    "shot": None, "shot_done": set(), "shot_n": 0, "warn": [], "steps": [], "fps": [], "hitch": [],
    "no_fps_until": 0.0, "minhp": 100.0, "fight_t": 0.0, "fallback": 0, "errors": 0, "crystal_goal": None,
    "seen": [], "last_status": 0.0, "done": False,
}
unreal._story_test = S
with open(LOG_PATH, "w", encoding="utf-8") as fh:
    fh.write("test_story %s cfg=%s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), json.dumps(CFG, ensure_ascii=False)))


def log(msg):
    line = "[%6.1f] %s" % (time.time() - S["t0"], msg)
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def warn(msg):
    S["warn"].append(msg)
    log("WARN " + msg)


# ------------------------------------------------------------------ 世界とアクタ
def world():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if w is None:
        for wd in unreal.ObjectIterator(unreal.World):
            if wd.get_name() != "Default__World" and unreal.GameplayStatics.get_player_character(wd, 0):
                w = wd
    return w


def cls(n):
    return unreal.load_class(None, BP + "%s.%s_C" % (n, n))


C_DIR, C_SLICE, C_ERA, C_MOVIE = cls("BP_StoryDirector"), cls("BP_SliceDirector"), cls("BP_EraManager"), cls("BP_EventMovie")


def actor_of(w, c):
    return unreal.GameplayStatics.get_actor_of_class(w, c)


def tagged(w, tag):
    if not tag or tag == "None":
        return []
    return list(unreal.GameplayStatics.get_all_actors_with_tag(w, unreal.Name(tag)))


def gp(o, k):
    return o.get_editor_property(k)


def is_dead(a):
    try:
        return bool(gp(a, "Dead"))
    except Exception:
        return False


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def ground(w, x, y, z, ignore):
    """(x, y) の z 付近の地面の高さ。上から下へレイを飛ばす。始点が物の中なら、もっと上から"""
    for up in (300.0, 1200.0, 3000.0):
        r = unreal.SystemLibrary.line_trace_single(w, V(x, y, z + up), V(x, y, z - 5000.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                   False, ignore, unreal.DrawDebugTrace.NONE, True)
        hit = r[0] if isinstance(r, tuple) else r
        if hit is None:
            continue
        t = hit.to_tuple()
        if t[0] and t[2] > 0.001:
            return t[4].z
    return None


def face(pl, pc, target, aim_z=0.0):
    me = pl.get_actor_location()
    dx, dy, dz = target.x - me.x, target.y - me.y, target.z - (me.z + aim_z)
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, max(1.0, math.hypot(dx, dy))))
    pl.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), True)
    if pc:
        pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def place_near(w, pl, pc, target, dist, why):
    """target のそばの地面へプレイヤーを移す（いまの位置の側から dist だけ手前）"""
    me = pl.get_actor_location()
    dx, dy = me.x - target.x, me.y - target.y
    d = math.hypot(dx, dy)
    ux, uy = (dx / d, dy / d) if d > 1.0 else (-1.0, 0.0)
    best = None
    for k in range(8):   # 手前が壁なら、まわりを回って探す
        a = math.atan2(uy, ux) + k * math.pi / 4.0
        px, py = target.x + math.cos(a) * dist, target.y + math.sin(a) * dist
        gz = ground(w, px, py, target.z, [pl])
        if gz is not None and abs(gz - target.z) < 600.0:
            best = (px, py, gz)
            break
    if best is None:
        gz = ground(w, target.x, target.y, target.z, [pl])
        if gz is None:
            warn("%s: 地面が見つからない（%.0f, %.0f, %.0f）。その高さへ置く" % (why, target.x, target.y, target.z))
            gz = target.z
        best = (target.x, target.y, gz)
    pl.set_actor_location(V(best[0], best[1], best[2] + 100.0), False, True)
    face(pl, pc, target)
    S["no_fps_until"] = time.time() + 0.6
    return best


# ------------------------------------------------------------------ スクショ（エディタの画面ごと撮って、ゲームの所だけ切り出す）
def files_now():
    out = {}
    for dd in SRC_DIRS:
        if os.path.isdir(dd):
            for f in os.listdir(dd):
                if f.lower().endswith(".png"):
                    p = os.path.join(dd, f)
                    out[p] = os.path.getmtime(p)
    return out


def shot_start(label):
    S["shot_n"] += 1
    S["shot"] = {"label": label, "before": files_now(), "t": time.time(), "sent": False, "size": -1, "stable": 0}


def shot_poll(w):
    sh = S["shot"]
    if not sh["sent"]:
        unreal.SystemLibrary.execute_console_command(w, "Shot showui")
        sh["sent"] = True
        sh["t"] = time.time()
        S["no_fps_until"] = time.time() + 0.6
        return False
    now = files_now()
    new = [p for p, m in now.items() if p not in sh["before"] or m > sh["before"][p]]
    if new:
        f = max(new, key=lambda p: now[p])
        size = os.path.getsize(f)
        if size == sh["size"] and size > 0:
            sh["stable"] += 1
        sh["size"] = size
        if sh["stable"] >= 2:
            dst = os.path.join(SHOT_DIR, "%02d_%s.png" % (S["shot_n"], sh["label"]))
            shutil.move(f, dst)
            log("shot %s" % os.path.basename(dst))
            S["shot"] = None
            return True
    if time.time() - sh["t"] > 12.0:
        warn("スクショが出てこない: %s" % sh["label"])
        S["shot"] = None
        return True
    return False


# ------------------------------------------------------------------ 状態の読み出し
def state(w, d, em, pl):
    hud = gp(d, "HUD")

    def txt(k):
        try:
            return str(gp(hud, k).get_text())
        except Exception:
            return ""
    l = pl.get_actor_location()
    return {
        "step": gp(d, "Step"), "t": gp(d, "StepTime"), "entered": gp(d, "Entered"), "wait": gp(d, "CurWait"),
        "era": gp(em, "CurrentEra"), "hp": gp(pl, "HP"), "loc": (l.x, l.y, l.z), "obj": txt("ObjectiveText"),
        "sub": txt("SubtitleText"), "eratext": txt("EraText"), "hint": txt("HintText"),
        "crystals": gp(d, "Crystals"), "recovered": gp(d, "Recovered"),
        "guard": (gp(d, "GuardPast"), gp(d, "GuardPresent"), gp(d, "GuardFuture")),
    }


def finish(reason):
    if S["done"]:
        return
    S["done"] = True
    try:
        unreal.unregister_slate_post_tick_callback(S["h"])
    except Exception:
        pass
    try:
        if S.get("msg_off") and world():
            unreal.SystemLibrary.execute_console_command(world(), "EnableAllScreenMessages")
    except Exception:
        pass
    f = sorted(S["fps"])
    n = len(f)
    lines = ["", "==== まとめ (%s) ====" % reason, "steps seen: %d / %d" % (len(set(S["seen"])), len(ROWS)),
             "path: %s" % " > ".join(LABEL.get(s, str(s)) for s in S["seen"] if s in LABEL)]
    if n:
        avg = n / sum(f)
        low = 1.0 / f[int(n * 0.99)] if n > 10 else 0.0
        lines.append("fps: avg %.1f / 1%% low %.1f / frames %d（移動・スクショ直後の 0.6 秒は除く）" % (avg, low, n))
        under = [h for h in S["hitch"]]
        lines.append("60fps を下回ったコマ: %d（%s）" % (len(under), ", ".join("%s %.0fms" % (a, b) for a, b in under[:12])))
    lines.append("player min HP (負ける戦い以外): %.0f / ダメージを直接入れた数: %d" % (S["minhp"], S["fallback"]))
    lines.append("WARN %d 件" % len(S["warn"]))
    lines += ["  - " + x for x in S["warn"]]
    lines.append("time: %.0f 秒" % (time.time() - S["t0"]))
    for x in lines:
        log(x)


# ------------------------------------------------------------------ 1 コマごと
def tick(dt):
    try:
        _tick(dt)
        S["errors"] = 0
    except Exception:
        S["errors"] += 1
        log("ERROR " + traceback.format_exc().replace("\n", " | "))
        if S["errors"] > 20:
            finish("errors")


def _tick(dt):
    now = time.time()
    if S["done"]:
        return
    if now - S["t0"] > CFG["timeout"]:
        finish("timeout")
        return
    w = world()
    if w is None:
        S.setdefault("none_since", now)
        if S["phase"] != "boot" and now - S["none_since"] > 20.0:
            finish("PIE stopped")
        return
    S.pop("none_since", None)
    if S["world"] is not None and w != S["world"] and S["phase"] == "story":
        S["phase"] = "restart"
        S["phase_t"] = now
        log("world changed (OpenLevel)")
    S["world"] = w
    # fps（移動とスクショの直後は除く）
    if S["phase"] in ("slice", "story") and now > S["no_fps_until"] and dt > 0:
        S["fps"].append(dt)
        if dt > 1.0 / 60.0 + 0.002:
            S["hitch"].append((LABEL.get(S["step"], str(S["step"])), dt * 1000.0))

    d, sd, em = actor_of(w, C_DIR), actor_of(w, C_SLICE), actor_of(w, C_ERA)
    pl = unreal.GameplayStatics.get_player_character(w, 0)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    if not (d and sd and em and pl):
        return

    if S["shot"] is not None:
        shot_poll(w)
        return

    ph = S["phase"]
    if ph == "boot":
        if not S.get("msg_off"):
            unreal.SystemLibrary.execute_console_command(w, "DisableAllScreenMessages")
            S["msg_off"] = True
        for m in unreal.GameplayStatics.get_all_actors_of_class(w, C_MOVIE):
            m.call_method("SkipMovie")
        if now - S["phase_t"] > 2.0:
            if CFG["start"] is not None:
                st = CFG["start"]
                si = IDX[st] if isinstance(st, str) else int(st)
                for k, v in CFG["state"].items():
                    d.set_editor_property(k, v)
                d.set_editor_property("Step", si)
                sd.set_editor_property("Stage", 2)
                log("start at %s (%d) state=%s" % (st, si, CFG["state"]))
                S["phase"] = "story"
            else:
                S["phase"] = "slice"
                S["slice_i"] = 0
            S["phase_t"] = now
        return

    if ph == "slice":
        stage = gp(sd, "Stage")
        tgt = [(-9000.0, 0.0, 120.0), (-3000.0, 0.0, 120.0)]
        if gp(d, "Active"):
            log("director took over at slice stage %d" % stage)
            S["phase"] = "story"
            return
        # 日常パートの始め（街）と、広場の手前を撮ってから進める
        for key, st_, nm in (("slice0", 0, "daily_street"), ("slice1", 1, "daily_plaza")):
            if CFG["shots"] and stage == st_ and key not in S["shot_done"]:
                if now - S["last_place"] > 2.0 and now - S["phase_t"] > 2.0:
                    S["shot_done"].add(key)
                    shot_start(nm)
                return
        i = min(stage, 1)
        if now - S["last_place"] > 1.0:
            x, y, z = tgt[i]
            pl.set_actor_location(V(x, y, z), False, True)
            S["last_place"] = now
            S["no_fps_until"] = now + 0.6
            log("slice stage %d -> move to x=%.0f" % (stage, x))
        return

    if ph == "restart":
        if now - S["phase_t"] < 3.0:
            return
        stage = gp(sd, "Stage")
        ok = (not gp(d, "Active")) and stage <= 1
        log("after restart: slice stage=%d director active=%s step=%d -> %s" % (stage, gp(d, "Active"), gp(d, "Step"), "OK" if ok else "NG"))
        if not ok:
            warn("最初に戻っていない（stage %d）" % stage)
        if CFG["shots"]:
            shot_start("restart")
            S["phase"] = "restart_shot"
            return
        finish("restart")
        return
    if ph == "restart_shot":
        finish("restart")
        return

    # ---------------------------------------------------------------- story
    st = state(w, d, em, pl)
    s = st["step"]
    if not st["entered"]:
        return
    if s != S["step"]:
        S["step"] = s
        S["entered_at"] = now
        S["acted"] = {}
        S["fight_t"] = 0.0
        S["seen"].append(s)
        S["steps"].append((s, now))
        log("step %3d %-13s w=%d era=%d hp=%.0f at (%.0f, %.0f, %.0f) | %s | %s | %s | 結晶 %d 返した %d 守った %s" % (
            s, LABEL.get(s, ""), st["wait"], st["era"], st["hp"], st["loc"][0], st["loc"][1], st["loc"][2],
            st["obj"], st["sub"], st["eratext"], st["crystals"], st["recovered"], st["guard"]))
        if CFG["stop_at"] is not None and (s == CFG["stop_at"] or LABEL.get(s) == CFG["stop_at"]):
            finish("stop_at")
            return
        # 戦いで敵へ向けたカメラの上下の角度が残っていたら戻す（人なら自分で戻す所。スクショが真下から見上げにならないように）
        #   移動（tele）のあるステップは、進行役が角度を決めているので触らない
        rw = ROWS[s] if s < len(ROWS) else None
        if st["wait"] not in (3, 4, 8) and pc and rw and rw["tele"][2] <= -99999.0:
            r = pc.get_control_rotation()
            p = r.pitch - 360.0 if r.pitch > 180.0 else r.pitch
            if p > 15.0 or p < -30.0:
                pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=-8.0, yaw=r.yaw))
    el = now - S["entered_at"]
    row = ROWS[s] if s < len(ROWS) else None
    w_ = st["wait"]
    n = row["num"] if row else 0.0
    label = LABEL.get(s, "")

    # 体力（負ける戦い以外）
    if w_ != 7:
        S["minhp"] = min(S["minhp"], st["hp"])
        if st["hp"] < 50.0:
            pl.set_editor_property("HP", 100.0)

    # スクショ
    if CFG["shots"] and s in SHOT_AT and s not in S["shot_done"]:
        nm, sec = SHOT_AT[s]
        if w_ in (3, 4, 8) and not S["acted"].get("near"):
            pass   # 戦いは敵のそばへ行ってから
        elif el >= sec:
            S["shot_done"].add(s)
            shot_start(nm)
            return
        elif w_ in (0, 5, 6, 7) or el < sec:
            return   # 撮るまで待つ

    # 最後
    if label == "restart":
        if not CFG["restart"]:
            finish("end")
        return

    # 廃墟の結晶を拾う（出ているものが近くにあれば先に）
    if CFG["crystals"] and st["era"] == 3 and w_ in (1, 2) and gp(em, "RuinsUnlocked"):
        gave = S.setdefault("crystal_gave_up", set())
        live = [a for a in tagged(w, "BigCrystal") if a.get_actor_location().z > STORE_LIMIT and a.get_name() not in gave]
        if live:
            goal = live[0]
            if now - S["last_e"] > 0.5:
                gl = goal.get_actor_location()
                place_near(w, pl, pc, gl, 150.0, "結晶 %s" % goal.get_name())
                em.call_method("TryInteract", (pl.get_actor_location(),))
                S["last_e"] = now
                tries = S.setdefault("crystal_tries", {})
                tries[goal.get_name()] = tries.get(goal.get_name(), 0) + 1
                if tries[goal.get_name()] > 12:
                    gave.add(goal.get_name())
                    warn("結晶が拾えない: %s at (%.0f, %.0f, %.0f)" % (goal.get_name(), gl.x, gl.y, gl.z))
            return

    if w_ == 0:
        if CFG["fast"] and el > 1.2 and st["t"] < n - 0.05:
            d.set_editor_property("StepTime", n - 0.02)
    elif w_ in (1, 2):
        if not S["acted"].get("placed") or (now - S["last_place"] > 3.0):
            tl = gp(d, "TargetLoc")
            # TargetLoc はタグのアクタの位置（歪みの印なら光の柱の中ほど = 1200 上）。進行役は 2D の距離で見るので、
            # 地面を探す高さはステップの pos の z を使う（柱の高さで探すと、部屋の屋根の上に乗ってしまう）
            pz = row["pos"][2] if row else tl.z
            dist = min(150.0, max(60.0, n * 0.4))
            gpos = place_near(w, pl, pc, V(tl.x, tl.y, pz), dist, "%s %s" % (label or s, "着く" if w_ == 1 else "調べる"))
            S["acted"]["placed"] = True
            S["last_place"] = now
            if abs(gpos[2] - pz) > 400.0:
                warn("step %d %s: 目的地 z %.0f と地面 z %.0f が離れている" % (s, label, pz, gpos[2]))
            return
        if w_ == 2 and now - S["last_e"] > 0.6:
            em.call_method("TryInteract", (pl.get_actor_location(),))
            S["last_e"] = now
        if el > 20.0 and not S["acted"].get("slow"):
            S["acted"]["slow"] = True
            warn("step %d %s: 20 秒たっても進まない（w=%d, 目的地 %s, いま %s, era %d / 要る %d）" % (
                s, label, w_, gp(d, "TargetLoc"), st["loc"], st["era"], gp(d, "CurEraReq")))
    elif w_ in (3, 4, 8):
        if w_ == 3:
            foes = [a for a in tagged(w, gp(d, "CurTag")) if a.get_actor_location().z > STORE_LIMIT and not is_dead(a)]
            if not foes and el > 1.5 and not S["acted"].get("none"):
                S["acted"]["none"] = True
                left = [a for a in tagged(w, gp(d, "CurTag")) if a.get_actor_location().z < STORE_LIMIT]
                if left:
                    warn("step %d %s: %s の敵がしまわれたまま %d 体" % (s, label, gp(d, "CurTag"), len(left)))
        else:
            b = gp(d, "Boss")
            foes = [b] if b and not gp(b, "Dead") else []
            if w_ in (4, 8) and el < 1.7:
                return   # 番人が動き出すまで
        if not foes:
            return
        me = pl.get_actor_location()
        foe = min(foes, key=lambda a: (a.get_actor_location() - me).length())
        S["fight_t"] += dt
        limit = 30.0 if w_ == 3 else 60.0
        if S["fight_t"] > limit:
            for a in foes:
                unreal.GameplayStatics.apply_damage(a, 100000.0, None, None, None)
            S["fallback"] += 1
            warn("step %d %s: %.0f 秒で倒しきれず、ダメージを直接入れた（%s）" % (s, label, limit, foe.get_name()))
            S["fight_t"] = -1000.0
            return
        if now - S["last_atk"] > 0.45:
            fl = foe.get_actor_location()
            gun = st["era"] == 1
            place_near(w, pl, pc, fl, 420.0 if gun else 150.0, "%s 戦い" % (label or s))
            face(pl, pc, fl, 60.0 if gun else 0.0)
            S["acted"]["near"] = True
            pl.call_method("DoAttack")
            S["last_atk"] = now
    elif w_ == 5:
        if el > 1.3 and not S["acted"].get("chose"):
            c = CFG["choices"].get(label, CFG["default_choice"])
            if c == "click":
                pl.call_method("DoAttack")
            else:
                em.call_method("TryInteract", (pl.get_actor_location(),))
            S["acted"]["chose"] = True
            log("  choose %s" % c)
        if el > 6.0 and not S["acted"].get("slow"):
            S["acted"]["slow"] = True
            warn("step %d %s: 選んでも進まない" % (s, label))
    elif w_ == 6:
        sp = gp(d, "SeqPlayer")
        if CFG["fast"] and el > 1.0 and sp and sp.is_playing() and not S["acted"].get("skip"):
            sp.go_to_end_and_stop()
            S["acted"]["skip"] = True
            log("  movie skipped at %.1f s" % el)
        if el > 60.0 and not S["acted"].get("slow"):
            S["acted"]["slow"] = True
            warn("step %d: ムービーが終わらない" % s)
    elif w_ == 7:
        S["acted"]["minhp"] = min(S["acted"].get("minhp", 100.0), st["hp"])
        if CFG["fast"] and el > 8.0 and st["hp"] > 35.0 and not S["acted"].get("lose"):
            S["acted"]["lose"] = True
            log("  lose fight: 8 秒で体力 %.0f まで（番人の攻撃）。体力を 30 にする" % S["acted"]["minhp"])
            pl.set_editor_property("HP", 30.0)
    # 進まないステップの見張り
    if el > 90.0 and not S["acted"].get("stuck"):
        S["acted"]["stuck"] = True
        warn("step %d %s (w=%d) が 90 秒たっても終わらない" % (s, label, w_))


S["h"] = unreal.register_slate_post_tick_callback(tick)
log("driver registered")
print("test_story started: %s" % CFG["name"])
