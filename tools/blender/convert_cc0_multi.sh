#!/bin/sh
# 複数マテリアル・部品選びの CC0 素材を UE 用 FBX にする（Art/Export/CC0/）。出典とライセンスは docs/クレジット.md
# 使い方（Git Bash、リポジトリ直下で）: sh tools/blender/convert_cc0_multi.sh
set -e
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
P=Art/CC0/polyhaven
O=Art/Export/CC0
cm() { "$B" -b --factory-startup --python tools/blender/convert_cc0_multi.py -- "$P/$1/$1_2k.gltf" "$O/$2.fbx" "$3" "${4:-0}" 2>&1 | grep -E "CONVERTED|Error|部品" || true; }
# 現代: 商店街の街灯（3.9m）、広場のベンチ（モジュールから背もたれ付きの一脚を組む）、ごみ箱、ごみ袋、マンホール、花の箱
cm street_lamp_01 SM_CC0_StreetLamp all
cm modular_street_seating SM_CC0_Bench legs_single,legs_double,crossbar,suspended_support_01,back_support_r,back_support_l,arm_rest_01,arm_rest_02,seat,seat_back
cm metal_trash_can SM_CC0_TrashCan metal_trash_can,metal_trash_can_handle_left,metal_trash_can_handle_right
cm metal_trash_can SM_CC0_TrashCanRust metal_trash_can_rust,metal_trash_can_rust_handle_left,metal_trash_can_rust_handle_right,metal_trash_can_rust_lid
cm trashbag SM_CC0_TrashBag all
cm water_manhole_cover SM_CC0_Manhole all
cm planter_box_01 SM_CC0_Planter all
