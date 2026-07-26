# slidekit — 品質ゲートの唯一の定義
#
# コマンドの内訳やフォント・文字数の上限は instructions/02-format.md にある。
# ここには書かない。
#
# ローカルの venv を使う場合:  make test PY=.venv/bin/python

PY   ?= python3
DECK ?=

.DEFAULT_GOAL := help

.PHONY: help test lint fmt validate dump deck-build deck-lint guard-DECK

help: ## このヘルプを表示する
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'
	@echo
	@echo "  DECK を取るターゲットの例:  make validate DECK=20260726-my-deck"

# ── ツール自体のチェック ──────────────────────────────────────
test: ## pytest を実行する
	$(PY) -m pytest

lint: ## ruff で静的チェックする
	$(PY) -m ruff check tools tests

fmt: ## ruff で整形する
	$(PY) -m ruff format tools tests
	$(PY) -m ruff check --fix tools tests

# ── デッキの操作 ──────────────────────────────────────────────
validate: guard-DECK ## slides.yaml が生成できる形か検証する
	$(PY) -m tools.validate_slides decks/$(DECK)

dump: guard-DECK ## slides.yaml を機械的に Markdown にする（作文ゼロ・照合用）
	$(PY) -m tools.dump_slides decks/$(DECK)

deck-build: guard-DECK ## slides.yaml から deck.pptx を生成する
	$(PY) -m tools.build_pptx decks/$(DECK)

deck-lint: guard-DECK ## 生成済み deck.pptx を読み戻して検査する
	$(PY) -m tools.lint_deck decks/$(DECK)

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
