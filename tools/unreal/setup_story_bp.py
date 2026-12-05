# 刻のカケラ: 通しプレイの進行役 BP_StoryDirector の入れ物（変数・配列・関数）を作る。あわせて、ほかの BP に足りない変数を足す
#   - BP_StoryDirector（新規、Actor）… 日常パートのあと（BP_SliceDirector の Stage 2 = 5時59分）から、エンディングまでを進める
#       ステップごとの中身は配列（SWait, SPos, ...）に入れる。中身は tools/unreal/story_steps.py、書き込みは setup_story_steps.py
#       グラフは tools/unreal/finale_graphs/BP_StoryDirector.*.lisp（write_graphs.py で書く）
#   - BP_EraManager.MaxEra … Q で渡れるいちばん先の時代（0 過去 … 3 廃墟）。章ごとに広げる（SwitchEra_Mid が見る）
#   - BP_Boss_Guardian.ParkLoc … 置いた場所（出番のないときに戻しておく所）。BeginPlay で覚える
#   - BP_Enemy.HP … 置いたアクタごとに変えられるようにする（中ボスは体力を多く）
#   - 効果音 SFX_Bell / SFX_TimeSignal を取り込む（tools/audio/make_story_sfx.py で作った自作の音）
# 何度流しても同じ結果（あるものは作り直さない）
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_story_bp.py
import os
import sys
import unreal
import toolset_registry
from editor_toolset.toolsets.blueprint import BlueprintTools as BT, ContainerType

bel = unreal.BlueprintEditorLibrary
eal = unreal.EditorAssetLibrary
BP = "/Game/ShardsOfTime/Blueprints/"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import sot_save  # noqa: E402  保存の前に読み取り専用を外す
out = []

# ------------------------------------------------------------------ 効果音
SFX_DST = "/Game/ShardsOfTime/Audio/SFX"
tasks = []
for name in ("SFX_Bell", "SFX_TimeSignal"):
    if unreal.EditorAssetLibrary.does_asset_exist(SFX_DST + "/" + name):
        continue   # 取り込み済み（作り直したときは消してから流す）
    src = os.path.join(REPO, "Art", "Audio", "SFX", name + ".wav")
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", src)
    t.set_editor_property("destination_path", SFX_DST)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    tasks.append(t)
if tasks:
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for t in tasks:
    out.append("imported %s" % list(t.get_editor_property("imported_object_paths")))

ARRAY = ContainerType.ARRAY


def ensure_vars(bp, spec):
    have = [str(n) for n in bel.list_member_variable_names(bp)]
    with toolset_registry.tool_raising_exceptions():
        for name, typ, arr in spec:
            if name in have:
                continue
            ct = ARRAY if arr else None
            if typ.startswith("/"):
                BT.add_object_variable(bp, name, unreal.load_class(None, typ), container_type=ct)
            else:
                BT.add_variable(bp, name, typ, container_type=ct)
            out.append("%s +%s%s" % (bp.get_name(), name, "[]" if arr else ""))


def ensure_fn(bp, name, params):
    with toolset_registry.tool_raising_exceptions():
        g = BT.add_function_graph(bp, name)
        nodes = unreal.BlueprintGraphEditor.get_graph_editor(g).list_all_nodes()
        entry = [n for n in nodes if n.get_class().get_name() == "K2Node_FunctionEntry"]
        have = [str(p.get_pin_name()) for p in BT._list_pins(entry[0], unreal.EdGraphPinDirection.EGPD_OUTPUT)] if entry else []
        for pname, ptype in params:
            if pname not in have:
                BT.add_function_param(g, pname, ptype, True)
                out.append("%s.%s +param %s" % (bp.get_name(), name, pname))


# ------------------------------------------------------------------ BP_StoryDirector
path = BP + "BP_StoryDirector"
if not eal.does_asset_exist(path):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    sd = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_StoryDirector", BP.rstrip("/"), unreal.Blueprint, f)
    out.append("created BP_StoryDirector")
sd = unreal.load_asset(path)
for nm in ("SShow", "SHide"):
    if nm in [str(n) for n in BT.list_variables(sd)]:
        arr = unreal.get_default_object(sd.generated_class()).get_editor_property(nm)   # 写しが返る（CDO は変わらない）
        arr.append("probe")
        if isinstance(arr[0], unreal.Name):
            with toolset_registry.tool_raising_exceptions():
                BT.remove_variable(sd, nm)
            out.append("removed %s (name[] -> string[])" % nm)

OBJ_SLICE = "/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C"
OBJ_FINALE = "/Game/ShardsOfTime/Blueprints/BP_FinaleDirector.BP_FinaleDirector_C"
OBJ_ERA = "/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C"
OBJ_BOSS = "/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C"
OBJ_KAEDE = "/Game/ShardsOfTime/Blueprints/BP_Kaede.BP_Kaede_C"
OBJ_HUD = "/Game/ShardsOfTime/UI/WBP_HUD.WBP_HUD_C"
OBJ_SEQP = "/Script/LevelSequence.LevelSequencePlayer"
OBJ_ACTOR = "/Script/Engine.Actor"

ensure_vars(sd, [
    # 進み
    ("Active", "bool", False), ("Step", "int", False), ("StepTime", "float", False), ("Entered", "bool", False),
    ("Done", "bool", False), ("NextStep", "int", False),
    ("LastInteract", "int", False), ("LastAttack", "int", False), ("Pressed", "bool", False), ("Struck", "bool", False),
    ("GuardPast", "int", False), ("GuardPresent", "int", False), ("GuardFuture", "int", False),
    ("Crystals", "int", False), ("Ending", "int", False), ("FollowSuzune", "bool", False), ("HUDHidden", "bool", False),
    ("PickupTime", "float", False), ("BossArmed", "bool", False), ("LineNow", "string", False),
    ("Recovered", "int", False), ("TargetLoc", "Vector", False),
    # 相手
    ("SliceDir", OBJ_SLICE, False), ("FinaleDir", OBJ_FINALE, False), ("EraMgr", OBJ_ERA, False), ("HUD", OBJ_HUD, False),
    ("Boss", OBJ_BOSS, False), ("Kaede", OBJ_KAEDE, False), ("SeqPlayer", OBJ_SEQP, False), ("Suzune", OBJ_ACTOR, False),
    ("FaceCam", OBJ_ACTOR, False), ("Fog", OBJ_ACTOR, False),
    # いまのステップ（EnterStep が配列から写す）
    ("CurWait", "int", False), ("CurNum", "float", False), ("CurPos", "Vector", False), ("CurTag", "name", False),
    ("CurNext", "int", False), ("CurEraReq", "int", False), ("CurBoss", "int", False), ("CurName", "string", False),
    ("CurObj", "string", False), ("CurLines", "string", True), ("CurTele", "Vector", False),
    # ステップごとの配列（story_steps.py）
    ("SWait", "int", True), ("SNum", "float", True), ("SPos", "Vector", True), ("STag", "name", True), ("SNext", "int", True),
    ("SEra", "int", True), ("SEraReq", "int", True), ("SLock", "int", True), ("SMaxEra", "int", True),
    ("STele", "Vector", True), ("SYaw", "float", True), ("SPitch", "float", True),
    ("SShow", "string", True), ("SHide", "string", True), ("SAct", "int", True), ("SObj", "string", True), ("SLines", "string", True),
    ("SFade", "int", True), ("SBoss", "int", True), ("SName", "string", True),
    ("SMove", "name", True), ("SMoveTo", "Vector", True), ("SMoveYaw", "float", True),
    ("SRespawn", "Vector", True), ("SRespawnYaw", "float", True),   # 中ボス戦の固定の生き返り地点と向き（2026-12-05）
])
for fn, params in (("InitStory", []), ("ParkBosses", []), ("TakeOver", []), ("StoryTick", [("DeltaSeconds", "float")]), ("EnterStep", []),
                   ("DoAction", [("Act", "int")]), ("CheckStep", []), ("StoryHUD", []), ("CrystalPickup", []),
                   ("FollowTick", [("DeltaSeconds", "float")])):
    ensure_fn(sd, fn, params)
bel.compile_blueprint(sd)
sot_save.save_asset(sd)

# ------------------------------------------------------------------ ほかの BP
era = unreal.load_asset(BP + "BP_EraManager")
ensure_vars(era, [("MaxEra", "int", False)])
bel.compile_blueprint(era)
unreal.get_default_object(era.generated_class()).set_editor_property("MaxEra", 3)
sot_save.save_asset(era)

boss = unreal.load_asset(BP + "BP_Boss_Guardian")
ensure_vars(boss, [("ParkLoc", "Vector", False)])
with toolset_registry.tool_raising_exceptions():
    BT.set_variable_instance_editable(boss, "MaxHP", True)   # 置いた番人ごとに体力を変える（最終戦の第2形態など）
bel.compile_blueprint(boss)
sot_save.save_asset(boss)

kaede = unreal.load_asset(BP + "BP_Kaede")
ensure_vars(kaede, [("StoryRespawn", "bool", False),    # 進行役がいるときは、倒れたら RespawnLoc（ステップの始めの場所）へ
                    ("RespawnYaw", "float", False)])    # 倒れて戻ったときに向く向き。-900 より小さければ向きは変えない（2026-12-05）
bel.compile_blueprint(kaede)
unreal.get_default_object(kaede.generated_class()).set_editor_property("RespawnYaw", -999.0)
sot_save.save_asset(kaede)

enemy = unreal.load_asset(BP + "BP_Enemy")
ensure_vars(enemy, [("StartLoc", "Vector", False)])   # はじめに動き出した所。カエデが倒れたら ReturnHome でここへ戻る（2026-12-05）
ensure_fn(enemy, "ReturnHome", [])
with toolset_registry.tool_raising_exceptions():
    BT.set_variable_instance_editable(enemy, "HP", True)
bel.compile_blueprint(enemy)
sot_save.save_asset(enemy)
out.append("BP_Enemy.HP instance editable")

# 通しプレイの自動確認（test_story.py）が、プレイ中に書き換える変数は「インスタンス編集可能」にする
#   （そうしないと Python の set_editor_property が「cannot be edited on instances」で断る）
for p, names in (("BP_StoryDirector", ("Step", "StepTime", "Entered", "Crystals", "Recovered", "GuardPast", "GuardPresent", "GuardFuture")),
                 ("BP_SliceDirector", ("Stage",)), ("BP_Kaede", ("HP",))):
    b = unreal.load_asset(BP + p)
    for nm in names:
        bel.set_blueprint_variable_instance_editable(b, nm, True)
    bel.compile_blueprint(b)
    sot_save.save_asset(b)
    out.append("%s: instance editable %s" % (p, ", ".join(names)))

for p in ("BP_StoryDirector", "BP_EraManager", "BP_Boss_Guardian", "BP_Enemy", "BP_Kaede"):
    b = unreal.load_asset(BP + p)
    out.append("%s status=%s vars=%d" % (p, b.get_editor_property("status"), len(bel.list_member_variable_names(b))))
with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_story_bp_log.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print("\n".join(out))
