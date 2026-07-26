# プロジェクトメモリ — slidekit（開発側）

このリポジトリは **slidekit というフレームワークそのものを開発する**ためのものです。
スライドを作るためのものではありません。スライドを作るときは `template/` を
別プロジェクトに `scripts/init.sh` で注入して使います。

パス: `/Users/yumatsuh/Desktop/slides/slidekit`
リモート: `https://github.com/Yumatsuhashi/slidekit.git`
作業ブランチは `develop`。**`main` に直接 push しない。**

## slidekit が何であるか

**自分が学んだことを勉強会でシェアするスライドを、詰めから作成まで手伝う道具。**

**内容を決めるのは人間。** Claude の仕事は4つだけ。

1. 前提となる聴衆のレベルを質問する
2. 論理チェック（つながり・抜け漏れ・飛躍・説明不足）→ 掲載内容を**提案**する
3. 分割（論理をスライド1枚ずつに落とし込む）
4. 文言のチェック・作成

**この4つ以外のことをする機能を足さないこと。** 過去に一度、話の型を強制して
「自分の頭ベースでスライドが作れない」状態を作った。同じことを繰り返さない。

## 設計の芯

### 1. 人の制御面は `instructions/`

`template/instructions/` が人の持ち物。**Claude は読むだけで書き換えない。**

指示・フォーマット・出力形式・注意点・最終チェック・設定が全部ここに集まる。
フレームワーク側にルールを持たせない。

### 2. 設定は `02-format.md` の yaml ブロック1つだけ

フォント・色・座標・数値の上限。**別の設定ファイルを作らないこと。**
（以前 `profiles/` と `design-tokens.yaml` に分散していて、どこに書くか
分からなくなった。統合済み。復活させない）

`tools/tokens.py` が Markdown から yaml ブロックを抜き出してパースする。

### 3. ERROR は「生成できない」か「人が弾くと決めた数値」だけ

`make validate` は話の順番も段の名前も出典の有無も見ない。
自分の頭の流れのまま書いて落ちないことが最優先。

弾くのは `rules.required_fields` / `max_bullets` / `max_chars_per_bullet` /
`title_max_chars` と、YAML が壊れている場合だけ。

**「良くない」を ERROR にしないこと。** それは `/deck-check` の提案の領分。

### 4. `00-dump.md` は作文ゼロ

`01-structure.md` は Claude が書くので文章が入る。`00-dump.md` は YAML を
機械的に写しただけ。両方あることで**Claude が内容を足していないかを人が
照合できる**。ここに整形の工夫を入れないこと。

## ディレクトリ構成

```
slidekit/
├── scripts/{init.sh,update.sh}   # プロジェクトへの注入・更新
├── template/                     # ★配布される payload
│   ├── instructions/               ★人が書く指示書の雛形
│   ├── .claude/{commands,skills,agents,settings.json}
│   ├── tools/                      Python
│   ├── tests/
│   ├── docs/                       仕組みの説明
│   ├── references/                 お手本の置き場
│   ├── decks/
│   ├── Makefile / pyproject.toml / requirements.txt
│   └── CLAUDE.md
├── container/                    # 配布イメージ（Claude Code 同梱）
├── examples/sample-workshop/     # 通した結果
├── docs/                         # slidekit 自体の開発ドキュメント
└── .claude/skills/steering/      # FW開発の作業記録用
```

**`.claude/` が2箇所ある。** 直下は「slidekit を開発するとき」用（steering のみ）。
`template/.claude/` は「注入先で使う」もの。ほぼ常に後者を触る。

### `init.sh` の3種類の扱い

| 種類 | 対象 | 挙動 |
|---|---|---|
| 上書きする | `.claude/` `tools/` `tests/` `docs/` `Makefile` など | 毎回入れ替え |
| 初回だけ置く | `instructions/` | **既にあれば絶対に触らない**（人が書いたものが消える） |
| 作るだけ | `decks/` `references/` | 既にあれば中身を残す |

## 技術スタック

- Python 3.12（`python-pptx` / `pyyaml` / `jsonschema` / `openpyxl` / `pypdf`）
- lint: `ruff` / test: `pytest`
- コンテナ: **podman**（Docker ではない）
- Node は配布イメージに Claude Code を入れるためだけ

## 品質ゲート

```bash
make venv     # 開発用の venv を作る
make test     # pytest（template/ で実行）
make lint     # ruff
make try      # /tmp に注入して validate → build → lint まで通す
make image    # 配布イメージを podman build
```

**ERROR が出た状態で「できました」と言わない。**

## 実装前に必ず読むもの

1. この CLAUDE.md
2. `/Users/yumatsuh/.claude/plans/structured-chasing-snowflake.md`（承認済みの計画）
3. Grep で既存の類似実装を検索し、パターンを踏襲する

## 既知の制約（蒸し返さないこと）

- **LibreOffice は同梱しない。** よって Claude は pptx の見た目を画像で確認
  できない。レビューは機械チェックと YAML のチェックまで
- **メイリオ UI は Windows フォント。** pptx にフォント名を書くこと自体は正しく、
  Windows の PowerPoint では正しく出る。macOS では代替表示
- **`references/master.pptx` を置いてもレイアウト継承は未実装**
- **スライド番号は持たない。** 並び順が番号（YAML では `no` が真偽値になる）
- **画像が無くても生成を止めない。** 枠にフォールバックして警告
- **profile 機構は廃止済み。** 復活させない。`test_claude_assets.py` の
  `TestProfileRemoved` が番人になっている
