# BP_Kaede の剣（Blade）と銃（Pistol）の相対回転を、calc_grip.py で出した値にする
import os
import unreal

ROT = {
    "Blade": unreal.Rotator(roll=-37.16, pitch=31.75, yaw=32.68),
    "Pistol": unreal.Rotator(roll=95.84, pitch=58.91, yaw=-28.76),
}
bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
handles = sub.k2_gather_subobject_data_for_blueprint(bp)
out = []
for h in handles:
    data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
    obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
    if obj is None:
        continue
    name = obj.get_name().replace("_GEN_VARIABLE", "")
    if name in ROT:
        obj.set_editor_property("relative_rotation", ROT[name])
        out.append("%s rot=%s loc=%s" % (name, obj.get_editor_property("relative_rotation"), obj.get_editor_property("relative_location")))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
with open(os.path.join(unreal.Paths.project_saved_dir(), "set_grip.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
