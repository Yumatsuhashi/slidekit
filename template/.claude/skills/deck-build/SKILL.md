---
name: deck-build
description: 02-slides.yaml から deck.pptx を生成し、失敗したら原因を切り分けるスキル。/deck-build の実行時に使用。
allowed-tools: Read, Edit, Bash, Glob
---

# deck-build スキル

判断の要らない機械作業。**途中でユーザーに聞かず完走する。**

## 手順

```bash
make validate   DECK=<デッキ名>    # 1. 先に検証。ERROR があれば止まる
make structure  DECK=<デッキ名>    # 2. 01-structure.md を更新
make deck-build DECK=<デッキ名>    # 3. deck.pptx を生成
make deck-lint  DECK=<デッキ名>    # 4. 生成物を検査
```

`make validate` が ERROR を出したら pptx を作らない。壊れた入力から作った pptx は
直すより作り直すほうが早い。

## エラーの切り分け

| 症状 | 原因 | 対処 |
|---|---|---|
| `必須フィールド 'X' が空です` | profile が要求している | YAML に足す。profile 側が間違っているなら profile を直す |
| `stage 'X' は storyline にありません` | 文字列の不一致 | `python -m tools.profile show <name>` で正しい段名を確認して合わせる |
| `map_recall がありません` | 地図より後ろのスライド | 「全体像のどこの話か」を1行足す |
| `出典 ID 'X' が…ありません` | evidence.yaml 未登録 | `/deck-research` で登録するか、id の綴りを直す |
| `bullet が N 本あります` | body_rules 超過 | 減らす。スライドを分ける。フォントを縮めて逃げない |
| `aspect は…のいずれかです` | 16:9 / 4:3 以外 | どちらかにする |

## 直してよい範囲

- YAML の書式ミス、綴り違い、必須フィールドの追加 → **直してよい**
- 本文を削る、スライドを分ける → **ユーザーに聞く**（内容の判断が入るため）

## 生成後に必ず伝えること

- 図の枠は差し替えが必要であること（`make deck-lint` が一覧を出す）
- **私は pptx の見た目を確認できない**こと。開いて見てほしいこと

```
decks/<名前>/output/deck.pptx を生成しました。

図の枠が2枚（スライド2・5）残っています。PowerPoint で差し替えてください。
なお私は見た目を画像で確認できないので、余白や文字サイズが実際に読めるかは
開いて確かめてもらえると助かります。
```
