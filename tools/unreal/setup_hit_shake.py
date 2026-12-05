# 当たったときの小さなカメラの揺れ CS_HitShake（2026-12-05、戦闘の手触り）
#   CameraShakeBase の子のブループリント。揺れは Perlin ノイズ（位置 0.6〜1.2cm、回転 0.25〜0.45 度、0.16 秒）。強さは呼ぶ側の Scale で変える
#   画面が大きく揺れて見にくくならないよう、ごく小さく短く（3 段目だけ Scale を上げる）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_hit_shake.py
import unreal

eal = unreal.EditorAssetLibrary
P, N = "/Game/ShardsOfTime/FX", "CS_HitShake"
out = []
if not eal.does_asset_exist(P + "/" + N):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.CameraShakeBase)
    unreal.AssetToolsHelpers.get_asset_tools().create_asset(N, P, unreal.Blueprint, f)
bp = unreal.load_asset(P + "/" + N)
cdo = unreal.get_default_object(unreal.load_object(None, P + "/" + N + "." + N + "_C"))
pat = unreal.new_object(unreal.PerlinNoiseCameraShakePattern, outer=cdo, name="HitPattern")
pat.set_editor_property("duration", 0.16)
pat.set_editor_property("blend_in_time", 0.0)
pat.set_editor_property("blend_out_time", 0.1)
for prop, amp, freq in (("x", 0.6, 28.0), ("y", 0.9, 30.0), ("z", 1.2, 26.0)):
    c = pat.get_editor_property(prop)
    c.set_editor_property("amplitude", amp)
    c.set_editor_property("frequency", freq)
    pat.set_editor_property(prop, c)
for prop, amp, freq in (("pitch", 0.45, 24.0), ("yaw", 0.3, 22.0), ("roll", 0.25, 20.0)):
    c = pat.get_editor_property(prop)
    c.set_editor_property("amplitude", amp)
    c.set_editor_property("frequency", freq)
    pat.set_editor_property(prop, c)
cdo.set_editor_property("root_shake_pattern", pat)
cdo.set_editor_property("single_instance", False)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
out.append("saved %s" % eal.save_asset(P + "/" + N, False))
cdo = unreal.get_default_object(unreal.load_object(None, P + "/" + N + "." + N + "_C"))
rp = cdo.get_editor_property("root_shake_pattern")
out.append("root pattern %s duration %s" % (rp.get_class().get_name() if rp else None, rp.get_editor_property("duration") if rp else None))
print("\n".join(out))
