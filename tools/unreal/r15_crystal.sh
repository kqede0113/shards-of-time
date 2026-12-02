#!/bin/sh
# r15 の水晶の寄りを撮る（プレイ中に）: sh tools/unreal/r14_crystal.sh before|after
S=tools/unreal/era_shot.sh
sh $S 3 -1700 -700 250 20 -2 ${1}_r15_crystal_tower
sh $S 3 -2300 2300 300 50 8 ${1}_r15_crystal_tree
sh $S 3 -1700 -1600 200 50 0 ${1}_r15_crystal_voice
sh $S 2 -1900 0 250 0 2 ${1}_r15_crystal_wall
sh $S 3 -5200 -300 300 160 -5 ${1}_r15_crystal_street
