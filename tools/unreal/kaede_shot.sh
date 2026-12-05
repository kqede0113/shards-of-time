#!/bin/sh
# カエデの見た目の寄りを撮る（プレイ中）: sh tools/unreal/kaede_shot.sh <寄り full|face|side|back> <時代 0-3> <写真の名前>
#   Saved/Screenshots/review_20261203/<写真の名前>.png に保存
echo "$1 $2" > Saved/kaede_cam.txt
python tools/unreal/run_in_editor.py tools/unreal/kaede_cam.py >/dev/null
sleep 2.5
SHOT_DIR=Saved/Screenshots/review_20261203 sh tools/unreal/review_shot.sh "$3"
