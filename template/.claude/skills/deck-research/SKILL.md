---
name: deck-research
description: 調べるべき論点を先に提示し、承認された分だけ並列調査して出典台帳に落とすスキル。/deck-research の実行時、およびスライドに載せる事実の裏取りが必要な時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, WebSearch, WebFetch, Task, AskUserQuestion
---

# deck-research スキル

「調べて」と言われて勝手に大量に調べない。**何を調べるべきかを先に見せて、
ユーザーに選ばせてから調べる。**

## 4ラウンドのループ

```
Round N
 ① 論点分解  リサーチクエスチョン(RQ)を一覧で提示
             → ユーザーが 採用 / 却下 / 追加 を決める（★ここで必ず止まる）
 ② 並列調査  採用した RQ ごとに research-agent を並列起動
 ③ 咀嚼      evidence.yaml に構造化。値・時点・出典・confidence を付ける
             矛盾・出典の弱さ・情報の古さを自動でフラグ
 ④ 提案      「こう言える」「ここが薄い」「次はこれを調べるべき」
             → 深掘りするか次へ進むかをユーザーが決める
```

## 出力先

| ファイル | 中身 |
|---|---|
| `decks/<名前>/research/notes.md` | ラウンドごとの調査ログ（追記していく） |
| `decks/<名前>/research/evidence.yaml` | 出典台帳。`slides[].facts[].evidence` から参照される |

## この工程が必要かどうか

profile が出典を要求しているかで変わる。

```bash
python -m tools.profile show <profile名> | grep -A2 '^evidence:'
```

- `required: true`（consulting）… 必須。数値に出典が無いと `make validate` が落ちる
- `required: false`（technical / lt）… 外部仕様やベンチマークを引くときだけ

technical で自分が作ったものを説明するだけなら、この工程は飛ばしてよい。

## 数値には必ず3点セットを付ける

**値・時点・出典。** どれか1つでも欠けたら `confidence` を下げる。

「約30%」だけでは使えない。「2024年3月期の有価証券報告書 p.42 によれば約29%」
まで揃って初めてスライドに載せられる。

## 詳細ガイド

RQ の立て方、並列調査の投げ方、confidence の付け方は `./guide.md` を読むこと。
`evidence.yaml` の雛形は `./template.md` にある。
