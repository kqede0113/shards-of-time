# 仮ボイス（Art/Audio/Voice/VO_*.wav、tools/voice/make_voices.py で作る）を取り込み、字幕に合わせて鳴らす係を置く
#   - /Game/ShardsOfTime/Audio/Voice/VO_* （SoundWave）
#   - BP_VoiceDirector: 画面の字幕（WBP_HUD の SubtitleText）が変わったら、同じ文の声を 2D で鳴らす。
#     対応表 Lines（字幕の文 → 声）は tools/voice/lines.json の subtitle から作る。進行のグラフには手を入れない
#   グラフは tools/unreal/finale_graphs/BP_VoiceDirector.*.lisp（write_graphs.py で書く）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_voice.py
import json
import os
import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(REPO, "Art", "Audio", "Voice")
DEST = "/Game/ShardsOfTime/Audio/Voice"
BPP = "/Game/ShardsOfTime/Blueprints/BP_VoiceDirector"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
bel = unreal.BlueprintEditorLibrary
out = []

tasks = []
for f in sorted(os.listdir(SRC)):
    if f.endswith(".wav"):
        t = unreal.AssetImportTask()
        t.filename = os.path.join(SRC, f)
        t.destination_path = DEST
        t.automated = True
        t.replace_existing = True
        t.save = True
        tasks.append(t)
at.import_asset_tasks(tasks)
out.append("imported %d voices" % len(tasks))

if eal.does_asset_exist(BPP):
    bp = unreal.load_asset(BPP)
else:
    fac = unreal.BlueprintFactory()
    fac.set_editor_property("parent_class", unreal.Actor)
    bp = at.create_asset("BP_VoiceDirector", "/Game/ShardsOfTime/Blueprints", unreal.Blueprint, fac)
have = [str(n) for n in bel.list_member_variable_names(bp)]
VARS = [("SliceDir", bel.get_object_reference_type(unreal.load_class(None, "/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C"))),
        ("LastText", bel.get_basic_type_by_name("string")),
        ("Lines", bel.get_map_type(bel.get_basic_type_by_name("string"), bel.get_object_reference_type(unreal.SoundBase)))]
for name, typ in VARS:
    if name not in have:
        out.append("+var %s %s" % (name, bel.add_member_variable(bp, name, typ)))
if "VoiceTick" not in [str(g) for g in bel.list_graph_names(bp)]:
    bel.add_function_graph(bp, "VoiceTick")
bel.compile_blueprint(bp)

spec = json.load(open(os.path.join(REPO, "tools", "voice", "lines.json"), encoding="utf-8"))
lines = {}
for ln in spec["lines"]:
    snd = unreal.load_asset("%s/VO_%s" % (DEST, ln["id"]))
    if snd:
        lines[ln["subtitle"]] = snd
cdo = unreal.get_default_object(bp.generated_class())
cdo.set_editor_property("Lines", lines)
eal.save_loaded_asset(bp)
out.append("lines %d" % len(lines))

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if not any(a.get_actor_label() == "VoiceDirector" for a in sub.get_all_level_actors()):
    a = sub.spawn_actor_from_class(bp.generated_class(), unreal.Vector(0, 0, 300), unreal.Rotator(0, 0, 0))
    a.set_actor_label("VoiceDirector")
    a.set_folder_path("Slice/Voice")
    out.append("placed VoiceDirector")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("\n".join(out))
