---
description: 参考資料のお手本に色・フォント・座標を寄せ、design-tokens.yaml を書く
---

`Skill('deck-design')` を読み込んで、見た目を整えます。

対象デッキ: $ARGUMENTS

## ステップ1: お手本を見る

- `references/exemplar/` の PNG を **Read で見る**
- `references/master.pptx` があれば `python-pptx` で座標を読む（読み方は
  `Skill('deck-design')` の guide.md 参照）

お手本が置かれていなければ、そう言って既定値のまま進む。
**無いものをあるかのように扱わない。**

## ステップ2: design-tokens.yaml を書く

`references/design-tokens.yaml` にフォント・色・座標を書く。

優先順位は `DEFAULT_TOKENS` < profile の `tokens` < このファイル。
ここに書けば必ず勝つ。

**座標はスライドごとに変えられない。** 全ページで同じ位置に同じ部品があることが
資料が整って見える理由なので、そういう設計にしてある。

## ステップ3: 03-design.md を書く

`output/03-design.md` に共通ルールとスライドごとの作図指示をまとめる。
雛形は `Skill('deck-design')` の guide.md 末尾。

## ステップ4: 生成して検査する

```bash
make deck-build DECK=<デッキ名>
make deck-lint  DECK=<デッキ名>
```

token を変えたら期待値も変わるので、**両方走らせる。** 片方だけでは検証にならない。

## ステップ5: 目視を依頼する

```
references/design-tokens.yaml を更新して再生成しました。

私は pptx の見た目を画像で確認できないので、開いて確かめてください:
- 余白が詰まりすぎていないか
- 本文がはみ出していないか
- 図の枠の大きさが足りているか

ずれていたら design-tokens.yaml の layout を調整します。
```

`tasklist.md` の `/deck-design` を `[x]` に。

## 完了条件

- [ ] お手本を見た（無ければ無いと言った）
- [ ] `references/design-tokens.yaml` がある
- [ ] `output/03-design.md` がある
- [ ] `make deck-build` と `make deck-lint` を両方走らせた
- [ ] `deck-lint` の ERROR が 0
- [ ] 目視確認を依頼した
