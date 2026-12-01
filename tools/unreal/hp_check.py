# カエデの体力の確かめ（プレイ中に流す）: ふつうの 30 ダメージのあと、マイナスのダメージ（-900）を入れて体力を見る
# 結果は Saved/hp_check.txt。上限（100）を超えなければよい
import os
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = unreal.GameplayStatics.get_player_character(w, 0)
out = ["start %.1f" % pc.get_editor_property("HP")]
unreal.GameplayStatics.apply_damage(pc, 30.0, None, None, None)
out.append("after +30 damage %.1f" % pc.get_editor_property("HP"))
unreal.GameplayStatics.apply_damage(pc, -900.0, None, None, None)
out.append("after -900 damage %.1f" % pc.get_editor_property("HP"))
open(os.path.join(unreal.Paths.project_saved_dir(), "hp_check.txt"), "w").write("\n".join(out))
print("\n".join(out))
