# BP_Kaede の剣（Blade）と銃（Pistol）の相対位置・回転を、calc_grip.py が書いた Saved/calc_grip.json の値にする
# （プレイを止めてから流す）
import json
import os
import unreal

with open(os.path.join(unreal.Paths.project_saved_dir(), "calc_grip.json"), encoding="utf-8") as f:
    G = json.load(f)
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
out = []
for h in sub.k2_gather_subobject_data_for_blueprint(bp):
    obj = lib.get_object(lib.get_data(h))
    if obj is None:
        continue
    name = obj.get_name().replace("_GEN_VARIABLE", "")
    if name in G:
        l, r = G[name]["loc"], G[name]["rot"]
        obj.set_editor_property("relative_location", unreal.Vector(*l))
        obj.set_editor_property("relative_rotation", unreal.Rotator(roll=r[0], pitch=r[1], yaw=r[2]))
        out.append("%s loc=%s rot=%s" % (name, l, r))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
with open(os.path.join(unreal.Paths.project_saved_dir(), "set_grip.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
