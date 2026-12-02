# 単色だった葉・草・蔦を、CC0 の草地のテクスチャ（Aerial Grass Rock）を使う質感に替える（docs/単色オブジェクト一覧.md の A/B/C の一部。2026-12-02）
#   鐘の丘の草 → MI_World_Past_Ground、大木・苗・未来の植え込みの葉 → MI_World_Leaf（濃い緑）、廃墟の蔦（MI_RIvy のスロット）→ MI_World_Ivy
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/setup_leaf_materials.py （PIE は止めておく）
import unreal
mel = unreal.MaterialEditingLibrary; eal = unreal.EditorAssetLibrary; at = unreal.AssetToolsHelpers.get_asset_tools()
MAT = "/Game/ShardsOfTime/Materials/World"
def mi(name, color, tiling, amount):
    p = MAT + "/" + name
    m = unreal.load_asset(p) if eal.does_asset_exist(p) else at.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(m, unreal.load_asset("/Game/ShardsOfTime/Materials/Surfaces/M_SurfaceMaster"))
    for k, pn in (("Color", "ColorTex"), ("Normal", "NormalTex"), ("ARM", "ARMTex")):
        mel.set_material_instance_texture_parameter_value(m, pn, unreal.load_asset("/Game/ShardsOfTime/Textures/Surfaces/T_aerial_grass_rock_" + k))
    mel.set_material_instance_vector_parameter_value(m, "BaseColor", unreal.LinearColor(*color, 1.0))
    for pn, v in (("Tiling", tiling), ("TexWeight", 1.0), ("ColorAmount", amount)):
        mel.set_material_instance_scalar_parameter_value(m, pn, v)
    mel.update_material_instance(m); eal.save_loaded_asset(m)
    return m
leaf = mi("MI_World_Leaf", (0.2, 0.36, 0.14), 3.0, 0.25)
ivy = mi("MI_World_Ivy", (0.16, 0.24, 0.12), 3.0, 0.2)
grass = unreal.load_asset(MAT + "/MI_World_Past_Ground")
SET = {"/Game/ShardsOfTime/Meshes/Slice/SM_Past_BellHill": {"Grass": grass},
       "/Game/ShardsOfTime/Meshes/Slice/SM_Present_BigTree": {"Leaf": leaf},
       "/Game/ShardsOfTime/Meshes/Slice/SM_Past_Sapling": {"Leaf": leaf},
       "/Game/ShardsOfTime/Meshes/Future/SM_Future_GreenPod": {"FLeaf": leaf}}
for path, slots in SET.items():
    m = unreal.load_asset(path)
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        key = str(sm.get_editor_property("material_slot_name")).split(".")[0].replace("M_", "")
        if key in slots:
            m.set_material(i, slots[key]); print(path.split("/")[-1], "slot", key)
    eal.save_loaded_asset(m)
for path in ("/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_Bldg_%d" % k for k in range(5)):
    pass
# 廃墟の蔦: MI_RIvy を使っているスロットを MI_World_Ivy に
n = 0
for p in eal.list_assets("/Game/ShardsOfTime/Meshes/Ruins", True, False):
    m = unreal.load_asset(p)
    if not isinstance(m, unreal.StaticMesh): continue
    ch = False
    for i, sm in enumerate(m.get_editor_property("static_materials")):
        mat = sm.get_editor_property("material_interface")
        if mat and mat.get_name() == "MI_RIvy":
            m.set_material(i, ivy); ch = True
    if ch:
        eal.save_loaded_asset(m); n += 1
print("ivy meshes", n)
