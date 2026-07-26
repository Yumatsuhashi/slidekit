# `output/02-slides.yaml` の書き方

これが単一の正。`01-structure.md` も `deck.pptx` もここから生成される。

```yaml
# スライド番号は書かない。slides[] の並び順が番号になる。
# （YAML では `no` が真偽値として解釈されるため、キー名としても使えない）
deck:
  profile: technical            # ★これで検証ルールが決まる
  title: "デッキのタイトル"
  audience: "誰が聞くか。何を知っていて何を知らないかまで書く"
  takeaway: "持ち帰ってほしいこと。1つに絞る"
  aspect: "16:9"                # 16:9 か 4:3

slides:
  # ── 地図を渡す前のスライド ──────────────────────────────
  - stage: これは何か（一言で）      # profile の storyline と完全一致させる
    title: "1行で言い切る"
    key_message: "このスライドが言いたいこと。1つだけ"
    prerequisites: "特になし"       # technical では必須

  # ── 地図（map_stage） ───────────────────────────────────
  - stage: 全体像（構成図1枚）
    title: "全体像のタイトル"
    key_message: "..."
    prerequisites: "Python 3.12 / python-pptx 1.0 系"
    body:                           # profile の body_rules が上限を縛る
      - "主語と述語を残して短く"
      - "1 bullet に2つのことを書かない"
    figure:
      type: 構成図                  # profile の figure_map の値
      intent: "何を見せたいのか。これが無いと作図できない"
      elements: ["要素A", "要素B", "要素C"]
      emphasis: ["要素A"]
      note_for_author: "作図する人への注意。「逆流の矢印は描かない」など"

  # ── 地図より後ろ ────────────────────────────────────────
  - stage: 各コンポーネントの詳細
    title: "..."
    key_message: "..."
    prerequisites: "上の全体像"
    map_recall: "全体像の『要素A』の話"   # ★technical では必須
    body:
      - "..."
    code:                           # code_block_allowed: true の profile のみ
      lang: python
      content: |
        def build(deck):
            ...
      caption: "抜粋"
```

## consulting profile のとき追加で要るもの

```yaml
  - stage: エグゼクティブサマリー（結論を全部言う）
    title: "A社はB社対比で収益性が高い"     # 体言止め禁止・言い切る
    subtitle: "セグメント別に見ると差が明確である"   # 必須
    key_message: "..."
    facts:                                  # 必須
      - claim: "情報セキュア事業は同部門売上の約29%"
        value: "29%"
        as_of: "2024年3月期"                # 時点を必ず書く
        evidence: ev-003                    # research/evidence.yaml の id
    logic:                                  # 必須
      what: "..."
      why: "..."
      how: "..."
    source: "有価証券報告書 2024年3月期 p.42"   # 必須
    notes: "連結ベース"                        # 必須
```

`evidence` は `research/evidence.yaml` に実在する id でないと ERROR になる。

```yaml
# research/evidence.yaml
- id: ev-003
  claim: "情報セキュア事業は同部門売上の約29%"
  value: "29%"
  as_of: "2024年3月期"
  type: web            # web | excel | pdf | interview | estimate
  source: "有価証券報告書 2024年3月期 p.42"
  url: "https://..."
  confidence: high     # high | medium | low
  retrieved_at: 2026-07-26
```

## 書いたら必ず

```bash
make validate DECK=<デッキ名>    # ERROR が 0 になるまで直す
make structure DECK=<デッキ名>   # 01-structure.md を生成してユーザーに見せる
```
