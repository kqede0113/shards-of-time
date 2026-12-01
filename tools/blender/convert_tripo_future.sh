#!/bin/sh
# Tripo Studio で作った未来のモデル（Art/Tripo/future_*.glb）を UE 用の FBX にする
#   Art/Export/TripoPro/SM_TP_Future_*.fbx  （import_tripo_pro.py で取り込むと、import_future.py がキットの代わりに置く）
# 使い方（Git Bash、リポジトリ直下で）: sh tools/blender/convert_tripo_future.sh
set -e
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
T=Art/Tripo
O=Art/Export/TripoPro
fit() { "$B" -b --python tools/blender/convert_tripo_fit.py -- "$T/$1.glb" "$O/$2.fbx" "$3" "$4" "$5" "$6" "${7:-1}" 2>&1 | grep -E "CONVERTED|Error" || true; }

# 時計塔（未来）: 正面（扉と文字盤）を -X へ。塔広場（60m 四方）に収まる太さ
fit future_clocktower SM_TP_Future_ClockTower 20 20 40 -90
# 時報機の間（build_future_kit.py の build_tower_hall が置き場所を持つ）
fit future_timesignal SM_TP_Future_TimeSignal 5.5 5.5 8.5 -90
fit future_wallgear SM_TP_Future_WallGear 2.4 6.0 6.0 0
fit future_console SM_TP_Future_Console 2.5 1.6 2.6 -90
# 番人と RIN-06（unreal 仕様のリグ）。最後の -90 は正面をマネキン（+Y）に合わせる回転
"$B" -b --python tools/blender/convert_tripo_rigged.py -- "$T/guardian_future_rigged.glb" "Art/Export/TripoRiggedNPC/SK_Guardian_Future.fbx" 1.75 -90 2>&1 | grep -E "CONVERTED|Error" || true
"$B" -b --python tools/blender/convert_tripo_rigged.py -- "$T/rin06_rigged.glb" "Art/Export/TripoRiggedNPC/SK_Rin06.fbx" 1.55 -90 2>&1 | grep -E "CONVERTED|Error" || true
