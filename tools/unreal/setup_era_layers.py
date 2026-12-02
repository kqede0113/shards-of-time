# 4 時代を World Partition の Data Layer（DL_Era_Past / Present / Future / Ruins）に分ける（2026-12-02 r14）
#   楓さんのエディタのスクショで、4 時代のアクタが同じ座標に重なって見え、Lumen の表面キャッシュが足りなくなっていたため
#   - アクタはタグ Era_<時代> で振り分ける。塔の中の時報機の間（タグ TowerHall）は未来へ
#   - エディタ: 既定では現代だけが見える（Data Layer の目のアイコンで切り替える）
#   - プレイ中の時代の切り替えは、今までどおり BP_EraManager.ApplyEra がタグで隠し、当たり判定を切る（層は 4 つとも有効で始める）
#   - 古い試作の範囲を囲んでいた見えない壁（Bound_*）は、段々の街へ出られないので、隠して当たり判定を切る
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_era_layers.py （PIE は止めておく）
import unreal

ERAS = ["Past", "Present", "Future", "Ruins"]
DIR = "/Game/ShardsOfTime/DataLayers"
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
dls = unreal.get_editor_subsystem(unreal.DataLayerEditorSubsystem)
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []

insts = {}
existing = {d.get_data_layer_short_name(): d for d in dls.get_all_data_layers()}
for era in ERAS:
    name = "DL_Era_" + era
    path = "%s/%s" % (DIR, name)
    asset = unreal.load_asset(path) if eal.does_asset_exist(path) else at.create_asset(name, DIR, unreal.DataLayerAsset, unreal.DataLayerFactory())
    asset.set_editor_property("data_layer_type", unreal.DataLayerType.RUNTIME)
    eal.save_loaded_asset(asset)
    inst = existing.get(name)
    if inst is None:
        p = unreal.DataLayerCreationParameters()
        p.set_editor_property("data_layer_asset", asset)
        inst = dls.create_data_layer_instance(p)
    insts[era] = inst
    dls.set_data_layer_initial_runtime_state(inst, unreal.DataLayerRuntimeState.ACTIVATED)

count = {e: 0 for e in ERAS}
for a in sub.get_all_level_actors():
    tags = [str(t) for t in a.tags]
    era = next((t[4:] for t in tags if t.startswith("Era_") and t[4:] in insts), None)
    if era is None and "TowerHall" in tags:
        era = "Future"
    if era is None:
        if a.get_actor_label().startswith("Bound_"):
            a.set_actor_hidden_in_game(True)
            a.set_actor_enable_collision(False)
            a.set_is_temporarily_hidden_in_editor(True)
        continue
    if not dls.is_actor_valid_for_data_layer_instances(a, [insts[era]]):
        continue
    dls.remove_actor_from_all_data_layers(a)
    dls.add_actor_to_data_layer(a, insts[era])
    count[era] += 1
for era in ERAS:
    vis = era == "Present"
    dls.set_data_layer_is_initially_visible(insts[era], vis)
    dls.set_data_layer_visibility(insts[era], vis)
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print("layers", count)
