#!/bin/sh
# 刻のカケラ: 真エンド以外のエンドを、分かれ道のステップから始めて順に確かめる（開発用、2026-12-05）
#   エディタを 1 つだけ開いておく（プレイは止めておく）。結果は Saved/test_story_<名前>.txt と Saved/Screenshots/story_<日付>/<名前>/
#   真エンドの通し（日常パートから）は: rm -f Saved/test_story_cfg.json; プレイを始めてから python tools/unreal/run_in_editor.py tools/unreal/test_story.py
cd "$(dirname "$0")/../.."
T=$(mktemp -d)
cat > "$T/pie_start.py" <<'PY'
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if not les.is_in_play_in_editor():
    les.editor_request_begin_play()
PY
cat > "$T/pie_stop.py" <<'PY'
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play()
PY
run() {   # run <名前> <設定の JSON>
  echo "$2" > Saved/test_story_cfg.json
  rm -f "Saved/test_story_$1.txt"
  python tools/unreal/run_in_editor.py "$T/pie_stop.py" > /dev/null 2>&1; sleep 4
  python tools/unreal/run_in_editor.py "$T/pie_start.py" > /dev/null 2>&1; sleep 14
  python tools/unreal/run_in_editor.py tools/unreal/test_story.py > /dev/null 2>&1
  timeout 240 sh -c "until grep -q 'まとめ' Saved/test_story_$1.txt 2>/dev/null; do sleep 3; done"
  echo "== $1"; grep -a "step \|まとめ\|WARN\|after restart\|choose" "Saved/test_story_$1.txt" | cut -c1-200
}
run defeat '{"name": "defeat", "start": "e09_choice", "choices": {"e09_choice": "click"}}'
run stop '{"name": "stop", "start": "final_choice", "state": {"Crystals": 11}, "choices": {"final_choice": "E"}}'
run past '{"name": "past", "start": "final_choice", "state": {"Crystals": 3, "GuardPast": 5, "GuardPresent": 2, "GuardFuture": 2}, "choices": {"final_choice": "click"}}'
run present '{"name": "present", "start": "final_choice", "state": {"Crystals": 3, "GuardPast": 2, "GuardPresent": 5, "GuardFuture": 2}, "choices": {"final_choice": "click"}}'
run future '{"name": "future", "start": "final_choice", "state": {"Crystals": 3, "GuardPast": 2, "GuardPresent": 2, "GuardFuture": 5}, "choices": {"final_choice": "click"}}'
python tools/unreal/run_in_editor.py "$T/pie_stop.py" > /dev/null 2>&1
rm -f Saved/test_story_cfg.json
rm -rf "$T"
