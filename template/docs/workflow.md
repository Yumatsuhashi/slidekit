# ワークフロー

slidekit でスライドを作る流れと、各工程が何を出すか。

## 全体像

```
口頭のダンプ
   │
   ├─ /deck-brief      4フェーズのインタビュー          → brief/
   ├─ /deck-outline    続きを2案 → 合意                 → brief/02-outline.md
   ├─ /deck-research   RQ を選ばせて並列調査（任意）     → research/
   │
   └─ /deck-structure  ここで機械可読になる             → output/02-slides.yaml ★
                            │
                            ├─ /deck-figure   作図指示   → figure ブロック
                            ├─ /deck-design   見た目     → design-tokens.yaml
                            ├─ /deck-build    生成       → output/deck.pptx
                            └─ /deck-review   レビュー   → output/04-review.md
                                                              │
                                              PowerPoint で図の枠を差し替えて完成
```

`02-slides.yaml` が単一の正。`01-structure.md` も `deck.pptx` も生成物。

## コマンド一覧

| コマンド | 型 | 出力 |
|---|---|---|
| `/deck-new <名前>` | 対話 | デッキの骨組み。profile を決める |
| `/deck-brief` | 対話（4フェーズ） | `brief/00-raw.md` `01-brief.md` `02-outline.md` |
| `/deck-outline` | 対話ループ | 続きの提案と穴の指摘 → 合意した構成 |
| `/deck-research` | 対話ループ | `research/notes.md` `evidence.yaml` |
| `/deck-structure` | 対話 | `output/02-slides.yaml` `01-structure.md` |
| `/deck-figure` | 対話ループ | `figure` ブロック |
| `/deck-design` | 対話 | `references/design-tokens.yaml` `output/03-design.md` |
| `/deck-build` | 自動 | `output/deck.pptx` |
| `/deck-review` | 自動 | `output/04-review.md` |
| `/deck-all` | 混合 | 上を通す。対話が要るところだけ止まる |

**対話** = 必ず人に返して合意してから次へ進む。
**自動** = 判断が要らない機械作業なので止まらず完走する。

判断が要るところは全部人に返る。自動なのは最後の2つだけ。

## 品質ゲート

コマンド名の定義は `Makefile` の1箇所にある。他の場所に別のコマンドを書かない。

| コマンド | 中身 |
|---|---|
| `make validate DECK=<名前>` | `02-slides.yaml` を profile に照らして検証 |
| `make structure DECK=<名前>` | `01-structure.md` を生成 |
| `make deck-build DECK=<名前>` | `deck.pptx` を生成 |
| `make deck-lint DECK=<名前>` | 生成物の規約違反を検出 |
| `make test` / `make lint` | ツール自体のテストと静的チェック |

## ファイルの役割

| パス | 誰が書くか | 直してよいか |
|---|---|---|
| `brief/00-raw.md` | Claude（無加工の転記） | 直さない。当時の発言の記録 |
| `brief/01-brief.md` | Claude（合意後） | 直してよい |
| `brief/02-outline.md` | Claude（合意後） | 直してよい |
| `research/evidence.yaml` | Claude | 直してよい |
| `output/02-slides.yaml` | Claude | **ここを直す** |
| `output/01-structure.md` | 生成物 | 直しても上書きされる |
| `output/03-design.md` | Claude | 直してよい |
| `output/04-review.md` | 生成物 | 直しても上書きされる |
| `output/deck.pptx` | 生成物 | **図の枠だけ差し替える。文字は YAML で直す** |
| `decisions.md` | Claude（追記） | 追記してよい |
| `tasklist.md` | Claude（追記） | 追記してよい |

### deck.pptx を手で直すことについて

図の枠の差し替えは手作業が前提。しかし**文字を PowerPoint で直すと次のビルドで
消える。** 文字を直したいときは `02-slides.yaml` を直して作り直す。

`make deck-lint` は手直しでフォントや位置が崩れていないかを見るので、
差し替え後にもう一度かけるとよい。

## 飛ばしてよい工程

| 工程 | 飛ばしてよい条件 |
|---|---|
| `/deck-research` | profile の `evidence.required` が false で、外部仕様を引く必要も無い |
| `/deck-figure` | どのスライドにも図が要らないと合意した |
| `/deck-design` | `references/` が空で、既定値のまま進める |

飛ばしたら `tasklist.md` に理由を書く。黙って飛ばさない。
