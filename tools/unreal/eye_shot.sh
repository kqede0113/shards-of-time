#!/bin/sh
# r22: 一人称の地上目線で撮る（プレイ中に）: sh tools/unreal/eye_shot.sh <era> <x> <y> <yaw> <pitch> <名前> [目の高さ cm]
#   写真は Saved/Screenshots/review_20261203/<名前>.png（SHOT_DIR で変えられる）
echo "$1 $2 $3 $4 $5 $7" > Saved/eye_cam.txt
python tools/unreal/run_in_editor.py tools/unreal/eye_cam.py >/dev/null 2>&1
python -c "import time; time.sleep(5)"
SHOT_DIR=${SHOT_DIR:-Saved/Screenshots/review_20261203} sh tools/unreal/review_shot.sh "$6"
