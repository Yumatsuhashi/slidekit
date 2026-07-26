#!/usr/bin/env bash
#
# slidekit を任意のプロジェクトに注入する。
#
#   cd ~/work/クライアントA
#   bash ~/tools/slidekit/scripts/init.sh
#
# 既存ファイルは上書きする前に .bak を作る。decks/ と references/ の中身には
# 一切触らない（成果物なので）。
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SLIDEKIT_ROOT="$(dirname "$SCRIPT_DIR")"
TEMPLATE_DIR="$SLIDEKIT_ROOT/template"
TARGET="${1:-$PWD}"

# 中身を丸ごと入れ替えるもの。ここに decks/ と references/ は入れない
MANAGED_DIRS=(.claude profiles tools tests container docs)
MANAGED_FILES=(Makefile pyproject.toml)

CLAUDE_MD_MARKER="<!-- slidekit:begin -->"

info()  { printf '  %s\n' "$*"; }
ok()    { printf '  \033[32m✓\033[0m %s\n' "$*"; }
warn()  { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()   { printf '\033[31mエラー:\033[0m %s\n' "$*" >&2; exit 1; }

# ── 事前チェック ──────────────────────────────────────────────

[ -d "$TEMPLATE_DIR" ] || die "$TEMPLATE_DIR が見つかりません。slidekit の clone が壊れています"
[ -d "$TARGET" ]       || die "$TARGET がありません"

TARGET="$(cd "$TARGET" && pwd)"

if [ "$TARGET" = "$SLIDEKIT_ROOT" ]; then
  die "slidekit 自身には注入できません。使いたいプロジェクトのディレクトリで実行してください"
fi

echo
echo "slidekit を注入します"
info "配布元: $SLIDEKIT_ROOT"
info "注入先: $TARGET"
echo

REINSTALL=no
if [ -d "$TARGET/.claude" ] && [ -f "$TARGET/Makefile" ]; then
  REINSTALL=yes
  warn "既に注入済みのようです。上書きします（decks/ と references/ は触りません）"
fi

IS_GIT=yes
if ! git -C "$TARGET" rev-parse --git-dir >/dev/null 2>&1; then
  IS_GIT=no
  warn "$TARGET は git リポジトリではありません"
  warn "上書きした内容を戻せないので、git init しておくことを勧めます"
  # コンテナの entrypoint など、対話できない場所から呼ばれることがある。
  # 止まってしまうと「podman run して claude を叩くだけ」が成立しない。
  if [ "${SLIDEKIT_ASSUME_YES:-}" = "1" ] || [ ! -t 0 ]; then
    warn "非対話なのでこのまま続けます（SLIDEKIT_ASSUME_YES / 端末なし）"
  else
    printf '  続けますか？ [y/N] '
    read -r answer
    case "$answer" in
      [yY]*) ;;
      *) echo "中止しました"; exit 0 ;;
    esac
  fi
fi

# 更新のたびに .bak を積むと、数回で目も当てられなくなる。
# git で戻せる更新なら退避しない。
NEED_BACKUP=yes
if [ "$REINSTALL" = yes ] && [ "$IS_GIT" = yes ]; then
  NEED_BACKUP=no
  info "git 管理下の更新なので退避ファイルは作りません（git diff で確認してください）"
fi

# ── バックアップしてコピー ────────────────────────────────────

backup() {
  local path="$1"
  [ -e "$path" ] || return 0
  if [ "$NEED_BACKUP" = no ]; then
    rm -rf "$path"
    return 0
  fi
  local stamp
  stamp="$(date +%Y%m%d-%H%M%S)"
  mv "$path" "$path.$stamp.bak"
  warn "$(basename "$path") を $(basename "$path").$stamp.bak に退避しました"
}

echo "ファイルを配置しています"

for dir in "${MANAGED_DIRS[@]}"; do
  [ -d "$TEMPLATE_DIR/$dir" ] || continue
  backup "$TARGET/$dir"
  cp -R "$TEMPLATE_DIR/$dir" "$TARGET/$dir"
  ok "$dir/"
done

for file in "${MANAGED_FILES[@]}"; do
  [ -f "$TEMPLATE_DIR/$file" ] || continue
  backup "$TARGET/$file"
  cp "$TEMPLATE_DIR/$file" "$TARGET/$file"
  ok "$file"
done

# 成果物の置き場は、既にあれば中身を残す
for dir in decks references references/exemplar; do
  if [ -d "$TARGET/$dir" ]; then
    info "$dir/ は既にあるのでそのまま"
  else
    mkdir -p "$TARGET/$dir"
    ok "$dir/"
  fi
done

[ -f "$TARGET/decks/.gitkeep" ] || touch "$TARGET/decks/.gitkeep"

# ── CLAUDE.md ─────────────────────────────────────────────────

if [ ! -f "$TARGET/CLAUDE.md" ]; then
  {
    echo "$CLAUDE_MD_MARKER"
    cat "$TEMPLATE_DIR/CLAUDE.md"
    echo "<!-- slidekit:end -->"
  } > "$TARGET/CLAUDE.md"
  ok "CLAUDE.md を作成"
elif grep -q "$CLAUDE_MD_MARKER" "$TARGET/CLAUDE.md"; then
  # 既に slidekit の節がある。その範囲だけ差し替える
  python3 - "$TARGET/CLAUDE.md" "$TEMPLATE_DIR/CLAUDE.md" <<'PY'
import sys, pathlib
target, source = (pathlib.Path(p) for p in sys.argv[1:3])
text = target.read_text(encoding="utf-8")
begin, end = "<!-- slidekit:begin -->", "<!-- slidekit:end -->"
head, _, rest = text.partition(begin)
_, _, tail = rest.partition(end)
body = source.read_text(encoding="utf-8")
target.write_text(f"{head}{begin}\n{body}{end}{tail}", encoding="utf-8")
PY
  ok "CLAUDE.md の slidekit 節を更新"
else
  {
    echo
    echo "$CLAUDE_MD_MARKER"
    cat "$TEMPLATE_DIR/CLAUDE.md"
    echo "<!-- slidekit:end -->"
  } >> "$TARGET/CLAUDE.md"
  ok "CLAUDE.md に slidekit の節を追記"
fi

# ── .gitignore ────────────────────────────────────────────────

if [ -f "$TARGET/.gitignore" ] && ! grep -q '^\*\.bak$' "$TARGET/.gitignore"; then
  {
    echo
    echo "# slidekit"
    echo "*.bak"
    echo "~\$*.pptx"
    echo "__pycache__/"
    echo ".pytest_cache/"
    echo ".ruff_cache/"
  } >> "$TARGET/.gitignore"
  ok ".gitignore に追記"
fi

# ── 仕上げ ────────────────────────────────────────────────────

echo
if [ "$REINSTALL" = yes ]; then
  echo "更新しました。"
else
  echo "注入しました。"
fi
cat <<'EOS'

次にやること:

  1. 依存を入れる
       python3 -m venv .venv
       .venv/bin/pip install -r container/requirements.txt

     または podman で:
       make image && make shell

  2. 動作確認
       make test PY=.venv/bin/python

  3. Claude Code を起動して始める
       claude
       > /deck-new <デッキ名>

     まず好きなだけ話してもらうところからです。
     順番も構造も気にしなくて大丈夫です。

お手本のデッキやスライドマスターがあれば references/ に置いてください。
お手本は PNG 書き出しも一緒に置くと、Claude が見た目を参考にできます。
EOS
echo
