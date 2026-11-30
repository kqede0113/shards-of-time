# カエデ（Tripo の unreal 仕様の骨）とマネキンの骨組みを互換にして、マネキンのアニメーション BP をそのまま使えるようにする
import os
import unreal

eal = unreal.EditorAssetLibrary
kaede_sk = unreal.load_asset("/Game/ShardsOfTime/Characters/SK_Kaede_Skeleton")
manny_sk = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SK_Mannequin")
out = []
for a, b in ((kaede_sk, manny_sk), (manny_sk, kaede_sk)):
    comp = list(a.get_editor_property("compatible_skeletons"))
    if b not in comp:
        comp.append(b)
        a.set_editor_property("compatible_skeletons", comp)
        eal.save_loaded_asset(a)
    out.append("%s compatible: %s" % (a.get_name(), [c.get_name() for c in a.get_editor_property("compatible_skeletons")]))
with open(os.path.join(unreal.Paths.project_saved_dir(), "kaede_anim_log.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
unreal.log("[kaede_anim] " + " | ".join(out))
