#!/bin/sh
# 複数マテリアル・部品選びの CC0 素材を UE 用 FBX にする（Art/Export/CC0/）。出典とライセンスは docs/クレジット.md
# 使い方（Git Bash、リポジトリ直下で）: sh tools/blender/convert_cc0_multi.sh
set -e
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
P=Art/CC0/polyhaven
O=Art/Export/CC0
cm() { "$B" -b --factory-startup --python tools/blender/convert_cc0_multi.py -- "$P/$1/$1_2k.gltf" "$O/$2.fbx" "$3" "${4:-0}" "${5:-0}" "${6:-}" 2>&1 | grep -E "CONVERTED|Error|部品" || true; }
# 現代: 商店街の街灯（3.9m）、広場のベンチ（モジュールから背もたれ付きの一脚を組む）、ごみ箱、ごみ袋、マンホール、花の箱
cm street_lamp_01 SM_CC0_StreetLamp all
cm modular_street_seating SM_CC0_Bench legs_single,legs_double,crossbar,suspended_support_01,back_support_r,back_support_l,arm_rest_01,arm_rest_02,seat,seat_back
cm metal_trash_can SM_CC0_TrashCan metal_trash_can,metal_trash_can_handle_left,metal_trash_can_handle_right
cm metal_trash_can SM_CC0_TrashCanRust metal_trash_can_rust,metal_trash_can_rust_handle_left,metal_trash_can_rust_handle_right,metal_trash_can_rust_lid
cm trashbag SM_CC0_TrashBag all
cm water_manhole_cover SM_CC0_Manhole all
cm planter_box_01 SM_CC0_Planter all
# 自然（PCG のばらまき用）: 木（三角 8 万に減らす）、シダ、大きな岩、枯れた幹
cm jacaranda_tree SM_CC0_Tree all 0 0 leaves:0.06:2.4,branches:0.08:2.0   # 葉は 6%・小枝は 8% 残して大きく（森で GPU が重かったので。三角 386 万→48 万）
cm fern_02 SM_CC0_Fern all 0 8000
cm namaqualand_boulder_03 SM_CC0_Boulder all 0 15000
cm dead_tree_trunk_02 SM_CC0_DeadTrunk all 0 20000
# 塔の広場と通りの飾り（2026-12-02、地図の A・B）: 過去は木と石の町の樽・木箱・桶・かご・素焼きの鉢・木のテーブル、
# 現代は店先の外テーブル一式とプラスチックの箱
cm wooden_barrels_01 SM_CC0_Barrels all 0 20000
cm wine_barrel_01 SM_CC0_WineBarrel all 0 8000
cm wooden_crate_01 SM_CC0_Crate all 0 4000
cm wooden_crate_02 SM_CC0_Crate2 all 0 4000
cm wooden_bucket_01 SM_CC0_Bucket all 0 4000
cm wicker_basket_01 SM_CC0_Basket all 0 6000
cm planter_pot_clay SM_CC0_ClayPot all 0 4000
cm round_wooden_table_01 SM_CC0_WoodTable all 0 6000
cm outdoor_table_chair_set_01 SM_CC0_CafeSet all 0 15000
cm plastic_crate_01 SM_CC0_PlasticCrate all 0 4000
# r22: 森の層（下草・低木・林縁）と林床の物（PCG のばらまき用）。素材集は株が横に並んでいるので、1 株ずつ選ぶ
cm shrub_02 SM_CC0_Shrub2 shrub_02_a 0 9000     # 背の高い低木（1.7m）
cm shrub_02 SM_CC0_Shrub2W shrub_02_c 0 9000    # 横に広い低木（2.2 × 1.5m、高さ 1.2m）
cm shrub_02 SM_CC0_Shrub2B shrub_02_b 0 6000    # 中くらいの低木（1.2m）
cm nettle_plant SM_CC0_Nettle nettle_plant_tall_a_LOD0 0 5000    # 下草（実寸 22cm。PCG で 3〜5 倍）
cm weed_plant_02 SM_CC0_Weed weed_plant_02_a_LOD0 0 3000         # 地面の雑草
cm tree_stump_01 SM_CC0_Stump all 0 8000
cm dry_branches_medium_01 SM_CC0_DryBranches all 0 6000
# 2026-12-05: Blender の箱で作った物の置き換え（Tripo のクレジットが無いため、CC0 の拾い物で）
#   廃墟の電柱（SM_Ruins_Pole の代わり）: 素材集の組み上がった電柱 3 種（変圧器・ヒューズ・腕木つき、6m）
cm modular_electricity_poles SM_CC0_ElecPoleA "preset_01_*" 0 40000
cm modular_electricity_poles SM_CC0_ElecPoleB "preset_02_*" 0 40000
cm modular_electricity_poles SM_CC0_ElecPoleC "preset_03_*" 0 40000
