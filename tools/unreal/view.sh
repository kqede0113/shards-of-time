#!/bin/sh
# 使い方: sh tools/unreal/view.sh <era> <x> <y> <yaw> <pitch> [写真の名前]
echo "$1 $2 $3 $4 $5" > Saved/review_view.txt
python tools/unreal/run_in_editor.py tools/unreal/review_view.py >/dev/null 2>&1
sleep 1.5
[ -n "$6" ] && sh tools/unreal/review_shot.sh "$6"
