#!/bin/sh
# 使い方（プレイ中に）: sh tools/unreal/era_shot.sh <era> <x> <y> <z> <yaw> <pitch> <写真の名前>
# 時代を直接決め、進行役を止めてから撮る（tools/unreal/era_cam.py → cam.py → review_shot.sh）。5 秒待って明るさをなじませる
echo "$1 $2 $3 $4 $5 $6" > Saved/era_cam.txt
python tools/unreal/run_in_editor.py tools/unreal/era_cam.py >/dev/null 2>&1
python tools/unreal/run_in_editor.py tools/unreal/cam.py >/dev/null 2>&1
python -c "import time; time.sleep(5)"
sh tools/unreal/review_shot.sh "$7"
