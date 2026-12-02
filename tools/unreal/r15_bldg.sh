#!/bin/sh
# r15 の建物・広場・通りを撮る（プレイ中に）: sh tools/unreal/r15_bldg.sh after
#   通りの 3 枚は r14_bldg.sh と同じ構図。Tripo の 4 棟は r14_bldg2.sh の構図（駅はカメラを下げた）。広場と通り B の見通しを足した
S=tools/unreal/era_shot.sh
sh $S 0 -6000 -400 250 120 4 ${1}_r15_bldg_street_past
sh $S 1 -6000 -400 250 120 4 ${1}_r15_bldg_street_present
sh $S 3 -6000 -400 250 120 4 ${1}_r15_bldg_street_ruins
sh $S 1 -29600 -700 -2420 90 6 ${1}_r15_bldg_station_present
sh $S 0 -3200 -26500 -1650 -90 2 ${1}_r15_bldg_mill_past
sh $S 1 23700 -900 -1000 90 6 ${1}_r15_bldg_school_present
sh $S 0 23500 1200 -900 -90 6 ${1}_r15_bldg_archive_past
sh $S 1 -2500 -2500 250 45 0 ${1}_r15_bldg_plaza_present
sh $S 0 -2500 -2500 250 45 0 ${1}_r15_bldg_plaza_past
sh $S 1 -9000 0 250 0 2 ${1}_r15_bldg_streetB_present
sh $S 0 -9000 0 250 0 2 ${1}_r15_bldg_streetB_past
sh $S 2 -9000 0 250 0 2 ${1}_r15_bldg_streetB_future
sh $S 3 -9000 0 250 0 2 ${1}_r15_bldg_streetB_ruins
