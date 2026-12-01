# 刻のカケラ: 試作の後半のブループリントに、変数と関数の入れ物を足す（setup_finale_assets.py のあと）
#   BP_Boss_Guardian  … 番人（歯車の執行者）の体力、状態、技の向き
#   BP_FinaleDirector … 後半の進行（段階、時間、関係するアクタ）
#   BP_EraManager     … InteractCount / AttackCount（E と左クリックの回数。後半のディレクターが見る）、RuinsUnlocked（番人を見逃すと廃墟が開く）
# グラフの中身は MCP の write_graph_dsl で書く（docs は tools/unreal/finale_graphs/*.lisp）
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_finale_vars.py
import os
import unreal

bel = unreal.BlueprintEditorLibrary
eal = unreal.EditorAssetLibrary
BP = "/Game/ShardsOfTime/Blueprints/"
out = []


def T(name):
    return bel.get_basic_type_by_name(name)


def O(path):
    return bel.get_object_reference_type(unreal.load_class(None, path))


def ensure(bp, vars_, funcs, defaults):
    have = [str(n) for n in bel.list_member_variable_names(bp)]
    for name, typ in vars_:
        if name not in have:
            ok = bel.add_member_variable(bp, name, typ)
            out.append("%s +%s %s" % (bp.get_name(), name, ok))
    graphs = [str(g) for g in bel.list_graph_names(bp)]
    for fn in funcs:
        if fn not in graphs:
            bel.add_function_graph(bp, fn)
            out.append("%s +fn %s" % (bp.get_name(), fn))
    bel.compile_blueprint(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    for k, v in defaults.items():
        cdo.set_editor_property(k, v)
    eal.save_loaded_asset(bp)


boss = unreal.load_asset(BP + "BP_Boss_Guardian")
ensure(boss,
       [("HP", T("real")), ("MaxHP", T("real")), ("Active", T("bool")), ("Dead", T("bool")),
        ("State", T("int")), ("StateTime", T("real")), ("Combo", T("int")), ("DidHit", T("bool")),
        ("DashDir", bel.get_struct_type(unreal.Vector.static_struct())), ("HomeLoc", bel.get_struct_type(unreal.Vector.static_struct())),
        ("LastText", T("string"))],
       ["BossTick", "BossHit", "ResetBoss", "SetTelegraph"],
       {"HP": 540.0, "MaxHP": 540.0})

era = unreal.load_asset(BP + "BP_EraManager")
ensure(era, [("InteractCount", T("int")), ("AttackCount", T("int")), ("RuinsUnlocked", T("bool"))], [], {})

fin = unreal.load_asset(BP + "BP_FinaleDirector")
ensure(fin,
       [("Stage", T("int")), ("StageTime", T("real")), ("LastInteract", T("int")), ("LastAttack", T("int")), ("VoiceCrystal", O("/Script/Engine.Actor")), ("FaceCam", O("/Script/Engine.Actor")),
        ("SliceDir", O("/Game/ShardsOfTime/Blueprints/BP_SliceDirector.BP_SliceDirector_C")),
        ("EraMgr", O("/Game/ShardsOfTime/Blueprints/BP_EraManager.BP_EraManager_C")),
        ("Boss", O("/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian.BP_Boss_Guardian_C")),
        ("HUD", O("/Game/ShardsOfTime/UI/WBP_HUD.WBP_HUD_C")),
        ("Rin06", O("/Script/Engine.Actor")), ("Crystal", O("/Script/Engine.Actor"))],
       ["InitFinale", "FinaleTick", "FinaleHUD", "EnterHall"],
       {})

with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_finale_vars_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("\n".join(out))
