#!/bin/sh
# r21: 丘の段差が分かる斜め横からの写真と、棚田の寄り（プレイ中に）: sh tools/unreal/r21_hill.sh after
S=tools/unreal/era_shot.sh
for e in 0 1 2 3; do
  n=$(echo past present future ruins | cut -d' ' -f$((e+1)))
  sh $S $e -32000 -32000 2500 45 -6 ${1}_r21_hill_side_$n   # 段々の丘を南西から横に広く（低いと建物や地面に入り込んだ）
  sh $S $e 15000 -30000 4000 -60 -25 ${1}_r21_fields_$n
done
