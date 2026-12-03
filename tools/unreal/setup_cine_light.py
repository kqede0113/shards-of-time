# ムービー用のライト BP_CineLight（2026-12-03）。明るさ = 変数 Glow（シーケンスで動かす）× Scale を毎コマ入れる。色 Color と届く距離 Radius は BeginPlay で（影は落とさない）
#   ライトのコンポーネントのトラックを作らずに、アクタの変数 1 つを動かせばよい（E02 の鈴音の光、カケラの光）
#   （MPC から読むノードは、同じ名前の別のノードと取り違えられたのでやめた）
# リポジトリ直下で（PIE は止めておく）: python tools/unreal/run_in_editor.py tools/unreal/setup_cine_light.py
import unreal
from editor_toolset.toolsets.blueprint import BlueprintTools as B

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
P = "/Game/ShardsOfTime/Blueprints/BP_CineLight"
MPCP = "/Game/ShardsOfTime/Materials/Cinematic/MPC_Cinematic"
mpc = unreal.load_asset(MPCP)
params = list(mpc.get_editor_property("scalar_parameters"))
have = [str(x.get_editor_property("parameter_name")) for x in params]
for nm in ("RinLight", "KakeraLight"):
    if nm not in have:
        sp_ = unreal.CollectionScalarParameter()
        sp_.set_editor_property("parameter_name", nm)
        sp_.set_editor_property("default_value", 0.0)
        params.append(sp_)
mpc.set_editor_property("scalar_parameters", params)
eal.save_loaded_asset(mpc)
if not eal.does_asset_exist(P):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.Actor)
    at.create_asset("BP_CineLight", "/Game/ShardsOfTime/Blueprints", unreal.Blueprint, f)
bp = unreal.load_asset(P)
sub = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
handles = sub.k2_gather_subobject_data_for_blueprint(bp)
names = []
for h in handles:
    d = lib.get_data(h)
    o = lib.get_associated_object(d) if hasattr(lib, "get_associated_object") else lib.get_object(d)
    if o:
        names.append(o.get_name().replace("_GEN_VARIABLE", ""))
if "Light" not in names:
    h, fail = sub.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=handles[0], new_class=unreal.PointLightComponent, blueprint_context=bp))
    sub.rename_subobject(h, "Light")
vars_ = [str(v) for v in B.list_variables(bp)]
if "Glow" not in vars_:
    B.add_variable(bp, "Glow", "float")
    B.set_variable_instance_editable(bp, "Glow", True)
# （「シネマティックスに公開」の印は Python から立てられなかった。実行時のトラックは名前で値を入れるので、無くても動く）
for vn, vt in (("Color", "LinearColor"), ("Radius", "float")):
    if vn not in vars_:
        B.add_variable(bp, vn, vt)
        B.set_variable_instance_editable(bp, vn, True)
if "Scale" not in vars_:
    B.add_variable(bp, "Scale", "float")
    B.set_variable_instance_editable(bp, "Scale", True)
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
eal.save_loaded_asset(bp)
print("BP_CineLight vars", [str(v) for v in B.list_variables(bp)])
