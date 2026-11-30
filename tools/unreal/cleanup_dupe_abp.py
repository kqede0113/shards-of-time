# リターゲットをやり直したときにできる重複（RTG_ABP_Unarmed1 など）を、参照されていなければ消す
import os, unreal
eal = unreal.EditorAssetLibrary
out = []
d = "/Game/ShardsOfTime/Characters/Kaede2/Retarget/Anims"
for p in eal.list_assets(d, recursive=False):
    name = p.split("/")[-1].split(".")[0]
    if name[-1:].isdigit() and name.startswith("RTG_ABP_Unarmed"):
        refs = eal.find_package_referencers_for_asset(p.split(".")[0], False)
        if refs:
            out.append("keep %s (refs %s)" % (name, list(refs)))
        else:
            out.append("delete %s %s" % (name, eal.delete_asset(p)))
with open(os.path.join(unreal.Paths.project_saved_dir(), "cleanup_dupe_abp.txt"), "w") as f:
    f.write("\n".join(out) or "nothing")
