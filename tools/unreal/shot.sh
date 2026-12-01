#!/bin/sh
# プレイ中のゲーム画面を撮って、縮小した PNG を書き出す（開発用）。使い方: sh tools/unreal/shot.sh <出力.png>
rm -rf Saved/Screenshots
cat > Saved/shot.py <<'PY'
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
unreal.SystemLibrary.execute_console_command(w, "HighResShot 1280x720")
PY
python tools/unreal/run_in_editor.py Saved/shot.py >/dev/null 2>&1
sleep 3
python -c "
import sys,glob
from PIL import Image
f=sorted(glob.glob('Saved/Screenshots/**/*.png',recursive=True))[-1]
im=Image.open(f).convert('RGB'); im.thumbnail((1000,1000)); im.save(sys.argv[1]); print(sys.argv[1])" "$1"
