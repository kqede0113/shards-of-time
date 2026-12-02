#!/bin/sh
# r19 の建物・広場・通りを撮る（プレイ中に）: sh tools/unreal/r15_bldg.sh after
#   通りの 3 枚は r14_bldg.sh と同じ構図。Tripo の 4 棟は r14_bldg2.sh の構図（駅はカメラを下げた）。広場と通り B の見通しを足した
S=tools/unreal/era_shot.sh
sh $S 0 -6000 -400 250 120 4 ${1}_r19_bldg_street_past
sh $S 1 -6000 -400 250 120 4 ${1}_r19_bldg_street_present
sh $S 3 -6000 -400 250 120 4 ${1}_r19_bldg_street_ruins
sh $S 1 -29600 -700 -2420 90 6 ${1}_r19_bldg_station_present
sh $S 0 -3200 -26500 -1650 -90 2 ${1}_r19_bldg_mill_past
sh $S 1 23700 -900 -1000 90 6 ${1}_r19_bldg_school_present
sh $S 0 23500 1200 -900 -90 6 ${1}_r19_bldg_archive_past
sh $S 1 -2500 -2500 250 45 0 ${1}_r19_bldg_plaza_present
sh $S 0 -2500 -2500 250 45 0 ${1}_r19_bldg_plaza_past
sh $S 1 -9000 0 250 0 2 ${1}_r19_bldg_streetB_present
sh $S 0 -9000 0 250 0 2 ${1}_r19_bldg_streetB_past
sh $S 2 -9000 0 250 0 2 ${1}_r19_bldg_streetB_future
sh $S 3 -9000 0 250 0 2 ${1}_r19_bldg_streetB_ruins
sh $S 3 -9200 -300 300 0 12 ${1}_r19_bldg_floating_ruins
sh $S 1 -29600 300 -2420 90 -4 ${1}_r19_bldg_station_front_present
sh $S 0 -45000 25000 1500 45 -35 ${1}_r19_bldg_fields_past
sh $S 1 -45000 25000 1500 45 -35 ${1}_r19_bldg_fields_present
