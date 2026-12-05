# 心情と天気（docs/イベントムービー.md の「心情と天気・光・色調」）をゲームの節目につなぐ BP_MoodWeather を作り、L_TowerStreet に 1 つ置く（2026-12-05）
#   値は tools/unreal/mood_weather.json（moods）。どの節目でどの心情にするかは、ここの STEP_MOOD（通しプレイの進行役のステップの名前 → 心情）と
#   json の slice_stage_mood（日常パートの段 → 心情）。どちらも BP_MoodWeather の配列の既定値に書く
#   中身のグラフは tools/unreal/finale_graphs/BP_MoodWeather.*.lisp（write_graphs.py で書く）
#   部品: Rain（NS_Weather。カメラについていく）、AmbWind（AMB_Dawn: 風と遠い街）、AmbRain（AMB_RainLight）、
#         PPCold / PPWarm（色温度と彩度。効き（BlendWeight）だけを心情で動かす。設定の構造体は毎コマ書き換えない）
# 何度流しても同じ結果
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_mood_weather.py
import json
import os
import sys

import unreal
import toolset_registry
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sot_save  # noqa: E402
import story_steps  # noqa: E402

bel = unreal.BlueprintEditorLibrary
eal = unreal.EditorAssetLibrary
BP = "/Game/ShardsOfTime/Blueprints/"
NAME = "BP_MoodWeather"
out = []
J = json.load(open(os.path.join(HERE, "mood_weather.json"), encoding="utf-8"))
MOODS = sorted(J["moods"])                      # "E01" … の並び = 心情の番号
MI = {k: i for i, k in enumerate(MOODS)}
PAUSE, KEEP = -1, -2                             # -1: ムービーの中（シーケンスが天気を動かすので、こちらは書かない）/ -2: 前の心情のまま

# 通しプレイの進行役のステップ → 心情。書いていないステップは前の心情のまま
#   戦闘の最中は天気を動かさない（docs）ので、戦いのステップではなく、その前後の語りのステップで変える
STEP_MOOD = {
    "e02": PAUSE,          # E02 のムービー（LS_RinVanish が光・雨・濡れを動かす）
    "wake": "E03",         # 時報機の間で目覚める（屋内。止まった粒子）
    "loss": "E04",
    "past": "E05",         # 過去へ。鐘のあと晴れていく（15 秒）
    "+past_boss": "E06",   # 「+名前」= そのステップの次（過去の番人戦のあと、晴れ間。40 秒で乾く）
    "present": "E07",      # 現代、止まった雨
    "future": "E07",       # 未来も止まった世界（止まった雨）。表に未来の着いたところの行は無いので、現代と同じ心情（仮）
    "hall": "E08",         # 未来の塔の中、時報機の間
    "e09": "E09",
    "ruins": "E11",
    "record": "E12",
    "d11": "E11",
    "e13": "E13",
    "top": "E14",
    "stop": "E15",
    "true": "E17",
    "era_past": "E16", "era_present": "E16", "era_future": "E16",
    "defeat": "E10",
}

steps = story_steps.S
labels = [s["label"] for s in steps]
step_mood = [KEEP] * len(steps)
for key, mood in STEP_MOOD.items():
    lab = key.lstrip("+")
    if lab not in labels:
        out.append("WARN step %s がない" % lab)
        continue
    i = labels.index(lab) + (1 if key.startswith("+") else 0)
    step_mood[i] = mood if isinstance(mood, int) else MI[mood]
slice_mood = [MI[m] if m != "E02" else MI["E02"] for m in J["slice_stage_mood"]]

# ------------------------------------------------------------------ BP
path = BP + NAME
if not eal.does_asset_exist(path):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, BP.rstrip("/"), unreal.Blueprint, f)
    out.append("created " + NAME)
bp = unreal.load_asset(path)

so = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def comps():
    res = {}
    for h in so.k2_gather_subobject_data_for_blueprint(bp):
        d = lib.get_data(h)
        o = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
        if o:
            res[o.get_name().replace("_GEN_VARIABLE", "")] = (h, o)
    return res


def ensure_comp(name, cls):
    c = comps()
    if name in c:
        return c[name][1]
    root = so.k2_gather_subobject_data_for_blueprint(bp)[0]
    h, fail = so.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=bp))
    so.rename_subobject(h, name)
    out.append("+comp %s" % name)
    return comps()[name][1]


rain = ensure_comp("Rain", unreal.NiagaraComponent)
rain.set_editor_property("asset", unreal.load_asset("/Game/ShardsOfTime/FX/NS_Weather"))
rain.set_editor_property("auto_activate", True)
rain.set_editor_property("absolute_location", True)
rain.set_editor_property("absolute_rotation", True)
for nm, cls_, snd in (("AmbWind", unreal.AudioComponent, "AMB_Dawn"), ("AmbRain", unreal.AudioComponent, "AMB_RainLight")):
    a = ensure_comp(nm, cls_)
    s = unreal.load_asset("/Game/ShardsOfTime/Audio/Ambience/" + snd)
    if not s.get_editor_property("looping"):
        s.set_editor_property("looping", True)
        sot_save.save_asset(s)
        out.append("looping %s" % snd)
    a.set_editor_property("sound", s)
    a.set_editor_property("auto_activate", True)
    a.set_editor_property("volume_multiplier", 0.001)


def pp(name, temp, sat, bias):
    c = ensure_comp(name, unreal.PostProcessComponent)
    c.set_editor_property("unbound", True)
    c.set_editor_property("priority", 2.0)
    c.set_editor_property("blend_weight", 0.0)
    st = c.get_editor_property("settings")
    st.set_editor_property("override_white_temp", True)
    st.set_editor_property("white_temp", temp)
    st.set_editor_property("override_color_saturation", True)
    st.set_editor_property("color_saturation", unreal.Vector4(sat, sat, sat, 1.0))
    st.set_editor_property("override_auto_exposure_bias", True)
    st.set_editor_property("auto_exposure_bias", bias)
    c.set_editor_property("settings", st)


# 効き 1 のとき: 冷たい = 7400K・彩度 -20%・-0.15 段、あたたかい = 5600K・彩度 +12%・+0.1 段。心情の warm（-1〜1）がそのまま効き
#   例: E02（warm -0.35）→ 約 6800K・彩度 -7%、E17（+0.5）→ 約 6050K・彩度 +6%
pp("PPCold", 7400.0, 0.8, -0.15)
pp("PPWarm", 5600.0, 1.12, 0.1)

ARR = ContainerType.ARRAY
have = [str(n) for n in bel.list_member_variable_names(bp)]
spec = [(n, "float", True) for n in ("MCloud", "MRain", "MFrozen", "MWet", "MSun", "MWarm", "MAmb", "MRainSnd", "MBlend")]
spec += [("StepMood", "int", True), ("SliceMood", "int", True), ("MoodNames", "string", True)]
spec += [(n, "float", False) for n in ("CCloud", "CRain", "CFrozen", "CWet", "CSun", "CWarm", "CAmb", "CRainSnd", "ChangeT")]
spec += [("Mood", "int", False), ("Paused", "bool", False), ("CloudMID", "/Script/Engine.MaterialInstanceDynamic", False)]
with toolset_registry.tool_raising_exceptions():
    for n, t, arr in spec:
        if n not in have:
            if t.startswith("/"):
                BT.add_object_variable(bp, n, unreal.load_class(None, t))
            else:
                BT.add_variable(bp, n, t, container_type=ARR if arr else None)
            out.append("+var %s" % n)
    for fn in ("MoodTick",):
        BT.add_function_graph(bp, fn)
g = unreal.load_object(None, path + "." + NAME + ":MoodTick")
try:
    with toolset_registry.tool_raising_exceptions():
        BT.add_function_param(g, "DeltaSeconds", "float", True)   # イベントグラフの Tick から渡す
    out.append("+param MoodTick.DeltaSeconds")
except RuntimeError:
    pass   # もうある
for n in ("StepMood", "SliceMood"):   # レベルに置いたものでも節目の対応を変えられるように（確かめるときも外から書ける）
    bel.set_blueprint_variable_instance_editable(bp, n, True)
bel.compile_blueprint(bp)

cdo =unreal.get_default_object(bp.generated_class())
col = {"MCloud": "cloud", "MRain": "rain", "MFrozen": "frozen", "MWet": "wet", "MSun": "sun", "MWarm": "warm", "MRainSnd": "rain_snd", "MBlend": "blend"}
for var, key in col.items():
    cdo.set_editor_property(var, [float(J["moods"][m][key]) for m in MOODS])
cdo.set_editor_property("MAmb", [float(max(J["moods"][m]["wind"], J["moods"][m]["city"])) for m in MOODS])
cdo.set_editor_property("StepMood", step_mood)
cdo.set_editor_property("SliceMood", slice_mood)
cdo.set_editor_property("MoodNames", MOODS)
cdo.set_editor_property("Mood", -1)
bel.compile_blueprint(bp)
out.append("saved %s" % sot_save.save_asset(bp))
out.append("moods %s" % MOODS)
out.append("step moods: %s" % [(labels[i], step_mood[i] if step_mood[i] < 0 else MOODS[step_mood[i]]) for i in range(len(steps)) if step_mood[i] != KEEP])

# ------------------------------------------------------------------ レベルに 1 つ置く
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
cls = unreal.load_class(None, path + "." + NAME + "_C")
placed = [a for a in eas.get_all_level_actors() if a.get_class() == cls]
if not placed:
    a = eas.spawn_actor_from_class(cls, unreal.Vector(-2600, 0, 400), unreal.Rotator(0, 0, 0))
    a.set_actor_label("MoodWeather")
    out.append("placed MoodWeather")
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
else:
    out.append("already placed %d" % len(placed))
clouds = [a.get_actor_label() for a in eas.get_all_level_actors() if "VolumetricCloud" in a.get_class().get_name()]
out.append("volumetric clouds in level: %s" % clouds)
open(unreal.Paths.project_saved_dir() + "setup_mood_weather.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
