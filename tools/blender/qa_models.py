# blender-skills（MIT、v1.4.0）の blender-asset-qa の qa_check.py で、UE に出した FBX をまとめて点検する（2026-12-02）
#   開いている Blender には触らない（バックグラウンドで 1 つずつ読み込む）
# 使い方: blender.exe -b --factory-startup --python tools/blender/qa_models.py -- <qa_check.py のフォルダ> <profile> <in.fbx> [...]
import json
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, argv[0])
import qa_check  # noqa: E402

for src in argv[2:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=src)
    objs = [o.name for o in bpy.context.scene.objects if o.type == "MESH"]
    res = qa_check.run(objects=objs, profile=argv[1])
    tris = {k: v.get("tris") for k, v in res.get("objects", {}).items()}
    print("QA %s pass=%s tris=%s" % (src.split("/")[-1], res["pass"], tris))
    for e in res["errors"]:
        print("   ERROR", json.dumps(e, ensure_ascii=False)[:300])
    for w in res["warnings"][:8]:
        print("   warn ", json.dumps(w, ensure_ascii=False)[:200])
