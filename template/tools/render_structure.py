"""02-slides.yaml から 01-structure.md を生成する。

出力は docs/deliverable-spec.md（元は slide_prompt/4_output.md）の 6-1〜6-5 に
対応する。人がレビューするための読み物であって、これを直しても意味はない。
直すのは常に 02-slides.yaml のほう。

表の列は profile が持つフィールドに合わせて増減する。technical なら前提と
地図の再掲、consulting なら出典と注記の列が出る。

CLI:
    python -m tools.render_structure decks/20260726-my-deck
    python -m tools.render_structure decks/... --stdout
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from tools.profile import ProfileError, load_profile
from tools.validate_slides import SLIDES_RELPATH, ValidationError

STRUCTURE_RELPATH = Path("output") / "01-structure.md"

#: 表に出しうる列。(フィールド名, 見出し, 値の取り出し方) の順。
#: profile が required/optional に挙げているものだけが実際に出る。
_OPTIONAL_COLUMNS: list[tuple[str, str]] = [
    ("section", "セクション"),
    ("prerequisites", "前提"),
    ("map_recall", "地図の再掲"),
    ("subtitle", "サブタイトル"),
    ("source", "出典"),
    ("notes", "注記"),
    ("gaps", "補うべき点"),
]


def _cell(value: Any) -> str:
    """Markdown の表に入れられる形にする。改行とパイプを潰す。"""
    if value is None:
        return "—"
    if isinstance(value, list):
        value = " / ".join(str(v) for v in value)
    text = str(value).replace("\n", " ").replace("|", "\\|").strip()
    return text or "—"


def _truncate(text: str, limit: int = 40) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _figure_summary(slide: dict[str, Any]) -> str:
    figure = slide.get("figure")
    if not figure:
        return "—"
    parts = [str(figure.get("type", "図"))]
    data = figure.get("data") or {}
    ref = "!".join(
        str(data[key]) for key in ("file", "sheet", "range") if data.get(key)
    )
    if ref:
        parts.append(ref)
    return " / ".join(parts)


def _active_columns(
    slides: list[dict[str, Any]], profile: dict[str, Any]
) -> list[tuple[str, str]]:
    """profile が知っていて、かつ実際に値が入っている列だけを返す。

    profile が許すだけで全行空の列を出すと、表が「—」だらけになって読めない。
    """
    known = set(profile["required_fields"]) | set(profile["optional_fields"])
    return [
        (field, label)
        for field, label in _OPTIONAL_COLUMNS
        if field in known and any(slide.get(field) for slide in slides)
    ]


# ── 各セクション ──────────────────────────────────────────────


def _render_header(deck: dict[str, Any], profile: dict[str, Any], count: int) -> list[str]:
    lines = [
        f"# 構成案: {deck.get('title', '(無題)')}",
        "",
        "> このファイルは `02-slides.yaml` から生成しています。",
        "> ここを直しても次回の `make structure` で上書きされます。直すのは YAML のほうです。",
        "",
        f"- profile: `{profile['name']}`（{profile['display_name']}）",
    ]
    if deck.get("audience"):
        lines.append(f"- 聞き手: {deck['audience']}")
    if deck.get("takeaway"):
        lines.append(f"- 持ち帰り: {deck['takeaway']}")
    lines.append(f"- スライド: {count} 枚")
    lines.append(f"- 生成: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    return lines


def _render_table(
    slides: list[dict[str, Any]], profile: dict[str, Any]
) -> list[str]:
    columns = _active_columns(slides, profile)
    headers = ["#", "段", "タイトル", "キーメッセージ"]
    if any(slide.get("figure") for slide in slides):
        headers.append("図")
        show_figure = True
    else:
        show_figure = False
    headers += [label for _, label in columns]

    lines = ["## 1. スライド構成", ""]
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("|" + "|".join(["---"] * len(headers)) + "|")

    for index, slide in enumerate(slides, start=1):
        row = [
            str(index),
            _cell(slide.get("stage")),
            _cell(slide.get("title")),
            _truncate(_cell(slide.get("key_message")), 50),
        ]
        if show_figure:
            row.append(_figure_summary(slide))
        row += [_truncate(_cell(slide.get(field)), 40) for field, _ in columns]
        lines.append("| " + " | ".join(row) + " |")

    lines.append("")
    return lines


def _render_storyline(slides: list[dict[str, Any]], profile: dict[str, Any]) -> list[str]:
    storyline = profile["storyline"]
    if not storyline:
        return []

    lines = [
        "## 2. storyline の充足状況",
        "",
        "使われていない段は、話が飛んでいる候補です。意図的に省いたのなら無視してください。",
        "",
    ]
    for stage in storyline:
        numbers = [
            str(i) for i, s in enumerate(slides, start=1) if s.get("stage") == stage
        ]
        if numbers:
            lines.append(f"- ✅ {stage} → スライド {', '.join(numbers)}")
        else:
            lines.append(f"- ❌ {stage} → **未使用**")
    lines.append("")
    return lines


def _render_titles(slides: list[dict[str, Any]]) -> list[str]:
    lines = ["## 3. タイトル一覧", "", "通しで読んで、これだけで話が通るかを確認してください。", ""]
    for index, slide in enumerate(slides, start=1):
        lines.append(f"{index}. {slide.get('title', '(無題)')}")
    lines.append("")
    return lines


def _render_bodies(slides: list[dict[str, Any]], profile: dict[str, Any]) -> list[str]:
    rules = profile["body_rules"]
    limit = rules.get("max_bullets")
    note = f"（上限 {limit} 本）" if limit else ""

    lines = ["## 4. 本文案", "", f"そのままスライドに貼れる形にしています{note}。", ""]
    for index, slide in enumerate(slides, start=1):
        lines.append(f"### スライド {index}: {slide.get('title', '(無題)')}")
        lines.append("")
        if slide.get("key_message"):
            lines.append(f"**{slide['key_message']}**")
            lines.append("")
        for bullet in slide.get("body") or []:
            lines.append(f"- {bullet}")
        if not slide.get("body"):
            lines.append("*(本文なし)*")
        code = slide.get("code")
        if code:
            lines.append("")
            lines.append(f"```{code.get('lang', '')}")
            lines.append(str(code.get("content", "")).rstrip())
            lines.append("```")
            if code.get("caption"):
                lines.append(f"*{code['caption']}*")
        lines.append("")
    return lines


def _render_figures(slides: list[dict[str, Any]]) -> list[str]:
    entries = [
        (index, slide["figure"])
        for index, slide in enumerate(slides, start=1)
        if slide.get("figure")
    ]
    if not entries:
        return []

    lines = [
        "## 5. 作図指示",
        "",
        "pptx には枠と指示だけが入ります。PowerPoint で枠を差し替えてください。",
        "",
    ]
    for index, figure in entries:
        lines.append(f"### スライド {index}: {figure.get('type', '図')}")
        lines.append("")
        for key, label in [
            ("intent", "狙い"),
            ("x_axis", "横軸"),
            ("y_axis", "縦軸"),
            ("elements", "要素"),
            ("emphasis", "強調"),
            ("palette", "配色"),
            ("ref_page", "参考"),
            ("note_for_author", "作図メモ"),
        ]:
            if figure.get(key):
                lines.append(f"- **{label}**: {_cell(figure[key])}")
        data = figure.get("data") or {}
        if data:
            ref = "!".join(
                str(data[k]) for k in ("file", "sheet", "range") if data.get(k)
            )
            if ref:
                lines.append(f"- **データ**: `{ref}`")
            if data.get("assumptions"):
                lines.append(f"- **計算前提**: {data['assumptions']}")
        lines.append("")
    return lines


# ── まとめ役 ──────────────────────────────────────────────────


def render_structure(deck_dir: Path, profiles_dir: Path | None = None) -> str:
    """デッキから構成案 Markdown を組み立てて返す。"""
    slides_path = deck_dir / SLIDES_RELPATH
    if not slides_path.is_file():
        raise ValidationError(f"スライド定義がありません: {slides_path}")

    data = yaml.safe_load(slides_path.read_text(encoding="utf-8")) or {}
    deck = data.get("deck") or {}
    slides = data.get("slides") or []

    profile_name = deck.get("profile")
    if not profile_name:
        raise ValidationError("deck.profile が指定されていません")
    profile = load_profile(profile_name, profiles_dir)

    lines: list[str] = []
    lines += _render_header(deck, profile, len(slides))
    lines += _render_table(slides, profile)
    lines += _render_storyline(slides, profile)
    lines += _render_titles(slides)
    lines += _render_bodies(slides, profile)
    lines += _render_figures(slides)

    return "\n".join(lines).rstrip() + "\n"


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.render_structure",
        description="02-slides.yaml から 01-structure.md を生成する",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument(
        "--stdout", action="store_true", help="ファイルに書かず標準出力に出す"
    )
    parser.add_argument("--profiles-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        text = render_structure(args.deck_dir, args.profiles_dir)
    except (ValidationError, ProfileError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2

    if args.stdout:
        print(text)
        return 0

    out_path = args.deck_dir / STRUCTURE_RELPATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(f"書き出しました: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
