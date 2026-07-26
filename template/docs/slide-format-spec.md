# 書式の規約

（出典: `slide_prompt/2_format.md`。profile 固有のルールは `profiles/*.yaml` に
移してあるので、ここには全 profile に共通する話だけを書く）

## フォント

| | |
|---|---|
| 書体 | メイリオ UI（`design-tokens.yaml` の `font.family`） |
| 下限 | `font.min_pt`。本文・注記・図表内テキストを含めてこれを下回らない |
| タイトル | `font.title_pt` |
| 統一 | タイトル・セクション見出し・図表見出しのサイズは全ページで同じ |

サイズの実際の値は profile が既定を持ち、`references/design-tokens.yaml` が
上書きする。技術説明資料と LT では適切な大きさが違うので、ここでは数値を決めない。

### `min_pt` は破れない

`build_pptx.py` は `min_pt` を下回るサイズを持ち上げる。「入らないから小さくする」
ができないようにしてある。

**入らないときはフォントではなく本文を削る。** それでも入らないならスライドを
分ける。これは規約として決めてある。

### メイリオ UI についての注意

メイリオ UI は Windows のフォント。pptx にフォント名を書き込むこと自体は正しく、
**Windows の PowerPoint では正しく表示される。** macOS で開くと代替フォントに
なり、字幅が違うので折り返し位置がずれる。

配布先が macOS 中心なら `design-tokens.yaml` の `font.family` を変えること。

なお python-pptx は欧文用の `a:latin` しか設定しないため、`build_pptx.py` は
日本語用の `a:ea` も明示している。これが無いと PowerPoint が日本語部分に
別のフォントを当ててしまう。

## タイトルとサブタイトル

タイトルは2層構造にする。

| 層 | 役割 |
|---|---|
| `title` | そのスライドの結論 |
| `subtitle` / `map_recall` | 1〜2行で根拠・示唆・読み方を補う |

### 「言い切り」を強制するかは profile が決める

元のプロンプトは「単なるテーマ名ではなく、必ず示唆が伝わる一文に」と全スライドに
要求していた。これはコンサル提案資料では正しいが、技術説明資料では
「アーキテクチャ全体像」で十分な場面がある。

だから `title_rules.assertive_required` として profile に持たせた。

```yaml
# consulting
title_rules: { assertive_required: true, forbid_taigendome: true, max_chars: 60 }

# technical
title_rules: { assertive_required: false, forbid_taigendome: false, max_chars: 40 }
```

体言止めの検出は**文末からの推定**なので、必ず WARNING に留まる。ERROR にしない。
「〜が高い」「〜すべきである」のような文末に当たらないものを疑うだけで、
誤検出はある。

### 良い例と悪い例（consulting の場合）

| | |
|---|---|
| 悪い | 類似企業比較 |
| 良い | A社は事業別に評価すると市場株価対比で割安である |
| 良い | A社はB社対比で収益性が高いにもかかわらず、マルチプルは同程度にとどまる |
| 良い | 低成長・低シナジー事業の整理が、A社のマルチプル改善の起点となる |

悪い例はテーマ名を置いただけで、読み手は中身を見るまで何が言いたいか分からない。

## 出典と注記

| profile | 扱い |
|---|---|
| `consulting` | **全ページ必須**（`required_fields` に `source` と `notes`） |
| `technical` / `lt` | 任意。外部仕様を引くときだけ |

必須の profile では、`deck-lint` が全ページに footer があるかを見る。

位置は `design-tokens.yaml` の `layout.footer` で固定される。ページごとに
動かせない。

## 本文

profile の `body_rules` が上限を持つ。

| | 意味 |
|---|---|
| `max_bullets` | 1スライドの bullet 数 |
| `max_lines_per_bullet` | 1 bullet の行数（明示的な改行のみ数える） |
| `max_chars_per_bullet` | 1 bullet の文字数 |
| `code_block_allowed` | コードブロックを許すか |

書き方:

- 主語と述語を明確にする。体言止めの羅列にしない
- 1 bullet に2つのことを書かない
- `key_message` の言い換えを bullet にしない（同じことを2回言うことになる）

### 「上限ぎりぎり」は機械が拾えない

`make validate` は上限を**超えたとき**だけ落ちる。ぎりぎりは通る。
しかし bullet 5本・各60字が3枚続いたら実際には読めない。
そこは `/deck-review` の design-reviewer が人の目で見る。

## 全ページで位置を統一する

セクション見出し・タイトル・サブタイトル・出典/注記・ページ番号の位置は
全ページで同じ。これが資料が整って見える理由のほぼ全て。

`design-tokens.yaml` の `layout` に座標を持ち、`build_pptx.py` がそこからしか
配置しない。**スライドごとに位置を変える余地は意図的に作っていない。**

`make deck-lint` は生成物を読み戻して、想定外の座標に要素が無いかを見る。
PowerPoint で手直しして位置がずれた場合もここで検出される。
