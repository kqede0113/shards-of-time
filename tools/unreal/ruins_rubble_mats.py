# r14-5: 廃墟の宙に浮いた瓦礫（歪み⑪、SM_Ruins_FloatingRubble）と瓦礫の山（SM_Ruins_RubblePile）が、ほぼ単色の MI_RStoneDark / MI_RConcrete で
# 黒い箱に見えていたので、テクスチャのある質感のマスターの子（MI_World_Ruins_Stone / Concrete、MI_Era_Ruins_Rust）にする（2026-12-02）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/ruins_rubble_mats.py
import unreal

SWAP = {"M_RStoneDark": "/Game/ShardsOfTime/Materials/World/MI_World_Ruins_Stone",
        "M_RStone": "/Game/ShardsOfTime/Materials/World/MI_World_Ruins_Stone",
        "M_RConcrete": "/Game/ShardsOfTime/Materials/World/MI_World_Ruins_Concrete",
        "M_RRust": "/Game/ShardsOfTime/Materials/Surfaces/MI_Era_Ruins_Rust"}
for p in ("/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_FloatingRubble", "/Game/ShardsOfTime/Meshes/Ruins/SM_Ruins_RubblePile"):
    m = unreal.load_asset(p)
    for i, s in enumerate(m.get_editor_property("static_materials")):
        new = SWAP.get(str(s.get_editor_property("material_slot_name")))
        if new:
            m.set_material(i, unreal.load_asset(new))
    unreal.EditorAssetLibrary.save_loaded_asset(m)
print("rubble materials swapped")
