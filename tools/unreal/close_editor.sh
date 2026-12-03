#!/bin/sh
# 自分のエディタを閉じる（2026-12-03）。taskkill の /F なしは「保存しますか？」で止まることがあり、閉じたつもりで次のエディタを開いて 2 重になった
#   1) リモート実行で、変更のあるアセットを保存してから終了を頼む  2) 30 秒待っても残っていれば強制終了  3) 残りが 0 か確かめる
cd "$(dirname "$0")/../.."
cat > Saved/close_editor.py <<'EOF'
import unreal
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.SystemLibrary.quit_editor()
EOF
python tools/unreal/run_in_editor.py Saved/close_editor.py > /dev/null 2>&1
for i in $(seq 1 15); do tasklist | grep -q UnrealEditor.exe || break; sleep 2; done
if tasklist | grep -q UnrealEditor.exe; then taskkill //F //IM UnrealEditor.exe > /dev/null 2>&1; sleep 3; fi
echo "UnrealEditor: $(tasklist | grep -c UnrealEditor.exe)"
