---
name: deck-review
description: 完成間際のデッキを機械チェックとサブエージェントでまとめてレビューするスキル。/deck-review の実行時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob, Task
---

# deck-review スキル

完成間際に一度まとめて見る。ふだんは `/deck-check`（論理）と
`/deck-write`（文言）と `/deck-build`（最終チェック）で足りる。

## レビューの観点はどこから取るか

**`instructions/` から取る。ハードコードしない。**

| ファイル | 何が書かれているか |
|---|---|
| `instructions/04-design-notes.md` | デザイン・構成の注意点 |
| `instructions/05-final-check.md` | 出力前に確認してほしいこと |
| `instructions/02-format.md` | 書式の指示 |
| `decks/<名前>/instructions.md` | このデッキだけの指示。あれば優先 |

指示書に書かれていない観点で指摘するときは「指示書には書かれていませんが」と
前置きする。

## 手順

1. `make validate` と `make deck-lint`
2. `logic-reviewer` と `design-reviewer` を**並列で**起動
3. 統合して `output/04-review.md` に書く

## 出力の形

1. **良い点** — 最低3つ。ここを省かない
2. **[必須]** — 直さないと成立しない
3. **[推奨]** — 直したほうが明らかに良い
4. **[提案]** — 好みの範囲

各指摘に **箇所・理由・具体的な直し方**。「分かりにくい」は指摘ではない。

## 私が見られないもの

**LibreOffice を同梱していないので、pptx の見た目は画像で確認できない。**

| 見られる | 見られない |
|---|---|
| YAML の論理構造 | 実際の余白の見え方 |
| 座標が全ページ一致しているか | 文字がはみ出していないか |
| フォント名と pt 値 | 折り返し位置 |
| bullet 数・文字数 | 画像の見え方 |
| 画像が埋め込まれているか | 画像の中身が適切か |

`04-review.md` の末尾に「目視で確認してほしいこと」を必ず書く。

## 詳細ガイド

統合の仕方と雛形は `./template.md` にある。
