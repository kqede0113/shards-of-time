# 変更のあるレベルとアセットを全部保存する
import unreal
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("[save_all] done")
