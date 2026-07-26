#!/usr/bin/env bash
#
# 注入済みのプロジェクトを slidekit の最新版に追従させる。
#
#   cd ~/work/クライアントA
#   bash ~/tools/slidekit/scripts/update.sh
#
# init.sh との違いは、注入済みであることを前提にして、確認プロンプトを
# 出さないこと。決して decks/ と references/ には触らない。
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-$PWD}"

if [ ! -d "$TARGET/.claude" ] || [ ! -f "$TARGET/Makefile" ]; then
  printf '\033[31mエラー:\033[0m %s は slidekit が注入されていません。\n' "$TARGET" >&2
  printf '        先に init.sh を実行してください。\n' >&2
  exit 1
fi

if git -C "$TARGET" rev-parse --git-dir >/dev/null 2>&1; then
  if [ -n "$(git -C "$TARGET" status --porcelain)" ]; then
    printf '\033[33m!\033[0m 未コミットの変更があります。上書き前にコミットを勧めます。\n'
    printf '  続けますか？ [y/N] '
    read -r answer
    case "$answer" in
      [yY]*) ;;
      *) echo "中止しました"; exit 0 ;;
    esac
  fi
fi

bash "$SCRIPT_DIR/init.sh" "$TARGET"
