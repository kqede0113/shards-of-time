#!/bin/sh
# 使い方（プレイ中に）: sh tools/unreal/measure_fps.sh <名前> "<era x y z yaw pitch>" [画面の割合 %]
# エディタを前面に出し（tools/unreal/focus_editor.ps1）、決めた場所で 10 秒の startfpschart / stopfpschart を取って、平均の fps と GPU / GameThread を書く
# 1440p 相当: 画面の割合 126.5（1920×1200 の画素数 × 1.6 = 2560×1440）
printf 'import unreal\nw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\nunreal.SystemLibrary.execute_console_command(w, open(unreal.Paths.project_saved_dir() + "fps_cmd.txt").read().strip())\n' > Saved/fps.py
cmd() { echo "$1" > Saved/fps_cmd.txt; python tools/unreal/run_in_editor.py Saved/fps.py >/dev/null; }
echo "$2" > Saved/era_cam.txt
python tools/unreal/run_in_editor.py tools/unreal/era_cam.py >/dev/null 2>&1
python tools/unreal/run_in_editor.py tools/unreal/cam.py >/dev/null 2>&1
cmd "r.ScreenPercentage ${3:-100}"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/unreal/focus_editor.ps1
python -c "import time; time.sleep(4)"
cmd startfpschart
python -c "import time; time.sleep(10)"
cmd stopfpschart
cmd "r.ScreenPercentage 100"
python -c "import time; time.sleep(3)"
f=$(ls -t Saved/Profiling/FPSChartStats/*/*.log | head -1)
echo "$1 ${3:-100}% | $(grep -E 'frames collected' $f | sed 's/.*for a //') | $(grep -E 'Average GPU' $f | sed 's/Average //') | $(grep -E 'Average GameThread' $f | sed 's/Average //')"
