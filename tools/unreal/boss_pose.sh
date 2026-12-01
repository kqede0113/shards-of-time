#!/bin/sh
# 使い方（プレイ中、時報機の間に入ってから）: sh tools/unreal/boss_pose.sh <アニメ名> <秒> <予告> <写真の名前>
echo "$1 $2 $3" > Saved/boss_pose.txt
python tools/unreal/run_in_editor.py tools/unreal/boss_pose_shot.py
sleep 1.5
sh tools/unreal/review_shot.sh "$4"
