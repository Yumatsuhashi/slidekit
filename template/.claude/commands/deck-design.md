---
description: 見た目の設定を見て、直す箇所を提案する（任意。直すのは人）
---

`Skill('deck-design')` を読み込みます。

対象デッキ: $ARGUMENTS

## このコマンドの立場

**設定は書き換えません。提案するだけです。**

フォント・色・座標は `instructions/02-format.md` の yaml ブロックにあります。
あそこはあなたのものなので、Claude は読むだけです。

## ステップ1: いまの設定を見せる

`instructions/02-format.md` の yaml ブロックを読み、実際に使われている値を示す。
ブロックが無ければ既定値が使われていることを伝える。

## ステップ2: お手本と見比べる

`references/exemplar/` に PNG があれば **Read で見る**。無ければ「お手本が
置かれていません」と言う。**無いものをあるかのように扱わない。**

`references/master.pptx` があれば座標を読み取る。

```bash
python - <<'PY'
from pptx import Presentation
p = Presentation("references/master.pptx")
print(f"{p.slide_width.cm:.2f} x {p.slide_height.cm:.2f} cm")
for layout in p.slide_masters[0].slide_layouts:
    print(f"\n[{layout.name}]")
    for ph in layout.placeholders:
        print(f"  {ph.placeholder_format.type} "
              f"({ph.left.cm:.2f}, {ph.top.cm:.2f}) "
              f"{ph.width.cm:.2f}x{ph.height.cm:.2f}")
PY
```

**レイアウト継承は未実装です。** 読み取った座標は人が `02-format.md` に
書き写す運用になります。

## ステップ3: 提案する

```
instructions/02-format.md の layout をこう変えるとお手本に近づきます。

  title.y:  1.6  →  2.1     お手本はタイトルが少し下にあります
  margin_left: 2.0 → 2.5    お手本の左余白のほうが広いです

該当箇所はこの yaml ブロックです:

  layout:
    margin_left: 2.0     ← ここ
    title: { y: 1.6, h: 1.9 }   ← ここ

直したら make deck-build と make deck-lint を両方走らせてください。
片方だけでは検証になりません（設定を変えると lint の期待値も変わるので）。
```

## ステップ4: 目視を依頼する

私は pptx の見た目を画像で確認できません。開いて確かめてもらう必要があります。

## 完了条件

- [ ] いまの設定値を示した
- [ ] お手本を見た（無ければ無いと言った）
- [ ] 変更箇所を「どのキーをどう変えるか」で提案した
- [ ] **`instructions/` を書き換えていない**
- [ ] 目視確認を依頼した
