#!/bin/sh
# 番人の刃の寄り（プレイ中、時報機の間に入ってから）: sh tools/unreal/blade_shot.sh <アニメ名> <秒> <写真の名前>
sh tools/unreal/boss_pose.sh "$1" "$2" 0 _tmp_pose >/dev/null
python tools/unreal/run_in_editor.py tools/unreal/blade_cam.py
sleep 1.5
sh tools/unreal/review_shot.sh "$3"
rm -f Saved/Screenshots/review_20261201/_tmp_pose.png
