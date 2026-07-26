# slidekit

**自分が学んだことを勉強会でシェアするスライドを、詰めから作成まで手伝うフレームワーク。**

内容を決めるのはあなたです。Claude の仕事は4つだけ。

1. 前提となる**聴衆のレベルを質問する**
2. **論理チェック** — つながり・抜け漏れ・飛躍・説明不足 → 掲載内容を**提案**する
3. **分割** — 論理をスライド1枚ずつに落とし込む
4. **文言のチェック・作成**

構成を決めたり、内容を足したりするのは Claude の仕事ではありません。

## 人が触るのは2箇所だけ

| 場所 | 何を書くか |
|---|---|
| `instructions/` | 指示・フォーマット・出力形式・注意点・最終チェック・設定 |
| `decks/<名前>/input/` | 資料本体と画像 |

### `instructions/` はあなたのもの

**Claude は読むだけで、書き換えません。**

```
instructions/
├── 01-reference.md       参照してほしい資料
├── 02-format.md          書式の指示 ＋ 機械が読む yaml ブロック
├── 03-output.md          出力してほしい内容の形式
├── 04-design-notes.md    デザインの注意点
└── 05-final-check.md     出力前に確認してほしいこと
```

`05-final-check.md` に書いた項目は、`/deck-build` が**1つずつ確認して結果を返します**。

```
✅ タイトルとサブタイトルの形式が全ページで統一されているか
   全6枚が title のみで、サブタイトルは使っていません

❌ 外部から引いた数値に出典が入っているか
   スライド5の「5分 → 20秒」に出典がありません

❓ すべてのタイトルが言いたいことが伝わる一文になっているか
   判断がつきません。「伝わる」の基準が指示書に書かれていないため、
   文末が言い切りかどうかだけ見ました
```

**判断がつかないものは ❓ で正直に返します。** 分かったふりをしません。

## 使い方

### 一度だけ

```bash
git clone https://github.com/Yumatsuhashi/slidekit.git ~/tools/slidekit
```

### プロジェクトごとに注入する

```bash
mkdir ~/work/勉強会 && cd ~/work/勉強会 && git init
bash ~/tools/slidekit/scripts/init.sh

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
make test PY=.venv/bin/python
```

`instructions/` `decks/` `references/` の中身には触らないので、
フレームワークを更新したら `update.sh` を叩けば追従できます。

### 資料を置いて作る

```
claude
> /deck-new 社内勉強会

  → decks/20260727-社内勉強会/ ができる

# 資料を置く（ここが本題）
  input/notes.md       スライドに載せたい内容
  input/figures/       載せたい画像

# 資料の中にこう書くと、その位置のスライドに画像が入る
  ![](figures/vm-vs-container.png)

> /deck-brief    資料を読んで、聴衆のレベルを質問される
> /deck-check    論理を見て提案される（従わなくてよい）
> /deck-split    スライド1枚ずつに割られる
> /deck-write    文言の提案（元の文は消さない）
> /deck-build    最終チェック → deck.pptx
```

`/deck-all` で通しでも回せます。**全ステップで止まります。**

### コンテナで配る

受け取った人は `podman run` して `claude` を叩くだけです。中で自動的に注入されます。

```bash
cd ~/tools/slidekit && make image

podman run -it --rm \
  -v "$PWD:/work" \
  -v "$HOME/.claude:/root/.claude" \
  slidekit
```

**認証だけは受け取る方ご自身のものが必要です**（`~/.claude` をマウントするか
`ANTHROPIC_API_KEY`）。イメージは約 870MB（Python + Node + Claude Code）。

## 話の型を押し付けません

`stage` は資料の見出しをそのまま使います。**決められた段はありません。**

結論が最後でも、失敗談が最初でも、同じ見出しが何度出てきても `make validate` は
通ります。自分の頭の流れのまま書けます。

`make validate` が弾くのは**「pptx を生成できない」か「あなたが `rules` で弾くと
決めた数値」だけ**です。

```yaml
# instructions/02-format.md
rules:
  required_fields: [title, key_message]   # 無ければ ERROR
  max_bullets: 4                          # 超えたら ERROR
  title_max_chars: 40                     # 超えたら ERROR
```

型に沿っているかを見たいときは `/deck-check` を使います。**提案するだけです。**

## Claude が作文していないかを確かめられます

`output/` に2つの Markdown が出ます。

| ファイル | 誰が書くか |
|---|---|
| `00-dump.md` | **Python**。`02-slides.yaml` をそのまま写したもの。作文ゼロ |
| `01-structure.md` | **Claude**。`instructions/03-output.md` の形式で書いた読み物 |

`01` を読んで「この文、私が書いた？」と思ったら `00` と見比べれば分かります。

## 品質ゲート

```bash
make validate   DECK=<名前>   # 生成できる形か ＋ rules の数値
make dump       DECK=<名前>   # 00-dump.md（照合用）
make deck-build DECK=<名前>   # deck.pptx
make deck-lint  DECK=<名前>   # 生成物を読み戻して検査
make test / make lint
```

`deck-lint` は生成した pptx を読み戻して、ページ部品が全ページで同じ座標にあるか、
フォントと文字サイズが指定どおりか、画像が入っているかを見ます。
**PowerPoint で手直しして崩れた場合もここで検出されます。**

## 決めてあること

- **画像は資料の `![](figures/x.png)` から拾って実際に埋め込む。**
  ファイルが無ければ枠にフォールバックして警告。**生成は止まらない**
- **LibreOffice は同梱しない。** よって Claude は pptx の見た目を画像で確認
  できません。お手本は PNG で `references/` に置いてもらえば直接見られます
- **メイリオ UI は Windows フォント。** Windows の PowerPoint では正しく表示され、
  macOS では代替表示になります。`instructions/02-format.md` で変えられます
- **スライド番号は持たない。** `slides[]` の並び順が番号です
  （YAML では `no` が真偽値として解釈されるという事情もあります）
- **本文が入らないときフォントを縮めない。** `min_pt` を下回る文字は生成時に
  持ち上げられます。削るかスライドを分けます

## リポジトリ構成

```
slidekit/
├── template/            ★init.sh が利用者のプロジェクトへコピーする中身
│   ├── instructions/      ★人が書く指示書の雛形
│   ├── .claude/           commands 13 / skills 10 / agents 3
│   ├── tools/             Python（validate / dump / build / lint）
│   ├── tests/             pytest 186 件
│   ├── docs/              仕組みの説明
│   ├── references/        お手本の置き場
│   └── Makefile           品質ゲートの唯一の定義
├── scripts/{init.sh,update.sh}
├── container/           配布イメージ（Claude Code 同梱）
├── examples/            通した結果のサンプル（deck.pptx 入り）
└── .claude/skills/steering/   slidekit 自体を開発するときに使う
```

`.claude/` が2箇所にあります。リポジトリ直下は「slidekit を開発するとき」用、
`template/.claude/` は「注入先プロジェクトで使う」ものです。

## まだ無いもの

- **既存 pptx の読み込み** — 既存スライドを直す用途には未対応です
- **`references/master.pptx` によるレイアウト継承** — 座標は `02-format.md` に
  書き写す運用です

## ライセンス

MIT。書籍『実践Claude Code入門』のサンプルリポジトリ
（[GenerativeAgents/claude-code-book-chapter8](https://github.com/GenerativeAgents/claude-code-book-chapter8)）
をテンプレートとして開始し、スライド作成フレームワークに作り替えたものです。
