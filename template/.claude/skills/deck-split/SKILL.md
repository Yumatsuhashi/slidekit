---
name: deck-split
description: 資料をスライド1枚ずつに割って 02-slides.yaml を書くスキル。資料の見出しと画像記法をそのまま引き継ぐ。/deck-split の実行時、および「スライドに分けて」と言われた時に使用。
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
---

# deck-split スキル

資料を意味のかたまりに割り、`output/02-slides.yaml` を書く。

## 一番大事な原則

**資料の言葉をそのまま使う。言い換えない。**

割るのはあなたの仕事だが、書くのはユーザーの仕事。資料に書かれている文を
別の言い方に直すと、本人が話せなくなる。

## 前提条件

- `decks/<名前>/input/` に資料があること
- `brief/01-brief.md` に聞き手が書かれていること（無ければ `/deck-brief` へ）

## 出力先

`decks/<名前>/output/02-slides.yaml`

書いたら必ず走らせる。

```bash
make validate DECK=<デッキ名>
make dump     DECK=<デッキ名>
```

`make dump` が出す `00-dump.md` は YAML をそのまま写したもの。
**ユーザーが「勝手に内容を足していないか」を照合するために使う。**

## 割る基準

| 分ける | 分けない |
|---|---|
| 言いたいことが2つある | 同じ主張の言い換え |
| `rules` の上限を超える情報量 | 上限内に収まる |
| 「〜だが、一方で」で繋がっている | 単なる列挙 |
| コードブロックが2つ以上 | 1つ |

上限は `instructions/02-format.md` の `rules:` にある。決め打ちしない。

## `stage` は資料の見出しをそのまま使う

**型は無い。** 決められた段に当てはめる必要はない。資料の `## 見出し` を
そのまま `stage` に入れる。同じ見出しから2枚できたら、2枚とも同じ `stage` でよい。

## 画像は資料の記法から拾う

資料に `![](figures/vm-vs-container.png)` と書かれていたら、その記法が
置かれているかたまりのスライドに紐づける。

```yaml
    image:
      path: input/figures/vm-vs-container.png   # デッキ基準の相対パス
      position: right                            # right | below | full
      caption: "VM とコンテナの違い"
```

**ファイルが無くても書く。** 生成時に枠にフォールバックして警告が出るだけで、
止まらない。まだ用意していない画像があるのは普通のこと。

## 詳細ガイド

割る手順と、判断に迷ったときの扱いは `./guide.md` を読むこと。
