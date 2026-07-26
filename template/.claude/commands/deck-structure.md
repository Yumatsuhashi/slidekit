---
description: 合意した構成を 02-slides.yaml に落とし、01-structure.md を生成する
---

`Skill('deck-logic')` を読み込んで、構成を機械可読にします。

対象デッキ: $ARGUMENTS

## 前提

`brief/02-outline.md` がユーザーと合意済みであること。
合意していないなら `/deck-outline` に戻る。

## ステップ1: profile の必須フィールドを確認する

```bash
python -m tools.profile show <profile名>
```

`required_fields` と `body_rules` と `storyline` を確認する。**決め打ちしない。**

## ステップ2: 02-slides.yaml を書く

雛形は `Skill('deck-logic')` の `template.md`。

守ること:
- **スライド番号は書かない。** 並び順が番号（YAML では `no` が真偽値になる）
- **`stage` を必ず付ける。** profile の `storyline` と文字列が完全一致していること
- profile の `required_fields` を全部埋める
- `body_rules` の上限を守る。入らないならフォントを縮めるのではなく本文を削る
- `map_recall`（technical）や `facts`/`source`/`notes`（consulting）を忘れない

## ステップ3: 検証する（ERROR が 0 になるまで）

```bash
make validate DECK=<デッキ名>
```

**ERROR が出た状態で報告しない。** 直してから次へ。

WARNING は残してよいが、内容を読んで報告に含めること。特に:
- `storyline_gap` … 段が抜けている。意図的かどうか判断する
- `storyline_unordered` … 話が行き来している
- `title_not_assertive` … 体言止めの疑い（推定なので誤検出もある）

## ステップ4: 構成案を生成して見せる

```bash
make structure DECK=<デッキ名>
```

`output/01-structure.md` をユーザーに見てもらう。**これが「スライド論理」の
閲覧用の形。** ここで違和感が出たら YAML に戻る。

## ステップ5: 記録

`tasklist.md` の `/deck-structure` を `[x]` に。

## 完了条件

- [ ] `output/02-slides.yaml` がある
- [ ] 全スライドに `stage` がある
- [ ] `make validate` の ERROR が 0
- [ ] WARNING の内容を報告した
- [ ] `output/01-structure.md` を生成してユーザーに見せた
