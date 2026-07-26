# profile（デッキの型）

## なぜ profile があるのか

「タイトルは結論を言い切れ」「すべての数値に出典を付けろ」——これらはコンサル
提案資料のルールであって、技術説明資料や勉強会 LT のルールではない。

これをツールに埋め込むと、技術資料を作るときに邪魔になる。かといって何も
縛らないと、コンサル資料を作るときに緩すぎる。

だから**ルールを全部 profile に外だしした。**

**同じ `02-slides.yaml` でも `deck.profile` を変えると検証結果が変わる。**
これが profile 機構が効いていることの証明になる。

| profile | 同一 YAML に対する結果 |
|---|---|
| `technical` | 指摘 0 件 |
| `consulting` | ERROR 多数（`subtitle` `facts` `logic` `source` `notes` が必須、結論スライド不在） |

## 同梱している型

| profile | 用途 | 状態 |
|---|---|---|
| `technical` | 技術説明資料。全体像→詳細 | **作り込み済み** |
| `lt` | 勉強会・LT。失敗談から入る5分の型 | 骨組みのみ・未検証 |
| `consulting` | コンサル提案。サマリー先出し＋SCQA | 移植のみ・未検証 |

`lt` と `consulting` は E2E 検証をしていない。実際に使うときに調整が入る前提。

## 見る

```bash
python -m tools.profile list              # 一覧
python -m tools.profile show technical    # 継承と既定値を解決した結果
```

## profile が制御するもの

| キー | 何を決めるか |
|---|---|
| `required_fields` | スライドに必須のキー |
| `optional_fields` | 書いてよいキー。ここにも無いキーは警告される |
| `title_rules` | 言い切りを強制するか、体言止めを禁じるか、最大文字数 |
| `body_rules` | bullet の本数・行数・文字数、コードブロックの可否 |
| `storyline` | 話の段。`stage` はここから選ぶ |
| `storyline_rules` | 地図の再掲を必須にするか、結論を前方に強制するか |
| `figure_map` | 主張の型 → 図の型 |
| `review_axes` | レビューの採点軸。エージェントはここから取る |
| `evidence` | 出典を必須にするか、最低限の確度 |
| `tokens` | フォントサイズの既定値 |
| `interview_focus` | `/deck-brief` が優先して聞く項目 |

書けるキーの正確な定義は `profiles/_schema.yaml`。ここに無いキーは書けない
（`additionalProperties: false`）。

## 自分の型を追加する

`profiles/<name>.yaml` を作る。`name` はファイル名と一致させること。

```yaml
name: internal-report
display_name: 社内報告
description: |
  定例の進捗報告。数字の推移と課題を短く。
required_fields: [title, key_message, metric]
optional_fields: [stage, section, body, figure, notes, source, status]
storyline:
  - サマリー
  - 実績（数字）
  - 課題
  - 今後
body_rules: { max_bullets: 4, max_lines_per_bullet: 2 }
review_axes: [数字の明示, 課題の具体性, 1スライド1メッセージ]
```

追加したら確認する。

```bash
python -m tools.profile show internal-report
```

## 既存の型を継承する

`extends` を使うと、土台の型から一部だけ変えられる。
配列は置換、`title_rules` などのオブジェクトはキー単位でマージされる。

```yaml
name: technical-short
display_name: 技術説明（短縮版）
extends: technical          # storyline も figure_map も引き継ぐ
body_rules:
  max_bullets: 3            # 本文量だけ絞る
```

`extends` を使う場合、`storyline` は親から継承されるので自分で書かなくてよい。

循環参照（A が B を、B が A を継承）は検出してエラーになる。

## 迷ったときの決め方

profile は**用途**から決まる。「何を誰に話すか」が決まれば自動的に決まる。

| 話すこと | 相手 | profile |
|---|---|---|
| 自分が作ったもの・扱っているシステム | 他のエンジニア | `technical` |
| やってみた話・失敗談 | 勉強会の参加者 | `lt` |
| こうすべきという提案 | 意思決定者 | `consulting` |
