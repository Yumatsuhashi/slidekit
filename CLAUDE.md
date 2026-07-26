# プロジェクトメモリ — slidekit（開発側）

このリポジトリは **slidekit というスライド作成フレームワークそのものを開発する**ためのものです。
スライドを作るためのものではありません。スライドを作るときは `template/` を別プロジェクトに注入して使います。

## slidekit とは

「**自分の頭の中を口頭で渡して、続きの論理構成を一緒に練って、技術の説明資料を作る**」道具。

パイプライン: 壁打ち → 調査 → 論理構成 → 作図指示 → pptx → レビュー

設計の重心は `/deck-brief` と `/deck-outline` の対話ループにあります。`/deck-build` や `/deck-review` はその後始末です。ここを取り違えて「pptx を出すツール」として作らないこと。

## 最重要: `.claude/` が2箇所ある

| パス | 用途 | 触るとき |
|---|---|---|
| `/.claude/` | **slidekit を開発するとき**に使う。steering スキルのみ | FW開発の作業記録を取るとき |
| `/template/.claude/` | **注入先プロジェクトで使う**。commands/skills/agents の実体 | 機能を作るとき（ほぼ常にこっち） |

`template/` 配下は「init.sh が利用者のプロジェクトにコピーする payload」です。ここに置いたものが配布物になります。

## ディレクトリ構成

パス: `/Users/yumatsuh/Desktop/slides/slidekit`
リモート: `https://github.com/Yumatsuhashi/slidekit.git`
作業ブランチは `develop`。**`main` に直接 push しない。**

```
slidekit/
├── scripts/{init.sh,update.sh}   # プロジェクトへの注入・更新
├── template/                     # ★配布される payload
│   ├── .claude/{commands,skills,agents,settings.json}
│   ├── profiles/                 # デッキの型（technical / lt / consulting）
│   ├── docs/                     # スライド仕様書
│   ├── tools/                    # Python
│   ├── tests/
│   ├── container/
│   ├── references/               # お手本・スライドマスター置き場
│   └── decks/
├── container/                    # 配布イメージ（Claude Code 同梱）
├── examples/                     # E2E検証済みサンプル
├── docs/                         # slidekit 自体の開発ドキュメント
└── .steering/                    # FW開発の作業記録（gitignore）
```

## 技術スタック

- Python 3.12（`python-pptx` / `pyyaml` / `jsonschema` / `openpyxl` / `pypdf`）
- lint: `ruff` / test: `pytest`
- コンテナ: **podman**（Docker ではない）
- Node は配布イメージに Claude Code を入れるためだけに使う

## 設計上の原則

1. **profile がルールを持つ。芯にルールを埋めない**
   「出典必須」「示唆型タイトル必須」は consulting のルールであって slidekit のルールではない。
   検証内容は `profiles/*.yaml` を読んで切り替える。
   *同じ YAML で `deck.profile` を変えると検証結果が変わる* ——これが機構が効いている証明。

2. **`02-slides.yaml` が単一の正**
   `01-structure.md` も `deck.pptx` も生成物。手で直さない。

3. **図は生成しない**
   pptx には枠と作図指示を置き、人が PowerPoint で差し替える。
   ネイティブ図形生成も Mermaid も入れない（決定済み・蒸し返さないこと）。

4. **合意前に `output/` を書かない**
   対話コマンドは合意してから初めてファイルを作る。

5. **品質ゲートのコマンド名は Makefile に集約する**
   `tasklist.md` テンプレート・`/deck-all`・レビューエージェントの3箇所が同じ名前を使う。
   （元リポジトリはここが3箇所バラバラで壊れていた。同じ轍を踏まない）

## 品質ゲート

```bash
make test                     # pytest
make lint                     # ruff check tools tests
make validate DECK=<name>     # slides.yaml の検証
make deck-build DECK=<name>
make deck-lint DECK=<name>
make image                    # podman build
```

## 作業の進め方

FW開発の作業計画・進捗記録には `Skill('steering')` を使い、`.steering/[YYYYMMDD]-[タスク名]/` に記録します。
`tasklist.md` が正式な進捗記録で、TodoWrite は補助です。

実装前に必ず確認すること:
1. この CLAUDE.md
2. `/Users/yumatsuh/.claude/plans/structured-chasing-snowflake.md`（承認済みの設計計画）
3. Grep で既存の類似実装を検索し、パターンを踏襲する

## 既知の制約（蒸し返さないこと）

- **メイリオ UI は Windows フォント**。pptx にフォント名を書くこと自体は正しく、Windows の PowerPoint では正しく表示される。macOS では代替表示になるがそれで良い
- **LibreOffice は同梱しない**。よって Claude が生成後の見た目を画像で確認することはできない。レビューは `lint_deck.py` の機械チェックと YAML の論理チェックで担保する
- **`references/master.pptx` と参考資料は未取得**。`build_pptx.py` は「master なし（tokens からゼロ生成）」経路を先に完成させる
- `lt` と `consulting` profile は同梱するが E2E 検証はしない
