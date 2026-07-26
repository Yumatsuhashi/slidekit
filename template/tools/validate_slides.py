"""02-slides.yaml を profile に照らして検証する。

ここには「出典が必要」「示唆型タイトルであるべき」といったルールを書かない。
すべて profiles/*.yaml から読む。同じ YAML でも deck.profile が違えば結果が
変わるのが正しい挙動。

深刻度の使い分け:
  ERROR   … 機械的に白黒がつくもの（必須フィールドの欠落、bullet 数超過、
            出典 ID の解決失敗）。exit 1 になる。
  WARNING … 推定が入るもの（体言止めの判定）、および人の判断に委ねたいもの
            （storyline の段が抜けている）。exit 0 のまま。

CLI:
    python -m tools.validate_slides decks/20260726-my-deck
    python -m tools.validate_slides decks/... --json
    python -m tools.validate_slides decks/... --strict   # WARNING も失敗扱い
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None

from tools.profile import ProfileError, load_profile, meets_confidence

SLIDES_RELPATH = Path("output") / "02-slides.yaml"
EVIDENCE_RELPATH = Path("research") / "evidence.yaml"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema" / "slides.schema.json"

ERROR = "ERROR"
WARNING = "WARNING"

#: profile が required/optional に挙げていなくても常に許すキー。
#: スライド番号は並び順から導出するので、番号のフィールドは存在しない。
ALWAYS_ALLOWED_FIELDS: frozenset[str] = frozenset()

#: 「言い切り」とみなす日本語の文末パターン。体言止め検出はここに当たらない
#: ものを疑うだけの推定なので、必ず WARNING に留めること。
_ASSERTIVE_TAIL = re.compile(
    r"(である|です|ます|だろう|していく|している|できる|できない|すべき|べきだ|"
    r"べきである|べき|しない|ない|がある|ある|いる|なる|れる|られる|"
    r"[うくぐすつぬぶむるい])\s*[。．]?$"
)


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
    profile: str
    slide_count: int
    findings: list[Finding] = field(default_factory=list)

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


def load_evidence(deck_dir: Path) -> dict[str, dict[str, Any]]:
    """research/evidence.yaml を id 引きの辞書にして返す。無ければ空。"""
    path = deck_dir / EVIDENCE_RELPATH
    if not path.is_file():
        return {}
    entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    if not isinstance(entries, list):
        raise ValidationError(f"{path} はリストである必要があります")
    result: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if isinstance(entry, dict) and entry.get("id"):
            result[str(entry["id"])] = entry
    return result


# ── 個別のチェック ────────────────────────────────────────────


def _check_schema(data: Any, findings: list[Finding]) -> bool:
    """JSON Schema による構造チェック。落ちたら以降のチェックは意味を成さない。"""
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


def _check_required_fields(
    slide: dict[str, Any], slide_no: int, profile: dict[str, Any], findings: list[Finding]
) -> None:
    for name in profile["required_fields"]:
        value = slide.get(name)
        if value is None or (isinstance(value, str | list | dict) and len(value) == 0):
            findings.append(
                Finding(
                    severity=ERROR,
                    code="required_field",
                    slide_no=slide_no,
                    message=f"必須フィールド '{name}' が空です",
                    hint=(
                        f"profile '{profile['name']}' が要求しています。"
                        f" profiles/{profile['name']}.yaml の required_fields を参照"
                    ),
                )
            )


def _check_unknown_fields(
    slide: dict[str, Any], slide_no: int, profile: dict[str, Any], findings: list[Finding]
) -> None:
    allowed = (
        set(profile["required_fields"]) | set(profile["optional_fields"]) | ALWAYS_ALLOWED_FIELDS
    )
    for name in slide:
        if name not in allowed:
            findings.append(
                Finding(
                    severity=WARNING,
                    code="unknown_field",
                    slide_no=slide_no,
                    message=(
                        f"'{name}' は profile '{profile['name']}' が"
                        "想定していないフィールドです"
                    ),
                    hint="打ち間違いでなければ profile の optional_fields に足してください",
                )
            )


def _check_title(
    slide: dict[str, Any], slide_no: int, profile: dict[str, Any], findings: list[Finding]
) -> None:
    title = slide.get("title")
    if not isinstance(title, str) or not title:
        return
    rules = profile["title_rules"]

    max_chars = rules.get("max_chars")
    if max_chars and len(title) > max_chars:
        findings.append(
            Finding(
                severity=ERROR,
                code="title_too_long",
                slide_no=slide_no,
                message=f"タイトルが {len(title)} 字あります（上限 {max_chars} 字）",
                hint="タイトルは1行で読み切れる長さに収めてください",
            )
        )

    wants_assertive = rules.get("assertive_required") or rules.get("forbid_taigendome")
    if wants_assertive and not _ASSERTIVE_TAIL.search(title):
        findings.append(
            Finding(
                severity=WARNING,
                code="title_not_assertive",
                slide_no=slide_no,
                message=f"タイトルが体言止めに見えます: 「{title}」",
                hint=(
                    "テーマ名ではなく結論を言い切る一文にしてください。"
                    "例:「類似企業比較」→「A社はB社対比で収益性が高い」"
                    "（文末からの推定なので、言い切れていれば無視して構いません）"
                ),
            )
        )


def _check_body(
    slide: dict[str, Any], slide_no: int, profile: dict[str, Any], findings: list[Finding]
) -> None:
    rules = profile["body_rules"]
    body = slide.get("body") or []

    max_bullets = rules.get("max_bullets")
    if max_bullets and len(body) > max_bullets:
        findings.append(
            Finding(
                severity=ERROR,
                code="too_many_bullets",
                slide_no=slide_no,
                message=f"bullet が {len(body)} 本あります（上限 {max_bullets} 本）",
                hint="1スライド1メッセージ。分割するか、言い切って本数を減らしてください",
            )
        )

    max_chars = rules.get("max_chars_per_bullet")
    max_lines = rules.get("max_lines_per_bullet")
    for index, bullet in enumerate(body, start=1):
        if not isinstance(bullet, str):
            continue
        if max_chars and len(bullet) > max_chars:
            findings.append(
                Finding(
                    severity=ERROR,
                    code="bullet_too_long",
                    slide_no=slide_no,
                    message=(
                        f"{index} 本目の bullet が {len(bullet)} 字あります"
                        f"（上限 {max_chars} 字）"
                    ),
                    hint=f"「{bullet[:30]}…」 主語と述語を残して削ってください",
                )
            )
        # 折り返しは描画してみないと分からないので、明示的な改行だけを数える
        lines = bullet.count("\n") + 1
        if max_lines and lines > max_lines:
            findings.append(
                Finding(
                    severity=ERROR,
                    code="bullet_too_many_lines",
                    slide_no=slide_no,
                    message=f"{index} 本目の bullet が {lines} 行あります（上限 {max_lines} 行）",
                )
            )

    if slide.get("code") and not rules.get("code_block_allowed", True):
        findings.append(
            Finding(
                severity=ERROR,
                code="code_not_allowed",
                slide_no=slide_no,
                message=f"profile '{profile['name']}' はコードブロックを許可していません",
            )
        )


def _check_stage(
    slide: dict[str, Any], slide_no: int, profile: dict[str, Any], findings: list[Finding]
) -> None:
    stage = slide.get("stage")
    if stage is None:
        return
    if stage not in profile["storyline"]:
        findings.append(
            Finding(
                severity=ERROR,
                code="unknown_stage",
                slide_no=slide_no,
                message=f"stage '{stage}' は profile '{profile['name']}' の storyline にありません",
                hint="使える段: " + " / ".join(profile["storyline"]),
            )
        )


def _check_evidence(
    slide: dict[str, Any],
    slide_no: int,
    profile: dict[str, Any],
    evidence: dict[str, dict[str, Any]],
    findings: list[Finding],
) -> None:
    settings = profile["evidence"]
    if not settings.get("required"):
        return

    facts = slide.get("facts") or []
    for index, fact in enumerate(facts, start=1):
        if not isinstance(fact, dict):
            continue
        ref = fact.get("evidence")
        claim = str(fact.get("claim", ""))[:40]
        if not ref:
            findings.append(
                Finding(
                    severity=ERROR,
                    code="evidence_missing",
                    slide_no=slide_no,
                    message=f"{index} 本目のファクトに出典 ID がありません: 「{claim}…」",
                    hint="research/evidence.yaml に登録して evidence: <id> で参照してください",
                )
            )
            continue
        entry = evidence.get(ref)
        if entry is None:
            findings.append(
                Finding(
                    severity=ERROR,
                    code="evidence_unresolved",
                    slide_no=slide_no,
                    message=f"出典 ID '{ref}' が research/evidence.yaml にありません",
                    hint="ID の打ち間違い、または evidence.yaml への登録漏れです",
                )
            )
            continue
        if not meets_confidence(entry.get("confidence"), settings.get("min_confidence")):
            findings.append(
                Finding(
                    severity=WARNING,
                    code="evidence_weak",
                    slide_no=slide_no,
                    message=(
                        f"出典 '{ref}' の confidence が "
                        f"{entry.get('confidence')!r} で、要求水準 "
                        f"{settings.get('min_confidence')!r} を満たしません"
                    ),
                    hint="一次資料を当たるか、主張のトーンを弱めてください",
                )
            )


# ── デッキ全体のチェック ──────────────────────────────────────


def _check_map_recall(
    slides: list[dict[str, Any]], profile: dict[str, Any], findings: list[Finding]
) -> None:
    rules = profile["storyline_rules"]
    if not rules.get("map_recall"):
        return

    map_stage = rules.get("map_stage")
    if not map_stage:
        findings.append(
            Finding(
                severity=WARNING,
                code="map_stage_unset",
                message=(
                    f"profile '{profile['name']}' は map_recall を要求していますが "
                    "map_stage が設定されていないため判定できません"
                ),
                hint=(
                    f"profiles/{profile['name']}.yaml に "
                    "storyline_rules.map_stage を足してください"
                ),
            )
        )
        return

    storyline = profile["storyline"]
    if map_stage not in storyline:
        findings.append(
            Finding(
                severity=ERROR,
                code="map_stage_invalid",
                message=f"map_stage '{map_stage}' が storyline にありません",
            )
        )
        return

    map_index = storyline.index(map_stage)
    for slide_no, slide in enumerate(slides, start=1):
        stage = slide.get("stage")
        if stage not in storyline:
            continue
        if storyline.index(stage) <= map_index:
            continue
        if not slide.get("map_recall"):
            findings.append(
                Finding(
                    severity=ERROR,
                    code="map_recall_missing",
                    slide_no=slide_no,
                    message=f"'{map_stage}' より後ろのスライドに map_recall がありません",
                    hint=(
                        "「全体像のどこの話か」を1行で再掲してください。"
                        "これが無いと聞き手は渡した地図を見失います"
                    ),
                )
            )


def _check_conclusion_first(
    slides: list[dict[str, Any]], profile: dict[str, Any], findings: list[Finding]
) -> None:
    rules = profile["storyline_rules"]
    if not rules.get("conclusion_first"):
        return

    stage = rules.get("conclusion_stage")
    if not stage:
        findings.append(
            Finding(
                severity=WARNING,
                code="conclusion_stage_unset",
                message=(
                    f"profile '{profile['name']}' は結論先出しを要求していますが "
                    "conclusion_stage が設定されていないため判定できません"
                ),
            )
        )
        return

    limit = rules.get("conclusion_max_slide_no", 3)
    matches = [
        slide_no for slide_no, s in enumerate(slides, start=1) if s.get("stage") == stage
    ]
    if not matches:
        findings.append(
            Finding(
                severity=ERROR,
                code="conclusion_missing",
                message=f"結論スライド（stage: '{stage}'）がありません",
                hint="結論を全部言い切るスライドを前方に置いてください",
            )
        )
        return
    earliest = min(matches)
    if earliest > limit:
        findings.append(
            Finding(
                severity=ERROR,
                code="conclusion_too_late",
                slide_no=earliest,
                message=f"結論スライドが {earliest} 枚目です（{limit} 枚目までに置いてください）",
            )
        )


def _check_storyline_coverage(
    slides: list[dict[str, Any]], profile: dict[str, Any], findings: list[Finding]
) -> None:
    storyline = profile["storyline"]
    if not storyline:
        return

    used = [s.get("stage") for s in slides if s.get("stage") in storyline]
    if not used:
        # stage 自体が無いのか、付いてはいるが profile に合っていないのかで
        # 打つべき手が違うので、メッセージを分ける
        tagged_at_all = any(s.get("stage") for s in slides)
        if tagged_at_all:
            findings.append(
                Finding(
                    severity=WARNING,
                    code="stage_profile_mismatch",
                    message=(
                        "stage は付いていますが、どれも profile "
                        f"'{profile['name']}' の storyline に一致しません"
                    ),
                    hint="profile を取り違えているか、構成を作り直す必要があります",
                )
            )
        else:
            findings.append(
                Finding(
                    severity=WARNING,
                    code="no_stage_tagged",
                    message="どのスライドにも stage が付いていないため storyline を検証できません",
                    hint="各スライドに stage を付けると、話の抜けと順序を機械的に検出できます",
                )
            )
        return

    missing = [stage for stage in storyline if stage not in used]
    if missing:
        findings.append(
            Finding(
                severity=WARNING,
                code="storyline_gap",
                message="storyline の段が使われていません: " + " / ".join(missing),
                hint="意図的に省いたのなら無視して構いません",
            )
        )

    indices = [storyline.index(stage) for stage in used]
    if indices != sorted(indices):
        findings.append(
            Finding(
                severity=WARNING,
                code="storyline_unordered",
                message="stage が storyline の順に並んでいません（話が行き来しています）",
                hint="抽象度が乱高下していないか確認してください",
            )
        )


# ── まとめ役 ──────────────────────────────────────────────────


def validate_deck(deck_dir: Path, profiles_dir: Path | None = None) -> Report:
    """デッキ1つを検証してレポートを返す。"""
    deck_dir = deck_dir.resolve()
    data = _load_yaml(deck_dir / SLIDES_RELPATH, "スライド定義")
    if not isinstance(data, dict):
        raise ValidationError(f"{deck_dir / SLIDES_RELPATH} はマッピングである必要があります")

    findings: list[Finding] = []
    structurally_ok = _check_schema(data, findings)

    deck = data.get("deck") or {}
    profile_name = deck.get("profile")
    if not profile_name:
        raise ValidationError("deck.profile が指定されていません")

    try:
        profile = load_profile(profile_name, profiles_dir)
    except ProfileError as exc:
        raise ValidationError(str(exc)) from exc

    slides = data.get("slides") or []
    report = Report(
        deck_dir=str(deck_dir),
        profile=profile_name,
        slide_count=len(slides),
        findings=findings,
    )

    if not structurally_ok:
        # 構造が壊れている状態で個別チェックを回しても雑音が増えるだけ
        return report

    evidence = load_evidence(deck_dir)

    for slide_no, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            continue
        _check_required_fields(slide, slide_no, profile, findings)
        _check_unknown_fields(slide, slide_no, profile, findings)
        _check_title(slide, slide_no, profile, findings)
        _check_body(slide, slide_no, profile, findings)
        _check_stage(slide, slide_no, profile, findings)
        _check_evidence(slide, slide_no, profile, evidence, findings)

    _check_map_recall(slides, profile, findings)
    _check_conclusion_first(slides, profile, findings)
    _check_storyline_coverage(slides, profile, findings)

    findings.sort(key=lambda f: (f.slide_no if f.slide_no is not None else -1, f.severity))
    return report


def format_report(report: Report, strict: bool = False) -> str:
    lines = [
        f"デッキ: {report.deck_dir}",
        f"profile: {report.profile} / スライド {report.slide_count} 枚",
        "",
    ]
    if not report.findings:
        lines.append("指摘なし。")
        return "\n".join(lines)

    for finding in report.findings:
        lines.append(finding.format())

    lines.append("")
    lines.append(f"ERROR {len(report.errors)} 件 / WARNING {len(report.warnings)} 件")
    if report.ok(strict):
        lines.append("合格。")
    elif report.errors:
        lines.append("不合格。ERROR を解消してください。")
    else:
        lines.append("--strict のため不合格。WARNING を解消してください。")
    return "\n".join(lines)


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.validate_slides",
        description="02-slides.yaml を profile に照らして検証する",
    )
    parser.add_argument("deck_dir", type=Path, help="decks/<デッキ名>")
    parser.add_argument("--json", action="store_true", help="JSON で出力する")
    parser.add_argument("--strict", action="store_true", help="WARNING も失敗扱いにする")
    parser.add_argument(
        "--profiles-dir", type=Path, default=None, help="profiles/ の場所を明示する"
    )
    args = parser.parse_args(argv)

    try:
        report = validate_deck(args.deck_dir, args.profiles_dir)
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
