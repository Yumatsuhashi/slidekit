"""02-slides.yaml から deck.pptx を生成する。

図は生成しない。図の位置には枠を置き、その中に作図指示を書き込む。人が
PowerPoint で枠ごと差し替える前提（決定済みの方針。Mermaid もネイティブ図形も
入れない）。

すべてのページで同じ座標に同じ部品を置くことを保証するのがこのモジュールの
仕事。位置をスライドごとにずらす余地は意図的に作っていない。

master あり経路（references/master.pptx のレイアウトを継承する）は未実装。
master が手に入ってから足す。それまでは tokens からゼロ生成する。

CLI:
    python -m tools.build_pptx decks/20260726-my-deck
    python -m tools.build_pptx decks/... -o /tmp/out.pptx
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Cm, Pt

from tools.profile import ProfileError, load_profile
from tools.tokens import clamp_pt, find_project_root, resolve_tokens
from tools.validate_slides import SLIDES_RELPATH, ValidationError

DECK_RELPATH = Path("output") / "deck.pptx"

#: 16:9 と 4:3 のスライド寸法（cm）。高さは共通。
SLIDE_SIZES = {
    "16:9": (33.867, 19.05),
    "4:3": (25.4, 19.05),
}

MASTER_RELPATH = Path("references") / "master.pptx"


# ── 低レベルの描画ヘルパ ──────────────────────────────────────


def _set_run_font(
    run,
    family: str,
    size_pt: float,
    color: str,
    bold: bool = False,
) -> None:
    """run にフォントを当てる。日本語が化けないよう ea も明示する。

    python-pptx が設定するのは a:latin（欧文）だけなので、それだけだと
    PowerPoint が日本語部分に別のフォントを当ててしまう。
    """
    font = run.font
    font.name = family
    font.size = Pt(size_pt)
    font.bold = bold
    font.color.rgb = RGBColor.from_string(color)

    rPr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        element = rPr.find(qn(tag))
        if element is None:
            element = rPr.makeelement(qn(tag), {})
            latin = rPr.find(qn("a:latin"))
            if latin is not None:
                latin.addnext(element)
            else:
                rPr.append(element)
        element.set("typeface", family)


def _add_textbox(
    slide,
    *,
    x: float,
    y: float,
    w: float,
    h: float,
    anchor=MSO_ANCHOR.TOP,
) -> Any:
    box = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = 0
    frame.margin_right = 0
    frame.margin_top = 0
    frame.margin_bottom = 0
    return box


def _write_lines(
    box,
    lines: list[str],
    *,
    family: str,
    size_pt: float,
    color: str,
    bold: bool = False,
    bullet: bool = False,
    align=PP_ALIGN.LEFT,
    space_after_pt: float = 6,
) -> None:
    frame = box.text_frame
    frame.clear()
    for index, text in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(space_after_pt)
        run = paragraph.add_run()
        run.text = ("・" + text) if bullet else text
        _set_run_font(run, family, size_pt, color, bold=bold)


# ── 各部品 ────────────────────────────────────────────────────


def _content_width(slide_w: float, layout: dict[str, Any]) -> float:
    return slide_w - layout["margin_left"] - layout["margin_right"]


def _draw_section_label(slide, text: str, geom: dict[str, Any], tokens) -> None:
    box = _add_textbox(
        slide,
        x=geom["left"],
        y=tokens["layout"]["section_label"]["y"],
        w=geom["width"],
        h=tokens["layout"]["section_label"]["h"],
    )
    _write_lines(
        box,
        [text],
        family=tokens["font"]["family"],
        size_pt=clamp_pt(tokens["font"]["note_pt"], tokens),
        color=tokens["colors"]["muted"],
    )


def _draw_title(slide, text: str, geom: dict[str, Any], tokens) -> None:
    box = _add_textbox(
        slide,
        x=geom["left"],
        y=tokens["layout"]["title"]["y"],
        w=geom["width"],
        h=tokens["layout"]["title"]["h"],
    )
    _write_lines(
        box,
        [text],
        family=tokens["font"]["family"],
        size_pt=tokens["font"]["title_pt"],
        color=tokens["colors"]["text"],
        bold=True,
    )


def _draw_subhead(slide, text: str, geom: dict[str, Any], tokens) -> None:
    """サブタイトル、または technical の「全体像のどこの話か」の再掲。"""
    box = _add_textbox(
        slide,
        x=geom["left"],
        y=tokens["layout"]["map_recall"]["y"],
        w=geom["width"],
        h=tokens["layout"]["map_recall"]["h"],
    )
    _write_lines(
        box,
        [text],
        family=tokens["font"]["family"],
        size_pt=clamp_pt(tokens["font"]["subtitle_pt"], tokens),
        color=tokens["colors"]["accent"],
    )


def _draw_body(slide, slide_data, region: dict[str, float], tokens) -> None:
    lines = list(slide_data.get("body") or [])
    code = slide_data.get("code")

    box = _add_textbox(
        slide, x=region["x"], y=region["y"], w=region["w"], h=region["h"]
    )
    _write_lines(
        box,
        lines,
        family=tokens["font"]["family"],
        size_pt=tokens["font"]["body_pt"],
        color=tokens["colors"]["text"],
        bullet=True,
        space_after_pt=10,
    )

    if not code:
        return

    # コードは本文の下に等幅で置く
    code_y = region["y"] + min(len(lines) * 1.2 + 0.6, region["h"] - 2.0)
    code_box = _add_textbox(
        slide,
        x=region["x"],
        y=code_y,
        w=region["w"],
        h=region["y"] + region["h"] - code_y,
    )
    _write_lines(
        code_box,
        str(code.get("content", "")).splitlines() or [""],
        family="Consolas",
        size_pt=clamp_pt(tokens["font"]["body_pt"] - 4, tokens),
        color=tokens["colors"]["text"],
        space_after_pt=0,
    )


def _figure_instructions(figure: dict[str, Any]) -> list[str]:
    """枠に埋め込む作図指示。ここを読めば人が図を描けること。"""
    lines = [f"［{figure.get('type', '図')}をここに作成］", ""]
    for key, label in [
        ("intent", "狙い"),
        ("x_axis", "横軸"),
        ("y_axis", "縦軸"),
        ("elements", "要素"),
        ("emphasis", "強調"),
        ("ref_page", "参考"),
    ]:
        value = figure.get(key)
        if not value:
            continue
        if isinstance(value, list):
            value = " / ".join(str(v) for v in value)
        lines.append(f"{label}: {value}")

    data = figure.get("data") or {}
    ref = "!".join(str(data[k]) for k in ("file", "sheet", "range") if data.get(k))
    if ref:
        lines.append(f"データ: {ref}")
    if data.get("assumptions"):
        lines.append(f"前提: {data['assumptions']}")
    if figure.get("note_for_author"):
        lines.append("")
        lines.append(f"※ {figure['note_for_author']}")
    return lines


def _draw_figure_placeholder(slide, figure, region: dict[str, float], tokens) -> None:
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Cm(region["x"]),
        Cm(region["y"]),
        Cm(region["w"]),
        Cm(region["h"]),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(tokens["colors"]["figure_fill"])
    shape.line.color.rgb = RGBColor.from_string(tokens["colors"]["figure_frame"])
    shape.line.width = Pt(1.25)
    shape.shadow.inherit = False

    frame = shape.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.TOP
    frame.margin_left = Cm(0.4)
    frame.margin_right = Cm(0.4)
    frame.margin_top = Cm(0.3)

    _write_lines(
        shape,
        _figure_instructions(figure),
        family=tokens["font"]["family"],
        size_pt=clamp_pt(tokens["font"]["note_pt"], tokens),
        color=tokens["colors"]["figure_text"],
        space_after_pt=2,
    )


def _draw_footer(slide, slide_data, geom, tokens) -> None:
    parts = []
    if slide_data.get("source"):
        parts.append(f"出典: {slide_data['source']}")
    if slide_data.get("notes"):
        parts.append(f"注記: {slide_data['notes']}")
    if not parts:
        return

    box = _add_textbox(
        slide,
        x=geom["left"],
        y=tokens["layout"]["footer"]["y"],
        w=geom["width"],
        h=tokens["layout"]["footer"]["h"],
        anchor=MSO_ANCHOR.BOTTOM,
    )
    _write_lines(
        box,
        parts,
        family=tokens["font"]["family"],
        size_pt=clamp_pt(tokens["font"]["note_pt"], tokens),
        color=tokens["colors"]["muted"],
        space_after_pt=2,
    )


def _draw_page_number(slide, number: int, slide_w: float, tokens) -> None:
    conf = tokens["layout"]["page_number"]
    box = _add_textbox(
        slide,
        x=slide_w - tokens["layout"]["margin_right"] - conf["w"],
        y=conf["y"],
        w=conf["w"],
        h=conf["h"],
    )
    _write_lines(
        box,
        [str(number)],
        family=tokens["font"]["family"],
        size_pt=clamp_pt(tokens["font"]["note_pt"], tokens),
        color=tokens["colors"]["muted"],
        align=PP_ALIGN.RIGHT,
    )


# ── 組み立て ──────────────────────────────────────────────────


def _content_regions(
    slide_data: dict[str, Any], geom: dict[str, float], layout: dict[str, Any]
) -> tuple[dict[str, float] | None, dict[str, float] | None]:
    """本文と図それぞれの領域を決める。片方しか無ければ全幅を使う。"""
    has_body = bool(slide_data.get("body") or slide_data.get("code"))
    has_figure = bool(slide_data.get("figure"))
    base = {
        "x": geom["left"],
        "y": layout["content"]["y"],
        "w": geom["width"],
        "h": layout["content"]["h"],
    }

    if has_body and has_figure:
        gap = layout["gap"]
        body_w = (geom["width"] - gap) * layout["body_ratio"]
        body = {**base, "w": body_w}
        figure = {
            **base,
            "x": geom["left"] + body_w + gap,
            "w": geom["width"] - body_w - gap,
        }
        return body, figure
    if has_body:
        return base, None
    if has_figure:
        return None, base
    return None, None


def build_deck(
    deck_dir: Path,
    output_path: Path | None = None,
    profiles_dir: Path | None = None,
) -> Path:
    """デッキを組み立てて pptx のパスを返す。"""
    slides_path = deck_dir / SLIDES_RELPATH
    if not slides_path.is_file():
        raise ValidationError(f"スライド定義がありません: {slides_path}")

    data = yaml.safe_load(slides_path.read_text(encoding="utf-8")) or {}
    deck = data.get("deck") or {}
    slides_data = data.get("slides") or []

    profile_name = deck.get("profile")
    if not profile_name:
        raise ValidationError("deck.profile が指定されていません")
    profile = load_profile(profile_name, profiles_dir)

    project_root = find_project_root(deck_dir)
    tokens = resolve_tokens(profile, project_root)
    layout = tokens["layout"]

    master_path = project_root / MASTER_RELPATH
    if master_path.is_file():
        print(
            f"注意: {master_path} が見つかりましたが、master 継承は未実装です。"
            " tokens からゼロ生成します。",
            file=sys.stderr,
        )

    aspect = deck.get("aspect", "16:9")
    if aspect not in SLIDE_SIZES:
        raise ValidationError(f"aspect は {list(SLIDE_SIZES)} のいずれかです: {aspect!r}")
    slide_w, slide_h = SLIDE_SIZES[aspect]

    presentation = Presentation()
    presentation.slide_width = Cm(slide_w)
    presentation.slide_height = Cm(slide_h)
    blank_layout = presentation.slide_layouts[6]

    geom = {
        "left": layout["margin_left"],
        "width": _content_width(slide_w, layout),
    }

    for number, slide_data in enumerate(slides_data, start=1):
        slide = presentation.slides.add_slide(blank_layout)

        if slide_data.get("section") or slide_data.get("stage"):
            _draw_section_label(
                slide,
                str(slide_data.get("section") or slide_data.get("stage")),
                geom,
                tokens,
            )

        _draw_title(slide, str(slide_data.get("title", "")), geom, tokens)

        subhead = slide_data.get("subtitle") or slide_data.get("map_recall")
        if subhead:
            _draw_subhead(slide, str(subhead), geom, tokens)

        body_region, figure_region = _content_regions(slide_data, geom, layout)
        if body_region:
            _draw_body(slide, slide_data, body_region, tokens)
        if figure_region:
            _draw_figure_placeholder(
                slide, slide_data["figure"], figure_region, tokens
            )

        _draw_footer(slide, slide_data, geom, tokens)
        _draw_page_number(slide, number, slide_w, tokens)

    target = output_path or (deck_dir / DECK_RELPATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(str(target))
    return target


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.build_pptx",
        description="02-slides.yaml から deck.pptx を生成する（図は枠＋作図指示）",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("-o", "--output", type=Path, default=None)
    parser.add_argument("--profiles-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        path = build_deck(args.deck_dir, args.output, args.profiles_dir)
    except (ValidationError, ProfileError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2

    print(f"書き出しました: {path}")
    print("図の枠は PowerPoint で差し替えてください。")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
