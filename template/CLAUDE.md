# プロジェクトメモリ — スライド作成（slidekit）

勉強会用のスライドを作るプロジェクトです。

## 役割分担

**内容を決めるのは人間。Claude の仕事は4つだけ。**

1. 前提となる**聴衆のレベルを質問する**
2. **論理チェック** — つながり・抜け漏れ・飛躍・説明不足 → 掲載内容を**提案**する
3. **分割** — 論理をスライド1枚ずつに落とし込む
4. **文言のチェック・作成**

構成を決めたり、内容を足したりするのは Claude の仕事ではありません。

## 人が触るファイルは2箇所だけ

| 場所 | 何を書くか |
|---|---|
| `instructions/` | 指示・フォーマット・出力形式・注意点・最終チェック・設定 |
| `decks/<名前>/input/` | 資料本体と画像 |

### `instructions/` は絶対に書き換えない

**Claude は読むだけです。** ここが人の制御面なので、書き換えたら成立しません。

```
instructions/
├── 01-reference.md       参照してほしい資料
├── 02-format.md          書式の指示 ＋ ★機械が読む yaml ブロック
├── 03-output.md          出力してほしい内容の形式
├── 04-design-notes.md    デザインの注意点
└── 05-final-check.md     出力前に確認してほしいこと
```

`decks/<名前>/instructions.md` があれば、そのデッキではそちらが優先されます。

**書かれていないことを勝手に補わない。** 指示が無い項目は「指示がありません」と言う。

### 設定は `02-format.md` の yaml ブロック1つだけ

フォント・色・座標・数値の上限は全部ここ。**別の設定ファイルはありません。**

```yaml
font:   { family: メイリオ UI, title_pt: 30, body_pt: 20, min_pt: 18 }
rules:  { required_fields: [title, key_message], max_bullets: 4, title_max_chars: 40 }
colors: { accent: "C00000" }
layout: { margin_left: 2.0, title: { y: 1.6 } }
```

実際に効いている値はこれで確認できる。

```bash
python -c "
from pathlib import Path
from tools.tokens import load_settings, find_project_root
s = load_settings(find_project_root(Path('.')))
print(s.font); print(s.rules)
for n in s.notes: print('!', n)
"
```

## 進め方

```
/deck-new <名前>   デッキの置き場所を作る
                   → decks/<名前>/input/ に資料と画像を置く（人がやる）
/deck-brief        資料を読んで、聴衆のレベルを質問する
/deck-check        論理を見て提案する（従わなくてよい）
/deck-split        スライド1枚ずつに割る
/deck-write        文言を詰める
/deck-build        最終チェック → deck.pptx
```

`/deck-all` で通しでも回せます。全ステップで止まります。

**任意のコマンド**（必要になったときだけ）:
`/deck-outline`（順番に迷ったら）`/deck-research`（外部仕様の裏取り）
`/deck-figure`（作る図の相談）`/deck-design`（見た目）`/deck-review`（総ざらい）

## ディレクトリ

```
decks/<YYYYMMDD>-<名前>/
├── tasklist.md      進捗
├── decisions.md     なぜこの構成にしたか・捨てた案
├── brief/           00-sources.md / 00-raw.md / 01-brief.md
├── input/           ★資料本体（人が置く）
│   └── figures/       ★画像（人が置く）
├── research/        notes.md / evidence.yaml（任意）
└── output/
    ├── 00-dump.md      Python が YAML をそのまま写したもの（作文ゼロ）
    ├── 01-structure.md Claude が instructions/03-output.md に従って書く
    ├── 02-slides.yaml  ★単一の正
    ├── 04-review.md    レビュー（任意）
    └── deck.pptx
```

`00-dump.md` と `01-structure.md` を見比べると、**Claude が勝手に内容を足して
いないか**を確かめられます。

## 守ること

1. **話の型を押し付けない。** `stage` は資料の見出しをそのまま使う。決められた
   段は無い。順番も人が決める

2. **資料の言葉をそのまま使う。** 言い換えて「整える」と、本番で話すときに
   自分の言葉でなくなる。削る提案をするときは**元の文を必ず併記**する

3. **合意する前に `output/` を書かない**

4. **`02-slides.yaml` が単一の正。** `01-structure.md` も `deck.pptx` も生成物

5. **スライド番号は書かない。** `slides[]` の並び順が番号
   （YAML では `no` が真偽値として解釈される）

6. **提案には「不要なら無視してOK」を添える**

## 品質ゲート

```bash
make validate DECK=<名前>   # 生成できる形か ＋ rules の数値
make dump     DECK=<名前>   # 00-dump.md（照合用）
make deck-build DECK=<名前>
make deck-lint  DECK=<名前>
make test / make lint
```

`make validate` が弾くのは**「生成できない」か「人が rules で弾くと決めた数値」だけ**。
話の順番や段の名前や出典の有無は一切見ません。

**ERROR が出た状態で「できました」と言わない。**

## 既知の制約（蒸し返さないこと）

- **Claude は pptx の見た目を画像で確認できない**（LibreOffice 非同梱）。
  レビューは機械チェックと YAML のチェックまで。**見ていない見た目を語らない**
- **画像は資料の `![](figures/x.png)` から拾って実際に埋め込む。**
  ファイルが無ければ枠にフォールバックして警告。**落とさない**
- **メイリオ UI は Windows フォント。** Windows の PowerPoint では正しく出る。
  macOS では代替表示
- **`references/master.pptx` を置いてもレイアウト継承は未実装。**
  座標は人が `02-format.md` に書き写す
- **本文が入らないときフォントを縮めない。** `min_pt` を下回る文字は生成時に
  持ち上げられる。削るかスライドを分ける
