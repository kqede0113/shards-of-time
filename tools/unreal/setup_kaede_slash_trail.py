# r23: カエデの剣の振りを見えるようにする（楓さん「攻撃が出ない」）
#   攻撃のアニメはマネキンの素手の連打（無料の物）で、剣を持ったままだと振りが小さく、攻撃に見えにくかった。
#   番人の剣と同じ光の軌跡（NS_GuardianBladeTrail、位置で引く帯）を、カエデの剣（Blade）の先の近くに SlashTrail として付ける（最初は止めておく）
#   光らせるのは DoAttack（振り始め）から、ApplyComboHit（当たる瞬間）の 0.15 秒あと（EndSlashTrail）まで
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_kaede_slash_trail.py
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede")
ns = unreal.load_asset("/Game/ShardsOfTime/FX/NS_GuardianBladeTrail")
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def obj(h):
    d = lib.get_data(h)
    return lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)


handles = sub.k2_gather_subobject_data_for_blueprint(bp)
have = {obj(h).get_name().replace("_GEN_VARIABLE", ""): h for h in handles if obj(h)}
if "SlashTrail" not in have:
    h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=have["Blade"], new_class=unreal.NiagaraComponent, blueprint_context=bp))
    sub.rename_subobject(h, "SlashTrail")
    have["SlashTrail"] = h
c = obj(have["SlashTrail"])
c.set_editor_property("asset", ns)
c.set_editor_property("auto_activate", False)
blade = obj(have["Blade"])
bb = blade.static_mesh.get_bounding_box()
tip = max(abs(bb.max.z), abs(bb.min.z), abs(bb.max.x), abs(bb.min.x), abs(bb.max.y), abs(bb.min.y))
axis = max((("z", bb.max.z - bb.min.z), ("x", bb.max.x - bb.min.x), ("y", bb.max.y - bb.min.y)), key=lambda t: t[1])[0]
v = {"x": unreal.Vector(bb.max.x * 0.8, 0, 0), "y": unreal.Vector(0, bb.max.y * 0.8, 0), "z": unreal.Vector(0, 0, bb.max.z * 0.8)}[axis]
c.set_editor_property("relative_location", v)
names = [g.get_name() for g in B.list_graphs(bp)]
if "EndSlashTrail" not in names:
    B.add_function_graph(bp, "EndSlashTrail")
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset("/Game/ShardsOfTime/Blueprints/BP_Kaede", False)
print("TRAIL at", axis, v, "bounds", bb)
