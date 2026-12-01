#!/bin/sh
# 前半の通しテスト（test_flow.py）をエディタの外から1手ずつ流す。使い方: sh tools/unreal/flow_step.sh street
S=Saved/test_flow_step.py
printf 'import sys\nsys.argv = ["test_flow.py", "%s"]\nexec(open(r"%s", encoding="utf-8").read())\n' "$1" "$(pwd -W)/tools/unreal/test_flow.py" > "$S"
PYTHONIOENCODING=utf-8 python tools/unreal/run_in_editor.py "$S" >/dev/null 2>&1
tail -n 12 Saved/test_flow.txt | sed -n '/step=/,$p'
