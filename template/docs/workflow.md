# ワークフロー

## 役割分担

**内容を決めるのは人。** Claude の仕事は4つ。

1. 聴衆のレベルを質問する
2. 論理チェック（提案）
3. 分割
4. 文言のチェック・作成

## 全体像

```
instructions/ に指示を書く（一度書けば使い回せる）
decks/<名前>/input/ に資料と画像を置く
   │
   ├─ /deck-brief   資料を読む ＋ 聴衆のレベルを質問     → brief/
   ├─ /deck-check   論理を見て提案（従わなくてよい）      → 口頭のみ
   ├─ /deck-split   スライド1枚ずつに割る                → output/02-slides.yaml ★
   ├─ /deck-write   文言を詰める
   └─ /deck-build   最終チェック → 生成                  → output/deck.pptx
```

`02-slides.yaml` が単一の正。`01-structure.md` も `deck.pptx` も生成物。

## コマンド一覧

### 中核（この5つで足りる）

| コマンド | 止まるか | 出力 |
|---|---|---|
| `/deck-new <名前>` | 対話 | デッキの骨組み |
| `/deck-brief` | 対話 | `brief/00-sources.md` `01-brief.md` |
| `/deck-check` | 対話 | 指摘と提案（ファイルは書かない） |
| `/deck-split` | 対話 | `output/02-slides.yaml` `00-dump.md` |
| `/deck-write` | 対話 | `02-slides.yaml` の文言 |
| `/deck-build` | 対話 | 最終チェックの結果 → `deck.pptx` |

**全部止まります。** 判断は人がします。

### 任意（必要になったときだけ）

| コマンド | いつ使うか |
|---|---|
| `/deck-outline` | 話の順番に迷っている |
| `/deck-research` | 外部の仕様を引いて裏を取りたい |
| `/deck-figure` | まだ画像が無く、どんな図を作るか相談したい |
| `/deck-design` | 見た目をお手本に寄せたい |
| `/deck-review` | 完成間際にまとめて一度見てほしい |
| `/deck-all` | 中核を通しで回す |
| `/deck-structure` | （旧）`/deck-split` と `/deck-write` に分かれた |

## 品質ゲート

コマンド名の定義は `Makefile` の1箇所にある。

| コマンド | 中身 |
|---|---|
| `make validate DECK=<名前>` | 生成できる形か ＋ `rules` の数値 |
| `make dump DECK=<名前>` | `00-dump.md`（作文ゼロ・照合用） |
| `make deck-build DECK=<名前>` | `deck.pptx` を生成 |
| `make deck-lint DECK=<名前>` | 生成物を読み戻して検査 |
| `make test` / `make lint` | ツール自体 |

### `make validate` が弾くもの・弾かないもの

**弾くのは「生成できない」か「人が `rules` で弾くと決めた数値」だけ。**

| 弾く | 弾かない |
|---|---|
| YAML が壊れている | 話の順番 |
| `title` が無い | 段（`stage`）の名前 |
| `rules.required_fields` が空 | 地図の再掲の有無 |
| `rules.max_bullets` 超過 | 結論の位置 |
| `rules.title_max_chars` 超過 | 出典の有無 |
| | 画像ファイルが無い（警告のみ） |

自分の頭の流れのまま書いて落ちないようにしてあります。

## ファイルの役割

| パス | 誰が書くか | 直してよいか |
|---|---|---|
| `instructions/` | **人** | **Claude は触らない** |
| `decks/<名前>/input/` | **人** | 人が直す |
| `brief/00-raw.md` | Claude（無加工の転記） | 直さない。当時の発言の記録 |
| `brief/00-sources.md` | Claude | 直してよい |
| `brief/01-brief.md` | Claude（質問して埋める） | 直してよい |
| `output/02-slides.yaml` | Claude | **ここを直す** |
| `output/00-dump.md` | 生成物（作文ゼロ） | 直しても上書きされる |
| `output/01-structure.md` | Claude（指示書に従って） | 直しても上書きされる |
| `output/deck.pptx` | 生成物 | **図の差し替えだけ。文字は YAML で直す** |
| `decisions.md` | Claude（追記） | 追記してよい |

### `00-dump.md` と `01-structure.md` の違い

| | 誰が書くか | 何のためにあるか |
|---|---|---|
| `00-dump.md` | Python | YAML をそのまま写したもの。**作文ゼロ** |
| `01-structure.md` | Claude | `instructions/03-output.md` の形式で書いた読み物 |

`01` を読んで「この文、私が書いた？」と思ったら `00` と見比べる。
**Claude が勝手に内容を足していないかを照合できる。**

### deck.pptx を手で直すことについて

図の差し替えは手作業が前提。ただし**文字を PowerPoint で直すと次のビルドで
消える。** 文字を直したいときは `02-slides.yaml` を直して作り直す。

`make deck-lint` は手直しでフォントや位置が崩れていないかを見る。
差し替え後にもう一度かけるとよい。
