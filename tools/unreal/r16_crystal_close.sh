#!/bin/sh
# r16 の水晶の寄り（プレイ中に）: sh tools/unreal/r16_crystal_close.sh before|after
S=tools/unreal/era_shot.sh
sh $S 3 -1250 -950 120 35 8 ${1}_r16_crystal_close_tower
sh $S 3 -1650 -900 130 30 -12 ${1}_r16_crystal_close_voice
sh $S 3 -2050 2050 180 50 15 ${1}_r16_crystal_close_tree
sh $S 3 -5600 -250 160 170 -8 ${1}_r16_crystal_close_street
sh $S 2 -1500 -250 200 15 5 ${1}_r16_crystal_close_wall
