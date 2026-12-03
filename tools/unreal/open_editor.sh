#!/bin/sh
# エディタを 1 つだけ開き、リモート実行が通るまで待つ（2026-12-03）。もう開いていれば開かない
cd "$(dirname "$0")/../.."
if tasklist | grep -q UnrealEditor.exe; then echo "already open: $(tasklist | grep -c UnrealEditor.exe)"; exit 0; fi
("/c/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe" "$(cygpath -w "$PWD/ShardsOfTime.uproject")" > /dev/null 2>&1 &)
echo "import unreal" > Saved/ping_editor.py
for i in $(seq 1 120); do sleep 5; python tools/unreal/run_in_editor.py Saved/ping_editor.py > /dev/null 2>&1 && { echo "ready after $((i*5))s"; exit 0; }; done
echo "editor not ready"; exit 1
