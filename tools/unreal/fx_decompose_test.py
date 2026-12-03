# r23: プレイ中に、ポリゴン分解（NS_PolyDecompose）を試す。Saved/fx_test.txt の "x y z mode" に近いスタティックメッシュのアクタを 1 つ選び、
#   その形で分解（mode 0）か復元（mode 1）を流す。分解は元を隠して始め、復元は終わってから元を見せる
#   tools/unreal/fx_shot.sh から呼ぶ（途中のコマを撮る）
import os
import unreal

w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
x, y, z, mode = [float(v) for v in open(os.path.join(unreal.Paths.project_saved_dir(), "fx_test.txt")).read().split()[:4]]
p = unreal.Vector(x, y, z)
best = None
for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.StaticMeshActor):
    c = a.static_mesh_component
    m = c.static_mesh
    if not m or not c.is_visible():
        continue
    o, ext = a.get_actor_bounds(False)
    size = max(ext.x, ext.y, ext.z)
    d = (o - p).length()
    if 30 < size < 450 and d < 1500 and (best is None or d < best[0]):
        best = (d, a)
a = best[1]
c = a.static_mesh_component
ns = unreal.load_asset("/Game/ShardsOfTime/FX/NS_PolyDecompose")
fx = unreal.NiagaraFunctionLibrary.spawn_system_at_location(w, ns, c.get_world_location(), c.get_world_rotation(), c.get_world_scale(), True, False)
unreal.NiagaraFunctionLibrary.override_system_user_variable_static_mesh_component(fx, "SourceMesh", c)
fx.set_variable_float("Mode", mode)
o, ext = a.get_actor_bounds(False)
area = 2 * (ext.x * ext.y + ext.y * ext.z + ext.x * ext.z) * 4
fx.set_variable_int("Count", int(max(300, min(4000, area / 120.0))))
fx.set_variable_float("ShardSize", max(8.0, min(30.0, max(ext.x, ext.y, ext.z) / 12.0)))
fx.activate(True)
if mode < 0.5:
    c.set_visibility(False)
open(os.path.join(unreal.Paths.project_saved_dir(), "fx_test_out.txt"), "w").write("%s %s bounds %s" % (a.get_actor_label() if hasattr(a, "get_actor_label") else a.get_name(), c.static_mesh.get_name(), ext))
