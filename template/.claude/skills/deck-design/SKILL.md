---
name: deck-design
description: 見た目の設定を読み、お手本と見比べて直す箇所を提案するスキル。設定は書き換えない。/deck-design の実行時、および「見た目を調整したい」と言われた時に使用。
allowed-tools: Read, Bash, Glob
---

# deck-design スキル

**設定を書き換えない。提案するだけ。**

フォント・色・座標は `instructions/02-format.md` の yaml ブロックにある。
あれは人のものなので、Claude は読むだけ。

## 設定はどこにあるか

```
instructions/02-format.md   の ```yaml ブロック   ← ここ1箇所だけ
decks/<名前>/instructions.md の ```yaml ブロック   ← デッキ固有。あれば優先
```

**別の設定ファイルは無い。** `design-tokens.yaml` は廃止した。

読み込みの優先順位は「既定値 → `02-format.md` → デッキ固有」。
実際に効いている値は次で確認できる。

```bash
python -c "
from pathlib import Path
from tools.tokens import load_settings, find_project_root
s = load_settings(find_project_root(Path('.')))
print(s.font); print(s.layout); print(s.rules)
for n in s.notes: print('!', n)
"
```

## 提案の書き方

「どのキーをどう変えるか」まで書く。「余白を広くしましょう」では人が直せない。

```
  margin_left: 2.0  →  2.5
```

## いまの制約（勝手に直そうとしないこと）

- **`references/master.pptx` があってもレイアウト継承は未実装。** 座標は人が
  `02-format.md` に書き写す
- **私は pptx の見た目を画像で確認できない**（LibreOffice 非同梱）。
  座標の提案をしたら、必ず目視確認を依頼する
- **メイリオ UI は Windows フォント。** pptx にフォント名を書くこと自体は正しく、
  Windows の PowerPoint では正しく出る。macOS では代替表示になる

## 設定を変えたあと

`make deck-build` と `make deck-lint` を**両方**走らせる。
設定を変えると lint の期待値も変わるので、片方だけでは検証にならない。

## 詳細ガイド

お手本からの読み取り方は `./guide.md` を読むこと。
