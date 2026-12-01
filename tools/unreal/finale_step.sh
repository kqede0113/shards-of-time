#!/bin/sh
# 使い方（リポジトリ直下で、プレイ中に）: sh tools/unreal/finale_step.sh jump
printf "%s" "$*" > Saved/test_finale_step.txt
PYTHONIOENCODING=utf-8 python tools/unreal/run_in_editor.py tools/unreal/test_finale.py
