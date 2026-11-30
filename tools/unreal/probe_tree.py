# 大木の枝の位置と高さを、上から下へのライントレースで測る（Saved/probe_tree.txt）
import math, os, unreal
world = unreal.EditorLevelLibrary.get_editor_world()
out = []
def probe(x, y, top=700):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, top), unreal.Vector(x, y, -50),
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
    t = hit.to_tuple()
    return "%s z=%.0f %s" % (t[0], t[4].z if t[0] else -1, t[9].get_actor_label() if t[0] and t[9] else "")
for ang in range(0, 360, 15):
    for rad in (180, 220, 250, 290, 330):
        x = rad * math.cos(math.radians(ang)); y = -1300 + rad * math.sin(math.radians(ang))
        out.append("ang=%3d r=%3d (%5.0f,%5.0f) %s" % (ang, rad, x, y, probe(x, y, 470 if ang != 90 else 470)))
with open(os.path.join(unreal.Paths.project_saved_dir(), "probe_tree.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
