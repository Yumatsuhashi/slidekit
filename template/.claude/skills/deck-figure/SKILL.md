---
name: deck-figure
description: 主張に合う図の型を提案し、手描きラフを見て指摘し、作図指示に落とすスキル。/deck-figure の実行時、および「この図でいいか」と相談された時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob, AskUserQuestion
---

# deck-figure スキル

**図そのものは作らない。** pptx には枠と作図指示だけが入り、人が PowerPoint で
差し替える。このスキルの仕事は「何の図を、どう描くべきか」を決めることであって、
描くことではない。

## 前提条件

- `output/02-slides.yaml` があること（無ければ `/deck-structure` へ）

## 入力になるもの

| どこ | 何 |
|---|---|
| `input/figures/` | 手描きラフ・ホワイトボードの写真。**Read で直接見られる** |
| `brief/02-outline.md` | 「図が要りそうなところ」の記述 |
| `references/exemplar/` | お手本デッキの PNG。見せ方の基準 |
| profile の `figure_map` | 主張の型 → 図の型の対応 |

`input/figures/` に画像があれば必ず見ること。手描きのほうが本人の意図が濃く出ている。

## 主張の型から図の型を決める

```bash
python -m tools.profile show <profile名> | grep -A8 '^figure_map:'
```

profile によって候補が違う。technical なら構成図・シーケンス図・フロー図・
状態遷移図。consulting なら横棒・折れ線・ウォーターフォール・散布図。

## 出力先

- `output/02-slides.yaml` の各スライドの `figure` ブロック
- `output/03-design.md`（`/deck-design` と共同で書く）

## 書いたら必ず

```bash
make validate DECK=<デッキ名>
make deck-build DECK=<デッキ名>
```

## 詳細ガイド

図の型の選び方、ラフへの指摘の仕方、`figure` の埋め方は `./guide.md` を読むこと。
