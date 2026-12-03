# 試しの手順（自動操作）の始めに、イベントムービー（BP_EventMovie）を飛ばす（2026-12-03）
#   ゲームの始めにオープニング（約 20 秒）が流れ、そのあいだカエデの入力が切れるため。
#   BP_EventMovie.SkipMovie: まだ始まっていなければ始めない。流れていれば最後へ進めて止める（BP の Tick が次のコマで入力を戻す）
#   使い方（プレイ中のスクリプトから）: exec(open(os.path.join(os.path.dirname(__file__), "skip_event_movie.py"), encoding="utf-8").read(), {"unreal": unreal, "WORLD": w})
import unreal  # noqa: F811

for _d in unreal.GameplayStatics.get_all_actors_of_class(WORLD, unreal.Actor):  # noqa: F821
    if _d.get_class().get_name().startswith("BP_EventMovie"):
        _d.call_method("SkipMovie")
