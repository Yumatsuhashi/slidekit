# プロジェクトメモリ — スライド作成（slidekit）

このプロジェクトは **slidekit** でスライドを作るためのものです。

## 作りたいもの

自分の頭の中を口頭で渡して、続きの論理構成を一緒に練って、資料にする。

**設計の重心は `/deck-brief` と `/deck-outline` の対話にあります。**
`/deck-build` や `/deck-review` はその後始末です。「pptx を出すツール」として
扱わないこと。

## 進め方

```
/deck-new <名前>   profile と骨組み
/deck-brief        口頭で話す → 構成が起きる（★本体）
/deck-outline      続きを2案出してもらう → 合意
/deck-research     裏取り（profile が出典を要求する場合のみ）
/deck-structure    02-slides.yaml と 01-structure.md
/deck-figure       作図指示
/deck-design       見た目
/deck-build        deck.pptx
/deck-review       04-review.md
```

`/deck-all` で通しでも回せます。対話が要るところだけ止まります。

## ディレクトリ

```
decks/<YYYYMMDD>-<名前>/
├── tasklist.md      進捗
├── decisions.md     ★なぜこの構成にしたか・捨てた案
├── brief/
│   ├── 00-raw.md      話した内容を無加工で
│   ├── 01-brief.md    目的・聞き手・前提・持ち帰り
│   └── 02-outline.md  合意した構成
├── input/           素材（Excel / pptx / PDF / 設計メモ）
│   └── figures/       手描き・ホワイトボードの写真
├── research/        notes.md（調査ログ）/ evidence.yaml（出典台帳）
└── output/
    ├── 01-structure.md  構成案（生成物）
    ├── 02-slides.yaml   ★単一の正
    ├── 03-design.md     作図指示
    ├── 04-review.md     修正すべきポイント
    └── deck.pptx

references/          お手本・スライドマスター・design-tokens.yaml（プロジェクト共通）
profiles/            デッキの型
```

## 守ること

1. **`02-slides.yaml` が単一の正。**
   `01-structure.md` も `deck.pptx` も生成物。手で直さない。直すのは YAML。

2. **ルールは profile が持つ。ツールに書かない。**
   「出典必須」「示唆型タイトル必須」は consulting のルールであって slidekit の
   ルールではない。`profiles/*.yaml` を読んで判断する。
   ```bash
   python -m tools.profile show <profile名>
   ```

3. **合意する前に `output/` を書かない。**
   合意していない構成を YAML にすると、後続がそれを確定事項として扱う。

4. **スライド番号は書かない。**
   `slides[]` の並び順が番号（YAML では `no` が真偽値として解釈される）。

5. **`stage` を必ず付ける。**
   profile の `storyline` と文字列が完全一致していること。これがあるから
   「地図の再掲があるか」「結論が前方にあるか」を機械判定できる。

6. **`decisions.md` に理由を残す。**
   レビューで必ず「なんでこの順番なの？」と聞かれる。捨てた案が残っていないと
   同じ議論をやり直すことになる。

## 品質ゲート

```bash
make validate   DECK=<名前>   # profile に照らして検証
make structure  DECK=<名前>   # 01-structure.md を生成
make deck-build DECK=<名前>   # deck.pptx を生成
make deck-lint  DECK=<名前>   # 生成物の規約違反を検出
make test / make lint         # ツール自体のテスト
```

**ERROR が出た状態で「できました」と言わない。**

## 既知の制約（蒸し返さないこと）

- **図は生成されない。** pptx には枠と作図指示が入る。人が PowerPoint で差し替える。
  Mermaid もネイティブ図形も採用しない（決定済み）
- **Claude は pptx の見た目を画像で確認できない**（LibreOffice 非同梱）。
  レビューは機械チェックと YAML の論理チェックまで。最終的な見た目はユーザーが
  PowerPoint で確認する。**見ていない見た目を語らないこと**
- **メイリオ UI は Windows フォント。** pptx にフォント名を書くこと自体は正しく、
  Windows の PowerPoint では正しく出る。macOS では代替表示になる
- **`references/master.pptx` を置いてもレイアウト継承は未実装。**
  design token からゼロ生成する
- **本文が入らないときフォントを縮めない。** 本文を削るか、スライドを分ける。
  `min_pt` を下回る文字は生成時に持ち上げられる
