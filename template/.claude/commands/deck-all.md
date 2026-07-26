---
description: 壁打ちから pptx まで通す。対話が要るところだけ止まる
---

デッキを最初から最後まで作ります。対象: $ARGUMENTS

## 止まるところと止まらないところ

**止まる（ユーザーの判断が要る）:**

| 工程 | 何を決めてもらうか |
|---|---|
| `/deck-new` | profile |
| `/deck-brief` | 4フェーズすべて |
| `/deck-outline` | 続きの案の選択・合意 |
| `/deck-research` | RQ の取捨選択、深掘りするか次へ行くか |
| `/deck-structure` | 構成案を見ての違和感 |
| `/deck-figure` | 図の型の合意 |

**止まらない（機械作業）:**

| 工程 |
|---|
| `/deck-design`（お手本が無ければ既定値のまま進む） |
| `/deck-build` |
| `/deck-review` |

## 進め方

上から順に実行する。各コマンドの中身はそれぞれの定義に従う。
対話が要る工程では**必ず止まってユーザーの返事を待つ**。

```
1. /deck-new       profile と骨組み
2. /deck-brief     口頭 → 構成（★本体）
3. /deck-outline   続きを2案 → 合意
4. /deck-research  profile が出典を要求する場合のみ
5. /deck-structure 02-slides.yaml
6. /deck-figure    作図指示
7. /deck-design    見た目
8. /deck-build     deck.pptx
9. /deck-review    04-review.md
```

## 飛ばしてよい工程

- **4（research）** — profile の `evidence.required` が false で、外部仕様を
  引く必要も無いとき。飛ばすときは理由を言う
- **6（figure）** — どのスライドにも図が要らないと合意したとき
- **7（design）** — `references/` が空で、既定値のまま進めるとき

飛ばしたら `tasklist.md` に理由を書いて `[x] ~~工程名~~（理由）` の形にする。
黙って飛ばさない。

## 各工程の後にやること

`tasklist.md` の該当行を `[x]` にする。まとめて更新しない。

## 完了条件

- [ ] `tasklist.md` に未完了（`[ ]`）が残っていない（飛ばしたものは理由付きで `[x]`）
- [ ] `make validate DECK=<名前>` の ERROR が 0
- [ ] `make deck-lint DECK=<名前>` の ERROR が 0
- [ ] `output/` に 01〜04 と `deck.pptx` が揃っている
- [ ] `decisions.md` に構成を決めた理由が残っている
- [ ] 残った手作業（図の枠の差し替え）を伝えた
