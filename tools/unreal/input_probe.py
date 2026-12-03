# 単体起動（-game）またはプレイ中に、攻撃・時代の状態を読む（入力の確かめ用）。結果は Saved/input_probe.txt に足す
import os
import unreal

game = None
for wd in unreal.ObjectIterator(unreal.World):
    if wd.get_name() != "Default__World" and unreal.GameplayStatics.get_player_character(wd, 0):
        game = wd
pc = unreal.GameplayStatics.get_player_character(game, 0)
em = [d for d in unreal.GameplayStatics.get_all_actors_of_class(game, unreal.Actor) if d.get_class().get_name().startswith("BP_EraManager")][0]
km = [c for c in pc.get_components_by_class(unreal.SkeletalMeshComponent) if c.get_name() == "KaedeMesh"][0]
m = km.get_anim_instance().get_current_active_montage()
line = "t %.1f combo %s attackcount %s era %s montage %s" % (unreal.GameplayStatics.get_time_seconds(game), pc.get_editor_property("ComboIdx"),
                                                            em.get_editor_property("AttackCount"), em.get_editor_property("CurrentEra"), m.get_name() if m else None)
open(os.path.join(unreal.Paths.project_saved_dir(), "input_probe.txt"), "a").write(line + "\n")
