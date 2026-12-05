# r24（2026-12-05）: 広場の環と通りの建物の、家ごとの色の揺らぎを、壁・屋根・木の MI に入れる（同じ家の繰り返しが目立たないように）
#   しくみは M_SurfaceMaster の HouseVar / HouseHue / HouseEra（tools/unreal/setup_surfaces.py）と、表 T_HouseLUT（tools/unreal/town_houses_lut.py）
#   揺らすのは、その時代の町並み（SM_Town_A / B_<時代>）の壁・屋根・木組みだけ。ほかの時代と分け合う MI（鉄・布・ガラス）は揺らさない。
#   表の外（区画 C〜F、田畑、塔の広場の中）では何も変わらない
# 順番: python tools/unreal/town_houses_lut.py → （Saved/surfaces_master_only.txt を置いて）setup_surfaces.py → これ
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_house_variation.py
import os
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sot_save  # noqa: E402

M = "/Game/ShardsOfTime/Materials/"
# (MI, 時代の番号, 明るさの揺れ, 色みの揺れ)
SPEC = [
    ("Surfaces/MI_Era_Past_Plaster", 0, 0.28, 1.00), ("World/MI_Town_Past_PlasterOchre", 0, 0.28, 1.00), ("World/MI_Town_Past_PlasterRose", 0, 0.28, 1.00),
    ("Surfaces/MI_Era_Past_Wood", 0, 0.25, 0.62), ("Surfaces/MI_Era_Past_Stone", 0, 0.18, 0.50), ("World/MI_Town_Past_RoofSlate", 0, 0.25, 0.50),
    ("Blockout/MI_Past_Roof", 0, 0.28, 0.75),
    ("World/MI_Town_Present_WallBeige", 1, 0.28, 1.00), ("World/MI_Town_Present_WallGrey", 1, 0.28, 1.00), ("World/MI_Town_Present_WallPink", 1, 0.25, 0.75),
    ("World/MI_Town_Present_WallBrown", 1, 0.25, 0.75), ("Surfaces/MI_Era_Present_Concrete", 1, 0.25, 0.62), ("World/MI_Town_Present_RoofTile", 1, 0.25, 0.62),
    ("Surfaces/MI_Era_Future_Concrete", 2, 0.25, 0.75), ("Surfaces/MI_Era_Future_Metal", 2, 0.28, 0.88), ("Surfaces/MI_Era_Future_MetalDark", 2, 0.30, 0.88),
    ("World/MI_World_Ruins_Concrete", 3, 0.25, 0.62), ("World/MI_World_Ruins_Stone", 3, 0.21, 0.50), ("Surfaces/MI_Era_Ruins_MossStone", 3, 0.21, 0.50),
]
mel = unreal.MaterialEditingLibrary
out = []
for path, era, var, hue in SPEC:
    mi = unreal.load_asset(M + path)
    if mi is None:
        out.append("MISSING %s" % path)
        continue
    for nm, v in (("HouseVar", var), ("HouseHue", hue), ("HouseEra", float(era))):
        mel.set_material_instance_scalar_parameter_value(mi, nm, v)
    mel.update_material_instance(mi)
    out.append("%s era %d var %.2f hue %.2f saved %s" % (path, era, var, hue, sot_save.save_asset(mi)))
open(unreal.Paths.project_saved_dir() + "setup_house_variation.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))
