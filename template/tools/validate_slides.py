"""02-slides.yaml を検証する。

## 何を弾いて、何を弾かないか

**ERROR は「pptx を生成できない」か「人が明示的に弾くと決めた数値」だけ。**

話の順番、段の名前、地図の再掲、結論の位置、出典の有無——これらは一切見ない。
自分の頭の流れで書いたものが落ちないようにするため。良し悪しの判断は
`instructions/` を読んだ Claude が `/deck-check` で提案する。

弾く数値は `instructions/02-format.md` の yaml ブロックの `rules:` に書かれている。
ツールにハードコードしない。

CLI:
    python -m tools.validate_slides decks/20260726-my-deck
    python -m tools.validate_slides decks/... --json
    python -m tools.validate_slides decks/... --strict   # WARNING も失敗扱い
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None

from tools.tokens import Settings, find_project_root, load_settings

SLIDES_RELPATH = Path("output") / "02-slides.yaml"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema" / "slides.schema.json"

ERROR = "ERROR"
WARNING = "WARNING"


class ValidationError(Exception):
    """検証を始める前の段階で失敗した（ファイルが無い、YAML が壊れている等）。"""


@dataclass
class Finding:
    severity: str
    code: str
    message: str
    slide_no: int | None = None
    hint: str = ""

    def format(self) -> str:
        where = f"スライド{self.slide_no}" if self.slide_no is not None else "デッキ全体"
        head = f"[{self.severity}] {where}: {self.message}"
        return f"{head}\n    → {self.hint}" if self.hint else head


@dataclass
class Report:
    deck_dir: str
    slide_count: int
    findings: list[Finding] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == WARNING]

    def ok(self, strict: bool = False) -> bool:
        return not self.errors and (not strict or not self.warnings)


# ── 読み込み ──────────────────────────────────────────────────


def _load_yaml(path: Path, what: str) -> Any:
    if not path.is_file():
        raise ValidationError(f"{what} がありません: {path}")
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValidationError(f"{what} の YAML が壊れています ({path}): {exc}") from exc


def _known_slide_fields() -> set[str]:
    """スキーマが知っているスライドのキー。打ち間違いの検出に使う。"""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return set(schema["$defs"]["slide"]["properties"])


# ── 生成できるかどうか ────────────────────────────────────────


def _check_schema(data: Any, findings: list[Finding]) -> bool:
    """構造チェック。落ちたら以降のチェックは意味を成さない。"""
    if jsonschema is None:  # pragma: no cover
        return True
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    for exc in errors:
        location = "/".join(str(p) for p in exc.absolute_path) or "(ルート)"
        findings.append(
            Finding(
                severity=ERROR,
                code="schema",
                message=f"{location}: {exc.message}",
                hint="書けるキーは tools/schema/slides.schema.json を参照",
            )
        )
    return not errors


def _check_required(
    slide: dict[str, Any], slide_no: int, settings: Settings, findings: list[Finding]
) -> None:
    """人が rules.required_fields に挙げたキーが埋まっているか。"""
    for name in settings.rules.get("required_fields") or []:
        value = slide.get(name)
        if value is None or (isinstance(value, str | list | dict) and len(value) == 0):
            findings.append(
                Finding(
                    severity=ERROR,
                    code="required_field",
                    slide_no=slide_no,
                    message=f"'{name}' が空です",
                    hint=(
                        "instructions/02-format.md の rules.required_fields で"
                        "必須に指定されています"
                    ),
                )
            )


def _check_unknown_fields(
    slide: dict[str, Any], slide_no: int, known: set[str], findings: list[Finding]
) -> None:
    for name in slide:
        if name not in known:
            findings.append(
                Finding(
                    severity=WARNING,
                    code="unknown_field",
                    slide_no=slide_no,
                    message=f"'{name}' は知らないキーです",
                    hint="打ち間違いでなければ無視して構いません",
                )
            )


def _check_image(
    slide: dict[str, Any],
    slide_no: int,
    deck_dir: Path,
    findings: list[Finding],
) -> None:
    """画像ファイルの実在。**無くても弾かない。**

    まだ画像を用意していないスライドがあるのは普通なので、枠にフォールバック
    させる。生成は止めない。

    パスはデッキディレクトリ基準（`input/figures/x.png`）。build_pptx と同じ。
    """
    image = slide.get("image")
    if not isinstance(image, dict):
        return
    path = image.get("path")
    if not path:
        return
    if not (deck_dir / path).is_file():
        findings.append(
            Finding(
                severity=WARNING,
                code="image_missing",
                slide_no=slide_no,
                message=f"画像が見つかりません: {path}",
                hint="生成は続きます。その位置には枠と「画像未配置」が入ります",
            )
        )


# ── 人が弾くと決めた数値 ──────────────────────────────────────


def _check_title_length(
    slide: dict[str, Any], slide_no: int, settings: Settings, findings: list[Finding]
) -> None:
    limit = settings.rules.get("title_max_chars")
    title = slide.get("title")
    if not limit or not isinstance(title, str):
        return
    if len(title) > limit:
        findings.append(
            Finding(
                severity=ERROR,
                code="title_too_long",
                slide_no=slide_no,
                message=f"タイトルが {len(title)} 字あります（上限 {limit} 字）",
                hint="上限は instructions/02-format.md の rules.title_max_chars",
            )
        )


def _check_body_amount(
    slide: dict[str, Any], slide_no: int, settings: Settings, findings: list[Finding]
) -> None:
    rules = settings.rules
    body = slide.get("body") or []

    max_bullets = rules.get("max_bullets")
    if max_bullets and len(body) > max_bullets:
        findings.append(
            Finding(
                severity=ERROR,
                code="too_many_bullets",
                slide_no=slide_no,
                message=f"bullet が {len(body)} 本あります（上限 {max_bullets} 本）",
                hint="スライドを分けるか、本文を削ってください",
            )
        )

    max_chars = rules.get("max_chars_per_bullet")
    if not max_chars:
        return
    for index, bullet in enumerate(body, start=1):
        if isinstance(bullet, str) and len(bullet) > max_chars:
            findings.append(
                Finding(
                    severity=ERROR,
                    code="bullet_too_long",
                    slide_no=slide_no,
                    message=(
                        f"{index} 本目の bullet が {len(bullet)} 字あります"
                        f"（上限 {max_chars} 字）"
                    ),
                    hint=f"「{bullet[:30]}…」",
                )
            )


# ── まとめ役 ──────────────────────────────────────────────────


def validate_deck(deck_dir: Path, project_root: Path | None = None) -> Report:
    """デッキ1つを検証してレポートを返す。"""
    deck_dir = deck_dir.resolve()
    root = project_root or find_project_root(deck_dir)
    settings = load_settings(root, deck_dir)

    data = _load_yaml(deck_dir / SLIDES_RELPATH, "スライド定義")
    if not isinstance(data, dict):
        raise ValidationError(f"{deck_dir / SLIDES_RELPATH} はマッピングである必要があります")

    findings: list[Finding] = []
    structurally_ok = _check_schema(data, findings)

    slides = data.get("slides") or []
    report = Report(
        deck_dir=str(deck_dir),
        slide_count=len(slides),
        findings=findings,
        notes=list(settings.notes),
    )

    if not structurally_ok:
        # 構造が壊れている状態で個別チェックを回しても雑音が増えるだけ
        return report

    known = _known_slide_fields()

    for slide_no, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            continue
        _check_required(slide, slide_no, settings, findings)
        _check_unknown_fields(slide, slide_no, known, findings)
        _check_title_length(slide, slide_no, settings, findings)
        _check_body_amount(slide, slide_no, settings, findings)
        _check_image(slide, slide_no, deck_dir, findings)

    findings.sort(key=lambda f: (f.slide_no if f.slide_no is not None else -1, f.severity))
    return report


def format_report(report: Report, strict: bool = False) -> str:
    lines = [f"デッキ: {report.deck_dir}", f"スライド {report.slide_count} 枚", ""]

    for note in report.notes:
        lines.append(f"（設定）{note}")
    if report.notes:
        lines.append("")

    if not report.findings:
        lines.append("指摘なし。")
        return "\n".join(lines)

    lines += [f.format() for f in report.findings]
    lines.append("")
    lines.append(f"ERROR {len(report.errors)} 件 / WARNING {len(report.warnings)} 件")
    if report.ok(strict):
        lines.append("合格。")
    elif report.errors:
        lines.append("不合格。ERROR を解消してください。")
    else:
        lines.append("--strict のため不合格。")
    return "\n".join(lines)


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.validate_slides",
        description="02-slides.yaml が生成できる形かを検証する",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("--json", action="store_true", help="JSON で出力する")
    parser.add_argument("--strict", action="store_true", help="WARNING も失敗扱いにする")
    parser.add_argument("--project-root", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        report = validate_deck(args.deck_dir, args.project_root)
    except ValidationError as exc:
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
