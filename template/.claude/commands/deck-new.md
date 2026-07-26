---
description: 新しいデッキを作る。profile と聞き手を対話で決めて骨組みを用意する
---

新しいデッキの置き場所を作ります。デッキ名: $ARGUMENTS

## ステップ1: profile を決める

使える型を一覧する。

```bash
python -m tools.profile list
```

`AskUserQuestion` で聞く。各選択肢には profile の `description` を添えること。
名前だけ並べても選べない。

| 型 | どんなときに選ぶか |
|---|---|
| `technical` | 自分が作ったもの・扱っているシステムを他のエンジニアに説明する |
| `lt` | 5分程度の登壇。持ち帰りを1つに絞る |
| `consulting` | 意思決定者への提案。出典必須、結論先出し |

**迷っている様子なら「何を誰に話すんですか」を先に聞く。** 型は用途から決まる。

`lt` と `consulting` は骨組みのみで E2E 検証していないことを伝えること。

## ステップ2: ディレクトリを作る

日付は `date +%Y%m%d` で取る。デッキ名が引数で渡っていなければ聞く。

```bash
DECK="$(date +%Y%m%d)-<デッキ名>"
mkdir -p "decks/$DECK"/{brief,input/figures,research,output}
```

## ステップ3: 骨組みのファイルを置く

`decks/$DECK/tasklist.md`:

```markdown
# タスク: {デッキ名}

- profile: `{profile名}`
- 開始: {日付}

## 進捗

- [ ] /deck-brief   口頭で話して構成を起こす
- [ ] /deck-outline 構成の続きを詰める
- [ ] /deck-research 裏取り（profile が出典を要求する場合のみ）
- [ ] /deck-structure 02-slides.yaml に落とす
- [ ] /deck-figure  作図指示を書く
- [ ] /deck-design  見た目を整える
- [ ] /deck-build   deck.pptx を生成
- [ ] /deck-review  レビュー
- [ ] 図の枠を PowerPoint で差し替える（人の手作業）

## 品質ゲート

- [ ] `make validate DECK={デッキ名}` が通る
- [ ] `make deck-lint DECK={デッキ名}` の ERROR が 0
```

`decks/$DECK/decisions.md`:

```markdown
# 決定の記録

なぜこの構成にしたか、どの案を捨てたか。レビューで「なんでこの順番なの？」と
聞かれたときに、同じ議論を最初からやり直さないためのもの。

---
```

`02-slides.yaml` はまだ作らない。構成に合意する前に作ると、後続がそれを確定事項
として扱ってしまう。

## ステップ4: 案内する

```
decks/{デッキ名}/ を作りました。profile は {technical} です。

素材があれば置いてください（無くても始められます）:
  input/          Excel・既存 pptx・PDF・設計メモ
  input/figures/  手描きラフやホワイトボードの写真

準備ができたら /deck-brief で始めます。
まず好きなだけ話してもらうところからです。順番も構造も気にしなくて大丈夫です。
```

## 完了条件

- [ ] profile が決まり、ユーザーが理由を理解している
- [ ] `decks/<日付>-<名前>/` に4つのサブディレクトリがある
- [ ] `tasklist.md` と `decisions.md` がある
- [ ] `output/02-slides.yaml` は**まだ無い**
