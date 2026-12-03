# カエデ（SK_Kaede）の髪とジャケットの裾を、Chiffon（GPU の布、ruyo/Chiffon、MIT）で揺らす（2026-12-03）
#   SK_Kaede は Tripo の 1 枚のメッシュで、骨はマネキンと同じ（髪や裾の骨は無い）。揺らす所は「塗った値」の層で決める:
#     頂点の位置は、UE から書き出した FBX を Blender のバックグラウンド（tools/blender/dump_mesh_verts.py）で読んで Saved/chiffon/verts.json に
#     Chiffon は塗った値を、位置が 1cm 以内の頂点へ割り当てる（ResolvePaint）ので、順番が違っても合う
#   値: 0 = 肌に付いたまま、1 = 揺れる（最大 MaxDistance）
#     ジャケットの裾: 高さ 86cm → 70cm で 0 → 1。脚の軸から水平に 9.5cm より外だけ（脚・レギンスは動かさない）。手の近くは 0
#     髪: 頭の軸から水平に 8.5cm より外、高さ 150 → 138cm で 0 → 0.35（短いボブなので少しだけ）。顔の前（y > 3 かつ |x| < 7）は 0
# リポジトリ直下で（PIE は止めておく）:
#   1) python tools/unreal/run_in_editor.py tools/unreal/setup_kaede_chiffon.py（verts.json が無ければ FBX を書き出して止まる）
#   2) blender.exe -b --factory-startup --python tools/blender/dump_mesh_verts.py -- Saved/chiffon/SK_Kaede.fbx Saved/chiffon/verts.json、そのあと 1) をもう一度
import json
import math
import os

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SAVED = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())
FBX = SAVED + "chiffon/SK_Kaede.fbx"
VERTS = SAVED + "chiffon/verts.json"
MESH = "/Game/ShardsOfTime/Characters/Kaede2/SK_Kaede"
DEF = "/Game/ShardsOfTime/Characters/Kaede2/CD_Kaede_Cloth"
log = []
sk = unreal.load_asset(MESH)
if not os.path.exists(VERTS):
    os.makedirs(os.path.dirname(FBX), exist_ok=True)
    t = unreal.AssetExportTask()
    t.object = sk
    t.filename = FBX
    t.automated = True
    t.replace_identical = True
    t.prompt = False
    t.exporter = unreal.SkeletalMeshExporterFBX()
    unreal.Exporter.run_asset_export_task(t)
    raise SystemExit("exported %s; run tools/blender/dump_mesh_verts.py in background Blender, then run this again" % FBX)

pts = json.load(open(VERTS))


def clamp01(v):
    return max(0.0, min(1.0, v))


def leg_dist(p):
    # 脚の軸（股関節 x=±9.3, y=3.5, z=94 → 膝 z=50）から水平の距離
    best = 1e9
    for sx in (-1, 1):
        cx, cy = 9.3 * sx, 3.0
        best = min(best, math.hypot(p[0] - cx, p[1] - cy))
    return best


def value(p):
    x, y, z = p
    v = 0.0
    # ジャケットの裾
    if 55 < z < 90 and abs(x) < 28:
        out = clamp01((leg_dist(p) - 8.5) / 2.0)   # 8.5cm で 0、10.5cm で 1
        h = clamp01((86.0 - z) / 16.0)
        v = max(v, out * h)
    # 髪
    if 134 < z < 156:
        r = math.hypot(x - 0.3, y + 0.5)
        face = y > 3 and abs(x) < 7
        if not face:
            v = max(v, 0.35 * clamp01((r - 8.5) / 1.5) * clamp01((150.0 - z) / 12.0))
    return v


vals = [value(p) for p in pts]
log.append("verts %d free(>0.05) %d" % (len(pts), sum(1 for v in vals if v > 0.05)))

if unreal.EditorAssetLibrary.does_asset_exist(DEF):
    d = unreal.load_asset(DEF)
else:
    d = unreal.ChiffonCookLibrary.create_chiffon_asset(DEF, unreal.ChiffonDeformer)
d.set_editor_property("mesh", sk)
for s in list(d.get_editor_property("settings")):
    unreal.ChiffonAutomationLibrary.remove_swing(d, s)
s = unreal.ChiffonAutomationLibrary.add_swing(d, "HairAndHem")
unreal.ChiffonCookLibrary.apply_tuning_preset(s, "KeepShape1")
s.set_editor_property("selection", unreal.ChiffonSelection.MATERIAL_SECTIONS)
s.set_editor_property("initial_mask", 0.0)
layer = unreal.ChiffonMaskLayer()
layer.set_editor_property("source", unreal.ChiffonMaskSource.VERTEX_COLOR)
layer.set_editor_property("blend", unreal.ChiffonMaskBlend.OVERRIDE)
layer.set_editor_property("enabled", True)
layer.set_editor_property("strength", 1.0)
layer.set_editor_property("paint_values", vals)
layer.set_editor_property("paint_positions", [unreal.Vector3f(p[0], p[1], p[2]) for p in pts])
s.set_editor_property("mask_layers", [layer])
s.set_editor_property("max_distance", 10.0)   # 14cm では、裾が大きく開いたときに裏地や脚がのぞいて欠けて見えた
s.set_editor_property("use_tethers", True)
s.set_editor_property("physics_asset_collision", True)
s.set_editor_property("inertia", 0.6)
s.set_editor_property("enable_reduction", True)
s.set_editor_property("reduce_pinned_vertices", True)
s.set_editor_property("simulation_reduction_percent", 70.0)
d.set_editor_property("lightweight_mode", True)   # 曲げ・体のメッシュとの接触を省く（髪と裾だけなので十分）
d.set_editor_property("async_compute", unreal.ChiffonAsyncCompute.OFF)   # 既定（AUTO）では、プレイを始めた直後に GPU が止まった（DXGI_ERROR_DEVICE_HUNG、2026-12-03）
d.set_editor_property("solver_mode", unreal.ChiffonSolverMode.GPU_NORMAL)
err = unreal.ChiffonCookLibrary.build_deformer(d, False)
log.append("build err %s" % (err,))
st = unreal.ChiffonAutomationLibrary.get_state(d)
log.append("state %s" % st)
dg = unreal.ChiffonAutomationLibrary.get_diagnostics(d, 0)
log.append("diag %s" % dg)
unreal.EditorAssetLibrary.save_asset(DEF, False)
# メッシュの既定のデフォーマにする（ゲーム中もこれで動く）
sk.set_editor_property("default_mesh_deformer", d)
unreal.EditorAssetLibrary.save_asset(MESH, False)
log.append("mesh deformer %s" % sk.get_editor_property("default_mesh_deformer"))
open(SAVED + "setup_kaede_chiffon.txt", "w", encoding="utf-8").write("\n".join(log))
