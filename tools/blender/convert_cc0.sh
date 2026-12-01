#!/bin/sh
# CC0 の素材（Art/CC0/）を UE 用の FBX にする（Art/Export/CC0/）。出典とライセンスは docs/クレジット.md
# 使い方（Git Bash、リポジトリ直下で）: sh tools/blender/convert_cc0.sh
set -e
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
P=Art/CC0/polyhaven
O=Art/Export/CC0
cc() { "$B" -b --python tools/blender/convert_cc0.py -- "$P/$1/$1_2k.gltf" "$O/$2.fbx" "$3" "${4:-0}" "${5:-1}" 2>&1 | grep -E "CONVERTED|Error" || true; }
cc covered_car SM_CC0_CoveredCar covered_car 0
cc fire_hydrant SM_CC0_FireHydrant fire_hydrant 0
cc fire_hydrant SM_CC0_FireHydrantAged fire_hydrant_aged 0  # 廃墟用（錆びた版のテクスチャ）
cc utility_box_01 SM_CC0_UtilityBox utility_box_01 0
cc concrete_road_barrier SM_CC0_RoadBarrier concrete_road_barrier 0
