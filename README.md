# slidekit

**自分の頭の中を口頭で渡して、続きの論理構成を一緒に練って、技術の説明資料を作る**ための Claude Code フレームワーク。

スライド作りで一番重いのは作図ではなく「何をどの順で言うか」を決めるところです。slidekit はそこを対話で固め、固まった論理を `02-slides.yaml` という単一の正に落として、そこから構成案・pptx・レビュー指摘を機械生成します。

```
口頭のダンプ ──/deck-brief──▶ 構成       ──/deck-outline──▶ 合意した構成
                                                                  │
              02-slides.yaml ◀──/deck-structure──────────────────┘
                    │
                    ├── make validate    profile に照らして検証
                    ├── make structure   01-structure.md（人がレビューする）
                    ├── make deck-build  deck.pptx（図は枠＋作図指示）
                    └── make deck-lint   生成物の規約違反を検出
```

## 設計の中心にあるもの: profile

「出典を必ず付けろ」「タイトルは結論を言い切れ」——これらはコンサル提案資料のルールであって、技術説明資料のルールではありません。slidekit はこの手のルールをツールに一切埋め込まず、`profiles/*.yaml` に外だししています。

**同じ `02-slides.yaml` でも `deck.profile` を変えると検証結果が変わります。**

| profile | 同一 YAML に対する `make validate` の結果 |
|---|---|
| `technical` | 指摘 0 件 |
| `consulting` | ERROR 43 件（subtitle・facts・logic・source・notes が必須、結論スライド不在） |

同梱している型:

| profile | 用途 | 状態 |
|---|---|---|
| `technical` | 技術説明資料。全体像→詳細。前提環境の明示が必須 | **作り込み済み** |
| `lt` | 勉強会・LT。失敗談から入る5分の型 | 骨組みのみ・未検証 |
| `consulting` | コンサル提案。サマリー先出し＋SCQA。出典必須 | 移植のみ・未検証 |

自分の型は `profiles/_schema.yaml` を見れば追加できます。`extends` で既存の型を継承して一部だけ変えることもできます。

## いま動くもの

```bash
# 依存を入れる
python3 -m venv .venv
.venv/bin/pip install -r template/container/requirements.txt

# サンプルデッキで一通り動かす
cd template
../.venv/bin/python -m tools.validate_slides   tests/fixtures/decks/technical-ok
../.venv/bin/python -m tools.render_structure  tests/fixtures/decks/technical-ok --stdout
../.venv/bin/python -m tools.build_pptx        tests/fixtures/decks/technical-ok -o /tmp/deck.pptx
../.venv/bin/python -m tools.lint_deck         tests/fixtures/decks/technical-ok --pptx /tmp/deck.pptx
```

生成済みのサンプルは `examples/sample-technical/` にあります（`deck.pptx` も入っています）。

`template/` に移ってプロジェクトとして使う場合:

```bash
make test                              # pytest
make lint                              # ruff
make validate   DECK=<デッキ名>
make structure  DECK=<デッキ名>
make deck-build DECK=<デッキ名>
make deck-lint  DECK=<デッキ名>
```

## まだ無いもの

このリポジトリは開発中です。以下は未実装です。

- `scripts/init.sh` — 任意のプロジェクトへの注入。いまは `template/` を手でコピーする必要があります
- `container/` — Claude Code 同梱の配布イメージ（podman）
- `.claude/` の commands / skills / agents — **`/deck-brief` や `/deck-outline` はまだありません**。現時点では Python ツールだけが動きます
- `template/docs/` の仕様書
- `references/master.pptx` によるレイアウト継承。いまは design token からゼロ生成します

## リポジトリ構成

```
slidekit/
├── template/            ★init.sh が利用者のプロジェクトへコピーする中身
│   ├── profiles/          デッキの型
│   ├── tools/             Python（validate / structure / build / lint）
│   ├── tests/             pytest
│   ├── Makefile           品質ゲートの唯一の定義
│   └── decks/             デッキはここに作る
├── examples/            E2E で通したサンプル
├── scripts/             （未実装）init.sh / update.sh
├── container/           （未実装）配布イメージ
└── .claude/skills/steering/   slidekit 自体を開発するときに使う
```

`.claude/` が2箇所にあります。リポジトリ直下は「slidekit を開発するとき」用、`template/.claude/` は「注入先プロジェクトで使う」ものです。

## 決めてあること（設計判断）

- **図は生成しない。** pptx には枠と作図指示だけを置き、人が PowerPoint で差し替えます。Mermaid はレンダリングに Chromium が要りイメージが太るうえ、貼った画像は PowerPoint で編集できないため採用していません
- **LibreOffice は同梱しない。** よって Claude が生成後の見た目を画像で確認することはできません。レビューは `lint_deck.py` の機械チェック（座標の全ページ一致・フォント・文字サイズ）と YAML の論理チェックで担保します
- **メイリオ UI は Windows フォント。** pptx にフォント名を書き込むこと自体は正しく、Windows の PowerPoint では正しく表示されます。macOS では代替表示になります
- **スライド番号は持たない。** `slides[]` の並び順が番号です（YAML では `no` が真偽値として解釈されるという事情もあります）

## ライセンス

MIT。書籍『実践Claude Code入門』のサンプルリポジトリ（[GenerativeAgents/claude-code-book-chapter8](https://github.com/GenerativeAgents/claude-code-book-chapter8)）をテンプレートとして開始し、スライド作成フレームワークに作り替えたものです。
