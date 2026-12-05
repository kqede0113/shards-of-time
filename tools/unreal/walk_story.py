# 刻のカケラ: 歩き確認（開発用、2026-12-05）
#   プレイ中（PIE）に、プレイヤーの入力だけで、日常パートから真エンドまでを進める。人が歩いて遊べるかを見るため
#     - 入力は Enhanced Input の注入: IA_Move（左スティック = 歩く・走る）/ IA_Look（右スティック = 視点）/ IA_Jump / IA_Interact（E）/ IA_Attack（左クリック）
#     - 目的地へのワープはしない。進行役（BP_StoryDirector）が章や場面の始めに移すのはゲームの流れなので、そのまま
#     - 字幕・ムービー（オープニング、E02）は早送りしない。体力も戻さない
#     - 道は walk_nav.py（今の時代の当たり判定を調べる格子の A*）で探し、カメラを向けながら歩く。敵には近づいて攻撃、番人の予告はよける
#   記録（Saved/Screenshots/story_<日付>/walk/<name>/。日付は設定の day、なければ今日。2026-12-05 の確認は story_20261205）:
#     log.txt   … ステップごとの記録、詰まった所・届かない所（ステップ名と座標）、章ごとの時間、まとめ
#     events.json / trail.csv（歩いた跡、0.25 秒ごと）/ shots/（章の始め、詰まった所、歩いているあいだ 40 秒ごと）
#   rescue が true の回は、歩いて着けないとき「RESCUE（テストのワープ）」の印を付けて目的地のそばへ移し、その先も調べる。
#   最後の確かめは rescue を false にして、ワープ 0 で通ることを見る
#
# 使い方（リポジトリ直下。エディタを 1 つだけ開き、プレイを始めてから。エディタが後ろでも遅くならないよう、スロットルを切っておく）:
#   python tools/unreal/run_in_editor.py tools/unreal/walk_story.py
#   設定は Saved/walk_story_cfg.json（なければ既定）。例: {"name": "walk1", "rescue": true}
#     途中から: {"name": "ruins", "start": "ruins", "state": {"Recovered": 9}}（test_story.py と同じ。日常パートと E02 は飛ぶ）
#   止める: {"stop": true} を書いて流し直す（PIE を止めても止まる）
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
import walk_nav as WN  # noqa: E402
importlib.reload(SS)
importlib.reload(WN)

SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
CFG_PATH = os.path.join(SAVED, "walk_story_cfg.json")
DEFAULTS = {
    "name": "walk",
    "start": None,
    "state": {},
    "choices": {"e09_choice": "E", "final_choice": "click"},
    "default_choice": "E",
    "rescue": True,
    "shots": True,
    "shot_every": 40.0,
    "stop_at": None,
    "restart": True,
    "timeout": 5400.0,
    "cell": 100.0,
    "plan_ms": 8.0,
}
BP = "/Game/ShardsOfTime/Blueprints/"
MOVERS = ("BP_Enemy", "BP_Boss", "BP_FollowerAnim", "BP_Pacer")
STORE_LIMIT = -60000.0

IA_PATHS = {"move": "/Game/Input/Actions/IA_Move", "look": "/Game/Input/Actions/IA_Look", "jump": "/Game/Input/Actions/IA_Jump",
            "attack": "/Game/ShardsOfTime/Input/IA_Attack", "interact": "/Game/ShardsOfTime/Input/IA_Interact",
            "era": "/Game/ShardsOfTime/Input/IA_SwitchEra"}

# 章（楓さんのルートの言い方）。ラベルのステップに入ったら、その章が始まる
CHAPTERS = [("E02", "e02"), ("序章", "wake"), ("過去", "past"), ("現代", "present"), ("未来", "future"), ("見逃す", "e09_choice"),
            ("廃墟", "ruins"), ("記録室", "record"), ("三つの鐘", "bell1"), ("最終戦", "top"), ("真エンド", "true")]

# 撮るステップ（ラベル → 入ってからの秒）。戦いは近づいてから
#   歩くステップ（着く・調べる）は 1.3 秒（溶けるような明け 1.4〜1.6 秒のあと）か、それより早く終わったら終わったときに撮る
#   「ラベル+N」はラベルの N 個あと（大きな歪みは着いたあとの戦いで撮る）
SHOTS = {"e02": 8.0, "wake": 1.5, "loss": 4.0, "past": 2.5, "past+1": 2.0, "e19": 1.5, "d1+1": 2.0, "d2+1": 2.0, "d3+1": 2.0,
         "past_boss": 4.0, "present": 1.5, "e20": 2.0, "d4+1": 2.0, "d5+1": 2.0, "d6+1": 2.0, "present_boss": 4.0, "future": 2.0,
         "e22": 2.0, "d7+1": 2.0, "d8+1": 2.0, "d9+1": 2.0, "wall": 2.0, "hall": 1.5, "hall_fight": 4.0, "e09_choice": 1.5,
         "ruins": 2.5, "voice": 1.5, "d10": 2.5, "record": 2.0, "d11": 2.0, "bell1": 2.0, "bell2": 2.0, "bell3": 2.0, "top": 1.8,
         "final1": 4.0, "final2": 4.0, "final_choice": 1.5, "true": 2.0, "end_true": 4.0}


def load_cfg():
    c = dict(DEFAULTS)
    if os.path.exists(CFG_PATH):
        with open(CFG_PATH, encoding="utf-8") as fh:
            c.update(json.load(fh))
    return c


# ------------------------------------------------------------------ 前の実行を止める
old = getattr(unreal, "_walk_story", None)
if old and old.get("h") is not None:
    try:
        unreal.unregister_slate_post_tick_callback(old["h"])
    except Exception:
        pass
    unreal._walk_story = None

CFG = load_cfg()
if CFG.get("stop"):
    print("stopped")
    raise SystemExit

ROWS, IDX = SS.resolve()
LABEL = {v: k for k, v in IDX.items()}


def label_index(k):
    """'d1' → そのステップ、'd1+1' → その次"""
    lab, _, off = k.partition("+")
    return IDX[lab] + int(off or 0) if lab in IDX else None


SHOT_AT = {label_index(k): (k, sec) for k, sec in SHOTS.items() if label_index(k) is not None}
CHAPTER_AT = {IDX[lab]: name for name, lab in CHAPTERS if lab in IDX}
BELL_ATS = [b[1] for b in SS.BELLS]

DIR_DAY = "story_" + (CFG.get("day") or datetime.date.today().strftime("%Y%m%d"))
OUT = os.path.join(SAVED, "Screenshots", DIR_DAY, "walk", CFG["name"])
if os.path.isdir(OUT):
    shutil.rmtree(OUT)
SHOT_DIR = os.path.join(OUT, "shots")
os.makedirs(SHOT_DIR, exist_ok=True)
LOG_PATH = os.path.join(OUT, "log.txt")
TRAIL_PATH = os.path.join(OUT, "trail.csv")
SRC_DIRS = [os.path.join(SAVED, "Screenshots", "WindowsEditor"), os.path.join(SAVED, "Screenshots", "Windows")]

S = {
    "h": None, "phase": "boot", "t0": time.time(), "world": None, "phase_t": time.time(), "done": False, "errors": 0,
    "step": None, "entered_at": 0.0, "acted": {}, "seen": [], "steps": [],
    "shot": None, "shot_done": set(), "shot_n": 0, "last_walk_shot": time.time(),
    "fps": [], "hitch": [], "plan_frames": 0, "no_fps_until": 0.0,
    "ng": [], "stuck": [], "rescues": 0, "fallback": 0, "deaths": 0, "dir_tele": 0, "inputs": {},
    "chapter": "オープニング", "chapter_t": time.time(), "chapter_g": 0.0, "chapters": [], "plan_wait": 0.0, "chapter_plan": 0.0,
    "last_trail": 0.0, "last_loc": None, "last_hp": 100.0, "opening_end": None, "slice_start": None,
    "last_atk": 0.0, "last_e": 0.0, "last_q": 0.0, "last_jump": 0.0, "pitch_sign": None, "cal": None,
    "crystal_gave_up": set(), "crystal_tries": {}, "bot_ms": [], "fps_ch": {}, "death_list": [],
    "game_ms": [], "bot_prev_ms": 0.0, "plan_ms_list": [], "game_off": 0.0, "last_gt_raw": 0.0,
}
unreal._walk_story = S
with open(LOG_PATH, "w", encoding="utf-8") as fh:
    fh.write("walk_story %s cfg=%s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), json.dumps(CFG, ensure_ascii=False)))
with open(TRAIL_PATH, "w", encoding="utf-8") as fh:
    fh.write("t,game_t,step,label,chapter,x,y,z,era,hp,mode\n")


def log(msg):
    line = "[%7.1f] %s" % (time.time() - S["t0"], msg)
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def ng(kind, msg, loc=None, shot=True):
    """詰まった所・届かない所などの記録（ステップ名と座標つき）"""
    lab = cur_label()
    e = {"kind": kind, "msg": msg, "step": S["step"], "label": lab, "chapter": S["chapter"],
         "loc": [round(v) for v in loc] if loc else None, "t": round(time.time() - S["t0"], 1)}
    S["ng"].append(e)
    log("NG[%s] step %s %s @ %s : %s" % (kind, S["step"], lab, e["loc"], msg))
    if shot and CFG["shots"] and S["shot"] is None:
        shot_start("ng_%s_%s" % (kind, lab or S["step"]))


def cur_label():
    s = S["step"]
    if s is None:
        return S["phase"]
    if s in LABEL:
        return LABEL[s]
    # ラベルのないステップは、前のラベル + 何番目か
    k = s
    while k >= 0 and k not in LABEL:
        k -= 1
    return "%s+%d" % (LABEL.get(k, "?"), s - k)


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


ACT_CACHE = {}
TAG_CACHE = {}


def actor_of(w, c):
    """クラスで 1 つ探す（世界ごとに覚えておく。毎コマ全部のアクタを見ると重いので）"""
    k = (w.get_name(), c.get_name())
    a = ACT_CACHE.get(k)
    if a is None or not alive(a):
        a = unreal.GameplayStatics.get_actor_of_class(w, c)
        ACT_CACHE[k] = a
    return a


def tagged(w, tag, max_age=0.25):
    """タグで探す（0.25 秒は前の結果を使う）"""
    if not tag or str(tag) == "None":
        return []
    k = (w.get_name(), str(tag))
    now = time.time()
    hit = TAG_CACHE.get(k)
    if hit and now - hit[0] < max_age:
        return [a for a in hit[1] if alive(a)]
    lst = list(unreal.GameplayStatics.get_all_actors_with_tag(w, unreal.Name(str(tag))))
    TAG_CACHE[k] = (now, lst)
    return lst


def nearest_foe(w, loc, era):
    """loc から、いま動ける敵（タグ Enemy。しまってある物・ほかの時代の敵・出番でない番人は除く）までの、いちばん近い横の距離（cm）"""
    best = None
    for a in tagged(w, "Enemy", max_age=0.0):
        try:
            l = a.get_actor_location()
            if l.z < -60000.0:
                continue
            if a.get_class().get_name().startswith("BP_Boss"):
                if not gp(a, "Active", False):
                    continue
            elif a.actor_has_tag("Era_Past") != (era == 0):
                continue
            dd = math.hypot(l.x - loc[0], l.y - loc[1])
            best = dd if best is None else min(best, dd)
        except Exception:
            continue
    return None if best is None else int(round(best))


def alive(a):
    """消えていないアクタか（消えたアクタは is_valid でも例外になることがある）"""
    try:
        return bool(unreal.SystemLibrary.is_valid(a)) and a.get_name() is not None
    except Exception:
        return False


def gp(o, k, default=None):
    try:
        return o.get_editor_property(k)
    except Exception:
        return default


def is_dead(a):
    return bool(gp(a, "Dead", False))


def V(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def d2(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def wrap(a):
    while a > 180.0:
        a -= 360.0
    while a < -180.0:
        a += 360.0
    return a


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def vt(v):
    return (v.x, v.y, v.z)


# ------------------------------------------------------------------ 入力（ゲームパッド相当）
IA = {k: unreal.load_asset(p) for k, p in IA_PATHS.items()}


def input_subsystem():
    for s in unreal.ObjectIterator(unreal.EnhancedInputLocalPlayerSubsystem):
        o = s.get_outer()
        if o is not None and isinstance(o, unreal.LocalPlayer):
            return s
    return None


class Pad:
    """1 コマぶんの入力をためて、最後にまとめて注入する。移動は世界の向きで受け取り、カメラの向きからスティックの値に直す"""

    def __init__(self):
        self.ss = None
        self.last_mv = None
        self.reset()

    def reset(self):
        if getattr(self, "mv", None):
            self.last_mv = self.mv
        self.mv = None
        self.lk = None
        self.hold = set()
        self.presses = []

    def move(self, dx, dy, scale=1.0):
        n = math.hypot(dx, dy)
        if n < 1e-6:
            self.mv = None
            return
        self.mv = (dx / n * scale, dy / n * scale)

    def look(self, lx, ly):
        self.lk = (lx, ly)

    def press(self, name):
        self.presses.append(name)
        S["inputs"][name] = S["inputs"].get(name, 0) + 1

    def flush(self, pc, pl):
        if self.ss is None:
            self.ss = input_subsystem()
            log("input subsystem: %s" % (self.ss.get_path_name() if self.ss else "なし（直接呼ぶ）"))
        yaw = math.radians(pc.get_control_rotation().yaw)
        if self.mv:
            mx, my = self.mv
            ax = mx * -math.sin(yaw) + my * math.cos(yaw)   # 右
            ay = mx * math.cos(yaw) + my * math.sin(yaw)    # 前
            self.inject("move", V(ax, ay, 0.0), pl, (mx, my))
            S["inputs"]["move_frames"] = S["inputs"].get("move_frames", 0) + 1
        if self.lk and (abs(self.lk[0]) > 1e-3 or abs(self.lk[1]) > 1e-3):
            self.inject("look", V(self.lk[0], self.lk[1], 0.0), pl, None)
            S["inputs"]["look_frames"] = S["inputs"].get("look_frames", 0) + 1
        for p in self.presses:
            self.inject(p, V(1.0, 0.0, 0.0), pl, None)
        self.reset()

    def inject(self, name, val, pl, world_dir):
        if self.ss is not None:
            try:
                self.ss.inject_input_vector_for_action(IA[name], val, [], [])
                return
            except Exception as e:
                log("inject %s failed: %s" % (name, e))
                self.ss = None
        # 注入が使えないときは、入力の先の関数を直接（同じ動き）
        if name == "move" and world_dir:
            pl.add_movement_input(V(world_dir[0], world_dir[1], 0.0), 1.0, False)
        elif name == "jump":
            pl.jump()
        elif name == "attack":
            pl.call_method("DoAttack")
        elif name == "interact":
            pl.call_method("DoInteract")


PAD = Pad()


def cam_to(pc, yaw_t, pitch_t, gain=1.0 / 30.0):
    """右スティックで、カメラを (yaw_t, pitch_t) へ向ける（倒しきると毎秒 200 度くらい）"""
    r = pc.get_control_rotation()
    p = r.pitch - 360.0 if r.pitch > 180.0 else r.pitch
    ey = wrap(yaw_t - r.yaw)
    ep = clamp(pitch_t, -60.0, 50.0) - p
    sign = S["pitch_sign"] or 1.0
    PAD.look(clamp(ey * gain, -1.0, 1.0), clamp(ep * gain, -1.0, 1.0) * sign)
    return abs(ey), abs(ep)


# ------------------------------------------------------------------ 歩く（道を探して、たどる）
class Walker:
    def __init__(self):
        self.nav = None
        self.world = None
        self.clear()

    def clear(self):
        self.goal = None
        self.path = None
        self.i = 0
        self.gen = None
        self.out = None
        self.leg_t = 0.0
        self.hist = []
        self.stuck_n = 0
        self.backoff = 0.0
        self.backdir = (0.0, 0.0)
        self.look_j = 0
        self.look_t = 0.0
        self.direct = False
        self.failed = False
        self.arrived = False
        self.plan_n = 0
        self.leg_len = 0.0
        self.nopath = 0

    def ensure_nav(self, w, pl):
        if self.nav is None or self.world != w:
            # 動くもの（敵・番人・リン・並んで歩く人）は壁として見ない（ぶつかったら詰まりの見張りが拾う）
            movers = [a for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor)
                      if a.get_class().get_name().startswith(MOVERS)]
            self.nav = WN.Nav(w, [pl] + movers, CFG["cell"])
            self.world = w
            self.clear()
            log("  道さがしの準備: 動くもの %d を壁として見ない" % len(movers))

    def set_goal(self, gx, gy, r, why, moved=250.0):
        """目的地を決める。前と同じ（moved 以内）なら、今の道のまま"""
        if self.goal and math.hypot(self.goal[0] - gx, self.goal[1] - gy) < moved and abs(self.goal[2] - r) < 1.0:
            self.goal = (self.goal[0], self.goal[1], r, why)
            return
        fresh = not self.goal or self.goal[3] != why
        self.goal = (gx, gy, r, why)
        self.path = None
        self.gen = None
        self.direct = False
        self.failed = False
        self.arrived = False
        if fresh:
            self.leg_t = time.time()
            self.stuck_n = 0
            self.hist = []
            self.nopath = 0

    def drop_goal(self):
        self.goal = None
        self.path = None
        self.gen = None

    def replan(self, p):
        gx, gy, r, why = self.goal
        self.out = {}
        far = d2(p, (gx, gy)) - r > 5000.0
        # 50m より遠いときは、道の長さより早さをとる（重み 2: 道は数 % 長くなるが、調べる点は半分ほど）
        self.gen = self.nav.plan((p[0], p[1], p[2] - 90.0), (gx, gy), r, max_nodes=150000, budget=plan_budget,
                                 weight=2.0 if far else 1.35, out=self.out)
        self.plan_n += 1

    def update(self, pl, dt, run=1.0):
        """今の目的地へ 1 コマぶん進む。戻り値: 'arrived' / 'walking' / 'planning' / 'failed'"""
        if not self.goal:
            return "arrived"
        loc = pl.get_actor_location()
        p = vt(loc)
        gx, gy, r, why = self.goal
        if d2(p, (gx, gy)) <= r:
            self.arrived = True
            return "arrived"
        now = time.time()
        # 道を探しているあいだ（コマごとに少しずつ）。跳んでいる・落ちている最中は、着いてから探す
        if self.path is None and not self.direct:
            if self.gen is None:
                mc = pl.get_movement_component()
                if mc and mc.is_falling():
                    if PAD.last_mv:
                        PAD.mv = PAD.last_mv
                    return "walking"
                self.replan(p)
            S["planning"] = True
            try:
                next(self.gen)
                return "planning"
            except StopIteration:
                self.gen = None
            res = self.out
            log("  plan %s: ok=%s nodes=%d %.1fs len=%d best=%.0f (%s)" % (
                why, res.get("ok"), res.get("nodes", 0), res.get("sec", 0.0), len(res.get("path", [])), res.get("best_d", -1),
                ", ".join("%s %d" % kv for kv in sorted(kinds_of(res.get("path", [])).items()))))
            if res.get("ok") and len(res["path"]) >= 1:
                self.path = res["path"]
                self.i = 0
                self.look_j = 0
                self.leg_len = sum(d2(a, b) for a, b in zip(self.path, self.path[1:]))
                for k, (x, y, z, kind) in enumerate(self.path):
                    if kind == "drop":
                        log("    飛び降り: (%.0f, %.0f) へ %.0fcm" % (x, y, self.path[k - 1][2] - z if k else 0))
            else:
                best = res.get("path", [])
                bl = best[-1] if best else p
                self.nopath += 1
                if self.nopath == 1:
                    if not best:
                        ng("道が見つからない", "%s へ（%.0f, %.0f, 半径 %.0f）: 立っている所のまわりに、歩き出せる床が見つからない" % (why, gx, gy, r), p)
                    else:
                        ng("道が見つからない", "%s へ（%.0f, %.0f, 半径 %.0f）の道がない。近づけたのは %.0f 先まで（%.0f, %.0f, %.0f）" % (
                            why, gx, gy, r, res.get("best_d", -1), bl[0], bl[1], bl[2]), p)
                self.direct = True     # まっすぐ向かってみる（人ならそうする）
                self.path = None
        # 進む方向
        if self.backoff > 0.0:
            self.backoff -= dt
            PAD.move(self.backdir[0], self.backdir[1], 1.0)
            return "walking"
        if self.direct:
            tx, ty, tz = gx, gy, p[2]
            jump_edge = False
        else:
            # いま近い点の次へ（8 点先まで見る）
            k0 = max(0, self.i - 1)      # 前のコマでいちばん近かった点から
            best_k, best_d = k0, 1e18
            for k in range(k0, min(k0 + 10, len(self.path))):
                dd = d2(p, self.path[k]) + 0.0
                if dd < best_d and abs((p[2] - 90.0) - self.path[k][2]) < 250.0:
                    best_k, best_d = k, dd
            if best_d > 450.0:
                # 道から外れた（押された・落ちた）→ 探し直す
                log("  道から外れた（%.0f 離れた）。探し直す at (%.0f, %.0f, %.0f) i=%d len=%d p0=%s pi=%s" % ((best_d,) + p + (
                    self.i, len(self.path), [round(v) for v in self.path[0][:3]], [round(v) for v in self.path[min(self.i, len(self.path) - 1)][:3]])))
                self.path = None
                return "planning"
            self.i = min(best_k + 1, len(self.path) - 1)
            # 先の点が見通せるなら、そちらへ（ギザギザを減らす）
            if now - self.look_t > 0.2:
                self.look_t = now
                j = self.i
                for k in range(self.i + 1, min(self.i + 7, len(self.path))):
                    if self.path[k][3] != "walk":
                        break
                    if not line_ok(p, self.path[k], down=60.0):
                        break
                    j = k
                self.look_j = j
            j = max(self.look_j, self.i)
            tx, ty, tz = self.path[j][0], self.path[j][1], self.path[j][2]
            jump_edge = self.path[self.i][3] == "jump" and d2(p, self.path[self.i]) < 160.0
        dx, dy = tx - p[0], ty - p[1]
        PAD.move(dx, dy, run)
        S["moving"] = True
        if jump_edge and now - S["last_jump"] > 0.9:
            PAD.press("jump")
            S["last_jump"] = now
        # 詰まりの見張り（2 秒で 50cm 進まない）
        self.hist.append((now, p[0], p[1]))
        while self.hist and now - self.hist[0][0] > 2.2:
            self.hist.pop(0)
        if len(self.hist) > 5 and now - self.hist[0][0] > 2.0:
            moved = math.hypot(p[0] - self.hist[0][1], p[1] - self.hist[0][2])
            if moved < 50.0:
                self.on_stuck(pl, p, (dx, dy))
                self.hist = []
        # 長すぎる
        limit = 60.0 + self.leg_len / 250.0
        if now - self.leg_t > limit and not self.failed:
            self.failed = True
            ng("届かない目的地", "%s（%.0f, %.0f, 半径 %.0f）に %.0f 秒で着かない。残り %.0f" % (why, gx, gy, r, limit, d2(p, (gx, gy))), p)
            return "failed"
        return "walking"

    def on_stuck(self, pl, p, mv):
        self.stuck_n += 1
        n = math.hypot(mv[0], mv[1]) or 1.0
        ux, uy = mv[0] / n, mv[1] / n
        hit = self.nav.sweep(V(p[0], p[1], p[2]), V(p[0] + ux * 80.0, p[1] + uy * 80.0, p[2]), hh=88.0) if self.nav else None
        who = hit[2] if hit else "（当たる物なし）"
        S["stuck"].append({"step": S["step"], "label": cur_label(), "chapter": S["chapter"], "t": round(time.time() - S["t0"], 1),
                           "loc": [round(v) for v in p], "n": self.stuck_n, "hit": who, "goal": self.goal[3] if self.goal else ""})
        log("  stuck #%d at (%.0f, %.0f, %.0f) 前に %s（%s へ）" % (self.stuck_n, p[0], p[1], p[2], who, self.goal[3] if self.goal else ""))
        if CFG["shots"] and S["shot"] is None and self.stuck_n in (1, 4):
            shot_start("stuck%d_%s" % (self.stuck_n, cur_label()))
        if self.stuck_n == 1:
            PAD.press("jump")      # まず跳んでみる
            S["last_jump"] = time.time()
            return
        # 通れなかったつなぎを外して、下がってから探し直す
        if self.path and 0 < self.i < len(self.path):
            self.nav.block(self.path[self.i - 1], self.path[self.i])
            if self.i + 1 < len(self.path):
                self.nav.block(self.path[self.i], self.path[self.i + 1])
        side = 1.0 if self.stuck_n % 2 else -1.0
        self.backdir = (-ux - uy * side * 0.8, -uy + ux * side * 0.8)
        self.backoff = 0.5
        self.path = None
        self.gen = None
        self.direct = self.nopath >= 2     # 2 回探して道がなければ、まっすぐのまま
        if self.stuck_n == 4:
            ng("引っかかる所", "%s へ向かう途中、同じあたりで 4 回止まった（前に %s）" % (self.goal[3] if self.goal else "", who), p)


WALK = Walker()


def plan_budget():
    """道探しに 1 コマで使える秒。ゲームだけのコマの重さ（直近 10 コマの最大）に足して 15.2ms（66fps）に収まるだけ。1〜plan_ms ms"""
    g = max(S["game_ms"][-10:]) if S["game_ms"] else 12.0
    return clamp(15.2 - g, 1.0, CFG["plan_ms"]) / 1000.0


def kinds_of(path):
    k = {}
    for q in path:
        k[q[3]] = k.get(q[3], 0) + 1
    return k


def rescue(pl, gx, gy, gz, r, why):
    """（rescue が true の回だけ）歩いて着けないときに、目的地のそばの床へ移す。テストのワープとして数える"""
    S["rescues"] += 1
    nav = WALK.nav
    spot = None
    for k in range(12):
        a = k * math.pi / 6.0
        rr = min(r * 0.6, 250.0)
        x, y = gx + math.cos(a) * rr, gy + math.sin(a) * rr
        f = nav.ground_at(x, y, gz) if nav else None
        if f:
            spot = (x, y, f[0])
            break
    if spot is None:
        spot = (gx, gy, gz)
    pl.set_actor_location(V(spot[0], spot[1], spot[2] + 100.0), False, True)
    S["no_fps_until"] = time.time() + 0.8
    log("RESCUE（テストのワープ）%s → (%.0f, %.0f, %.0f)" % (why, spot[0], spot[1], spot[2]))
    WALK.drop_goal()


# ------------------------------------------------------------------ 戦う
def melee_range(era):
    return 285.0 if era == 2 else 245.0


def fight(w, pl, pc, st, foe, boss=None):
    """foe に近づいて攻撃。番人は予告をよける。現代は銃で狙う"""
    now = time.time()
    me = vt(pl.get_actor_location())
    fl = vt(foe.get_actor_location())
    dist2 = d2(me, fl)
    dist3 = math.sqrt(dist2 * dist2 + (fl[2] - me[2]) ** 2)
    era = st["era"]
    gun = era == 1
    # 番人の予告（1 斬る / 2 突進 / 3 時の環）
    if boss is not None:
        bs, bt = gp(boss, "State", 0), gp(boss, "StateTime", 0.0)
        fwd = boss.get_actor_forward_vector()
        if bs in (1, 2) and bt < 0.62 and dist2 < 520.0:
            # 横へ逃げる（突進は向きの横、斬るは外へ）
            sx, sy = -fwd.y, fwd.x
            side = 1.0 if (me[0] - fl[0]) * sx + (me[1] - fl[1]) * sy >= 0 else -1.0
            ax, ay = (me[0] - fl[0]) / max(dist2, 1.0), (me[1] - fl[1]) / max(dist2, 1.0)
            PAD.move(sx * side + ax * 0.6, sy * side + ay * 0.6, 1.0)
            cam_to(pc, math.degrees(math.atan2(fl[1] - me[1], fl[0] - me[0])), -10.0)
            S["acted"]["dodge"] = S["acted"].get("dodge", 0) + (1 if not S["acted"].get("dodging") else 0)
            S["acted"]["dodging"] = True
            return
        S["acted"]["dodging"] = False
        if bs == 3 and 0.92 < bt < 1.12 and now - S["last_jump"] > 0.8 and dist2 < 700.0:
            PAD.press("jump")
            S["last_jump"] = now
    yaw = math.degrees(math.atan2(fl[1] - me[1], fl[0] - me[0]))
    if gun:
        want = 650.0
        if dist2 > 1100.0 or not line_ok(me, fl):
            WALK.set_goal(fl[0], fl[1], 800.0, "敵 %s" % foe.get_name(), moved=300.0)
            res = WALK.update(pl, S["dt"])
            if res != "arrived":
                cam_to(pc, yaw, -5.0)
                return
        elif dist2 < 350.0:
            PAD.move(me[0] - fl[0], me[1] - fl[1], 0.8)   # 近すぎたら下がる
        pitch = math.degrees(math.atan2(fl[2] - (me[2] + 60.0), max(dist2, 1.0)))
        ey, ep = cam_to(pc, yaw, pitch, gain=1.0 / 20.0)
        if ey < 6.0 and ep < 6.0 and now - S["last_atk"] > 0.45:
            PAD.press("attack")
            S["last_atk"] = now
        return
    rng = melee_range(era)
    if dist2 > 600.0 or not line_ok(me, fl):
        WALK.set_goal(fl[0], fl[1], 140.0, "敵 %s" % foe.get_name(), moved=250.0)
        res = WALK.update(pl, S["dt"])
        cam_to(pc, yaw, -10.0)
        if res not in ("arrived",):
            return
    WALK.drop_goal()
    cam_to(pc, yaw, -10.0)
    if dist2 > 150.0:
        if ledge_ok(me, yaw):
            PAD.move(fl[0] - me[0], fl[1] - me[1], 1.0)
    else:
        # 向きを合わせるだけの小さな入力（走る向きに体が向く作り）
        fwd = pl.get_actor_forward_vector()
        dot = (fwd.x * (fl[0] - me[0]) + fwd.y * (fl[1] - me[1])) / max(dist2, 1.0)
        if dot < 0.6 and ledge_ok(me, yaw):
            PAD.move(fl[0] - me[0], fl[1] - me[1], 0.25)
    if dist3 < rng and now - S["last_atk"] > 0.45:
        PAD.press("attack")
        S["last_atk"] = now


def line_ok(a, b, down=150.0):
    """a（カプセルの中心）から b へ、まっすぐ歩いて行けるか（50cm ごとの床と、体のカプセル）。down より大きく下がる所があれば False"""
    nav = WALK.nav
    if nav is None:
        return True
    n = max(1, int(d2(a, b) / 50.0))
    z = a[2] - 90.0
    hi = z
    for k in range(1, n + 1):
        t = k / float(n)
        f = nav.floor(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z)
        if not f or f[0] - z > WN.Nav.STEP or z - f[0] > down:
            return False
        z = f[0]
        hi = max(hi, z)
    top = hi + WN.Nav.STEP + 5.0 + WN.Nav.HH2
    return nav.sweep(V(a[0], a[1], top), V(b[0], b[1], top)) is None


def ledge_ok(me, yaw):
    """前 90cm に、落ちずに立てる床があるか（頂上の足場から落ちないように）"""
    nav = WALK.nav
    if nav is None:
        return True
    r = math.radians(yaw)
    f = nav.floor(me[0] + math.cos(r) * 90.0, me[1] + math.sin(r) * 90.0, me[2] - 90.0)
    return bool(f) and (me[2] - 90.0) - f[0] < 150.0


# ------------------------------------------------------------------ スクショ（エディタの画面ごと。切り出しは crop_story_shots.py）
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
        return
    now = files_now()
    new = [p for p, m in now.items() if p not in sh["before"] or m > sh["before"][p]]
    if new:
        f = max(new, key=lambda p: now[p])
        size = os.path.getsize(f)
        if size == sh["size"] and size > 0:
            sh["stable"] += 1
        sh["size"] = size
        if sh["stable"] >= 2:
            dst = os.path.join(SHOT_DIR, "%03d_%s.png" % (S["shot_n"], sh["label"]))
            shutil.move(f, dst)
            log("shot %s" % os.path.basename(dst))
            S["shot"] = None
            S["no_fps_until"] = time.time() + 0.3
            return
    if time.time() - sh["t"] > 12.0:
        log("WARN スクショが出てこない: %s" % sh["label"])
        S["shot"] = None


# ------------------------------------------------------------------ 状態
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
        "sub": txt("SubtitleText"), "hint": txt("HintText"), "crystals": gp(d, "Crystals"), "recovered": gp(d, "Recovered"),
        "req": gp(d, "CurEraReq"),
    }


def game_time(w):
    """ゲーム内の秒。最初からやり直す（OpenLevel）と 0 に戻るので、前の世界の分を足す"""
    try:
        raw = unreal.GameplayStatics.get_time_seconds(w)
    except Exception:
        return S["game_off"]
    if w == S["world"]:
        S["last_gt_raw"] = raw
    return raw + S["game_off"]


def chapter_enter(name, w):
    now = time.time()
    g = game_time(w)
    if S["chapter"] is not None:
        S["chapters"].append({"name": S["chapter"], "real": now - S["chapter_t"], "game": g - S["chapter_g"],
                              "plan_wait": S["plan_wait"] - S["chapter_plan"]})
        c = S["chapters"][-1]
        log("== 章 %s: %.1f 秒（ゲーム内 %.1f 秒、道探しの立ち止まり %.1f 秒）" % (c["name"], c["real"], c["game"], c["plan_wait"]))
    S["chapter"] = name
    S["chapter_t"] = now
    S["chapter_g"] = g
    S["chapter_plan"] = S["plan_wait"]
    log("== 章 %s に入った" % name)


def finish(reason):
    if S["done"]:
        return
    S["done"] = True
    try:
        unreal.unregister_slate_post_tick_callback(S["h"])
    except Exception:
        pass
    w = world()
    if w is not None:
        chapter_enter(None, w)
    f = sorted(S["fps"])
    n = len(f)
    L = ["", "==== まとめ (%s) ====" % reason, "steps seen: %d / %d" % (len(set(S["seen"])), len(ROWS)),
         "path: %s" % " > ".join(LABEL.get(s, str(s)) for s in S["seen"] if s in LABEL)]
    L.append("章ごとの時間（秒。実時間 / ゲーム内 / うち道探しの立ち止まり）:")
    tot = [0.0, 0.0, 0.0]
    for c in S["chapters"]:
        L.append("  %-10s %7.1f / %7.1f / %5.1f" % (c["name"], c["real"], c["game"], c["plan_wait"]))
        tot = [tot[0] + c["real"], tot[1] + c["game"], tot[2] + c["plan_wait"]]
    L.append("  %-10s %7.1f / %7.1f / %5.1f" % ("合計", tot[0], tot[1], tot[2]))
    if n:
        avg = n / sum(f)
        low = 1.0 / f[int(n * 0.99)] if n > 10 else 0.0
        L.append("fps: avg %.1f / 1%% low %.1f / 最低 %.1f / frames %d（スクショ・進行役の移動の直後は除く。道探しをしたコマ %d は入れた）" % (
            avg, low, 1.0 / f[-1], n, S["plan_frames"]))
        L.append("60fps を下回ったコマ: %d（%s）" % (len(S["hitch"]), ", ".join("%s %.0fms" % (a, b) for a, b in S["hitch"][:16])))
    for ch, lst in S["fps_ch"].items():
        g = sorted(lst)
        if len(g) > 20:
            L.append("  fps %-8s avg %.1f / 1%% low %.1f（%d コマ）" % (ch, len(g) / sum(g), 1.0 / g[int(len(g) * 0.99)], len(g)))
    bm = sorted(S["bot_ms"])
    if bm:
        L.append("確かめの道具の処理: 1 コマ平均 %.2f ms / 99%% %.2f ms / 最大 %.1f ms（道探しのコマは除く。この分もコマの時間に入っている）" % (
            sum(bm) / len(bm), bm[int(len(bm) * 0.99)], bm[-1]))
    pm = sorted(S["plan_ms_list"])
    if pm:
        L.append("道探しのコマ: %d コマ、1 コマ平均 %.2f ms / 最大 %.1f ms（ゲームのコマと足して 66fps に収まるよう毎コマ決める）" % (
            len(pm), sum(pm) / len(pm), pm[-1]))
    L.append("入力: %s" % json.dumps(S["inputs"], ensure_ascii=False))
    L.append("詰まり %d 回 / NG %d 件 / RESCUE（テストのワープ）%d 回 / 敵にダメージを直接入れた %d / 倒れた %d / 進行役の移動 %d" % (
        len(S["stuck"]), len(S["ng"]), S["rescues"], S["fallback"], S["deaths"], S["dir_tele"]))
    for e in S["ng"]:
        L.append("  - [%s] %s %s @ %s : %s" % (e["kind"], e["chapter"], e["label"], e["loc"], e["msg"]))
    if S["death_list"]:
        L.append("倒れた所（戦いの中、体力が尽きて生き返り地点へ戻った）: 倒れた所 → 戻った所（いちばん近い敵まで / 戻ってから次の傷まで）")
        for e in S["death_list"]:
            L.append("  - %s %s @ %s → %s（%s / %s）" % (
                e["chapter"], e["label"], e["loc"], e.get("back"), "-" if e.get("foe") is None else "%d cm" % e["foe"],
                "傷なし" if e.get("calm") is None else "%.1f 秒" % e["calm"]))
    L.append("time: %.0f 秒" % (time.time() - S["t0"]))
    for x in L:
        log(x)
    with open(os.path.join(OUT, "events.json"), "w", encoding="utf-8") as fh:
        json.dump({"reason": reason, "cfg": CFG, "chapters": S["chapters"], "ng": S["ng"], "stuck": S["stuck"],
                   "rescues": S["rescues"], "fallback": S["fallback"], "deaths": S["deaths"], "death_list": S["death_list"], "dir_tele": S["dir_tele"],
                   "inputs": S["inputs"], "seen": [LABEL.get(s, str(s)) for s in S["seen"]],
                   "fps": {"avg": (n / sum(f)) if n else 0, "low1": (1.0 / f[int(n * 0.99)]) if n > 10 else 0, "frames": n,
                           "plan_frames": S["plan_frames"], "hitch": S["hitch"]}}, fh, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ 1 コマごと
def tick(dt):
    t_in = time.perf_counter()
    if dt > 0:
        gm = dt * 1000.0 - S["bot_prev_ms"]
        if time.time() > S["no_fps_until"]:
            S["game_ms"].append(gm)
            if len(S["game_ms"]) > 40:
                del S["game_ms"][:-20]
    try:
        S["dt"] = dt
        S["planning"] = False
        _tick(dt)
        S["errors"] = 0
    except Exception:
        S["errors"] += 1
        log("ERROR " + traceback.format_exc().replace("\n", " | "))
        if S["errors"] > 20:
            finish("errors")
    finally:
        try:
            w = S.get("world")
            if w is not None and not S["done"]:
                pc = unreal.GameplayStatics.get_player_controller(w, 0)
                pl = unreal.GameplayStatics.get_player_character(w, 0)
                if pc and pl:
                    PAD.flush(pc, pl)
                else:
                    PAD.reset()
        except Exception:
            PAD.reset()
        ms = (time.perf_counter() - t_in) * 1000.0
        S["bot_prev_ms"] = ms
        if S.get("planned_last"):
            S["plan_ms_list"].append(ms)
        else:
            S["bot_ms"].append(ms)


def trail(w, pl, st, mode):
    now = time.time()
    if now - S["last_trail"] < 0.25:
        return
    S["last_trail"] = now
    l = pl.get_actor_location()
    with open(TRAIL_PATH, "a", encoding="utf-8") as fh:
        fh.write("%.2f,%.2f,%s,%s,%s,%.0f,%.0f,%.0f,%s,%.0f,%s\n" % (
            now - S["t0"], game_time(w), S["step"] if S["step"] is not None else -1, cur_label(), S["chapter"],
            l.x, l.y, l.z, st.get("era", -1) if st else -1, gp(pl, "HP", 0.0), mode))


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
    if S["world"] is not None and w != S["world"]:
        S["game_off"] += S["last_gt_raw"]
        S["last_gt_raw"] = 0.0
        if S["phase"] == "story":
            S["phase"] = "restart"
            S["phase_t"] = now
            log("world changed (OpenLevel)")
    S["world"] = w
    game_time(w)
    d, sd, em = actor_of(w, C_DIR), actor_of(w, C_SLICE), actor_of(w, C_ERA)
    pl = unreal.GameplayStatics.get_player_character(w, 0)
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    if not (d and sd and em and pl and pc):
        return
    WALK.ensure_nav(w, pl)

    # fps（スクショの直後・進行役の移動の直後・道探しをしたコマは除く）
    loc = vt(pl.get_actor_location())
    if S["last_loc"] is not None and math.dist(loc, S["last_loc"]) > 900.0 and S["phase"] in ("slice", "story"):
        S["dir_tele"] += 1
        S["no_fps_until"] = now + 0.6
        log("  移った（進行役）: (%.0f, %.0f, %.0f) → (%.0f, %.0f, %.0f)" % (S["last_loc"] + loc))
        S["tele_t"] = now
        WALK.drop_goal()
    S["last_loc"] = loc
    if S["phase"] in ("slice", "story") and dt > 0:
        if S.get("planned_last"):
            S["plan_frames"] += 1
        if now > S["no_fps_until"]:
            S["fps"].append(dt)
            S["fps_ch"].setdefault(S["chapter"], []).append(dt)
            if dt > 1.0 / 60.0 + 0.002:
                S["hitch"].append((cur_label() + ("（道探し）" if S.get("planned_last") else ""), dt * 1000.0))
    S["planned_last"] = False

    if S["shot"] is not None:
        shot_poll(w)       # 撮っているあいだも、そのまま歩く・戦う（止めると時間が延びる）
    S["moving"] = False

    ph = S["phase"]
    if ph == "boot":
        # オープニング（BP_EventMovie）は飛ばさずに見る。入力が戻ったら、右スティックの上下の向きを確かめる
        mv = actor_of(w, C_MOVIE)
        playing = bool(gp(mv, "Playing", False)) if mv else False
        started = bool(gp(mv, "Started", True)) if mv else True
        if now - S["phase_t"] < 1.0 or playing or not started or pc.is_move_input_ignored():
            return
        if S["opening_end"] is None:
            S["opening_end"] = now
            log("opening movie done after %.1f s" % (now - S["t0"]))
        cal = S["cal"]
        if cal is None:
            r = pc.get_control_rotation()
            S["cal"] = {"p0": r.pitch - 360.0 if r.pitch > 180.0 else r.pitch, "t": now}
            PAD.look(0.0, 0.6)
            return
        if now - cal["t"] < 0.25:
            PAD.look(0.0, 0.6)
            return
        r = pc.get_control_rotation()
        p1 = r.pitch - 360.0 if r.pitch > 180.0 else r.pitch
        S["pitch_sign"] = 1.0 if p1 >= cal["p0"] else -1.0
        log("look calibration: pitch %.1f -> %.1f (sign %+.0f)" % (cal["p0"], p1, S["pitch_sign"]))
        if CFG["start"] is not None:
            st_ = CFG["start"]
            si = IDX[st_] if isinstance(st_, str) else int(st_)
            for k, v in CFG["state"].items():
                d.set_editor_property(k, v)
            d.set_editor_property("Step", si)
            sd.set_editor_property("Stage", 2)
            log("start at %s (%d) state=%s" % (st_, si, CFG["state"]))
            S["phase"] = "story"
            chapter_enter("途中から", w)
        else:
            S["phase"] = "slice"
            chapter_enter("日常パート", w)
            if CFG["shots"]:
                shot_start("daily_start")
        S["phase_t"] = now
        return

    if ph == "slice":
        stage = gp(sd, "Stage")
        if gp(d, "Active"):
            log("director took over at slice stage %d" % stage)
            S["phase"] = "story"
            return
        if stage != S.get("slice_stage"):
            S["slice_stage"] = stage
            log("slice stage %d at (%.0f, %.0f, %.0f)" % ((stage,) + loc))
            if CFG["shots"] and stage == 1 and S["shot"] is None:
                shot_start("daily_stage1")
        if stage >= 2:
            return      # 事故（5時59分）。進行役が引き継ぐまで待つ
        # 通りを東へ（x > -9300 で段 1、x > -3300 で段 2）
        res = WALK.update(pl, dt) if WALK.goal else None
        if not WALK.goal:
            WALK.set_goal(-2900.0, 0.0, 150.0, "日常パート: 塔の広場へ")
            res = WALK.update(pl, dt)
        if res == "planning":
            S["plan_wait"] += dt
            S["planned_last"] = True
        elif res == "failed":
            if CFG["rescue"]:
                rescue(pl, -2900.0, 0.0, 120.0, 150.0, "日常パート")
            else:
                finish("unreachable")
                return
        face_walk(pc, pl)
        trail(w, pl, {"era": gp(em, "CurrentEra")}, "walk")
        periodic_shot()
        return

    if ph == "restart":
        if now - S["phase_t"] < 3.0 or S["shot"] is not None:
            return
        stage = gp(sd, "Stage")
        ok = (not gp(d, "Active")) and stage <= 1
        log("after restart: slice stage=%d director active=%s -> %s" % (stage, gp(d, "Active"), "OK" if ok else "NG"))
        if CFG["shots"] and not S.get("restart_shot"):
            S["restart_shot"] = True
            shot_start("restart")
            return
        finish("restart")
        return

    # ---------------------------------------------------------------- story
    st = state(w, d, em, pl)
    s = st["step"]
    if not st["entered"]:
        return
    if s != S["step"]:
        prev = S["step"]
        if (CFG["shots"] and prev in SHOT_AT and prev not in S["shot_done"] and S["shot"] is None and S.get("tele_t") != now
                and s < len(ROWS) and not ROWS[s].get("fade")):
            S["shot_done"].add(prev)
            shot_start(SHOT_AT[prev][0] + "_end")
        S["step"] = s
        S["entered_at"] = now
        S["acted"] = {}
        S["seen"].append(s)
        S["steps"].append((s, now))
        WALK.drop_goal()
        if s in CHAPTER_AT:
            chapter_enter(CHAPTER_AT[s], w)
        log("step %3d %-13s w=%d era=%d hp=%.0f at (%.0f, %.0f, %.0f) | %s | %s | 結晶 %d 返した %d" % (
            s, LABEL.get(s, ""), st["wait"], st["era"], st["hp"], st["loc"][0], st["loc"][1], st["loc"][2],
            st["obj"], st["sub"], st["crystals"], st["recovered"]))
        if CFG["stop_at"] is not None and (s == CFG["stop_at"] or LABEL.get(s) == CFG["stop_at"]):
            finish("stop_at")
            return
    el = now - S["entered_at"]
    row = ROWS[s] if s < len(ROWS) else None
    w_ = st["wait"]
    n = row["num"] if row else 0.0
    label = LABEL.get(s, "")

    # 倒れた（同じステップのうちに体力が 100 に戻った = BP_Kaede.TakeHit の復帰。負ける戦いのあとに進行役が戻すのは数えない）
    #   2026-12-05: 戻った所から、いちばん近い（いま動ける）敵までの距離と、戻ってから次に傷を受けるまでの秒（ゲーム内）も残す
    if st["hp"] > S["last_hp"] + 30.0 and s == S.get("last_step_hp") and w_ != 7:
        S["deaths"] += 1
        foe = nearest_foe(w, st["loc"], st["era"])
        rec = {"step": s, "label": cur_label(), "chapter": S["chapter"], "loc": [round(v) for v in S["last_loc_hp"]],
               "t": round(time.time() - S["t0"], 1), "back": [round(v) for v in st["loc"]], "foe": foe, "calm": None}
        S["death_list"].append(rec)
        S["calm_rec"] = (rec, game_time(w))
        log("  倒れた（%s）: 体力 %.0f のあと 100 に戻って %s へ。いちばん近い敵まで %s" % (
            cur_label(), S["last_hp"], rec["back"], "-" if foe is None else "%d cm" % foe))
    elif S.get("calm_rec") and st["hp"] < S["last_hp"] - 0.01:
        rec, t_back = S.pop("calm_rec")
        rec["calm"] = round(game_time(w) - t_back, 1)
        rec["calm_at"] = cur_label()   # 次の傷を受けたステップ（同じ戦いのうちか、次の戦いか）
        log("  戻ってから %.1f 秒で次の傷（%s）" % (rec["calm"], cur_label()))
    S["last_hp"] = st["hp"]
    S["last_step_hp"] = s
    S["last_loc_hp"] = st["loc"]

    # スクショ（章の始めなど）。止めずに撮る
    if CFG["shots"] and s in SHOT_AT and s not in S["shot_done"] and S["shot"] is None:
        nm, sec = SHOT_AT[s]
        if w_ in (3, 4, 7, 8):
            due = bool(S["acted"].get("near")) and el >= sec
        elif w_ in (1, 2):
            due = el >= min(sec, 1.3)
        else:
            due = el >= sec
        if due:
            S["shot_done"].add(s)
            shot_start(nm)

    if label == "restart":
        if not CFG["restart"]:
            finish("end")
        trail(w, pl, st, "idle")
        return

    mode = "idle"
    # 廃墟の結晶を拾う（近くのもの、または進行役が待っているあいだの遠回り）
    if crystal_tick(w, pl, pc, d, em, st, w_):
        S["acted"]["crystal_t"] = S["acted"].get("crystal_t", 0.0) + dt
        trail(w, pl, st, "crystal")
        periodic_shot()
        return

    if w_ in (1, 2):
        mode = "walk"
        # 時代が違うなら Q
        if st["req"] >= 0 and st["era"] != st["req"] and now - S["last_q"] > 1.5:
            PAD.press("era")
            S["last_q"] = now
            log("  Q（%d → 要る %d）" % (st["era"], st["req"]))
        tl = gp(d, "TargetLoc")
        r = max(80.0, n - (90.0 if w_ == 2 else 70.0))
        WALK.set_goal(tl.x, tl.y, r, "%s %s" % (label or cur_label(), "着く" if w_ == 1 else "調べる"), moved=300.0)
        res = WALK.update(pl, dt)
        if res == "planning":
            S["plan_wait"] += dt
            S["planned_last"] = True
        elif res == "failed":
            if CFG["rescue"]:
                rescue(pl, tl.x, tl.y, row["pos"][2] if row and not isinstance(row["pos"][2], str) else tl.z, r, cur_label())
            else:
                finish("unreachable")
                return
        if res == "arrived":
            cam_to(pc, math.degrees(math.atan2(tl.y - st["loc"][1], tl.x - st["loc"][0])), -10.0)
            if w_ == 2 and now - S["last_e"] > 0.6:
                PAD.press("interact")
                S["last_e"] = now
                S["acted"]["e"] = S["acted"].get("e", 0) + 1
                if S["acted"]["e"] == 8:
                    ng("調べても進まない", "E を 8 回押しても進まない（目的地まで %.0f、要る %.0f、時代 %d / 要る %d）" % (
                        d2(st["loc"], (tl.x, tl.y)), n, st["era"], st["req"]), st["loc"])
        else:
            face_walk(pc, pl)
        if el - S["acted"].get("crystal_t", 0.0) > 150.0 and not S["acted"].get("slow"):
            S["acted"]["slow"] = True
            ng("進まない", "150 秒たっても終わらない（w=%d。結晶を拾いに回った %.0f 秒は除く）" % (w_, S["acted"].get("crystal_t", 0.0)), st["loc"])
    elif w_ in (3, 4, 7, 8):
        mode = "fight"
        if w_ == 3:
            foes = [a for a in tagged(w, gp(d, "CurTag")) if a.get_actor_location().z > STORE_LIMIT and not is_dead(a)]
            boss = None
        else:
            b = gp(d, "Boss")
            foes = [b] if b and not gp(b, "Dead", False) else []
            boss = b
        if foes:
            me = st["loc"]
            foe = min(foes, key=lambda a: d2(me, vt(a.get_actor_location())))
            if d2(me, vt(foe.get_actor_location())) < 700.0:
                S["acted"]["near"] = True
            S["acted"]["fight_t"] = S["acted"].get("fight_t", 0.0) + dt
            limit = 90.0 if w_ == 3 else 150.0
            if S["acted"]["fight_t"] > limit and not S["acted"].get("fb") and w_ != 7:
                S["acted"]["fb"] = True
                ng("倒せない", "%.0f 秒で倒しきれない（%s at %s）" % (limit, foe.get_name(), [round(v) for v in vt(foe.get_actor_location())]), st["loc"])
                if CFG["rescue"]:
                    for a in foes:
                        unreal.GameplayStatics.apply_damage(a, 100000.0, None, None, None)
                    S["fallback"] += 1
                else:
                    finish("unwinnable")
                    return
            else:
                fight(w, pl, pc, st, foe, boss)
                if S.get("planning"):
                    S["plan_wait"] += dt
                    S["planned_last"] = True
    elif w_ == 5:
        if el > 1.5 and not S["acted"].get("chose"):
            c = CFG["choices"].get(label, CFG["default_choice"])
            PAD.press("attack" if c == "click" else "interact")
            S["acted"]["chose"] = True
            log("  choose %s" % c)
        if el > 8.0 and not S["acted"].get("slow"):
            S["acted"]["slow"] = True
            ng("選んでも進まない", "選択で止まった", st["loc"])
    elif w_ == 6:
        if el > 90.0 and not S["acted"].get("slow"):
            S["acted"]["slow"] = True
            ng("ムービーが終わらない", "90 秒", st["loc"], shot=False)
    trail(w, pl, st, mode)
    if mode == "walk":
        periodic_shot()


def face_walk(pc, pl):
    """歩く向きへカメラを向ける（少し下を見る）"""
    v = pl.get_velocity()
    if math.hypot(v.x, v.y) > 150.0:
        cam_to(pc, math.degrees(math.atan2(v.y, v.x)), -10.0, gain=1.0 / 45.0)


def periodic_shot():
    if CFG["shots"] and CFG["shot_every"] and time.time() - S["last_walk_shot"] > CFG["shot_every"] and S["shot"] is None:
        S["last_walk_shot"] = time.time()
        shot_start("walk_%s" % cur_label())


def area(p):
    """区域: 時報機の間（地下 200m）、仮の部屋（x 50000 より先の地下 300m）、頂上の足場、街"""
    if p[2] < -25000.0 and p[0] > 50000.0:
        return "rooms"
    if p[2] < -15000.0:
        return "hall"
    if p[2] > 2200.0 and abs(p[0]) < 4000.0 and abs(p[1]) < 4000.0:
        return "top"
    return "town"


def crystal_tick(w, pl, pc, d, em, st, w_):
    """廃墟で、出ている結晶（BigCrystal）を拾う。近くのもの（25m 以内）はいつでも、遠くのものは進行役が待っているあいだ（着く・調べる）だけ。
    鐘のそば（あとで鐘の場面で移される所）の結晶は、そのときに拾う"""
    if st["era"] != 3 or not gp(em, "RuinsUnlocked", False) or w_ not in (0, 1, 2):
        return False
    me = st["loc"]
    live = [a for a in tagged(w, "BigCrystal") if a.get_actor_location().z > STORE_LIMIT and a.get_name() not in S["crystal_gave_up"]]
    cands = []
    for a in live:
        al = vt(a.get_actor_location())
        if area(al) != area(me):
            continue
        dd = d2(me, al)
        near_bell = min(d2(al, b) for b in BELL_ATS) < 3500.0
        if dd < 2500.0 or (w_ in (1, 2) and dd < 4500.0) or (w_ in (1, 2) and not near_bell):
            cands.append((dd, a, al))
    if not cands:
        if WALK.goal and WALK.goal[3].startswith("結晶"):
            WALK.drop_goal()
        return False
    dd, a, al = min(cands, key=lambda c: c[0])
    nm = a.get_name()
    if dd < 360.0:
        WALK.drop_goal()
        if time.time() - S["last_e"] > 0.6:
            PAD.press("interact")
            S["last_e"] = time.time()
            S["crystal_tries"][nm] = S["crystal_tries"].get(nm, 0) + 1
            if S["crystal_tries"][nm] == 1:
                log("  結晶 %s のそばで E（%.0f, %.0f, %.0f）結晶 %d" % (nm, al[0], al[1], al[2], st["crystals"]))
            if S["crystal_tries"][nm] > 10:
                S["crystal_gave_up"].add(nm)
                ng("結晶が拾えない", "%s のそばで E を 10 回押しても拾えない" % nm, me)
        return True
    WALK.set_goal(al[0], al[1], 300.0, "結晶 %s" % nm, moved=100.0)
    res = WALK.update(pl, S["dt"])
    if res == "planning":
        S["plan_wait"] += S["dt"]
        S["planned_last"] = True
    elif res == "failed":
        if CFG["rescue"]:
            rescue(pl, al[0], al[1], al[2], 300.0, "結晶 %s" % nm)
        else:
            S["crystal_gave_up"].add(nm)
            finish("unreachable")
    face_walk(pc, pl)
    return True


S["h"] = unreal.register_slate_post_tick_callback(tick)
log("driver registered")
print("walk_story started: %s" % CFG["name"])
