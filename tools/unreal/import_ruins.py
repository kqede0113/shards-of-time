# 刻のカケラ: 廃墟（果て）の塔前の広場と通りを取り込み、L_TowerStreet の "Slice/Ruins" に置く
#   Art/Export/Ruins/*.fbx と materials.json / placements.json（tools/blender/build_ruins_kit.py で作る）
#   中身は import_future.py と同じ（KIT を "Ruins" にして流す）
# リポジトリ直下で: python tools/unreal/run_in_editor.py tools/unreal/import_ruins.py
import os
KIT = "Ruins"
_here = os.path.dirname(os.path.abspath(__file__))
_p = os.path.join(_here, "import_future.py")
exec(compile(open(_p, encoding="utf-8").read(), _p, "exec"))
