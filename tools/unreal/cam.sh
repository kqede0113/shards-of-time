#!/bin/sh
# 使い方（プレイ中に）: sh tools/unreal/cam.sh <era> <x> <y> <z> <yaw> <pitch> [写真の名前]
# 人物を隠して宙に浮かせ、決めた位置から撮る（見直しの写真用。時代が -1 ならそのまま）
echo "$1 $2 $3 $4 $5 $6" > Saved/cam.txt
python tools/unreal/run_in_editor.py tools/unreal/cam.py >/dev/null 2>&1
sleep 1.5
[ -n "$7" ] && sh tools/unreal/review_shot.sh "$7"
