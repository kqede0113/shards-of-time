#!/bin/sh
# r23: 敵の撃破の分解を、途中のコマで撮る（プレイ中に）。使い方: sh tools/unreal/fx_enemy_shot.sh <敵の名前の一部> <x> <y> <z> <カメラ "era x y z yaw pitch"> <名前>
D=Saved/Screenshots/review_20261203
echo "$1 $2 $3 $4" > Saved/fx_enemy.txt
echo "$5" > Saved/cam.txt
python tools/unreal/run_in_editor.py tools/unreal/cam.py >/dev/null 2>&1
echo place > Saved/fx_enemy_step.txt
python tools/unreal/run_in_editor.py tools/unreal/fx_enemy_kill.py >/dev/null 2>&1
sleep 2
SHOT_DIR=$D sh tools/unreal/review_shot.sh "$6_0before" >/dev/null
echo kill > Saved/fx_enemy_step.txt
python tools/unreal/run_in_editor.py tools/unreal/fx_enemy_kill.py >/dev/null 2>&1
SHOT_DIR=$D sh tools/unreal/review_shot.sh "$6_1mid" >/dev/null
SHOT_DIR=$D sh tools/unreal/review_shot.sh "$6_2late" >/dev/null
ls $D/$6_*
