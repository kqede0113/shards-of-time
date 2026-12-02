#!/bin/sh
# プレイ中のゲーム画面を Saved/Screenshots/review_20261201/<名前>.png に保存する（見直し用）
# 使い方: sh tools/unreal/review_shot.sh <名前>
D=${SHOT_DIR:-Saved/Screenshots/review_20261201}
mkdir -p "$D"
rm -rf Saved/Screenshots/WindowsEditor
cat > Saved/shot.py <<'PY'
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
unreal.SystemLibrary.execute_console_command(w, "HighResShot 1600x900")
PY
python tools/unreal/run_in_editor.py Saved/shot.py >/dev/null 2>&1
sleep 3
f=$(ls -t Saved/Screenshots/WindowsEditor/*.png 2>/dev/null | head -1)
cp "$f" "$D/$1.png" && echo "$D/$1.png"
