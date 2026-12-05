# 刻のカケラ: 通しプレイのステップ表（tools/unreal/story_steps.py）を、BP_StoryDirector の配列に書き込む
#   クラスの既定値（CDO）と、レベルに置いた進行役の両方に書く（置いた物は既定値の変更を自動では受け取らないため）
#   ステップ表を直したら、これを流し直すだけでよい（グラフは書き直さなくてよい）
#
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_story_steps.py
import importlib
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import story_steps as SS  # noqa: E402
import sot_save  # noqa: E402
importlib.reload(SS)

rows, idx = SS.resolve()


def V(t):
    return unreal.Vector(float(t[0]), float(t[1]), float(t[2]))


arrays = {
    "SWait": [r["wait"] for r in rows], "SNum": [r["num"] for r in rows], "SPos": [V(r["pos"]) for r in rows],
    "STag": [unreal.Name(r["tag"]) for r in rows], "SNext": [r["nxt"] for r in rows], "SEra": [r["era"] for r in rows],
    "SEraReq": [r["era_req"] for r in rows], "SLock": [r["lock"] for r in rows], "SMaxEra": [r["max_era"] for r in rows],
    "STele": [V(r["tele"]) for r in rows], "SYaw": [r["yaw"] for r in rows], "SPitch": [r["pitch"] for r in rows],
    "SShow": [r["show"] for r in rows], "SHide": [r["hide"] for r in rows], "SAct": [r["act"] for r in rows],
    "SObj": [r["obj"] for r in rows], "SLines": [r["lines"] for r in rows], "SFade": [r["fade"] for r in rows],
    "SBoss": [r["boss"] for r in rows], "SName": [r["name"] for r in rows], "SMove": [unreal.Name(r["move"]) for r in rows],
    "SMoveTo": [V(r["move_to"]) for r in rows], "SMoveYaw": [r["move_yaw"] for r in rows],
    "SRespawn": [V(r["respawn"]) for r in rows], "SRespawnYaw": [r["respawn_yaw"] for r in rows],
}
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_StoryDirector")
# 置いた進行役にも書けるように、配列を「インスタンス編集可能」にする（何度流しても同じ）
for k in arrays:
    unreal.BlueprintEditorLibrary.set_blueprint_variable_instance_editable(bp, k, True)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
cls = bp.generated_class()
targets = [unreal.get_default_object(cls)]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    if a.get_class() == cls:
        targets.append(a)
for t in targets:
    for k, v in arrays.items():
        t.set_editor_property(k, v)
sot_save.save_asset(bp)
sot_save.save_dirty()
cdo = targets[0]
msg = "wrote %d steps to %d targets (CDO + %d placed). check: SWait[0]=%s SLines[5]=%s labels=%s" % (
    len(rows), len(targets), len(targets) - 1, cdo.get_editor_property("SWait")[0], cdo.get_editor_property("SLines")[5],
    {k: idx[k] for k in ("past", "present", "future", "ruins", "defeat", "end_true")})
with open(os.path.join(unreal.Paths.project_saved_dir(), "setup_story_steps_log.txt"), "w", encoding="utf-8") as fh:
    fh.write(msg)
print(msg)
