# boss_anim_log.py で止めた時間を戻す
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
unreal.GameplayStatics.set_global_time_dilation(w, 1.0)
