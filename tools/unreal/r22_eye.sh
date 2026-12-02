#!/bin/sh
# r22: 一人称の地上目線（地面から 1.65m）で、広場・通り・田畑・森 × 4 時代を撮る（プレイ中に）
# 使い方: sh tools/unreal/r22_eye.sh before   → Saved/Screenshots/review_20261203/before_r22_{plaza,street,fields,forest}_{past,present,future,ruins}.png
S=tools/unreal/eye_shot.sh
sh $S 1 -3500 -1500 23 8 _warmup >/dev/null   # プレイ開始直後の 1 枚目はカメラの高さがずれることがあるので、空撮り
rm -f Saved/Screenshots/review_20261203/_warmup.png
for e in 0 1 2 3; do
  n=$(echo past present future ruins | cut -d' ' -f$((e+1)))
  sh $S $e -3500 -1500 23 8 ${1}_r22_plaza_$n        # 塔の広場の南西の端から、中心（塔）へ
  sh $S $e -15000 300 0 2 ${1}_r22_street_$n         # 通り B の西寄りから、塔の方へ
  sh $S $e -52000 32000 135 2 ${1}_r22_fields_$n     # 北西の田畑の縁から、畑と林の縁の方へ
  sh $S $e -60000 40000 135 2 ${1}_r22_forest_$n     # 北西の山すその林の中
done
