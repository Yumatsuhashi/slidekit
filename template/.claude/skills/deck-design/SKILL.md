---
name: deck-design
description: 参考資料のお手本に色・フォント・座標を寄せ、design-tokens.yaml と作図指示をまとめるスキル。/deck-design の実行時、および見た目を調整したい時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob
---

# deck-design スキル

見た目のルールを `references/design-tokens.yaml` の1箇所に集める。
スライドごとに位置や色をずらせる余地は作らない。**全ページで同じ位置に同じ部品が
あること**が、資料が整って見える理由のほぼ全てだから。

## 前提条件

- `output/02-slides.yaml` があること

## 入力になるもの

| どこ | 何 |
|---|---|
| `references/exemplar/` | お手本デッキ。**PNG があれば Read で直接見られる** |
| `references/master.pptx` | スライドマスター（あれば） |
| profile の `tokens` | フォントサイズの既定値 |

## 出力先

| ファイル | 中身 |
|---|---|
| `references/design-tokens.yaml` | 色・フォント・座標。プロジェクト共通 |
| `output/03-design.md` | 作図指示のまとめ（`/deck-figure` と共同） |

## token の優先順位

```
tools/tokens.py の DEFAULT_TOKENS
  ↓ 上書き
profile の tokens（profiles/<name>.yaml）
  ↓ 上書き
references/design-tokens.yaml     ← ここを書けば必ず勝つ
```

## いまの制約（勝手に直そうとしないこと）

- **`references/master.pptx` があってもレイアウト継承は未実装。** token から
  ゼロ生成する。master を置くと `build_pptx.py` が注意を出すが、動作はする
- **私は生成された pptx の見た目を画像で確認できない**（LibreOffice 非同梱）。
  座標を変えたら、ユーザーに開いて確認してもらうこと
- **メイリオ UI は Windows フォント。** pptx にフォント名を書くこと自体は正しく、
  Windows の PowerPoint では正しく出る。macOS では代替表示になる

## 詳細ガイド

お手本からの読み取り方、token の決め方は `./guide.md` を読むこと。
