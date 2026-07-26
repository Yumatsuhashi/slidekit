"""slidekit のツール群。

スライドの論理（`output/02-slides.yaml`）を単一の正として、そこから
`00-dump.md` と `deck.pptx` を生成し、生成物を読み戻して検査する。

**検証ルールはここに書かない。** フォント・数値の上限・必須フィールドは
`instructions/02-format.md` の yaml ブロックから読む。あそこは人の持ち物で、
ツールが勝手に決めてよいものではない。

| モジュール | 役割 |
|---|---|
| `tokens` | 設定の読み込み（`instructions/02-format.md` の yaml ブロック） |
| `validate_slides` | 生成できる形か ＋ 人が弾くと決めた数値 |
| `dump_slides` | YAML をそのまま Markdown に（作文ゼロ・照合用） |
| `build_pptx` | pptx を生成（画像を実際に埋め込む） |
| `lint_deck` | 生成物を読み戻して検査 |
"""
