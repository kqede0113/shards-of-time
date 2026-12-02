#!/bin/sh
# r14 の鳥瞰（マップ全体）を 4 時代で撮る（プレイ中に）: sh tools/unreal/r14_bird.sh before|after
S=tools/unreal/era_shot.sh
for e in 0 1 2 3; do
  n=$(echo past present future ruins | cut -d' ' -f$((e+1)))
  sh $S $e -20000 0 110000 0 -89.5 ${1}_r14_bird_top_$n
  sh $S $e -95000 -62000 32000 33 -17 ${1}_r14_bird_$n
done
