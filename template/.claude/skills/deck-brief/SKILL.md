---
name: deck-brief
description: 口頭で話された断片を聞き取り、デッキの目的・聞き手・構成の骨組みに落とすスキル。/deck-brief の実行時、および「スライドを作りたい」と相談された時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob, AskUserQuestion
---

# deck-brief スキル

ユーザーが**口頭でだらだら話した内容**から、デッキの構成を起こす。slidekit の
本体はここにある。pptx を出す工程はこの後始末に過ぎない。

## 前提条件

- `decks/<デッキ名>/` が存在すること（無ければ `/deck-new` を先に実行）
- `deck.profile` が決まっていること

## 出力先

| ファイル | 中身 | いつ書くか |
|---|---|---|
| `decks/<名前>/brief/00-raw.md` | 話された内容を**無加工**で | フェーズA の直後 |
| `decks/<名前>/brief/01-brief.md` | 目的・聞き手・前提・持ち帰り | フェーズD（合意後） |
| `decks/<名前>/brief/02-outline.md` | 構成 | フェーズD（合意後） |
| `decks/<名前>/decisions.md` | なぜこの構成にしたか・捨てた案 | フェーズD（合意後・追記） |

**フェーズD の前に `01-brief.md` や `02-outline.md` を書かないこと。**
合意していない構成をファイルにすると、次の工程がそれを既定として扱ってしまう。

## 4つのフェーズ

各フェーズの終わりで必ずユーザーに返す。まとめて進めない。

1. **発散** — 遮らずに全部話してもらう。要約も質問もしない
2. **構造化して返す** — profile の storyline に当てはめ、埋まった段と空いた段を見せる
3. **穴を埋める** — 空いた段を質問で埋める。**1回に3問まで**
4. **合意して書く** — ここで初めてファイルを作る

## profile の読み方

storyline と interview_focus は profile から取る。決め打ちしない。

```bash
python -m tools.profile show <profile名>
```

- `storyline` … フェーズB で当てはめる段
- `interview_focus` … フェーズC で優先して聞く項目

## 詳細ガイド

各フェーズの具体的な進め方、聞き方の例、打ち切り条件は `./guide.md` を読むこと。
出力ファイルの雛形は `./template.md` にある。
