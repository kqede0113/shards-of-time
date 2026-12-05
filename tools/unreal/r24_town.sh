#!/bin/sh
# r24（2026-12-05）: 4 時代の広場と通りの見た目（同じ家の繰り返し）の前後比較を撮る（プレイ中に）
# 使い方: sh tools/unreal/r24_town.sh before|after → Saved/Screenshots/review_20261203/<before|after>_r24_{plaza,street,street2}_{past,present,future,ruins}.png
S=tools/unreal/eye_shot.sh
sh $S 1 -3500 -1500 23 8 _warmup >/dev/null
rm -f Saved/Screenshots/review_20261203/_warmup.png
for e in 0 1 2 3; do
  n=$(echo past present future ruins | cut -d' ' -f$((e+1)))
  sh $S $e -3500 -1500 23 8 ${1}_r24_plaza_$n        # 塔の広場の南西の端から、中心（塔）へ
  sh $S $e -15000 300 0 2 ${1}_r24_street_$n         # 通り B の西寄りから、塔の方へ
  sh $S $e -9000 -600 200 2 ${1}_r24_street2_$n      # 通り B の中ほどから、西（街の外）の方へ
done
