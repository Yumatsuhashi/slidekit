"""生成済み deck.pptx を読み戻して検査する。

LibreOffice を同梱しないので見た目のレンダリングは確認できない。その代わり、
pptx の中身から機械的に分かることを見る。

見るもの:
  - ページ部品（セクション見出し・タイトル・サブ見出し・出典注記・ページ番号）が
    全ページで同じ座標にあるか
  - フォント名と文字サイズが `instructions/02-format.md` の指定どおりか
  - 画像が埋め込まれているか、枠のまま残っているか

**人が PowerPoint で手直しした後にもう一度かけることを想定している。**
手直しでフォントや位置が崩れるのが一番よくあるため。

CLI:
    python -m tools.lint_deck decks/20260726-my-deck
    python -m tools.lint_deck decks/... --json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from pptx import Presentation

from tools.build_pptx import (
    CODE_FONT,
    DECK_RELPATH,
    MISSING_IMAGE_MARK,
    PLACEHOLDER_MARK,
    SLIDE_SIZES,
)
from tools.tokens import Settings, find_project_root, load_settings
from tools.validate_slides import (
    ERROR,
    SLIDES_RELPATH,
    WARNING,
    Finding,
    Report,
    ValidationError,
    _load_yaml,
)

#: 座標の突き合わせに使う許容差（cm）。PowerPoint 側の丸めを吸収する。
POSITION_TOLERANCE_CM = 0.05

#: 画像とその説明は領域内で中央寄せされるので、座標が動く。
#: 内容領域からこれだけはみ出していたら「ずれ」とみなす。
CONTENT_SLACK_CM = 0.3

#: python-pptx の MSO_SHAPE_TYPE.PICTURE
PICTURE_SHAPE_TYPE = 13


def _furniture_anchors(s: Settings, slide_w: float) -> dict[str, tuple[float, float]]:
    """全ページで一致しているべきページ部品の (left, top)。

    内容領域（本文・画像・枠）はここに含めない。あちらは中身によって
    位置が変わるのが正しいため。
    """
    layout = s.layout
    left = layout["margin_left"]
    page = layout["page_number"]
    return {
        "セクション見出し": (left, layout["section_label"]["y"]),
        "タイトル": (left, layout["title"]["y"]),
        "サブ見出し": (left, layout["subhead"]["y"]),
        "出典・注記": (left, layout["footer"]["y"]),
        "ページ番号": (slide_w - layout["margin_right"] - page["w"], page["y"]),
    }


def _content_rect(s: Settings, slide_w: float) -> tuple[float, float, float, float]:
    layout = s.layout
    left = layout["margin_left"]
    width = slide_w - layout["margin_left"] - layout["margin_right"]
    conf = layout["content"]
    return left, conf["y"], width, conf["h"]


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= POSITION_TOLERANCE_CM


def _matches_furniture(left: float, top: float, anchors) -> str | None:
    for name, (ax, ay) in anchors.items():
        if _close(left, ax) and _close(top, ay):
            return name
    return None


def _inside_content(shape, rect) -> bool:
    x, y, w, h = rect
    left = shape.left.cm if shape.left is not None else 0.0
    top = shape.top.cm if shape.top is not None else 0.0
    right = left + (shape.width.cm if shape.width is not None else 0.0)
    bottom = top + (shape.height.cm if shape.height is not None else 0.0)
    return (
        left >= x - CONTENT_SLACK_CM
        and top >= y - CONTENT_SLACK_CM
        and right <= x + w + CONTENT_SLACK_CM
        and bottom <= y + h + CONTENT_SLACK_CM
    )


def _iter_runs(shape):
    if not shape.has_text_frame:
        return
    for paragraph in shape.text_frame.paragraphs:
        yield from paragraph.runs


def _check_run(
    run,
    *,
    slide_no: int,
    is_title: bool,
    s: Settings,
    findings: list[Finding],
) -> None:
    family = s.font["family"]
    name = run.font.name
    # コードブロックは意図的に等幅にしているので対象外
    if name and name not in (family, CODE_FONT):
        findings.append(
            Finding(
                severity=ERROR,
                code="font_mismatch",
                slide_no=slide_no,
                message=f"フォントが '{name}' です（規定は '{family}'）",
                hint=f"「{run.text[:20]}」",
            )
        )

    size = run.font.size
    if size is None:
        return
    pt = size.pt
    min_pt = s.font.get("min_pt")
    if min_pt and pt < min_pt and name != CODE_FONT:
        findings.append(
            Finding(
                severity=ERROR,
                code="font_too_small",
                slide_no=slide_no,
                message=f"{pt:g}pt の文字があります（下限 {min_pt:g}pt）",
                hint=f"「{run.text[:20]}」",
            )
        )
    title_pt = s.font.get("title_pt")
    if is_title and title_pt and pt < title_pt:
        findings.append(
            Finding(
                severity=ERROR,
                code="title_too_small",
                slide_no=slide_no,
                message=f"タイトルが {pt:g}pt です（規定 {title_pt:g}pt）",
            )
        )


def lint_deck(
    deck_dir: Path,
    pptx_path: Path | None = None,
    project_root: Path | None = None,
) -> Report:
    """pptx を読み戻して検査する。"""
    deck_dir = deck_dir.resolve()
    root = project_root or find_project_root(deck_dir)
    settings = load_settings(root, deck_dir)

    data = _load_yaml(deck_dir / SLIDES_RELPATH, "スライド定義")
    deck = (data or {}).get("deck") or {}

    target = pptx_path or (deck_dir / DECK_RELPATH)
    if not target.is_file():
        raise ValidationError(
            f"{target} がありません。先に `make deck-build DECK=...` を実行してください"
        )

    slide_w = SLIDE_SIZES.get(deck.get("aspect", "16:9"), SLIDE_SIZES["16:9"])[0]
    anchors = _furniture_anchors(settings, slide_w)
    rect = _content_rect(settings, slide_w)
    title_anchor = anchors["タイトル"]

    presentation = Presentation(str(target))
    findings: list[Finding] = []
    unreplaced: list[int] = []
    missing_image: list[int] = []
    embedded = 0

    for slide_no, slide in enumerate(presentation.slides, start=1):
        for shape in slide.shapes:
            left = shape.left.cm if shape.left is not None else 0.0
            top = shape.top.cm if shape.top is not None else 0.0
            text = shape.text_frame.text if shape.has_text_frame else ""

            if shape.shape_type == PICTURE_SHAPE_TYPE:
                embedded += 1
                if not _inside_content(shape, rect):
                    findings.append(
                        Finding(
                            severity=WARNING,
                            code="image_outside_content",
                            slide_no=slide_no,
                            message="画像が内容領域からはみ出しています",
                            hint="手で動かした場合は元に戻すか、layout を調整してください",
                        )
                    )
                continue

            role = _matches_furniture(left, top, anchors)
            if role is None and text.strip() and not _inside_content(shape, rect):
                findings.append(
                    Finding(
                        severity=WARNING,
                        code="position_drift",
                        slide_no=slide_no,
                        message=(
                            f"想定外の位置に要素があります: ({left:.2f}, {top:.2f}) cm "
                            f"「{text.strip()[:20]}」"
                        ),
                        hint=(
                            "ページ部品は全ページ同じ位置に置く規約から外れています。"
                            " 手で動かした場合は元に戻すか、"
                            "instructions/02-format.md の layout を直してください"
                        ),
                    )
                )

            if MISSING_IMAGE_MARK in text and slide_no not in missing_image:
                missing_image.append(slide_no)
            if PLACEHOLDER_MARK in text and slide_no not in unreplaced:
                unreplaced.append(slide_no)

            is_title = _close(left, title_anchor[0]) and _close(top, title_anchor[1])
            for run in _iter_runs(shape):
                if run.text.strip():
                    _check_run(
                        run,
                        slide_no=slide_no,
                        is_title=is_title,
                        s=settings,
                        findings=findings,
                    )

    for slide_no in missing_image:
        findings.append(
            Finding(
                severity=WARNING,
                code="image_missing",
                slide_no=slide_no,
                message="画像が未配置です（枠が入っています）",
                hint="input/figures/ に画像を置いて再生成してください",
            )
        )
    for slide_no in unreplaced:
        findings.append(
            Finding(
                severity=WARNING,
                code="figure_placeholder",
                slide_no=slide_no,
                message="作図の枠が差し替えられていません",
                hint="PowerPoint で枠を実際の図に置き換えてください",
            )
        )

    findings.sort(key=lambda f: (f.slide_no or -1, f.severity, f.code))
    report = Report(
        deck_dir=str(deck_dir),
        slide_count=len(presentation.slides),
        findings=findings,
        notes=[*settings.notes, f"埋め込まれた画像: {embedded} 枚"],
    )
    return report


def format_report(report: Report, strict: bool = False) -> str:
    lines = [f"pptx: {report.deck_dir}", f"スライド {report.slide_count} 枚", ""]
    for note in report.notes:
        lines.append(f"（情報）{note}")
    lines.append("")
    if not report.findings:
        lines.append("指摘なし。")
        return "\n".join(lines)
    lines += [f.format() for f in report.findings]
    lines.append("")
    lines.append(f"ERROR {len(report.errors)} 件 / WARNING {len(report.warnings)} 件")
    lines.append("合格。" if report.ok(strict) else "不合格。")
    return "\n".join(lines)


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.lint_deck",
        description="生成済み deck.pptx を読み戻して検査する",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("--pptx", type=Path, default=None, help="pptx の場所を明示する")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="WARNING も失敗扱いにする")
    parser.add_argument("--project-root", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        report = lint_deck(args.deck_dir, args.pptx, args.project_root)
    except ValidationError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2

    if args.json:
        payload: dict[str, Any] = asdict(report)
        payload["error_count"] = len(report.errors)
        payload["warning_count"] = len(report.warnings)
        payload["ok"] = report.ok(args.strict)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_report(report, args.strict))

    return 0 if report.ok(args.strict) else 1


if __name__ == "__main__":
    raise SystemExit(_cli())
