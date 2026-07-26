# 書式の規約

**書式を決めるのはあなたです。** ここはその仕組みの説明で、規約そのものは
`instructions/02-format.md` にあります。

## 設定は1箇所だけ

`instructions/02-format.md` の yaml ブロック。**別の設定ファイルはありません。**

```yaml
font:
  family: メイリオ UI
  title_pt: 30
  body_pt: 20
  note_pt: 12
  min_pt: 18              # これを下回る文字は生成されない
rules:                    # 超えたら make validate が ERROR で弾く
  required_fields: [title, key_message]
  max_bullets: 4
  max_chars_per_bullet: 50
  title_max_chars: 40
colors:
  accent: "C00000"        # # は付けない
layout:                   # 単位は cm
  margin_left: 2.0
  title: { y: 1.6, h: 1.9 }
```

同じファイルの自然文の部分は Claude が読みます。yaml と自然文に同じことを
書いても構いません（食い違ったら Claude が指摘します）。

## 優先順位

```
tools/tokens.py の DEFAULT_SETTINGS
  ↓ 上書き
instructions/02-format.md の yaml ブロック
  ↓ 上書き
decks/<名前>/instructions.md の yaml ブロック    ← このデッキだけ
```

yaml ブロックが無い・壊れている場合は既定値で動きます。**落ちません。**
ただしその旨が必ず報告されます（黙って既定値を使いません）。

実際に効いている値の確認:

```bash
python -c "
from pathlib import Path
from tools.tokens import load_settings, find_project_root
s = load_settings(find_project_root(Path('.')))
print(s.font); print(s.rules)
for n in s.notes: print('!', n)
"
```

## `min_pt` は破れない

`build_pptx.py` は `min_pt` を下回るサイズを持ち上げます。
「入らないから小さくする」ができないようにしてあります。

**入らないときはフォントではなく本文を削る。** それでも入らないなら
スライドを分ける。`/deck-write` と `/deck-split` の出番です。

## メイリオ UI についての注意

メイリオ UI は Windows のフォントです。pptx にフォント名を書き込むこと自体は
正しく、**Windows の PowerPoint では正しく表示されます。** macOS で開くと
代替フォントになり、字幅が違うので折り返し位置がずれます。

配布先が macOS 中心なら `font.family` を変えてください。

なお python-pptx は欧文用の `a:latin` しか設定しないため、`build_pptx.py` は
日本語用の `a:ea` も明示しています。これが無いと PowerPoint が日本語部分に
別のフォントを当ててしまいます。

## 位置は全ページ共通

セクション見出し・タイトル・サブ見出し・出典注記・ページ番号は、
全ページで同じ座標に置かれます。**スライドごとに変える仕組みはありません。**

これが資料が整って見える理由のほとんどなので、意図的にそうしてあります。

本文・画像・作図枠は内容領域の中で位置が変わります（画像は中央寄せ）。

`make deck-lint` はページ部品を座標で見て、内容領域のものは
「領域からはみ出していないか」だけを見ます。**PowerPoint で手直しして
ずらした場合も検出されます。**

## 「上限ぎりぎり」は機械が拾えない

`make validate` は上限を**超えたとき**だけ落ちます。ぎりぎりは通ります。
しかし上限ぎりぎりが3枚続いたら、通っていても実際には読めません。

そこは `/deck-check` や `/deck-review` が人の目で見ます。
`instructions/05-final-check.md` に「情報量が多すぎないか」と書いておくと、
`/deck-build` の最終チェックで毎回見ます。
