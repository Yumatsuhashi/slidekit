# `research/evidence.yaml` の書き方

`slides[].facts[].evidence` から `id` で参照される。profile が
`evidence.required: true` のとき、解決できない id があると `make validate` が落ちる。

```yaml
# 出典台帳。1エントリ = 1つの検証可能な事実。
# 主張ごとに分ける。1エントリに複数の数値を詰め込まない。

- id: ev-001                    # 短く一意に。ev-001 形式で通す
  claim: "情報セキュア事業は同部門売上の約29%を占める"
  value: "29%"                  # 数値そのもの。無ければ null
  as_of: "2024年3月期"           # ★時点。これが無いと使えない
  type: web                     # web | excel | pdf | interview | estimate
  source: "有価証券報告書 2024年3月期 p.42"
  url: "https://example.com/..."
  confidence: high              # high | medium | low
  retrieved_at: 2026-07-26

# Excel から取った数値は、シートとセルまで書く
- id: ev-002
  claim: "セグメント別売上の内訳"
  value: null
  as_of: "2024年3月期"
  type: excel
  source: "input/財務.xlsx"
  excel:
    file: input/財務.xlsx
    sheet: Summary
    cell: D12
  confidence: high
  retrieved_at: 2026-07-26

# 自分で測ったものも一次資料として high でよい。測り方を source に書く
- id: ev-003
  claim: "7枚のデッキの生成に 0.4 秒かかる"
  value: "0.4s"
  as_of: "2026-07-26"
  type: interview
  source: "手元の M2 Mac で make deck-build を10回実行した中央値"
  confidence: high
  retrieved_at: 2026-07-26

# 二次情報しか無いものは medium 以下にする。断定しない
- id: ev-004
  claim: "Meiryo UI は macOS でヒラギノ角ゴシックに代替される"
  value: null
  as_of: "2026-07"
  type: web
  source: "複数のブログ記事が一致。公式の記述は見つからず"
  confidence: medium
  retrieved_at: 2026-07-26
```

## 書くときの決まり

- **`as_of` を空にしない。** 時点の無い数値はスライドに載せられない
- **迷ったら `confidence` を下げる。** 高く付けて後で覆るほうが痛い
- **1エントリ1主張。** 「売上は29%で、営業利益は12%」は2エントリに分ける
- **id は使い回さない。** 内容が変わったら新しい id を振る

---

# `research/notes.md` の書き方

```markdown
# 調査ログ

ラウンド単位で追記する。上書きしない。
「なぜこの結論になったか」を後から辿るためのもの。

---

## Round 1 (2026-07-26)

### 採用した RQ
- RQ1 {論点}
- RQ2 {論点}

### 却下した RQ
- RQ3 {論点}（{却下した理由}）

### 分かったこと
- **RQ1**: {結論}（confidence: {high} / {出典}）
- **RQ2**: {結論}（confidence: {medium} / {出典}）

### 構成への影響
- {何枚目がどう変わるか}

### 残った疑問
- {次のラウンドで調べる候補、または諦めた理由}
```
