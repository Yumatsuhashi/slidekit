# references/

**見せ方**のお手本を置く場所。プロジェクト共通（デッキごとではない）。

```
references/
├── master.pptx          スライドマスター
├── exemplar/            お手本デッキ
│   ├── deck.pptx
│   └── p12.png          ★PNG 書き出しも一緒に置く
└── design-tokens.yaml   色・フォント・座標
```

## PNG も置いてください

Claude は **pptx の見た目を見られません**（座標や文字は読めますが、どう見えるかは
分かりません）。PNG なら直接見られます。

全ページでなくて構いません。参考にしたいページだけ、PowerPoint の
「ファイル > エクスポート > 画像」で書き出して置いてください。

## 中身の材料はここではありません

| どこ | 何を置くか |
|---|---|
| `references/` | 見せ方のお手本。マスター、デザインの基準 |
| `decks/<名前>/input/` | 中身の材料。Excel、PDF、既存 pptx、設計メモ |
| `decks/<名前>/input/figures/` | 手描きラフ、ホワイトボードの写真 |

## 空でも動きます

何も置かなくても `make deck-build` は通ります。profile の既定値で生成されます。

詳しくは `docs/reference-assets.md`。
