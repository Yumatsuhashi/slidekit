# スライド論理の仕様

`output/02-slides.yaml` が何を表しているかの定義。

（出典: `slide_prompt/3_configration.md`。手で貼り直す運用だったものを機械可読に
した。会社名など個別の値は `deck.subject` / `deck.comparators` に抽象化してある）

## なぜ YAML なのか

元の運用は「現時点のスライド構成案を貼り付けます。この構成案は今後変更する
可能性があるため、貼り付けられた内容を最新版として扱ってください」という
プロンプトだった。つまり**最新版がどれかが人の手に依存していた。**

YAML を単一の正にすると、最新版はファイルに1つしか存在しない。そこから
構成案 Markdown も pptx も生成されるので、ずれようがない。

## スライド1枚が持つもの

元のプロンプトが定義していたスライドの構造は以下だった。

```
スライド2：エグゼクティブサマリー：〜すべきである
  メインメッセージ（タイトル）
  サブタイトル
  メインメッセージ（段落）
  メインメッセージを支えるファクト
    - 事実（数値＋時点＋出典）
  ロジック（What / Why / How）
```

これを YAML のキーに対応させた。

| 元の呼び方 | YAML のキー | 備考 |
|---|---|---|
| メインメッセージ（タイトル） | `title` | |
| サブタイトル | `subtitle` | |
| メインメッセージ（段落） | `key_message` | 1スライド1つに絞る |
| 支えるファクト | `facts[]` | `claim` / `value` / `as_of` / `evidence` |
| ロジック | `logic` | `what` / `why` / `how` |
| 出典・注記 | `source` / `notes` | |

これに加えて、機械判定のために以下を足した。

| キー | なぜ足したか |
|---|---|
| `stage` | storyline のどの段か。これがあるから話の抜けと順序を検出できる |
| `prerequisites` | 何を知っている前提で話すか。技術資料の事故の大半はここ |
| `map_recall` | 全体像のどこの話か。地図を渡した後に見失わせないため |
| `figure` | 作図指示。図は生成しないので、指示だけを構造化して持つ |
| `gaps` | 既存スライドから補うべき点（改修モード用・未実装） |

## どのキーが必須かは profile が決める

**ここが設計の要。** 「出典を必ず付けろ」はコンサル提案資料のルールであって、
技術説明資料のルールではない。だからスキーマ側では必須にせず、
`profiles/*.yaml` の `required_fields` が決める。

```bash
python -m tools.profile show <profile名>
```

同じ `02-slides.yaml` でも `deck.profile` を変えると `make validate` の結果が
変わる。それが正しい挙動。

詳しくは `profiles.md` を参照。

## スライド番号を持たない

`slides[]` の並び順が番号。理由は2つ。

1. 明示番号と並び順がずれる事故が起きる
2. YAML では `no` が真偽値として解釈される（`no: 1` が `False: 1` になる）

並べ替えたいときはリストの要素を動かす。

## 数値の書き方

数値には**値・時点・出典**の3点を付ける。どれか欠けたら `confidence` を下げる。

```yaml
facts:
  - claim: "情報セキュア事業は同部門売上の約29%を占める"
    value: "29%"
    as_of: "2024年3月期"      # ★時点。これが無いと使えない
    evidence: ev-003          # research/evidence.yaml の id
```

`evidence` は `research/evidence.yaml` に実在する id でなければならない
（profile が `evidence.required: true` のとき）。「約30%」だけの数字が
スライドに載ることを機械的に防ぐための仕掛け。

## スキーマ

正確な定義は `tools/schema/slides.schema.json`。
書き方の実例は `.claude/skills/deck-logic/template.md`。
