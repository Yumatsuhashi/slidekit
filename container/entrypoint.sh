#!/usr/bin/env bash
#
# 配布イメージの入口。
# /work が空（未注入）なら slidekit を注入してから shell を渡す。
# 受け取った人が何も知らなくても claude を叩けば始められる状態にするため。
#
set -euo pipefail

SLIDEKIT_HOME=/opt/slidekit

if [ ! -d /work/.claude ]; then
  echo "slidekit が未注入なので /work に展開します"
  # ここで確認プロンプトを出すと、podman run が止まって始められなくなる
  SLIDEKIT_ASSUME_YES=1 bash "$SLIDEKIT_HOME/scripts/init.sh" /work
fi

if [ -z "${ANTHROPIC_API_KEY:-}" ] && [ ! -d /root/.claude ]; then
  cat <<'EOS'

──────────────────────────────────────────────────────────
  Claude Code の認証がありません。

  どちらかを指定して起動し直してください:

    -v "$HOME/.claude:/root/.claude"      ホストのログインを使う
    -e ANTHROPIC_API_KEY=sk-ant-...       API キーを使う

  認証は受け取った方ご自身のものが必要です。
──────────────────────────────────────────────────────────

EOS
fi

exec "$@"
