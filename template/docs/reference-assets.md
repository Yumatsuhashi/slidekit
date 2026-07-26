# 参考資料の置き方

（出典: `slide_prompt/1_reference.md`。「参考資料」と「スライドマスター.pptx」を
必ず参照せよ、という指示を、置き場所のルールとして具体化したもの）

## 置き場所

```
references/
├── master.pptx            スライドマスター
└── exemplar/              お手本デッキ
    ├── deck.pptx
    ├── p01.png            ★PNG 書き出しも一緒に置く
    └── p12.png
```

**設定はここには置きません。** 色・フォント・座標は
`instructions/02-format.md` の yaml ブロックにあります。

`references/` はプロジェクト共通。デッキごとではない。
複数のデッキで同じお手本を使うため。

## PNG を一緒に置いてほしい理由

**Claude は pptx の見た目を見られない。** python-pptx で座標や文字は読めるが、
「どう見えるか」は分からない。

PNG なら Read で直接見られる。だから、

- お手本デッキ → **PNG に書き出して置く**（PowerPoint の「図として保存」または
  「ファイル > エクスポート > 画像」）
- 全ページでなくてよい。**参考にしたいページだけ**で十分

ファイル名にページ番号を入れておくと、`figure.ref_page` から引きやすい。

```yaml
figure:
  ref_page: "references/exemplar/p12.png に近い見せ方"
```

## `master.pptx` の扱い（いまの制約）

**レイアウト継承は未実装。** `references/master.pptx` を置いても、
`build_pptx.py` は design token からゼロ生成する。置いてあると注意メッセージを
出すが、動作はする。

いまできるのは、master から座標を**読み取って `instructions/02-format.md` の
`layout` に書き写す**こと。書き写すのは人（Claude は指示書を書き換えない）。

```bash
python - <<'PY'
from pptx import Presentation
p = Presentation("references/master.pptx")
print(f"{p.slide_width.cm:.2f} x {p.slide_height.cm:.2f} cm")
for layout in p.slide_masters[0].slide_layouts:
    print(f"\n[{layout.name}]")
    for ph in layout.placeholders:
        print(f"  {ph.placeholder_format.type} "
              f"({ph.left.cm:.2f}, {ph.top.cm:.2f}) "
              f"{ph.width.cm:.2f}x{ph.height.cm:.2f}")
PY
```

`/deck-design` がこれをやる。

## お手本から読み取るもの

| 見るもの | `instructions/02-format.md` のどのキーに落とすか |
|---|---|
| タイトルの位置と大きさ | `layout.title` / `font.title_pt` |
| セクション見出しの有無と位置 | `layout.section_label` |
| 出典・注記の位置 | `layout.footer` |
| ページ番号の位置 | `layout.page_number` |
| 余白の広さ | `layout.margin_left` / `margin_right` |
| 強調色 | `colors.accent` |
| 比較対象の色 | `colors.secondary` |
| 表のハイライト色 | `colors.table_highlight` |

## 何も置かなくても動く

`references/` が空でも `make deck-build` は通る。`instructions/02-format.md` の
設定（無ければ既定値）で生成される。

お手本が無いなら `/deck-design` はそう言って既定値のまま進む。
**無いものをあるかのように扱わないこと。**

## 一次資料は `references/` ではなく `input/` へ

紛らわしいので区別しておく。

| ディレクトリ | 何を置くか | 範囲 |
|---|---|---|
| `references/` | **見せ方**のお手本。マスター、デザインの基準 | プロジェクト共通 |
| `decks/<名前>/input/` | **中身**の材料。Excel、PDF、既存 pptx、設計メモ | そのデッキだけ |
| `decks/<名前>/input/figures/` | **スライドに載せる画像**。手描きラフも可 | そのデッキだけ |

`input/figures/` に置いた画像は、資料の中に `![](figures/x.png)` と書くと
そのスライドに**実際に埋め込まれる**。Claude が中身を見て指摘することもできる。
