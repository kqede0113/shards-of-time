# UE の CSV プロファイル（Saved/Profiling/CSV/*.csv、見出しの行は最後）を、8 区間の平均にまとめる（r19）
# 使い方: python tools/unreal/csv_summary.py <csv>
import csv
import sys

rows = list(csv.reader(open(sys.argv[1], encoding="utf-8", errors="replace")))
hdr = rows[-2] if rows[-1] and rows[-1][0].startswith("[HasHeaderRowAtEnd]") else rows[0]
idx = {h: i for i, h in enumerate(hdr)}
fr = [r for r in rows[1:-2] if r and r[0] in ("",) or (r and r[0] not in ("EVENTS",) and not r[0].startswith("["))]


def v(r, n):
    try:
        return float(r[idx[n]])
    except Exception:
        return None


n = len(fr)
print("frames", n)
for k in range(8):
    a, b = k * n // 8, (k + 1) * n // 8

    def seg(c):
        vals = [x for x in (v(r, c) for r in fr[a:b]) if x is not None]
        return sum(vals) / len(vals) if vals else -1
    f = seg("FrameTime")
    print("%5d-%5d frame %.2fms (%.1f fps) GPU %.2f GT %.2f RT %.2f draws %.0f prims %.0f pos (%.0f, %.0f, %.0f)" % (
        a, b, f, 1000 / f if f > 0 else 0, seg("GPUTime"), seg("GameThreadTime"), seg("RenderThreadTime"), seg("RHI/DrawCalls"),
        seg("RHI/PrimitivesDrawn"), seg("View/PosX"), seg("View/PosY"), seg("View/PosZ")))
