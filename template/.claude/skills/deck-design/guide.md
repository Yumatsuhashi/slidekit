# deck-design 詳細ガイド

## お手本から読み取る

`references/exemplar/` に PNG があれば Read で見る。見るのは以下。

| 見るもの | token のどこに落とすか |
|---|---|
| タイトルの位置と大きさ | `layout.title` / `font.title_pt` |
| セクション見出しの有無と位置 | `layout.section_label` |
| 出典・注記の位置 | `layout.footer` |
| ページ番号の位置 | `layout.page_number` |
| 余白の広さ | `layout.margin_left` / `margin_right` |
| 強調色 | `colors.accent` |
| 比較対象の色 | `colors.secondary` |
| 表のハイライト色 | `colors.table_highlight` |

`references/master.pptx` があれば、レイアウト名とプレースホルダの座標を
`python-pptx` で読み取れる。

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

読み取った座標を `design-tokens.yaml` に書き写す。**継承ではなく書き写し**である
ことに注意（master 継承は未実装）。

---

## `references/design-tokens.yaml`

```yaml
font:
  family: "メイリオ UI"      # Windows のフォント。macOS では代替表示になる
  title_pt: 28
  subtitle_pt: 16
  body_pt: 18
  note_pt: 11
  min_pt: 16                # ★これを下回る文字は生成されない

colors:                     # # は付けない。6桁の16進
  text: "222222"
  muted: "666666"
  accent: "C00000"          # 主役に当てる色
  secondary: "1F3864"       # 比較対象。濃紺
  neutral: "7F7F7F"
  table_highlight: "DEEBF7" # 薄い青
  figure_frame: "9DC3E6"    # 作図枠の線
  figure_fill: "F2F7FC"     # 作図枠の中
  figure_text: "44546A"

layout:                     # 単位は cm。高さは 16:9 も 4:3 も 19.05cm
  margin_left: 2.0
  margin_right: 2.0
  section_label: { y: 0.8, h: 0.7 }
  title:         { y: 1.6, h: 1.9 }
  map_recall:    { y: 3.5, h: 0.9 }
  content:       { y: 4.7, h: 11.9 }
  footer:        { y: 16.9, h: 1.3 }
  page_number:   { y: 17.9, w: 2.0, h: 0.7 }
  body_ratio: 0.45          # 本文と図を並べるときの本文の幅の割合
  gap: 0.6
```

### `min_pt` の意味

これを下回るフォントサイズは `build_pptx.py` が持ち上げる。「14pt 以上で読める
分量に」という規約を、生成の時点で破れなくするための仕掛け。

小さくしないと入らない、という状況になったら、フォントを縮めるのではなく
**本文を削るか、スライドを分ける。**

### 座標を変えたときにやること

```bash
make deck-build DECK=<デッキ名>
make deck-lint  DECK=<デッキ名>
```

`deck-lint` は全ページの部品が同じ座標にあるかを見る。token を変えれば期待値も
変わるので、両方走らせないと検証にならない。

そのうえで**ユーザーに pptx を開いてもらう。** 私は見た目を確認できない。

---

## `output/03-design.md`

作図指示のまとめ。`make structure` が生成する `01-structure.md` の「5. 作図指示」と
内容は重なるが、こちらは人が手で足した注意書きを載せる場所。

```markdown
# デザイン指示: {デッキ名}

## 共通ルール

- フォント: メイリオ UI。本文 {18}pt 以上
- 強調色: {#C00000}。主役以外は濃紺かグレー
- 太字は結論・数値・アップサイドに限る。乱用しない
- タイトル・出典・ページ番号の位置は全ページ共通（design-tokens.yaml で固定）

## スライドごとの作図指示

### スライド {2}: {構成図}

- **狙い**: {YAML から pptx への一方向の流れを見せる}
- **要素**: {02-slides.yaml / build_pptx.py / deck.pptx}
- **強調**: {02-slides.yaml}
- **やってはいけないこと**: {逆流の点線を描かない}
- **参考**: {references/exemplar/p12.png に近い見せ方}

## 差し替え待ちの枠

`make deck-lint` の出力を貼る。ここが空になったら完成。
```
