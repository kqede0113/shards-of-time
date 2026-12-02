#!/bin/sh
# r14 の Tripo の建物 4 つを、区画の広場の側から撮る（プレイ中に）: sh tools/unreal/r14_bldg2.sh <名前の頭>
# r14_bldg.sh の駅・水車の構図は壁に向いていて建物が写らなかったので、建物の場所（Slice/TripoR14）から決め直した
S=tools/unreal/era_shot.sh
sh $S 1 -29600 -700 -2420 90 6 ${1}_r14_bldg2_station_present
sh $S 0 -3200 -26500 -1650 -90 2 ${1}_r14_bldg2_mill_past
sh $S 1 23700 -900 -1000 90 6 ${1}_r14_bldg2_school_present
sh $S 0 23500 1200 -900 -90 6 ${1}_r14_bldg2_archive_past
