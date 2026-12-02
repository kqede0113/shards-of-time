#!/bin/sh
# r14 の建物の寄りを撮る（プレイ中に）: sh tools/unreal/r14_bldg.sh before|after
S=tools/unreal/era_shot.sh
sh $S 0 -6000 -400 250 120 4 ${1}_r14_bldg_street_past
sh $S 1 -6000 -400 250 120 4 ${1}_r14_bldg_street_present
sh $S 1 -27500 -2200 -2400 70 6 ${1}_r14_bldg_station_present
sh $S 0 -1500 -25500 -2700 -110 4 ${1}_r14_bldg_mill_past
sh $S 1 21000 1200 -1150 80 6 ${1}_r14_bldg_school_present
sh $S 3 -6000 -400 250 120 4 ${1}_r14_bldg_street_ruins
