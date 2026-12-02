# 番人の剣を振ったときの軌跡（時の光の帯）を付ける（2026-12-02）
#   /Game/ShardsOfTime/FX/NS_GuardianBladeTrail: Niagara の「位置で引く帯（LocationBasedRibbon）」。青緑に薄く光り、0.18 秒で消える
#     （MCP の NiagaraToolset_System で作った: 生む数 120/秒、寿命 0.18 秒、色 (0.15, 1.1, 2.0) 不透明度 0.38、帯の幅 18cm。最初の 34cm・白に近い色は、番人が隠れるほど強かった）
#   BP_Boss_Guardian に TrailR / TrailL（Niagara コンポーネント、最初は止めておく）を足し、BeginPlay で刃（BladeR / BladeL）の先の近くに付ける
#   光らせるのは技で刃が走るあいだだけ（BossTick）: 斬る 0.45〜0.95 秒、突進 0.55〜1.25 秒、時の環 1.05〜1.5 秒
#   どれも予告の円が消える瞬間（斬る・突進 0.6 秒、時の環 1.2 秒）を含む
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_guardian_trails.py （PIE は止めておく）
import unreal

bp = unreal.load_asset("/Game/ShardsOfTime/Blueprints/BP_Boss_Guardian")
ns = unreal.load_asset("/Game/ShardsOfTime/FX/NS_GuardianBladeTrail")
unreal.EditorAssetLibrary.save_loaded_asset(ns)
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary


def obj(h):
    d = lib.get_data(h)
    return lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)


handles = sub.k2_gather_subobject_data_for_blueprint(bp)
have = {obj(h).get_name().replace("_GEN_VARIABLE", ""): h for h in handles if obj(h)}
blades = {n: obj(have[n]) for n in ("BladeR", "BladeL")}
for name, blade in (("TrailR", "BladeR"), ("TrailL", "BladeL")):
    if name not in have:
        h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.NiagaraComponent, blueprint_context=bp))
        sub.rename_subobject(h, name)
        have[name] = h
    c = obj(have[name])
    c.set_editor_property("asset", ns)
    c.set_editor_property("auto_activate", False)
    tip = blades[blade].static_mesh.get_bounding_box().max.z
    c.set_editor_property("relative_location", unreal.Vector(0, 0, tip * 0.8))   # 刃の先の近く（刃の付け根からの 8 割）
    print(name, "at", round(tip * 0.8, 1))
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_loaded_asset(bp)
