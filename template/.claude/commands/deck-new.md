---
description: 新しいデッキの置き場所を作る
---

新しいデッキを作ります。デッキ名: $ARGUMENTS

## ステップ1: 名前を決める

引数が無ければ聞く。日付は `date +%Y%m%d` で取る。

```bash
DECK="$(date +%Y%m%d)-<デッキ名>"
mkdir -p "decks/$DECK"/{brief,input/figures,output}
```

## ステップ2: 骨組みのファイルを置く

`decks/$DECK/tasklist.md`:

```markdown
# タスク: {デッキ名}

開始: {日付}

## 進捗

- [ ] input/ に資料と画像を置く（人がやる）
- [ ] /deck-brief   資料を読んで聴衆のレベルを決める
- [ ] /deck-check   論理のつながりと抜け漏れを見る（提案）
- [ ] /deck-split   スライド1枚ずつに割る
- [ ] /deck-write   文言を詰める
- [ ] /deck-build   deck.pptx を生成（最終チェック込み）
- [ ] PowerPoint で確認する（人がやる）

## 品質ゲート

- [ ] `make validate DECK={デッキ名}` が通る
- [ ] `make deck-lint DECK={デッキ名}` の ERROR が 0
```

`decks/$DECK/decisions.md`:

```markdown
# 決定の記録

なぜこの構成にしたか、どの案を捨てたか。
レビューで「なんでこの順番なの？」と聞かれたときに、同じ議論を
最初からやり直さないためのもの。

---
```

**`output/02-slides.yaml` はまだ作らない。** 資料を読む前に作ると、
中身が推測になる。

## ステップ3: 案内する

```
decks/{デッキ名}/ を作りました。

まず資料を置いてください:

  decks/{デッキ名}/input/notes.md       スライドに載せたい内容
  decks/{デッキ名}/input/figures/       載せたい画像

資料の中に ![](figures/x.png) と書いておくと、
その位置のスライドに画像が入ります。

置いたら /deck-brief で始めます。資料を読んで、聴衆のレベルを聞きます。
```

`instructions/` がまだ空（雛形のまま）なら、そのことも伝える。

```
なお instructions/ が雛形のままです。
フォント・出力形式・注意点・最終チェックの指示はそこに書いてください。
空でも動きますが、書いておくと毎回それに従います。
```

## 完了条件

- [ ] `decks/<日付>-<名前>/` に `brief/` `input/figures/` `output/` がある
- [ ] `tasklist.md` と `decisions.md` がある
- [ ] `output/02-slides.yaml` は**まだ無い**
- [ ] 資料の置き方（`![](figures/x.png)` を含む）を伝えた
