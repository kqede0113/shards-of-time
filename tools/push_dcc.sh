#!/usr/bin/env bash
# DCC Gitへコードと資料だけを送る（LFS管理の大きいアセットは除外。DCC GitはLFS非対応）
# 使い方: DCC_GIT_TOKEN_FILE=鍵ファイル tools/push_dcc.sh
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"; cd "$ROOT"
TOKFILE="${DCC_GIT_TOKEN_FILE:-$HOME/.secrets/dcc_git_token}"
TMP=$(mktemp -d)
git worktree add -q --detach "$TMP" HEAD
trap 'cd "$ROOT"; git worktree remove --force "$TMP"; git branch -D "dcc-snap-$$" -q 2>/dev/null || true' EXIT
cd "$TMP"
git checkout -q --orphan dcc-snap-$$
git lfs ls-files -n | xargs -r -d '\n' git rm -q --cached
git -c user.name="カエデ" -c user.email="croquis777@outlook.jp" commit -qm "刻のカケラ コードと資料 ($(git -C "$OLDPWD" rev-parse --short HEAD 2>/dev/null || echo snapshot))"
D=$(cat "$TOKFILE")
git push --force "https://hiiragikaede1016:${D}@git.shu-dcc.net/hiiragikaede1016/shards-of-time.git" HEAD:main 2>&1 | sed "s/$D/***/g"
