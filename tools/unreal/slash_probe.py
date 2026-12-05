# 剣の振りのアニメ（AS_Kaede_Slash1〜3 など）の骨と刃先の位置を、コマごとに JSON に書き出す（開発用、2026-12-05）
#   図にするのは tools/unreal/slash_plot.py（エディタの外の Python）
#   リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/slash_probe.py
#   Saved/slash_probe_cfg.txt があれば、その行のアニメ名（空白区切り）を書き出す
import json
import os
import sys

import unreal

sys.path.insert(0, os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "tools", "unreal"))
from pose_math import Rig, add, mul, qrot  # noqa: E402

SRC = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims/"
S = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
cfgp = os.path.join(S, "slash_probe_cfg.txt")
names = open(cfgp).read().split() if os.path.exists(cfgp) else ["AS_Kaede_Slash1", "AS_Kaede_Slash2", "AS_Kaede_Slash3"]
BONES = ["pelvis", "spine_03", "spine_05", "neck_01", "head", "upperarm_r", "lowerarm_r", "hand_r", "upperarm_l", "lowerarm_l", "hand_l",
         "thigh_r", "calf_r", "foot_r", "thigh_l", "calf_l", "foot_l"]
res = {}
for n in names:
    a = unreal.load_asset(SRC + n)
    R = Rig(a)
    nf = unreal.AnimationLibrary.get_num_frames(a)
    fr = []
    for f in range(nf + 1):
        cs = R.fk(R.local_of_frame(a, f))
        d = {b: cs[b][0] for b in BONES if b in cs}
        d["tip"] = add(cs["hand_r"][0], mul(qrot(cs["hand_r"][1], (0.0, 0.0, 1.0)), 59.0))
        d["edge"] = qrot(cs["hand_r"][1], (0.0, 1.0, 0.0))
        fr.append(d)
    res[n] = {"len": a.get_play_length(), "frames": fr}
json.dump(res, open(os.path.join(S, "slash_probe.json"), "w"))
print("ok", {k: len(v["frames"]) for k, v in res.items()})
