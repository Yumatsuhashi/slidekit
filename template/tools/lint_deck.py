"""生成済み deck.pptx を読み戻して規約違反を検出する。

LibreOffice を同梱しないので見た目のレンダリングは確認できない。その代わり、
pptx の中身から機械的に分かることを全部見る。docs/design-checklist.md の
「位置を全ページで統一」「14pt 以上」は、ここで初めて機械的に守られる。

人が PowerPoint で手直しした後にもう一度かけることを想定している。
（手直しでフォントや位置が崩れるのが一番よくあるため）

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

import yaml
from pptx import Presentation

from tools.build_pptx import DECK_RELPATH, SLIDE_SIZES
from tools.profile import ProfileError, load_profile
from tools.tokens import find_project_root, resolve_tokens
from tools.validate_slides import (
    ERROR,
    SLIDES_RELPATH,
    WARNING,
    Finding,
    Report,
    ValidationError,
)

#: 座標の突き合わせに使う許容差（cm）。PowerPoint 側の丸めを吸収する。
POSITION_TOLERANCE_CM = 0.05

#: build_pptx が図の枠に入れる文字列の目印。
PLACEHOLDER_MARK = "をここに作成］"


def _expected_anchors(tokens: dict[str, Any], slide_w: float) -> dict[str, tuple[float, float]]:
    """全ページで一致しているべき (left, top) の一覧。"""
    layout = tokens["layout"]
    left = layout["margin_left"]
    width = slide_w - layout["margin_left"] - layout["margin_right"]
    gap = layout["gap"]
    body_w = (width - gap) * layout["body_ratio"]
    page = layout["page_number"]

    return {
        "セクション見出し": (left, layout["section_label"]["y"]),
        "タイトル": (left, layout["title"]["y"]),
        "サブタイトル・地図の再掲": (left, layout["map_recall"]["y"]),
        "本文（全幅）": (left, layout["content"]["y"]),
        "図（全幅）": (left, layout["content"]["y"]),
        "図（右半分）": (left + body_w + gap, layout["content"]["y"]),
        "出典・注記": (left, layout["footer"]["y"]),
        "ページ番号": (
            slide_w - layout["margin_right"] - page["w"],
            page["y"],
        ),
    }


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= POSITION_TOLERANCE_CM


def _match_anchor(
    left: float, top: float, anchors: dict[str, tuple[float, float]]
) -> str | None:
    for name, (ax, ay) in anchors.items():
        if _close(left, ax) and _close(top, ay):
            return name
    return None


def _iter_runs(shape):
    if not shape.has_text_frame:
        return
    for paragraph in shape.text_frame.paragraphs:
        yield from paragraph.runs


def lint_deck(
    deck_dir: Path,
    pptx_path: Path | None = None,
    profiles_dir: Path | None = None,
) -> Report:
    """pptx を読み戻して検査する。"""
    slides_path = deck_dir / SLIDES_RELPATH
    if not slides_path.is_file():
        raise ValidationError(f"スライド定義がありません: {slides_path}")
    data = yaml.safe_load(slides_path.read_text(encoding="utf-8")) or {}
    deck = data.get("deck") or {}

    profile_name = deck.get("profile")
    if not profile_name:
        raise ValidationError("deck.profile が指定されていません")
    profile = load_profile(profile_name, profiles_dir)

    target = pptx_path or (deck_dir / DECK_RELPATH)
    if not target.is_file():
        raise ValidationError(
            f"{target} がありません。先に `make deck-build DECK=...` を実行してください"
        )

    tokens = resolve_tokens(profile, find_project_root(deck_dir))
    slide_w = SLIDE_SIZES.get(deck.get("aspect", "16:9"), SLIDE_SIZES["16:9"])[0]
    anchors = _expected_anchors(tokens, slide_w)

    family = tokens["font"]["family"]
    min_pt = tokens["font"]["min_pt"]
    title_pt = tokens["font"]["title_pt"]
    title_anchor = anchors["タイトル"]

    presentation = Presentation(str(target))
    findings: list[Finding] = []
    unreplaced: list[int] = []

    for slide_no, slide in enumerate(presentation.slides, start=1):
        for shape in slide.shapes:
            # python-pptx の Length は EMU を包んだ int。.cm で cm が取れる
            left = shape.left.cm if shape.left is not None else 0.0
            top = shape.top.cm if shape.top is not None else 0.0

            role = _match_anchor(left, top, anchors)
            text = shape.text_frame.text if shape.has_text_frame else ""

            if role is None and text.strip():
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
                            "全ページで同じ位置に部品を置く規約から外れています。"
                            "手で動かした場合は元に戻すか、design-tokens.yaml を直してください"
                        ),
                    )
                )

            if PLACEHOLDER_MARK in text and slide_no not in unreplaced:
                unreplaced.append(slide_no)

            is_title = _close(left, title_anchor[0]) and _close(top, title_anchor[1])
            for run in _iter_runs(shape):
                if not run.text.strip():
                    continue
                _check_run(
                    run,
                    slide_no=slide_no,
                    is_title=is_title,
                    family=family,
                    min_pt=min_pt,
                    title_pt=title_pt,
                    findings=findings,
                )

    _check_required_furniture(presentation, profile, anchors, findings)

    for slide_no in unreplaced:
        findings.append(
            Finding(
                severity=WARNING,
                code="figure_placeholder",
                slide_no=slide_no,
                message="図の枠が差し替えられていません",
                hint="PowerPoint で枠を実際の図に置き換えてください",
            )
        )

    findings.sort(key=lambda f: (f.slide_no or -1, f.severity, f.code))
    return Report(
        deck_dir=str(deck_dir.resolve()),
        profile=profile_name,
        slide_count=len(presentation.slides),
        findings=findings,
    )


def _check_run(
    run,
    *,
    slide_no: int,
    is_title: bool,
    family: str,
    min_pt: float,
    title_pt: float,
    findings: list[Finding],
) -> None:
    name = run.font.name
    # 等幅で意図的に落としているコードブロックは対象外
    if name and name != family and name != "Consolas":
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
    if pt < min_pt and name != "Consolas":
        findings.append(
            Finding(
                severity=ERROR,
                code="font_too_small",
                slide_no=slide_no,
                message=f"{pt:g}pt の文字があります（下限 {min_pt:g}pt）",
                hint=f"「{run.text[:20]}」",
            )
        )
    if is_title and pt < title_pt:
        findings.append(
            Finding(
                severity=ERROR,
                code="title_too_small",
                slide_no=slide_no,
                message=f"タイトルが {pt:g}pt です（規定 {title_pt:g}pt）",
            )
        )


def _check_required_furniture(
    presentation, profile: dict[str, Any], anchors, findings: list[Finding]
) -> None:
    """profile が出典・注記を必須にしているなら、全ページに footer があること。"""
    required = set(profile["required_fields"])
    if not ({"source", "notes"} & required):
        return

    footer_anchor = anchors["出典・注記"]
    for slide_no, slide in enumerate(presentation.slides, start=1):
        has_footer = any(
            _close(s.left.cm, footer_anchor[0])
            and _close(s.top.cm, footer_anchor[1])
            and s.has_text_frame
            and s.text_frame.text.strip()
            for s in slide.shapes
            if s.left is not None and s.top is not None
        )
        if not has_footer:
            findings.append(
                Finding(
                    severity=ERROR,
                    code="footer_missing",
                    slide_no=slide_no,
                    message="出典・注記が入っていません",
                    hint=f"profile '{profile['name']}' は全ページに出典と注記を要求します",
                )
            )


def format_report(report: Report, strict: bool = False) -> str:
    lines = [
        f"pptx: {report.deck_dir}",
        f"profile: {report.profile} / スライド {report.slide_count} 枚",
        "",
    ]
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
        description="生成済み deck.pptx の規約違反を検出する",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("--pptx", type=Path, default=None, help="pptx の場所を明示する")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true", help="WARNING も失敗扱いにする")
    parser.add_argument("--profiles-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        report = lint_deck(args.deck_dir, args.pptx, args.profiles_dir)
    except (ValidationError, ProfileError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2

    if args.json:
        payload = asdict(report)
        payload["error_count"] = len(report.errors)
        payload["warning_count"] = len(report.warnings)
        payload["ok"] = report.ok(args.strict)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_report(report, args.strict))

    return 0 if report.ok(args.strict) else 1


if __name__ == "__main__":
    raise SystemExit(_cli())
