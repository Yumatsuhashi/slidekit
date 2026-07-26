# 2. フォーマット指定

<!--
自然文で書いてください。Claude が読みます。
下の yaml ブロックは機械が読みます。数値を変えると生成と検証に反映されます。
-->

## フォント

すべてのテキストは メイリオ UI を使用してください。
本文・注記・図表内テキストを含め、原則として 18pt 以上にしてください。
タイトルは 30pt 以上を目安にしてください。
スライドタイトル、セクション見出し、図表見出しのフォントサイズは全ページで統一してください。

## タイトル

各スライドのタイトルは、そのスライドで言いたいことが伝わる一文にしてください。
タイトルの下に1行で補足を入れてください。

## 出典・注記

外部の資料から引いた数値や図には、出典を入れてください。
自分で試した結果はその旨が分かるように書いてください。

## 位置

セクション見出し、タイトル、サブタイトル、出典・注記、ページ番号の位置は
全ページで統一してください。

---

<!-- ↓ ここから下は機械が読みます。消すと既定値で動きます -->

```yaml
font:
  family: メイリオ UI
  title_pt: 30
  body_pt: 20
  note_pt: 12
  min_pt: 18                       # これを下回る文字は生成されない

rules:                             # 超えたら make validate が ERROR で弾く
  required_fields: [title, key_message]
  max_bullets: 4
  max_chars_per_bullet: 50
  title_max_chars: 40

colors:                            # # は付けない。6桁の16進
  text: "222222"
  muted: "666666"
  accent: "C00000"                 # 主役に当てる色
  secondary: "1F3864"              # 比較対象。濃紺
  neutral: "7F7F7F"
  table_highlight: "DEEBF7"        # 薄い青
  figure_frame: "9DC3E6"           # 画像が未配置のときの枠線
  figure_fill: "F2F7FC"
  figure_text: "44546A"

layout:                            # 単位は cm。高さは 16:9 も 4:3 も 19.05cm
  margin_left: 2.0
  margin_right: 2.0
  section_label: { y: 0.8, h: 0.7 }
  title:         { y: 1.6, h: 1.9 }
  subhead:       { y: 3.5, h: 0.9 }
  content:       { y: 4.7, h: 11.9 }
  footer:        { y: 16.9, h: 1.3 }
  page_number:   { y: 17.9, w: 2.0, h: 0.7 }
  body_ratio: 0.45                 # 本文と画像を並べるときの本文の幅の割合
  gap: 0.6
```
