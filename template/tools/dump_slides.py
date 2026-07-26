"""02-slides.yaml を機械的に Markdown の表にする。

## これは何のためにあるのか

`output/01-structure.md`（人がレビューする構成案）は **Claude が
`instructions/03-output.md` の指定に従って書く**。つまり Claude の文章が入る。

このモジュールが出す `output/00-dump.md` は **YAML をそのまま写しただけ**で、
作文が一切入らない。両方を見比べれば「Claude が勝手に内容を足していないか」を
確かめられる。

だから、ここで整形の工夫をしてはいけない。要約も並べ替えも解釈もしない。
書かれているものを書かれているまま出す。

CLI:
    python -m tools.dump_slides decks/20260726-my-deck
    python -m tools.dump_slides decks/... --stdout
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

from tools.validate_slides import SLIDES_RELPATH, ValidationError

DUMP_RELPATH = Path("output") / "00-dump.md"

#: 一覧表に出す列の順。ここに無いキーは「全フィールド」側にだけ出る。
_OVERVIEW_KEYS = ["stage", "section", "title", "key_message"]


def _inline(value: Any) -> str:
    """表のセルに入れられる形にする。改行とパイプだけ潰す。要約はしない。"""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return " / ".join(_inline(v) for v in value)
    if isinstance(value, dict):
        return " ".join(f"{k}={_inline(v)}" for k, v in value.items())
    return str(value).replace("\n", " ⏎ ").replace("|", "\\|")


def _field_lines(value: Any, indent: int = 0) -> list[str]:
    """値を階層のまま箇条書きにする。切り詰めない。"""
    pad = "  " * indent
    if isinstance(value, list):
        lines = []
        for item in value:
            if isinstance(item, dict | list):
                lines.append(f"{pad}-")
                lines += _field_lines(item, indent + 1)
            else:
                lines.append(f"{pad}- {item}")
        return lines
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if isinstance(item, dict | list):
                lines.append(f"{pad}- **{key}**:")
                lines += _field_lines(item, indent + 1)
            else:
                lines.append(f"{pad}- **{key}**: {item}")
        return lines
    text = str(value)
    if "\n" in text:
        return [f"{pad}  {line}" for line in text.splitlines()]
    return [f"{pad}{text}"]


def dump_deck(deck_dir: Path) -> str:
    slides_path = deck_dir / SLIDES_RELPATH
    if not slides_path.is_file():
        raise ValidationError(f"スライド定義がありません: {slides_path}")

    data = yaml.safe_load(slides_path.read_text(encoding="utf-8")) or {}
    deck = data.get("deck") or {}
    slides = data.get("slides") or []

    lines = [
        "# 02-slides.yaml の機械ダンプ",
        "",
        "> このファイルは `02-slides.yaml` から機械的に生成しています。",
        "> **作文は一切入っていません。**",
        ">",
        "> `01-structure.md` の内容がここと食い違っていたら、それは Claude が",
        "> 足したものです。見比べる用のファイルです。",
        "",
        f"スライド {len(slides)} 枚",
        "",
        "## deck",
        "",
        "| キー | 値 |",
        "|---|---|",
    ]
    for key, value in deck.items():
        lines.append(f"| {key} | {_inline(value)} |")
    lines.append("")

    # ── 一覧 ──
    present = [k for k in _OVERVIEW_KEYS if any(s.get(k) for s in slides)]
    lines += ["## 一覧", "", "| # | " + " | ".join(present) + " |"]
    lines.append("|---|" + "|".join(["---"] * len(present)) + "|")
    for index, slide in enumerate(slides, start=1):
        row = [_inline(slide.get(k)) for k in present]
        lines.append(f"| {index} | " + " | ".join(row) + " |")
    lines.append("")

    # ── 全フィールド ──
    lines += ["## 全フィールド", ""]
    for index, slide in enumerate(slides, start=1):
        lines.append(f"### スライド {index}")
        lines.append("")
        for key, value in slide.items():
            if isinstance(value, dict | list):
                lines.append(f"- **{key}**:")
                lines += [f"  {line}" for line in _field_lines(value)]
            else:
                text = str(value)
                if "\n" in text:
                    lines.append(f"- **{key}**:")
                    lines += [f"  {line}" for line in text.splitlines()]
                else:
                    lines.append(f"- **{key}**: {text}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.dump_slides",
        description="02-slides.yaml を機械的に Markdown にする（作文ゼロ・照合用）",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("--stdout", action="store_true", help="ファイルに書かず標準出力へ")
    args = parser.parse_args(argv)

    try:
        text = dump_deck(args.deck_dir)
    except ValidationError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2

    if args.stdout:
        print(text)
        return 0

    out = args.deck_dir / DUMP_RELPATH
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"書き出しました: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
