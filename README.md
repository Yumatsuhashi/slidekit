# slidekit

**自分の頭の中を口頭で渡して、続きの論理構成を一緒に練って、技術の説明資料を作る**ための Claude Code フレームワーク。

スライド作りで一番重いのは作図ではなく「何をどの順で言うか」を決めるところです。slidekit はそこを対話で固め、固まった論理を `02-slides.yaml` という単一の正に落として、そこから構成案・pptx・レビュー指摘を機械生成します。

```
口頭のダンプ
   │
   ├─ /deck-brief      4フェーズのインタビュー        → brief/
   ├─ /deck-outline    続きを2案 → 合意               → brief/02-outline.md
   ├─ /deck-research   RQ を選ばせて並列調査（任意）   → research/
   │
   └─ /deck-structure  ここで機械可読になる           → output/02-slides.yaml ★
                            │
                            ├─ /deck-figure   作図指示
                            ├─ /deck-design   見た目
                            ├─ /deck-build    生成      → output/deck.pptx
                            └─ /deck-review   レビュー  → output/04-review.md
```

## 使い方

### 1. 一度だけ

```bash
git clone https://github.com/Yumatsuhashi/slidekit.git ~/tools/slidekit
```

### 2. プロジェクトごとに注入する

```bash
mkdir ~/work/技術説明資料 && cd ~/work/技術説明資料 && git init
bash ~/tools/slidekit/scripts/init.sh

python3 -m venv .venv
.venv/bin/pip install -r container/requirements.txt
make test PY=.venv/bin/python
```

`decks/` と `references/` の中身には触らないので、フレームワークを更新したら
`update.sh` を叩けば追従できます。

### 3. Claude Code で作る

```
claude
> /deck-new 社内勉強会

  → 「technical / lt / consulting どれ？」「聞き手は？」を対話で決める

> /deck-brief      ★ここが本体
    A: 好きなだけ話す（順番も構造も気にしない）  → 00-raw.md に無加工で保存
    B: 型に当てはめて「埋まった／空いた」を返される
    C: 空いたところを3問ずつ聞かれる
    D: 合意 → 01-brief.md, 02-outline.md

> /deck-outline    ★続きを2案出してくる。選ぶ／直す → decisions.md に理由が残る
> /deck-structure  02-slides.yaml と 01-structure.md（＝スライド論理）
> /deck-figure     ホワイトボード写真を見て図の指摘、作図指示に落とす
> /deck-build      deck.pptx を生成
> /deck-review     修正すべきポイントを 04-review.md に
```

`/deck-all` で通しでも回せます。対話が要るところだけ止まります。

### コンテナで配る

受け取った人は `podman run` して `claude` を叩くだけです。中で自動的に注入されます。

```bash
cd ~/tools/slidekit && make image

podman run -it --rm \
  -v "$PWD:/work" \
  -v "$HOME/.claude:/root/.claude" \
  slidekit
# → コンテナ内で claude
```

**認証だけは受け取る方ご自身のものが必要です**（`~/.claude` をマウントするか
`ANTHROPIC_API_KEY`）。イメージは約 870MB（Python + Node + Claude Code）。

## 設計の中心にあるもの: profile

「出典を必ず付けろ」「タイトルは結論を言い切れ」——これらはコンサル提案資料のルールであって、技術説明資料のルールではありません。slidekit はこの手のルールをツールに一切埋め込まず、`profiles/*.yaml` に外だししています。

**同じ `02-slides.yaml` でも `deck.profile` を変えると検証結果が変わります。**

| profile | 同一 YAML に対する `make validate` の結果 |
|---|---|
| `technical` | 指摘 0 件 |
| `consulting` | ERROR 43 件（`subtitle` `facts` `logic` `source` `notes` が必須、結論スライド不在） |

| profile | 用途 | 状態 |
|---|---|---|
| `technical` | 技術説明資料。全体像→詳細。前提環境の明示が必須 | **作り込み済み** |
| `lt` | 勉強会・LT。失敗談から入る5分の型 | 骨組みのみ・未検証 |
| `consulting` | コンサル提案。サマリー先出し＋SCQA。出典必須 | 移植のみ・未検証 |

自分の型は `profiles/_schema.yaml` を見れば追加できます。`extends` で既存の型を
継承して一部だけ変えることもできます。詳しくは `template/docs/profiles.md`。

## 品質ゲート

```bash
make validate   DECK=<名前>   # profile に照らして検証
make structure  DECK=<名前>   # 01-structure.md を生成
make deck-build DECK=<名前>   # deck.pptx を生成
make deck-lint  DECK=<名前>   # 生成物の規約違反を検出
make test / make lint
```

`deck-lint` は生成した pptx を読み戻して、部品が全ページで同じ座標にあるか、
フォントと文字サイズが規定どおりか、図の枠が差し替えられたかを見ます。
**PowerPoint で手直しして崩れた場合もここで検出されます。**

## 決めてあること（設計判断）

- **図は生成しない。** pptx には枠と作図指示だけを置き、人が PowerPoint で
  差し替えます。Mermaid はレンダリングに Chromium が要りイメージが太るうえ、
  貼った画像は PowerPoint で編集できないため採用していません
- **LibreOffice は同梱しない。** よって Claude が生成後の見た目を画像で確認する
  ことはできません。レビューは `lint_deck.py` の機械チェックと YAML の論理
  チェックで担保し、最終的な見た目はユーザーが PowerPoint で確認します。
  お手本は PNG で置いてもらえば Claude が直接見られます
- **メイリオ UI は Windows フォント。** pptx にフォント名を書き込むこと自体は
  正しく、Windows の PowerPoint では正しく表示されます。macOS では代替表示です
- **スライド番号は持たない。** `slides[]` の並び順が番号です（YAML では `no` が
  真偽値として解釈されるという事情もあります）
- **本文が入らないときフォントを縮めない。** `min_pt` を下回る文字は生成時に
  持ち上げられます。削るかスライドを分けます

## リポジトリ構成

```
slidekit/
├── template/            ★init.sh が利用者のプロジェクトへコピーする中身
│   ├── .claude/           commands 10 / skills 7 / agents 3
│   ├── profiles/          デッキの型
│   ├── docs/              仕様書7本
│   ├── tools/             Python（validate / structure / build / lint）
│   ├── tests/             pytest 178 件
│   ├── references/        お手本・スライドマスターの置き場
│   └── Makefile           品質ゲートの唯一の定義
├── scripts/{init.sh,update.sh}
├── container/           配布イメージ（Claude Code 同梱）
├── examples/            E2E で通したサンプル（deck.pptx 入り）
└── .claude/skills/steering/   slidekit 自体を開発するときに使う
```

`.claude/` が2箇所にあります。リポジトリ直下は「slidekit を開発するとき」用、
`template/.claude/` は「注入先プロジェクトで使う」ものです。

## まだ無いもの

- **既存スライドの改修モード** — 既存 pptx を読んで `02-slides.yaml` に逆変換する
  機能。`gaps` フィールドだけ用意してあります
- **`references/master.pptx` によるレイアウト継承** — いまは design token から
  ゼロ生成します。master からは座標を読み取って token に書き写す運用です
- **`lt` と `consulting` の E2E 検証** — 同梱していますが実際のデッキで
  通していません

## ライセンス

MIT。書籍『実践Claude Code入門』のサンプルリポジトリ
（[GenerativeAgents/claude-code-book-chapter8](https://github.com/GenerativeAgents/claude-code-book-chapter8)）
をテンプレートとして開始し、スライド作成フレームワークに作り替えたものです。
