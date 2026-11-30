import os, unreal
names = [n for n in dir(unreal.IKRetargeterController) if not n.startswith("_")]
with open(os.path.join(unreal.Paths.project_saved_dir(), "rtg_api.txt"), "w") as f:
    f.write("\n".join(names))
    for n in names:
        if "align" in n.lower() or "pose" in n.lower():
            f.write("\n\n== %s\n%s" % (n, getattr(unreal.IKRetargeterController, n).__doc__))
