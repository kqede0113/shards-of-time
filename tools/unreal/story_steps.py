# 刻のカケラ: 通しプレイの進行（BP_StoryDirector）のステップ表（2026-12-05、仮置き）
#   日常パート（BP_SliceDirector）が 5時59分に入ったところから、エンディングまで。中身は docs/設定まとめ.md の第4節の順番に合わせる
#   書き込みは tools/unreal/setup_story_steps.py（BP_StoryDirector の既定値の配列に入れる）。置くアクタは setup_story_level.py
#
# 1 ステップ = 1 つの待ち（WAIT）と、入ったときに 1 回だけ行うこと（移動・時代・出し入れ・番人・行動・フェード）
#   字幕（lines）は 4 秒ずつ順に出る。時間待ち（WAIT_TIME）で num を省くと、字幕を出し切るまで待つ
#   出し入れ（show / hide）はタグを "|" でつなぐ。しまってあるアクタは本来の位置の 100000 下にいる（STORE_Z）
#   字幕と目的の文は CLAUDE.md の決まりどおり、短い感覚の描写かキャラのセリフだけ。操作の案内は HUD の操作欄（BP の StoryHUD）
import math

STORE_Z = -100000.0
NO_TELE = (0.0, 0.0, STORE_Z)

# 待ち方（BP_StoryDirector.CheckStep と同じ番号）
WAIT_TIME, WAIT_REACH, WAIT_INTERACT, WAIT_KILL, WAIT_BOSS, WAIT_CHOICE, WAIT_SEQ, WAIT_LOSE, WAIT_BOSS_PART, \
    WAIT_RECOVERED, WAIT_CRYSTALS, WAIT_BEST_ERA, WAIT_JUMP = range(13)

# 行動（BP_StoryDirector.DoAction と同じ番号）
ACT = dict(none=0, e02=1, wake=2, facecam=3, viewback=4, clock=5, ruins=8, bell=13, chime=14, follow=15, unfollow=16,
           mask=17, timesignal=18, restart=19, guard_past=20, guard_present=21, guard_future=22, recovered=23)
END_DEFEAT, END_STOP, END_PAST, END_PRESENT, END_FUTURE, END_TRUE = 31, 32, 33, 34, 35, 36

# フェード: 1 白から明ける / 2 白へ / 3 黒から明ける / 4 黒へ
FADE_IN_WHITE, FADE_OUT_WHITE, FADE_IN_BLACK, FADE_OUT_BLACK = 1, 2, 3, 4

PAST, PRESENT, FUTURE, RUINS = 0, 1, 2, 3

# ---------------------------------------------------------------- 場所
PLAZA = (-2600.0, 0.0, 120.0)            # 時計塔の前の広場（どの時代も同じ）
HALL_WAKE = (-1010.0, 30.0, -19900.0)    # 時報機の間で目覚める所（E02 の最後と同じ）
HALL_ENTRY = (-2250.0, 0.0, -19900.0)    # 時報機の間の入口
HALL_BOSS = (-560.0, 0.0, -19905.0)      # 番人（Boss_Guardian_Future）の立ち位置
PAST_RIN = (-1300.0, 1150.0, 5.0)        # 過去のリン
TOWER_DOOR = (-1050.0, 0.0, 0.0)         # 塔の扉
CRYSTAL_WALL = (-1180.0, 0.0, 0.0)       # 未来の塔の前の結晶の壁
VOICE_CRYSTAL = (-1500.0, -700.0, 0.0)   # 廃墟の声の結晶
ROOM_DIAL = (60000.0, 0.0, -30000.0)     # 文字盤の間（仮の部屋。setup_story_level.py が作る）
ROOM_RECORD = (60000.0, 6000.0, -30000.0)  # 番人の記録室（仮の部屋）
TOP = (0.0, 0.0, 2800.0)                 # 廃墟の時計塔の頂上（仮の足場 Arena）
TOP_PLAYER = (-900.0, 0.0, 2900.0)
TOP_BOSS = (300.0, 0.0, 2900.0)
PAST_BOSS = (-1500.0, 0.0, 100.0)        # 過去の番人戦（広場）
PRESENT_BOSS = (-29400.0, 0.0, -2300.0)  # 現代の番人戦（C 地区、駅前）
PRESENT_BOSS_PLAYER = (-30600.0, 0.0, -2290.0)


def yaw_to(frm, to):
    return math.degrees(math.atan2(to[1] - frm[1], to[0] - frm[0]))


# 大きな歪み（① 〜 ⑪）。marker = 歪みの印を置く所、tele = 着く所（印へ向く）
#   fight = 出す敵のタグ（MB = 中ボス、E = 小さな敵）。choice = (A の名前, A を守る時代, A の字幕, B の名前, B の時代, B の字幕)
#   選択肢は docs/仮決め_2026-11-29_その2.md 第6節の表に合わせる。表で「廃墟＋1」だった ③⑥⑦ の B は、
#   守護値の対象外になったので仮に付け替えた（③ 未来、⑥ 未来、⑦ 過去。過去・現代・未来が 6 つずつになる。設定まとめ 第13節）
#   respawn = 中ボス戦の固定の生き返り地点（下の RESPAWN_*）

# 中ボス戦の生き返り地点（2026-12-05、楓さん「リスポーン地点はどっかに固定しようぜ」）。((x, y, z), 向き)
#   ふつうは倒れたら「ステップの始めの場所」（着く所）へ戻るが、中ボスは 3 体がそこへ寄ってくるので、戻ったとたんにまた倒れていた
#   （歩き確認 walk2: ① 4 回、⑦ 5 回、⑩ 4 回。間は 1.6〜2.5 秒）。そこで戦いの場の入口側に、戦いごとの固定の地点を決めて、そこへ戻す
#   区画 C の通り（① ④ ⑦）: 北の町から下りてくる側の、着く所の 26m 北。敵の初めの位置から 22〜31m、
#     前回倒れた所から 24m 以上（敵が寄ってくるのは 18m 以内）。向きは南（戦いの場のほう）
#   時報機の間（⑩）: 30m × 24m の閉じた部屋で 18m は離せないので、敵からいちばん遠い南西の隅（いちばん近い敵まで 15m、
#     敵の速さ 1.5m/秒 で、立っていれば寄ってくるまで約 9 秒）。向きは敵のほう
RESPAWN_C = ((-27400.0, -100.0, -2290.0), 180.0)
RESPAWN_D10 = ((ROOM_DIAL[0] - 1300.0, ROOM_DIAL[1] - 950.0, ROOM_DIAL[2] + 110.0), 35.0)

DIST = {
    1: dict(era=PAST, marker=(-30800.0, -1300.0, -2390.0), tele=(-30000.0, -300.0, -2300.0), fight="MB1", fight_name="目的：残鐘の大振り子を返す",
            respawn=RESPAWN_C,
            intro="鐘の音が、ひずんでいる",
            choice=("鐘楼を守る", PAST, "鐘の音が、澄んだ", "丘の下の暮らしを守る", PRESENT, "丘の下で、朝の支度の音がした")),
    2: dict(era=PAST, marker=(-1600.0, -29500.0, -4222.0), tele=(-800.0, -29000.0, -4085.0), fight="E2", fight_name="目的：錆びた衛兵を返す",
            intro="水車が、途中で止まっている",
            choice=("水車を守る", PAST, "水車が、また回りはじめた", "川下の家を守る", PRESENT, "川沿いの家に、明かりが灯った")),
    3: dict(era=PAST, marker=(23500.0, -1300.0, -2396.0), tele=(23500.0, 400.0, -2297.0), fight="E3", fight_name="目的：振り子コウモリを返す",
            intro="頁の文字が、にじんでいる",
            choice=("年代記を守る", PAST, "古い頁が、静かに閉じた", "塔の書庫を守る", FUTURE, "ガラスの書架に、光の頁が並んだ")),
    4: dict(era=PRESENT, marker=(-29600.0, 1300.0, -2396.0), tele=(-30000.0, -200.0, -2290.0), fight="MB4", fight_name="目的：雨籠の大傘を返す",
            respawn=RESPAWN_C,
            intro="信号が、赤のまま止まっている",
            choice=("交差点の日常を守る", PRESENT, "信号の音が、戻ってきた", "時報の正しさを守る", FUTURE, "遠い塔で、時を刻む音がそろった")),
    5: dict(era=PRESENT, marker=(23700.0, 1500.0, -2396.0), tele=(23500.0, -200.0, -2297.0), fight="E5", fight_name="目的：止まり傘を返す",
            intro="校庭の時計が、5時59分を指している",
            choice=("放課後を進める", PRESENT, "校庭から、笑い声がした", "古い名簿を守る", PAST, "古い頁の匂いがした")),
    6: dict(era=PRESENT, marker=(-1600.0, 23000.0, -3005.0), tele=(0.0, 22000.0, -2897.0), fight="E6", fight_name="目的：止まり傘を返す",
            intro="桜が、咲いたまま凍っている",
            choice=("公園の季節を進める", PRESENT, "花びらが、肩に落ちた",
                    "ドームの種を守る", FUTURE, "鈴音「……この桜、覚えてる？」|鈴音「いいよ。わたしの分、使って」|ガラスの向こうで、緑が揺れた")),
    7: dict(era=FUTURE, marker=(-29600.0, 1300.0, -2396.0), tele=(-30000.0, -200.0, -2290.0), fight="MB7", fight_name="目的：環衛の巨機を返す",
            respawn=RESPAWN_C,
            intro="光の線が、途中で切れている",
            choice=("人の出入りを守る", FUTURE, "光の線が、街をめぐりはじめた", "鐘楼の記録を守る", PAST, "鐘楼の帳面に、墨の匂いが戻った")),
    8: dict(era=FUTURE, marker=(-1600.0, -29500.0, -4222.0), tele=(-800.0, -29000.0, -4085.0), fight="E8", fight_name="目的：巡回機を返す",
            intro="青い水が、凍りついている",
            choice=("塔の冷却を守る", FUTURE, "青い水が、ふたたび流れた", "運河の流れを守る", PAST, "どこかで、水車のきしむ音がした")),
    9: dict(era=FUTURE, marker=(1200.0, 22800.0, -2999.0), tele=(0.0, 22000.0, -2897.0), fight="E9", fight_name="目的：巡回機を返す",
            intro="ドームの中の霧が、止まっている",
            choice=("ドームの植物を守る", FUTURE, "ドームの中に、温かい霧が満ちた", "公園の緑を守る", PRESENT, "公園の木々が、風に鳴った")),
}
D10_MARKER = (ROOM_DIAL[0] + 700.0, ROOM_DIAL[1], ROOM_DIAL[2] + 60.0)
D10_PLAYER = (ROOM_DIAL[0] - 900.0, ROOM_DIAL[1], ROOM_DIAL[2] + 110.0)
D11_MARKER = (-5600.0, 0.0, 0.0)
D11_PLAYER = (-3600.0, 0.0, 100.0)
RECORD_PANEL = (ROOM_RECORD[0] + 600.0, ROOM_RECORD[1], ROOM_RECORD[2] + 100.0)
RECORD_PLAYER = (ROOM_RECORD[0] - 700.0, ROOM_RECORD[1], ROOM_RECORD[2] + 110.0)

# 廃墟: 大きな結晶（タグ BigCrystal）。① 〜 ⑨ の歪みの跡（CrystalA）と、⑩（Crystal10）、⑪（Crystal11）
RUINS_CRYSTALS = [(-30800.0, -1300.0, -2396.0), (-1600.0, -29500.0, -4222.0), (23500.0, -1300.0, -2396.0),
                  (-29600.0, 1300.0, -2396.0), (23700.0, 1500.0, -2396.0), (-1600.0, 23000.0, -3005.0),
                  (-30200.0, 900.0, -2396.0), (-800.0, -29000.0, -4185.0), (1200.0, 22800.0, -2996.0)]
CRYSTAL10 = (ROOM_DIAL[0] + 300.0, ROOM_DIAL[1] + 500.0, ROOM_DIAL[2])
CRYSTAL11 = (-5200.0, 300.0, 0.0)

# 廃墟の三つの鐘（鐘楼跡・駅舎跡・塔の鐘）。(鐘の位置, 着く所)
BELLS = [((-31300.0, -900.0, -2405.0), (-30500.0, -400.0, -2290.0), "目的：鐘楼跡の鐘を鳴らす"),
         ((-29000.0, 1000.0, -2396.0), (-29800.0, 300.0, -2290.0), "目的：駅舎跡の鐘を鳴らす"),
         ((-1300.0, -300.0, 4.0), PLAZA, "目的：塔の鐘を鳴らす")]


# ---------------------------------------------------------------- ステップを作る道具
def step(label=None, wait=WAIT_TIME, num=0.0, pos=(0.0, 0.0, 0.0), tag="None", nxt=None, era=-1, era_req=-1, lock=0,
         max_era=-1, tele=None, yaw=0.0, pitch=-6.0, show="", hide="", act="none", obj="", lines=(), fade=0, boss=0,
         name="", move="None", move_to=(0.0, 0.0, 0.0), move_yaw=0.0, respawn=None):
    """respawn = ((x, y, z), 向き): 倒れたら戻る固定の地点（移動はしない。tele のあとに上書きする）。None なら tele のまま"""
    if isinstance(lines, str):
        lines = [lines]
    lines = [l for part in lines for l in part.split("|") if l]
    if wait == WAIT_TIME and not num:
        num = max(1.2, 4.0 * len(lines) + 0.6)
    return dict(label=label, wait=wait, num=float(num), pos=tuple(v if isinstance(v, str) else float(v) for v in pos), tag=tag, nxt=nxt, era=era,
                era_req=era_req, lock=lock, max_era=max_era, tele=tuple(float(v) for v in (tele or NO_TELE)), yaw=float(yaw),
                pitch=float(pitch), show=show, hide=hide, act=ACT[act] if isinstance(act, str) else int(act), obj=obj,
                lines="|".join(lines), fade=fade, boss=boss, name=name, move=move,
                move_to=tuple(float(v) for v in move_to), move_yaw=float(move_yaw),
                respawn=tuple(float(v) for v in (respawn[0] if respawn else NO_TELE)),
                respawn_yaw=float(respawn[1]) if respawn else 0.0)


def distortion(n, d):
    """大きな歪み 1 つ: 着く → 敵を返す → 歪みに手をかざす → どちらを守るか → A / B"""
    era = d["era"]
    a_name, a_era, a_lines, b_name, b_era, b_lines = d["choice"]
    guard = {PAST: "guard_past", PRESENT: "guard_present", FUTURE: "guard_future"}
    after = "d%d_end" % n
    return [
        step("d%d" % n, WAIT_REACH, 900, pos=d["marker"], era=era, era_req=era, lock=2, tele=d["tele"], fade=FADE_IN_BLACK,
             yaw=yaw_to(d["tele"], d["marker"]), show="D%d|%s" % (n, d["fight"]), lines=d["intro"], obj="目的：ひずみのほうへ",
             respawn=d.get("respawn")),
        step(None, WAIT_KILL, tag=d["fight"], lock=1, obj=d["fight_name"], respawn=d.get("respawn")),
        step(None, WAIT_INTERACT, 450, pos=d["marker"], tag="D%d" % n, era_req=era, lock=2, obj="目的：ひずみに手をかざす"),
        step("d%d_choice" % n, WAIT_CHOICE, act="recovered", obj="E　%s　／　左クリック　%s" % (a_name, b_name), nxt="d%d_b" % n),
        step(None, WAIT_TIME, act=guard[a_era], lines=a_lines, hide="D%d" % n, nxt=after),
        step("d%d_b" % n, WAIT_TIME, act=guard[b_era], lines=b_lines, hide="D%d" % n),
        step(after, WAIT_TIME, 0.5),
    ]


S = []
add = S.extend

# ---------------------------------------------------------------- 序章: 5時59分（E02）→ 時報機の間で目覚める → 番人との初戦（負け）
add([
    step("e02", WAIT_SEQ, act="e02", lock=1, max_era=PAST),
    step("wake", WAIT_TIME, 3.6, act="wake", era=FUTURE, lock=1, tele=HALL_WAKE, yaw=0.0, pitch=-4.0, lines="（……ここは？）"),
    step("loss", WAIT_LOSE, 40.0, boss=2, tag="BossHall", pos=HALL_BOSS, tele=HALL_WAKE, yaw=0.0, name="仮面の番人",
         obj="目的：身を守る"),
    step("loss_end", WAIT_TIME, act="bell", lock=1, fade=FADE_OUT_WHITE, lines="遠くで、鐘が鳴った"),
])

# ---------------------------------------------------------------- 過去（双剣）: リン → 衛兵 → 時代ダイヤル → ①②③ → 黒針の騎士
add([
    step("past", WAIT_REACH, 450, pos=PAST_RIN, tag="NPC_Rin", era=PAST, era_req=PAST, lock=1, max_era=PAST, tele=(-2300.0, 0.0, 120.0),
         yaw=yaw_to((-2300.0, 0.0), PAST_RIN), fade=FADE_IN_WHITE, lines="手の中のカケラが、針の形をしている", obj="目的：鐘の音のほうへ"),
    step(None, WAIT_TIME, lines=["リン「……あなた、鐘の音で来たの？」", "リン「来る……お願い、止めて」"]),
    step(None, WAIT_KILL, tag="EnemyPast", show="EnemyPast", obj="目的：錆びた衛兵と振り子コウモリを返す"),
    step("e19", WAIT_TIME, act="chime", lock=2, max_era=PRESENT, lines=["カケラが、鳴った", "リン「この街の歪み、あなたにも見えるの？」"]),
])
for n in (1, 2, 3):
    add(distortion(n, DIST[n]))
add([
    step("past_boss", WAIT_BOSS_PART, 0.5, boss=1, tag="BossPast", pos=PAST_BOSS, era=PAST, lock=1, tele=PLAZA, yaw=0.0,
         fade=FADE_IN_BLACK, name="黒針の騎士", obj="目的：黒針の騎士を退ける", lines="鐘の音が、止まった"),
    step(None, WAIT_TIME, lock=1, act="bell", fade=FADE_OUT_WHITE, lines="月の影が、双剣に宿った"),
])

# ---------------------------------------------------------------- 現代（銃）: 鈴音 → 止まり傘 → ④⑤⑥ → 雨止めの影
add([
    step("present", WAIT_REACH, 350, pos=(-1700.0, 350.0, 15.0), tag="NPC_Suzune", era=PRESENT, era_req=PRESENT, lock=1,
         max_era=PRESENT, tele=PLAZA, yaw=0.0, fade=FADE_IN_WHITE,
         move="NPC_Suzune", move_to=(-1700.0, 350.0, 15.0), move_yaw=yaw_to((-1700.0, 350.0), PLAZA) - 90.0,
         lines="手の中のカケラが、冷たい銃の形になった", obj="目的：人影のほうへ"),
    step("e20", WAIT_TIME, act="follow", lines=["鈴音「……カエデ？」", "鈴音「どうしたの？ 急ごう」"]),
    step(None, WAIT_KILL, tag="EnemyPresent", show="EnemyPresent", lock=2, obj="目的：止まり傘を返す"),
])
for n in (4, 5, 6):
    add(distortion(n, DIST[n]))
add([
    step("present_boss", WAIT_BOSS_PART, 0.5, boss=1, tag="BossPresent", pos=PRESENT_BOSS, era=PRESENT, lock=1,
         tele=PRESENT_BOSS_PLAYER, yaw=0.0, act="unfollow", fade=FADE_IN_BLACK, name="雨止めの影", obj="目的：雨止めの影を退ける",
         lines="雨の音が、途中で消えた"),
    step(None, WAIT_TIME, lock=1, fade=FADE_OUT_WHITE, lines="雨が、空の途中で止まっている"),
])

# ---------------------------------------------------------------- 未来（魔法）: RIN-06 → ⑦⑧⑨ → 結晶の壁 → 塔の扉 → 歯車の執行者 → とどめか見逃すか
add([
    step("future", WAIT_REACH, 450, pos=(-1700.0, 420.0, 0.0), tag="NPC_Rin06", era=FUTURE, era_req=FUTURE, lock=1, max_era=FUTURE,
         tele=PLAZA, yaw=0.0, fade=FADE_IN_WHITE, lines="手の中のカケラが、光の輪になった", obj="目的：人影のほうへ"),
    step("e22", WAIT_TIME, lock=2, lines=["RIN-06「……」", "RIN-06「約束の6時を、待っている」", "手首が、温かい"]),
])
for n in (7, 8, 9):
    add(distortion(n, DIST[n]))
add([
    step("wall", WAIT_INTERACT, 500, pos=CRYSTAL_WALL, tag="CrystalWall", era_req=FUTURE, era=FUTURE, lock=2, tele=PLAZA, yaw=0.0,
         fade=FADE_IN_BLACK, obj="目的：結晶に手をかざす"),
    step(None, WAIT_TIME, hide="CrystalWall", act="chime", lines="結晶が、溶けて崩れた"),
    step(None, WAIT_REACH, 260, pos=TOWER_DOOR, era_req=FUTURE, obj="目的：塔の扉から中へ入る"),
    step("hall", WAIT_TIME, era=FUTURE, lock=1, tele=HALL_ENTRY, yaw=0.0, pitch=-6.0, fade=FADE_IN_BLACK,
         lines="番人「……また来たのか。帳尻は、何度やっても合わない」"),
    step("hall_fight", WAIT_BOSS, boss=1, tag="BossHall", pos=HALL_BOSS, tele=HALL_ENTRY, yaw=0.0, lock=1, name="歯車の執行者",
         obj="目的：番人を鎮める"),
    # E09: ①「大切な人も消える」②仮面が割れる ③（5 つ以上取り戻していれば）記憶が流れ込む ④「もう、手は引いてやれない」
    step("e09", WAIT_TIME, boss=3, act="facecam", lines="番人「……私を倒したら、あなたの大切な人も消える」"),
    step(None, WAIT_TIME, 3.5, boss=3, act="mask"),
    step(None, WAIT_RECOVERED, 5, boss=3, nxt="e09_4"),
    step(None, WAIT_TIME, boss=3, lines=["冷たい手の記憶が、流れ込んでくる", "同じ朝が、何度も見えた"]),
    step("e09_4", WAIT_TIME, boss=3, act="viewback", lines="番人「……もう、手は引いてやれない」"),
    step("e09_choice", WAIT_CHOICE, boss=3, obj="左クリック　とどめを刺す　／　E　見逃す", nxt="defeat"),
    step("spare", WAIT_TIME, fade=FADE_OUT_WHITE, lines="番人「……見てこい。その先を」"),
])

# ---------------------------------------------------------------- 廃墟（E11）: 声の結晶 → ⑩（文字盤の間）→ 記録室 → ⑪ → 三つの鐘 → 頂上 → 最終戦
add([
    step("ruins", WAIT_TIME, act="ruins", era=RUINS, lock=2, max_era=RUINS, tele=PLAZA, yaw=0.0, fade=FADE_IN_WHITE,
         show="CrystalA", lines="（……静かだ）"),
    step(None, WAIT_INTERACT, 380, pos=VOICE_CRYSTAL, tag="VoiceCrystal", era_req=RUINS, obj="目的：かすかな音のほうへ"),
    step("voice", WAIT_TIME, hide="VoiceCrystal",
         lines=["結晶の中で、小さな鐘が鳴った", "「……カエデ。今年こそ、一緒に6時の鐘を聞こうね」"]),
    step(None, WAIT_REACH, 260, pos=TOWER_DOOR, era_req=RUINS, obj="目的：塔の扉から中へ入る"),
    step("d10", WAIT_KILL, tag="MB10", era=RUINS, lock=1, tele=D10_PLAYER, yaw=0.0, fade=FADE_IN_BLACK, show="D10|MB10",
         lines="文字盤の裏で、針が止まっている", obj="目的：十二刻の巨兵を返す", respawn=RESPAWN_D10),
    step(None, WAIT_INTERACT, 450, pos=D10_MARKER, tag="D10", era_req=RUINS, obj="目的：ひずみに手をかざす"),
    step(None, WAIT_TIME, act="recovered", hide="D10", show="Crystal10", lines="止まった針が、ひとつ震えた"),
    step(None, WAIT_REACH, 300, pos=(ROOM_DIAL[0] - 1100.0, ROOM_DIAL[1], ROOM_DIAL[2]), era_req=RUINS, obj="目的：上の階へ"),
    step("record", WAIT_INTERACT, 500, pos=RECORD_PANEL, era=RUINS, lock=1, tele=RECORD_PLAYER, yaw=0.0, fade=FADE_IN_BLACK,
         lines="紙の匂いと、止まった時報機の音がする", obj="目的：記録を読む"),
    step("e12", WAIT_TIME, lines=["記録「この廃墟は、直そうとして付けた傷だ」",
                                  "記録「救えたあいだも、押し出した先で消え続け、直すうちに請求がまたリンへ戻ってきた」",
                                  "記録「どれも、来なかった明日の澱だった」"]),
    step("d11", WAIT_INTERACT, 450, pos=D11_MARKER, tag="D11", era=RUINS, era_req=RUINS, lock=2, tele=D11_PLAYER, yaw=180.0,
         fade=FADE_IN_BLACK, show="D11", lines="崩れた石が、宙に浮いたまま止まっている", obj="目的：ひずみに手をかざす"),
    step(None, WAIT_TIME, act="recovered", hide="D11", show="Crystal11", lines="浮いていた石が、静かに降りた"),
])
for i, (bell, at, obj) in enumerate(BELLS):
    add([
        step("bell%d" % (i + 1), WAIT_INTERACT, 450, pos=bell, tag="Bell%d" % (i + 1), era=RUINS, era_req=RUINS, lock=2,
             tele=at, yaw=yaw_to(at, bell), fade=FADE_IN_BLACK, show="Bell%d" % (i + 1), obj=obj),
        step(None, WAIT_TIME, act="bell", hide="Bell%d" % (i + 1), lines="鐘が、鳴った"),
    ])
add([
    step("e13", WAIT_TIME, lines="塔の上で、扉の開く音がした"),
    step(None, WAIT_REACH, 260, pos=TOWER_DOOR, era_req=RUINS, obj="目的：塔の扉から頂上へ"),
    step("top", WAIT_TIME, era=RUINS, lock=1, tele=TOP_PLAYER, yaw=0.0, fade=FADE_IN_BLACK, show="Arena",
         lines="（……風が、止まっている）"),
    step("final1", WAIT_BOSS, boss=1, tag="BossFinal1", pos=TOP_BOSS, tele=TOP_PLAYER, yaw=0.0, lock=1, name="止まった時間",
         obj="目的：止まった時間を鎮める"),
    step(None, WAIT_TIME, lines="止まった時間が、形を変えた"),
    step("final2", WAIT_BOSS, boss=1, tag="BossFinal2", pos=(TOP_BOSS[0], TOP_BOSS[1], TOP_BOSS[2] + 200.0), tele=TOP_PLAYER,
         yaw=0.0, lock=2, name="止まった時間", obj="目的：止まった時間を鎮める"),
    step("final_end", WAIT_TIME, lines="「……カエデ。今年こそ、一緒に6時の鐘を聞こうね」"),
    step("final_choice", WAIT_CHOICE, obj="E　止めたままにする　／　左クリック　時計を動かす", nxt="move"),
    step("stop", WAIT_TIME, lock=1, lines="5時59分のまま、風だけが吹いている", nxt="end_stop"),
    step("move", WAIT_CRYSTALS, 11, nxt="era_branch"),
    step("true", WAIT_TIME, fade=FADE_OUT_WHITE, lines=["番人「……針を、進めよう」", "リン「うん。三人で」"]),
    step(None, WAIT_TIME, era=PRESENT, lock=1, tele=PLAZA, yaw=0.0, pitch=8.0, act="timesignal", fade=FADE_IN_WHITE,
         move="NPC_Suzune", move_to=(-2420.0, 170.0, 15.0), move_yaw=yaw_to((-2420.0, 170.0), PLAZA) - 90.0,
         lines=["6時の鐘が、鳴った", "鈴音「……おはよう、カエデ」"], nxt="end_true"),
    step("era_branch", WAIT_BEST_ERA, pos=("era_past", "era_present", "era_future")),
    step("era_past", WAIT_TIME, era=PAST, lock=1, max_era=PAST, tele=PLAZA, yaw=0.0, pitch=8.0, fade=FADE_IN_WHITE,
         lines=["時計が、動きだした", "（……もう、ほかの時代へは渡れない）"], nxt="end_past"),
    step("era_present", WAIT_TIME, era=PRESENT, lock=1, max_era=PRESENT, tele=PLAZA, yaw=0.0, pitch=8.0, act="clock",
         fade=FADE_IN_WHITE, lines=["時計が、動きだした", "（……もう、ほかの時代へは渡れない）"], nxt="end_present"),
    step("era_future", WAIT_TIME, era=FUTURE, lock=1, max_era=FUTURE, tele=PLAZA, yaw=0.0, pitch=8.0, fade=FADE_IN_WHITE,
         lines=["時計が、動きだした", "（……もう、ほかの時代へは渡れない）"], nxt="end_future"),
])

# ---------------------------------------------------------------- 敗北エンド（E10）: とどめを刺したとき
add([
    step("defeat", WAIT_TIME, lock=1, fade=FADE_OUT_BLACK, lines="番人「……時計が動くなら、それでいい」"),
    step(None, WAIT_TIME, era=PRESENT, lock=1, tele=PLAZA, yaw=0.0, pitch=24.0, act="clock", fade=FADE_IN_BLACK,
         lines=["（……誰か、いた気がする）", "ポケットが、温かい"], nxt="end_defeat"),
])

# ---------------------------------------------------------------- 終わり（エンドの番号を残し、黒へ → はじめから）
for label, code in (("end_defeat", END_DEFEAT), ("end_stop", END_STOP), ("end_past", END_PAST),
                    ("end_present", END_PRESENT), ("end_future", END_FUTURE), ("end_true", END_TRUE)):
    # 字幕は 1 行 4 秒なので、同じ行を 2 つ並べて黒の 9 秒のあいだ出しておく
    add([step(label, WAIT_TIME, 9.0, act=code, fade=FADE_OUT_BLACK, lines=["刻のカケラ　おわり"] * 2, nxt="restart")])
add([step("restart", WAIT_TIME, 999.0, act="restart")])


def resolve(steps=S):
    """ラベルを番号に直した表を返す（nxt と、いちばん多く守った時代の行き先 pos）"""
    idx = {}
    for i, s in enumerate(steps):
        if s["label"]:
            assert s["label"] not in idx, "ラベルが重なっている: %s" % s["label"]
            idx[s["label"]] = i
    out = []
    for i, s in enumerate(steps):
        s = dict(s)
        s["nxt"] = idx[s["nxt"]] if isinstance(s["nxt"], str) else (-1 if s["nxt"] is None else int(s["nxt"]))
        if s["wait"] == WAIT_BEST_ERA:
            s["pos"] = tuple(float(idx[v]) for v in s["pos"]) if isinstance(s["pos"][0], str) else s["pos"]
        out.append(s)
    return out, idx


if __name__ == "__main__":
    rows, idx = resolve()
    for i, s in enumerate(rows):
        print("%3d %-14s w=%-2d n=%-6s next=%-3d boss=%d act=%-2d %s %s" % (
            i, s["label"] or "", s["wait"], s["num"], s["nxt"], s["boss"], s["act"], s["obj"], s["lines"][:40]))
    print(len(rows), "steps")
