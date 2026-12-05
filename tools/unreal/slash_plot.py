# slash_probe.py の JSON から、剣の振りの棒人間の連続図（正面と上から）を描く（開発用、2026-12-05）
#   python tools/unreal/slash_plot.py <出力.png>
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

d = json.load(open("Saved/slash_probe.json"))
LINES = [("pelvis", "spine_03"), ("spine_03", "spine_05"), ("spine_05", "neck_01"), ("neck_01", "head"),
         ("spine_05", "upperarm_r"), ("upperarm_r", "lowerarm_r"), ("lowerarm_r", "hand_r"),
         ("spine_05", "upperarm_l"), ("upperarm_l", "lowerarm_l"), ("lowerarm_l", "hand_l"),
         ("pelvis", "thigh_r"), ("thigh_r", "calf_r"), ("calf_r", "foot_r"), ("pelvis", "thigh_l"), ("thigh_l", "calf_l"), ("calf_l", "foot_l")]
names = list(d)
K = 9
fig, axs = plt.subplots(len(names) * 2, K, figsize=(K * 2.0, len(names) * 2 * 2.4))
for r, n in enumerate(names):
    fr = d[n]["frames"]
    idx = [round(i * (len(fr) - 1) / (K - 1)) for i in range(K)]
    for c, i in enumerate(idx):
        for row, (ax_i, ax_j, lab) in enumerate(((0, 2, "front"), (0, 1, "top"))):
            ax = axs[r * 2 + row][c]
            f = fr[i]
            # 正面: 横 = -X（カエデから見て右が画面の左）、縦 = Z。上から: 横 = -X、縦 = Y（前）
            for a, b in LINES:
                if a in f and b in f:
                    ax.plot([-f[a][ax_i], -f[b][ax_i]], [f[a][ax_j], f[b][ax_j]], "k-", lw=1)
            ax.plot([-f["hand_r"][ax_i], -f["tip"][ax_i]], [f["hand_r"][ax_j], f["tip"][ax_j]], "r-", lw=2.5)
            tr = fr[:i + 1]
            ax.plot([-t["tip"][ax_i] for t in tr], [t["tip"][ax_j] for t in tr], "r:", lw=0.7)
            ax.set_aspect("equal")
            if row == 0:
                ax.set_xlim(-90, 90); ax.set_ylim(0, 200)
            else:
                ax.set_xlim(-90, 90); ax.set_ylim(-70, 110)
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title("%s %s t=%.2f" % (n[-6:], lab, i / 30.0), fontsize=7)
plt.tight_layout()
plt.savefig(sys.argv[1], dpi=70)
print(sys.argv[1])
