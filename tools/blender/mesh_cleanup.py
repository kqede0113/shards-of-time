# Tripo の AI メッシュの掃除（2026-12-02。blender-skills の blender-asset-qa の点検で見つかったものを直す）
#   - 同じ位置の頂点をつなぐ（1e-5 m 以内だけ。UV の切れ目は保つ）
#   - つぶれた面・長さ 0 の辺を消す
#   - 同じ頂点でできた重なった面（z ファイティング）を 1 枚にする
#   - 面の向き（巻き方）をそろえる
# convert_tripo_fit.py / convert_tripo_rigged.py から呼ぶ
import bmesh


def clean(ob):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    before = len(bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    seen = {}
    dup = []
    for f in bm.faces:
        key = tuple(sorted(v.index for v in f.verts))
        if key in seen:
            dup.append(f)
        else:
            seen[key] = f
    if dup:
        bmesh.ops.delete(bm, geom=dup, context="FACES_ONLY")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    after = len(bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return "cleanup faces %d -> %d (duplicate %d, loose verts %d)" % (before, after, len(dup), len(loose))
