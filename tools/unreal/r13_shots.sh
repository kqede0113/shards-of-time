#!/bin/sh
# r13（街の密度）の見直しの写真を、決まったアングルで撮る（プレイ中に）: sh tools/unreal/r13_shots.sh before|after
P=$1
S=tools/unreal/era_shot.sh
sh $S 1 -6500 0 1200 0 -8 ${P}_r13_A_present
sh $S 0 -6500 0 1200 0 -8 ${P}_r13_A_past
sh $S 3 -6500 0 1200 0 -8 ${P}_r13_A_ruins
sh $S 2 -6500 0 1200 0 -8 ${P}_r13_A_future
sh $S 0 -3000 0 350 180 -3 ${P}_r13_B_past
sh $S 1 -3000 0 350 180 -3 ${P}_r13_B_present
sh $S 2 -3000 0 600 180 -5 ${P}_r13_B_future
sh $S 3 -3000 0 400 180 -3 ${P}_r13_B_ruins
sh $S 1 -2200 2200 180 -45 0 ${P}_r13_A_present_eye
sh $S 0 -26000 0 30000 0 -62 ${P}_r13_bird_past
sh $S 1 -26000 0 30000 0 -62 ${P}_r13_bird_present
sh $S 1 -30000 -20000 6000 35 -12 ${P}_r13_far_present
# 高低差が分かる鳥瞰と横から（段々の街、r13 の追加）
sh $S 0 -24000 -16000 9000 33 -28 ${P}_r13_terrace_bird_past
sh $S 1 -24000 -16000 9000 33 -28 ${P}_r13_terrace_bird_present
sh $S 0 3000 -26000 600 90 4 ${P}_r13_terrace_side_past
sh $S 1 3000 -26000 600 90 4 ${P}_r13_terrace_side_present
