#!/usr/bin/env bash
# 開発PCのセットアップ確認（Git Bash で実行）
# 使い方: tools/check_setup.sh
ok=0; ng=0
check() { # 名前 コマンド
  if out=$(eval "$2" 2>/dev/null) && [ -n "$out" ]; then
    printf '  OK  %-14s %s\n' "$1" "$(echo "$out" | head -1)"; ok=$((ok+1))
  else
    printf '  --  %-14s 見つからない\n' "$1"; ng=$((ng+1))
  fi
}
echo "== ツール =="
check "Git"          "git --version"
check "Git LFS"      "git lfs version"
check "Claude Code"  "claude --version"
check "uv"           "uv --version"
check "Blender"      "blender --version || ls -d '/c/Program Files/Blender Foundation/'*/ 2>/dev/null"
check "Unreal Engine" "ls -d '/c/Program Files/Epic Games/UE_5'*/ 2>/dev/null"
check "VS 2022"      "ls -d '/c/Program Files/Microsoft Visual Studio/2022/'*/ 2>/dev/null"

echo "== リポジトリ =="
cd "$(git rev-parse --show-toplevel 2>/dev/null || echo .)"
check "LFS フック"   "git config --get filter.lfs.process"
missing=$(git lfs ls-files -n 2>/dev/null | while read -r f; do head -c 40 "$f" 2>/dev/null | grep -q 'git-lfs.github.com' && echo "$f"; done | wc -l)
if [ "$missing" = "0" ]; then echo "  OK  LFS の実体    すべて取得済み"; ok=$((ok+1)); else echo "  --  LFS の実体    ${missing} 件が未取得（git lfs pull）"; ng=$((ng+1)); fi
check "UE プロジェクト" "ls ShardsOfTime.uproject"
check ".mcp.json"    "ls .mcp.json"
if git ls-files --error-unmatch .mcp.json >/dev/null 2>&1; then echo "  !!  .mcp.json がコミットされている。git rm --cached .mcp.json"; ng=$((ng+1)); fi

echo
echo "OK ${ok} / 未 ${ng}（UE プロジェクトと .mcp.json は README の 3〜4 の手順で作る）"
