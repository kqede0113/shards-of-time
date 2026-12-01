#!/bin/sh
# Tripo Pro で作り直したモデル（Art/Tripo/*.glb）を、まとめて UE 用の FBX にする
#   Art/Export/TripoPro/       スタティックメッシュ（キットの寸法に合わせる）
#   Art/Export/TripoRiggedNPC/ リンと鈴音のリグ付き
# 使い方（Git Bash、リポジトリ直下で）: sh tools/blender/convert_tripo_pro.sh
set -e
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
T=Art/Tripo
O=Art/Export/TripoPro
R=Art/Export/TripoRiggedNPC
fit() { "$B" -b --python tools/blender/convert_tripo_fit.py -- "$T/$1.glb" "$O/$2.fbx" "$3" "$4" "$5" "$6" "${7:-1}" 2>&1 | grep -E "CONVERTED|Error" || true; }

# 時計塔（過去）: 正面（時計）を -X へ
fit past_clocktower SM_TP_Past_ClockTower 14 14 48 -90
# 街灯・灯籠・屋台
fit present_streetlamp SM_TP_Present_StreetLamp 2.2 2.2 5.2 0
fit past_lantern SM_TP_Past_Lantern 1.6 1.6 3.6 0
fit past_stall SM_TP_Past_Stall 4.4 3.4 3.2 180
# 通りの建物（キットの5種の幅に合わせる。奥行き 11m、正面は +Y）
fit past_house_a SM_TP_Past_House_0 10 11 11.5 180 1.35
fit past_house_b SM_TP_Past_House_1 12 11 13.5 180 1.35
fit past_house_a SM_TP_Past_House_2 14 11 12.5 180 1.35
fit past_house_b SM_TP_Past_House_3 16 11 14.5 180 1.35
fit past_house_a SM_TP_Past_House_4 19 11 12.0 180 1.35
fit present_shop_a SM_TP_Present_Bldg_0 12 11 14 180 1.35
fit present_shop_b SM_TP_Present_Bldg_1 15 11 20 180 1.35
fit present_shop_a SM_TP_Present_Bldg_2 18 11 12 180 1.35
fit present_shop_b SM_TP_Present_Bldg_3 20 11 26 180 1.35
fit present_shop_a SM_TP_Present_Bldg_4 14 11 17 180 1.35
# 刻銃と止まり傘
fit sekondo_pistol SM_TP_Weapon_SekondoPistol 0.32 0.32 0.32 90
fit stopped_umbrella SM_TP_Enemy_StoppedUmbrella 1.2 1.2 1.6 0

# リンと鈴音（リグ付き）
# 最後の -90 は正面の向きを UE のマネキン（+Y）に合わせる回転（docs/人型の動き.md）
"$B" -b --python tools/blender/convert_tripo_rigged.py -- "$T/rin_rigged.glb" "$R/SK_Rin.fbx" 1.55 -90 2>&1 | grep -E "CONVERTED|Error" || true
"$B" -b --python tools/blender/convert_tripo_rigged.py -- "$T/suzune_rigged.glb" "$R/SK_Suzune.fbx" 1.58 -90 2>&1 | grep -E "CONVERTED|Error" || true
# カエデ（操作キャラ）。tools/unreal/import_tripo.py で /Game/ShardsOfTime/Characters/Kaede2 に入る
"$B" -b --python tools/blender/convert_tripo_rigged.py -- "$T/kaede_rigged.glb" "Art/Export/TripoRigged/SK_Kaede.fbx" 1.65 -90 2>&1 | grep -E "CONVERTED|Error" || true

# 看板（置き場所は build_slice_kit.py の build_signs。Blender のキットには無く、Tripo のものだけを置く）
fit present_sign SM_TP_Present_Sign 0.9 0.9 2.4 0
fit past_sign SM_TP_Past_Sign 1.2 1.2 2.6 0
