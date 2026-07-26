---
description: deck.pptx を生成する（自動・途中で止まらない）
---

`Skill('deck-build')` を読み込んで、pptx を生成します。

対象デッキ: $ARGUMENTS

**この工程は判断が要らない機械作業です。途中でユーザーに聞かず完走してください。**

## ステップ1: 検証

```bash
make validate DECK=<デッキ名>
```

ERROR があれば直す。書式ミス・綴り違い・必須フィールドの追加は自分で直してよい。
**本文を削る／スライドを分ける判断はユーザーに聞く**（内容の判断が入るため）。

ERROR が残った状態で pptx を作らない。

## ステップ2: 構成案を更新

```bash
make structure DECK=<デッキ名>
```

## ステップ3: 生成

```bash
make deck-build DECK=<デッキ名>
```

## ステップ4: 検査

```bash
make deck-lint DECK=<デッキ名>
```

## ステップ5: 報告

```
decks/{名前}/output/deck.pptx を生成しました（{7} 枚）。

図の枠が {2} 枚（スライド {2}・{5}）残っています。PowerPoint で差し替えてください。

なお私は pptx の見た目を画像で確認できません（LibreOffice 非同梱）。
余白や文字サイズが実際に読めるかは開いて確かめてもらえると助かります。
```

`tasklist.md` の `/deck-build` を `[x]` に。

## 完了条件

- [ ] `make validate` の ERROR が 0
- [ ] `output/deck.pptx` がある
- [ ] `make deck-lint` の ERROR が 0
- [ ] 未差し替えの図の枚数を伝えた
- [ ] 見た目の目視確認を依頼した
