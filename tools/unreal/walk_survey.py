# 刻のカケラ: 歩き確認の地図の下地（2026-12-05）。プレイ中（PIE）に、時代ごとの当たり判定で上から床の高さを調べる
#   Saved/walk_survey/<名前>.bin（float32 の 高さ, 法線z をならべたもの。何もなければ NaN）と <名前>.json（範囲と大きさ）
#   街（200cm ごと、各時代）と、地下の時報機の間・仮の部屋・頂上の足場（50cm ごと、天井の下から）
#   時代を切り替えるので、歩き確認（walk_story.py）と同時には流さない。地図にするのは walk_maps.py（ふつうの python）
#   仮の部屋や頂上の足場は、出番まで本来の位置の 100000 下にしまってあるので、調べる前に（このプレイの中だけ）上げる。
#   プレイを止めれば元に戻る（レベルは変えない）
#   使い方: python tools/unreal/run_in_editor.py tools/unreal/walk_survey.py
#     一部だけ: Saved/walk_survey_cfg.json に {"only": ["town_3", "rooms"]}（1 回のエディタの止まりを短くしたいとき）
import json
import os
import struct
import time

import unreal

SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
OUT = os.path.join(SAVED, "walk_survey")
os.makedirs(OUT, exist_ok=True)

# (名前, 時代, x0, y0, x1, y1, 間隔, 上, 下)
BOXES = [("town_%d" % e, e, -36000.0, -36000.0, 36000.0, 36000.0, 200.0, 20000.0, -20000.0) for e in (0, 1, 2, 3)]
BOXES += [
    ("hall", 2, -3600.0, -2600.0, 1600.0, 2600.0, 50.0, -19200.0, -21000.0),
    ("rooms", 3, 58000.0, -2000.0, 62000.0, 8000.0, 50.0, -29250.0, -30600.0),
    ("top", 3, -2000.0, -2000.0, 2000.0, 2000.0, 50.0, 3600.0, 2400.0),
]

CFG_P = os.path.join(SAVED, "walk_survey_cfg.json")
ONLY = json.load(open(CFG_P)).get("only") if os.path.exists(CFG_P) else None
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if w is None:
    raise SystemExit("プレイ（PIE）を始めてから流す")
# しまってある物（z < -60000）を本来の位置へ（このプレイの中で 1 回だけ）
if getattr(unreal, "_walk_survey_raised", None) != w.get_name():
    n = 0
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
        l = a.get_actor_location()
        if l.z < -60000.0:
            a.set_actor_location(unreal.Vector(l.x, l.y, l.z + 100000.0), False, True)
            n += 1
    unreal._walk_survey_raised = w.get_name()
    print("raised", n)
em = None
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
    if a.get_class().get_name().startswith("BP_EraManager"):
        em = a
pl = unreal.GameplayStatics.get_player_character(w, 0)
V = unreal.Vector
CH = unreal.TraceTypeQuery.ECC_VISIBILITY
NONE = unreal.DrawDebugTrace.NONE
era0 = em.get_editor_property("CurrentEra")
done = []
for name, era, x0, y0, x1, y1, step, ztop, zbot in BOXES:
    if ONLY and name not in ONLY:
        continue
    if em.get_editor_property("CurrentEra") != era:
        em.call_method("SetEra", (era,))
    t = time.perf_counter()
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    buf = bytearray()
    for j in range(ny):
        y = y0 + j * step
        for i in range(nx):
            x = x0 + i * step
            r = unreal.SystemLibrary.line_trace_single(w, V(x, y, ztop), V(x, y, zbot), CH, False, [pl], NONE, True)
            z, nz = float("nan"), 0.0
            if r:
                tt = r.to_tuple()
                if tt[0] and not tt[1]:
                    z, nz = tt[4].z, tt[7].z
            buf += struct.pack("<ff", z, nz)
    with open(os.path.join(OUT, name + ".bin"), "wb") as fh:
        fh.write(bytes(buf))
    with open(os.path.join(OUT, name + ".json"), "w") as fh:
        json.dump({"name": name, "era": era, "box": [x0, y0, x1, y1, step], "nx": nx, "ny": ny, "z": [ztop, zbot],
                   "sec": round(time.perf_counter() - t, 1)}, fh)
    done.append("%s %dx%d %.1fs" % (name, nx, ny, time.perf_counter() - t))
em.call_method("SetEra", (era0,))
with open(os.path.join(OUT, "done.txt"), "a", encoding="utf-8") as fh:
    fh.write("\n".join(done) + "\n")
print("walk_survey done", done)
