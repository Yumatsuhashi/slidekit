# slidekit — 品質ゲートの唯一の定義
#
# tasklist.md のテンプレート・/deck-all・レビューエージェントは
# すべてここのターゲット名を呼ぶこと。3箇所に別々のコマンドを書かない。
#
# ローカルの venv を使う場合:  make test PY=.venv/bin/python

PY    ?= python3
DECK  ?=
IMAGE ?= slidekit-tools

.DEFAULT_GOAL := help

.PHONY: help test lint fmt validate structure deck-build deck-lint image shell guard-DECK

help: ## このヘルプを表示する
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'
	@echo
	@echo "  DECK を取るターゲットの例:  make validate DECK=20260726-my-deck"

# ── 品質ゲート ────────────────────────────────────────────────
test: ## pytest を実行する
	$(PY) -m pytest

lint: ## ruff で静的チェックする
	$(PY) -m ruff check tools tests

fmt: ## ruff で整形する
	$(PY) -m ruff format tools tests
	$(PY) -m ruff check --fix tools tests

# ── デッキの操作 ──────────────────────────────────────────────
validate: guard-DECK ## slides.yaml を profile に照らして検証する
	$(PY) -m tools.validate_slides decks/$(DECK)

structure: guard-DECK ## slides.yaml から 01-structure.md を生成する
	$(PY) -m tools.render_structure decks/$(DECK)

deck-build: guard-DECK ## slides.yaml から deck.pptx を生成する
	$(PY) -m tools.build_pptx decks/$(DECK)

deck-lint: guard-DECK ## 生成済み deck.pptx の規約違反を検出する
	$(PY) -m tools.lint_deck decks/$(DECK)

# ── コンテナ ──────────────────────────────────────────────────
image: ## ツール用の podman イメージを作る（Claude Code は入らない）
	podman build -t $(IMAGE) -f container/Containerfile .

shell: ## ツールイメージの中に入る
	podman run -it --rm -v "$(PWD):/work:Z" -w /work $(IMAGE) bash

# ── 内部 ──────────────────────────────────────────────────────
guard-DECK:
	@if [ -z "$(DECK)" ]; then \
		echo "エラー: DECK が指定されていません。"; \
		echo "  使い方: make $(MAKECMDGOALS) DECK=<デッキ名>"; \
		echo "  候補:"; \
		ls -1 decks 2>/dev/null | grep -v '^\.' | sed 's/^/    /' || echo "    (decks/ が空です)"; \
		exit 1; \
	fi
	@if [ ! -d "decks/$(DECK)" ]; then \
		echo "エラー: decks/$(DECK) がありません。"; exit 1; \
	fi
