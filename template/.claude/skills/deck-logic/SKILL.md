---
name: deck-logic
description: 途中まで組んだ構成の続きを提案し、論理の穴を指摘して詰めるスキル。さらに合意した構成を 02-slides.yaml に落とす。/deck-outline と /deck-structure の実行時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, AskUserQuestion
---

# deck-logic スキル

2つの役割を持つ。

| 使われ方 | やること | 出力 |
|---|---|---|
| `/deck-outline` | **続きを提案する**・論理の穴を指摘する | 合意した構成（`brief/02-outline.md` を更新） |
| `/deck-structure` | 合意した構成を機械可読にする | `output/02-slides.yaml` と `01-structure.md` |

## 一番大事な原則

**`/deck-outline` は批評だけで終わらせない。必ず続きを提案する。**

ユーザーは「途中まで考えたものの続きを一緒に練りたい」からこれを呼んでいる。
穴を指摘されるだけでは前に進まない。**穴の指摘は副産物で、主たる仕事は
「その先どう並べるか」を2案出すこと。**

## 前提条件

- `brief/01-brief.md` と `brief/02-outline.md` があること（無ければ `/deck-brief` へ）
- `deck.profile` が決まっていること

## profile の読み方

storyline も本文量の上限も profile から取る。決め打ちしない。

```bash
python -m tools.profile show <profile名>
```

## 合意前に output/ を書かない

`/deck-outline` は `brief/02-outline.md` までしか触らない。
`output/02-slides.yaml` を作るのは `/deck-structure`、つまり構成に合意した後。

合意していない構成を YAML にすると、後続の工程がそれを確定事項として扱う。

## 検証は必ず走らせる

`/deck-structure` で YAML を書いたら、報告する前に必ず:

```bash
make validate DECK=<デッキ名>
make structure DECK=<デッキ名>
```

ERROR が出た状態で「できました」と言わない。

## 詳細ガイド

続きの出し方、穴の検出観点、YAML への落とし方は `./guide.md` を読むこと。
`02-slides.yaml` の書き方は `./template.md` にある。
