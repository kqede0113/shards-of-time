# エディタにつないだあと、残りの仕上げを一度に流す（取り込み → 重複の掃除 → 街に置き直す → 保存）
#   - Tripo Pro の店の2つ目と看板、持ち方を焼き込んだ剣と銃を取り込む（import_tripo_pro.py）
#   - FBX と一緒に入る重複テクスチャを消す（cleanup_tripo_dupes.py）
#   - placements.json どおりに置き直す（看板の12か所が増える。import_slice.py）
# エディタのコンソールで: py "<repo>/tools/unreal/finish_slice.py"
import os
import runpy
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
for s in ("import_tripo_pro.py", "cleanup_tripo_dupes.py", "import_slice.py", "save_all.py"):
    unreal.log("[finish_slice] run " + s)
    runpy.run_path(os.path.join(HERE, s), run_name="__main__")
unreal.log("[finish_slice] done")
