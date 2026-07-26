"""02-slides.yaml から deck.pptx を生成する。

## 画像

資料に `![](figures/x.png)` と書いたものが `image` として渡ってくる。
**実際に埋め込む。** アスペクト比を保って領域に収める。

ファイルが見つからないときは**落とさない**。枠と「画像未配置」を置き、
戻り値の `notes` に入れて呼び出し側から人に伝える。まだ画像を用意していない
スライドがあるのは普通のことなので、そこで生成を止めない。

`image` が無く `figure`（作図指示）があるときは、枠に指示を書き込む。

## 位置

すべてのページで同じ座標に同じ部品を置く。位置をスライドごとにずらす余地は
意図的に作っていない。座標は `instructions/02-format.md` の layout にある。

master あり経路（references/master.pptx のレイアウトを継承する）は未実装。

CLI:
    python -m tools.build_pptx decks/20260726-my-deck
    python -m tools.build_pptx decks/... -o /tmp/out.pptx
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.parts.image import Image as PptxImage
from pptx.util import Cm, Pt

from tools.tokens import Settings, find_project_root, load_settings
from tools.validate_slides import SLIDES_RELPATH, ValidationError

DECK_RELPATH = Path("output") / "deck.pptx"

#: 16:9 と 4:3 のスライド寸法（cm）。高さは共通。
SLIDE_SIZES = {
    "16:9": (33.867, 19.05),
    "4:3": (25.4, 19.05),
}

MASTER_RELPATH = Path("references") / "master.pptx"

#: 画像が見つからないときに枠へ入れる目印。lint_deck が拾う。
MISSING_IMAGE_MARK = "［画像未配置］"

#: 作図指示の枠に入れる目印。lint_deck が拾う。
PLACEHOLDER_MARK = "をここに作成］"

CODE_FONT = "Consolas"


@dataclass
class BuildResult:
    path: Path
    slide_count: int
    notes: list[str] = field(default_factory=list)


# ── 低レベルの描画ヘルパ ──────────────────────────────────────


def _set_run_font(run, family: str, size_pt: float, color: str, bold: bool = False) -> None:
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


def _add_textbox(slide, *, x, y, w, h, anchor=MSO_ANCHOR.TOP):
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


def _draw_section_label(slide, text: str, geom, s: Settings) -> None:
    conf = s.layout["section_label"]
    box = _add_textbox(slide, x=geom["left"], y=conf["y"], w=geom["width"], h=conf["h"])
    _write_lines(
        box,
        [text],
        family=s.font["family"],
        size_pt=s.clamp_pt(s.font["note_pt"]),
        color=s.colors["muted"],
    )


def _draw_title(slide, text: str, geom, s: Settings) -> None:
    conf = s.layout["title"]
    box = _add_textbox(slide, x=geom["left"], y=conf["y"], w=geom["width"], h=conf["h"])
    _write_lines(
        box,
        [text],
        family=s.font["family"],
        size_pt=s.font["title_pt"],
        color=s.colors["text"],
        bold=True,
    )


def _draw_subhead(slide, text: str, geom, s: Settings) -> None:
    conf = s.layout["subhead"]
    box = _add_textbox(slide, x=geom["left"], y=conf["y"], w=geom["width"], h=conf["h"])
    _write_lines(
        box,
        [text],
        family=s.font["family"],
        size_pt=s.clamp_pt(s.font["subtitle_pt"]),
        color=s.colors["accent"],
    )


def _draw_body(slide, slide_data, region, s: Settings) -> None:
    lines = list(slide_data.get("body") or [])
    code = slide_data.get("code")

    box = _add_textbox(slide, x=region["x"], y=region["y"], w=region["w"], h=region["h"])
    _write_lines(
        box,
        lines,
        family=s.font["family"],
        size_pt=s.font["body_pt"],
        color=s.colors["text"],
        bullet=True,
        space_after_pt=10,
    )

    if not code:
        return

    code_y = region["y"] + min(len(lines) * 1.2 + 0.6, max(region["h"] - 2.0, 0.5))
    code_box = _add_textbox(
        slide,
        x=region["x"],
        y=code_y,
        w=region["w"],
        h=max(region["y"] + region["h"] - code_y, 1.0),
    )
    _write_lines(
        code_box,
        str(code.get("content", "")).splitlines() or [""],
        family=CODE_FONT,
        size_pt=s.clamp_pt(s.font["body_pt"] - 4),
        color=s.colors["text"],
        space_after_pt=0,
    )


def _fit_box(native_w: float, native_h: float, region: dict[str, float]) -> tuple[float, ...]:
    """アスペクト比を保って region に収め、中央に置いた (x, y, w, h) を返す。"""
    if native_w <= 0 or native_h <= 0:
        return region["x"], region["y"], region["w"], region["h"]
    scale = min(region["w"] / native_w, region["h"] / native_h)
    w = native_w * scale
    h = native_h * scale
    x = region["x"] + (region["w"] - w) / 2
    y = region["y"] + (region["h"] - h) / 2
    return x, y, w, h


def _draw_image(slide, image: dict[str, Any], region, s: Settings, deck_dir: Path) -> str | None:
    """画像を埋め込む。見つからなければ枠を置いて、その旨を返す。"""
    rel = str(image.get("path", ""))
    path = deck_dir / rel

    if not path.is_file():
        _draw_missing_image(slide, rel, region, s)
        return f"画像が見つかりません: {rel}（枠を置きました）"

    native = PptxImage.from_file(str(path)).size
    x, y, w, h = _fit_box(float(native[0]), float(native[1]), region)
    slide.shapes.add_picture(str(path), Cm(x), Cm(y), Cm(w), Cm(h))

    caption = image.get("caption")
    if caption:
        cap_y = y + h + 0.15
        remaining = region["y"] + region["h"] - cap_y
        if remaining > 0.4:
            box = _add_textbox(slide, x=region["x"], y=cap_y, w=region["w"], h=remaining)
            _write_lines(
                box,
                [str(caption)],
                family=s.font["family"],
                size_pt=s.clamp_pt(s.font["note_pt"]),
                color=s.colors["muted"],
                align=PP_ALIGN.CENTER,
            )
    return None


def _frame(slide, region, s: Settings):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Cm(region["x"]),
        Cm(region["y"]),
        Cm(region["w"]),
        Cm(region["h"]),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor.from_string(s.colors["figure_fill"])
    shape.line.color.rgb = RGBColor.from_string(s.colors["figure_frame"])
    shape.line.width = Pt(1.25)
    shape.shadow.inherit = False
    frame = shape.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.TOP
    frame.margin_left = Cm(0.4)
    frame.margin_right = Cm(0.4)
    frame.margin_top = Cm(0.3)
    return shape


def _draw_missing_image(slide, rel: str, region, s: Settings) -> None:
    shape = _frame(slide, region, s)
    _write_lines(
        shape,
        [MISSING_IMAGE_MARK, "", f"想定していたファイル: {rel}", "", "ここに画像を置いてください"],
        family=s.font["family"],
        size_pt=s.clamp_pt(s.font["note_pt"]),
        color=s.colors["figure_text"],
        align=PP_ALIGN.CENTER,
        space_after_pt=2,
    )


def _figure_instructions(figure: dict[str, Any]) -> list[str]:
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
    if figure.get("note_for_author"):
        lines += ["", f"※ {figure['note_for_author']}"]
    return lines


def _draw_figure_placeholder(slide, figure, region, s: Settings) -> None:
    shape = _frame(slide, region, s)
    _write_lines(
        shape,
        _figure_instructions(figure),
        family=s.font["family"],
        size_pt=s.clamp_pt(s.font["note_pt"]),
        color=s.colors["figure_text"],
        space_after_pt=2,
    )


def _draw_footer(slide, slide_data, geom, s: Settings) -> None:
    parts = []
    if slide_data.get("source"):
        parts.append(f"出典: {slide_data['source']}")
    if slide_data.get("notes"):
        parts.append(f"注記: {slide_data['notes']}")
    if not parts:
        return
    conf = s.layout["footer"]
    box = _add_textbox(
        slide,
        x=geom["left"],
        y=conf["y"],
        w=geom["width"],
        h=conf["h"],
        anchor=MSO_ANCHOR.BOTTOM,
    )
    _write_lines(
        box,
        parts,
        family=s.font["family"],
        size_pt=s.clamp_pt(s.font["note_pt"]),
        color=s.colors["muted"],
        space_after_pt=2,
    )


def _draw_page_number(slide, number: int, slide_w: float, s: Settings) -> None:
    conf = s.layout["page_number"]
    box = _add_textbox(
        slide,
        x=slide_w - s.layout["margin_right"] - conf["w"],
        y=conf["y"],
        w=conf["w"],
        h=conf["h"],
    )
    _write_lines(
        box,
        [str(number)],
        family=s.font["family"],
        size_pt=s.clamp_pt(s.font["note_pt"]),
        color=s.colors["muted"],
        align=PP_ALIGN.RIGHT,
    )


# ── 領域の割り振り ────────────────────────────────────────────


def _content_regions(slide_data, geom, layout) -> tuple[dict | None, dict | None]:
    """本文と視覚要素（画像 or 作図枠）それぞれの領域を決める。

    position:
      right … 本文を左、視覚要素を右（既定）
      below … 本文を上、視覚要素を下
      full  … 視覚要素が全面。本文があれば below と同じ扱いにする
    """
    has_body = bool(slide_data.get("body") or slide_data.get("code"))
    image = slide_data.get("image")
    has_visual = bool(image or slide_data.get("figure"))
    base = {
        "x": geom["left"],
        "y": layout["content"]["y"],
        "w": geom["width"],
        "h": layout["content"]["h"],
    }

    if not has_visual:
        return (base, None) if has_body else (None, None)
    if not has_body:
        return None, base

    position = (image or {}).get("position", "right") if isinstance(image, dict) else "right"
    gap = layout["gap"]

    if position in ("below", "full"):
        body_h = base["h"] * 0.35
        body = {**base, "h": body_h}
        visual = {**base, "y": base["y"] + body_h + gap, "h": base["h"] - body_h - gap}
        return body, visual

    body_w = (geom["width"] - gap) * layout["body_ratio"]
    body = {**base, "w": body_w}
    visual = {**base, "x": geom["left"] + body_w + gap, "w": geom["width"] - body_w - gap}
    return body, visual


# ── 組み立て ──────────────────────────────────────────────────


def build_deck(
    deck_dir: Path,
    output_path: Path | None = None,
    project_root: Path | None = None,
) -> BuildResult:
    """デッキを組み立てて結果を返す。"""
    deck_dir = deck_dir.resolve()
    root = project_root or find_project_root(deck_dir)
    settings = load_settings(root, deck_dir)
    notes = list(settings.notes)

    slides_path = deck_dir / SLIDES_RELPATH
    if not slides_path.is_file():
        raise ValidationError(f"スライド定義がありません: {slides_path}")

    data = yaml.safe_load(slides_path.read_text(encoding="utf-8")) or {}
    deck = data.get("deck") or {}
    slides_data = data.get("slides") or []

    if (root / MASTER_RELPATH).is_file():
        notes.append(
            f"{MASTER_RELPATH} がありますが、レイアウト継承は未実装です。"
            " 02-format.md の設定から生成しました。"
        )

    aspect = deck.get("aspect", "16:9")
    if aspect not in SLIDE_SIZES:
        raise ValidationError(f"aspect は {list(SLIDE_SIZES)} のいずれかです: {aspect!r}")
    slide_w, slide_h = SLIDE_SIZES[aspect]

    layout = settings.layout
    presentation = Presentation()
    presentation.slide_width = Cm(slide_w)
    presentation.slide_height = Cm(slide_h)
    blank_layout = presentation.slide_layouts[6]

    geom = {
        "left": layout["margin_left"],
        "width": slide_w - layout["margin_left"] - layout["margin_right"],
    }

    for number, slide_data in enumerate(slides_data, start=1):
        slide = presentation.slides.add_slide(blank_layout)

        label = slide_data.get("section") or slide_data.get("stage")
        if label:
            _draw_section_label(slide, str(label), geom, settings)

        _draw_title(slide, str(slide_data.get("title", "")), geom, settings)

        subhead = slide_data.get("subtitle") or slide_data.get("map_recall")
        if subhead:
            _draw_subhead(slide, str(subhead), geom, settings)

        body_region, visual_region = _content_regions(slide_data, geom, layout)
        if body_region:
            _draw_body(slide, slide_data, body_region, settings)
        if visual_region:
            image = slide_data.get("image")
            if isinstance(image, dict):
                problem = _draw_image(slide, image, visual_region, settings, deck_dir)
                if problem:
                    notes.append(f"スライド{number}: {problem}")
            else:
                _draw_figure_placeholder(
                    slide, slide_data["figure"], visual_region, settings
                )

        _draw_footer(slide, slide_data, geom, settings)
        _draw_page_number(slide, number, slide_w, settings)

    target = output_path or (deck_dir / DECK_RELPATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(str(target))
    return BuildResult(path=target, slide_count=len(slides_data), notes=notes)


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.build_pptx",
        description="02-slides.yaml から deck.pptx を生成する",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("-o", "--output", type=Path, default=None)
    parser.add_argument("--project-root", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        result = build_deck(args.deck_dir, args.output, args.project_root)
    except ValidationError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2

    print(f"書き出しました: {result.path}（{result.slide_count} 枚）")
    for note in result.notes:
        print(f"  ! {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
