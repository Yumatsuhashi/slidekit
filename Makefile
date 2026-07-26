# slidekit 自体を開発するための Makefile。
# スライドを作るための Makefile は template/Makefile のほう。

PY    ?= .venv/bin/python
IMAGE ?= slidekit

.DEFAULT_GOAL := help

.PHONY: help venv test lint fmt image try clean

help: ## このヘルプを表示する
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

venv: ## 開発用の venv を作る
	python3 -m venv .venv
	.venv/bin/pip install --quiet --upgrade pip
	.venv/bin/pip install --quiet -r template/container/requirements.txt
	@echo "できました。make test で確認してください。"

test: ## template/ のテストを実行する
	cd template && $(abspath $(PY)) -m pytest

lint: ## ruff で静的チェックする
	cd template && $(abspath $(PY)) -m ruff check tools tests

fmt: ## ruff で整形する
	cd template && $(abspath $(PY)) -m ruff format tools tests
	cd template && $(abspath $(PY)) -m ruff check --fix tools tests

image: ## 配布イメージ（Claude Code 同梱）を作る
	podman build -t $(IMAGE) -f container/Containerfile .

try: ## /tmp に注入して動くところまで確認する
	rm -rf /tmp/slidekit-try && mkdir -p /tmp/slidekit-try
	cd /tmp/slidekit-try && git init -q
	bash scripts/init.sh /tmp/slidekit-try < /dev/null
	cp -R template/tests/fixtures/decks/technical-ok /tmp/slidekit-try/decks/20260101-try
	cd /tmp/slidekit-try && make validate   DECK=20260101-try PY=$(abspath $(PY))
	cd /tmp/slidekit-try && make deck-build DECK=20260101-try PY=$(abspath $(PY))
	cd /tmp/slidekit-try && make deck-lint  DECK=20260101-try PY=$(abspath $(PY))
	@echo
	@echo "注入と生成が通りました: /tmp/slidekit-try"

clean: ## 生成物と一時ファイルを消す
	rm -rf /tmp/slidekit-try
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	find . -name .pytest_cache -type d -prune -exec rm -rf {} +
	find . -name .ruff_cache -type d -prune -exec rm -rf {} +
