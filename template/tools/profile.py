"""profile（デッキの型）の読み込み・継承解決・検証。

profile は「示唆型タイトル必須」「出典必須」といったルールを持つ。これらは
slidekit の芯ではないので、ツール側にハードコードしないこと。同じ
02-slides.yaml でも deck.profile を変えると検証結果が変わるのが正しい挙動。

CLI:
    python -m tools.profile list
    python -m tools.profile show technical
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

import yaml

try:
    import jsonschema
except ImportError:  # pragma: no cover - 実行環境では requirements で入る
    jsonschema = None

SCHEMA_FILENAME = "_schema.yaml"

#: profile が省略したキーの既定値。
#: 「何も指定しなければ何も強制しない」を原則にしている。ルールは profile が
#: 明示的に書いたときだけ効く。
DEFAULTS: dict[str, Any] = {
    "description": "",
    "required_fields": ["title", "key_message"],
    "optional_fields": [],
    "title_rules": {
        "assertive_required": False,
        "forbid_taigendome": False,
        "max_chars": None,
    },
    "body_rules": {
        "max_bullets": None,
        "max_lines_per_bullet": None,
        "max_chars_per_bullet": None,
        "code_block_allowed": True,
    },
    "storyline": [],
    "storyline_rules": {
        "map_recall": False,
        "conclusion_first": False,
    },
    "figure_map": {},
    "review_axes": [],
    "evidence": {
        "required": False,
        "min_confidence": "low",
    },
    "tokens": {},
    "interview_focus": [],
}

#: 継承やマージのときに「上書き」ではなく「浅いマージ」をするキー。
#: 配列は置換、これらのオブジェクトはキー単位でマージする。
_MERGEABLE_KEYS = frozenset(
    {"title_rules", "body_rules", "storyline_rules", "evidence", "tokens", "figure_map"}
)

#: confidence の強さ。min_confidence の比較に使う。
CONFIDENCE_ORDER = {"low": 0, "medium": 1, "high": 2}


class ProfileError(Exception):
    """profile の読み込み・検証に失敗した。"""


def find_profiles_dir(start: Path | None = None) -> Path:
    """profiles/ ディレクトリを探す。

    カレント（または start）から上へ辿って最初に見つかった profiles/ を返す。
    注入先プロジェクトのどこで実行しても効くようにするため。
    """
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        profiles = candidate / "profiles"
        if (profiles / SCHEMA_FILENAME).is_file():
            return profiles
    raise ProfileError(
        f"profiles/ が見つかりません（{current} から上を探索しました）。"
        " slidekit が注入されたプロジェクト内で実行してください。"
    )


def available_profiles(profiles_dir: Path | None = None) -> list[str]:
    """使える profile 名の一覧。_schema.yaml は除く。"""
    directory = profiles_dir or find_profiles_dir()
    names = [
        path.stem
        for path in sorted(directory.glob("*.yaml"))
        if path.name != SCHEMA_FILENAME
    ]
    return names


def _load_schema(profiles_dir: Path) -> dict[str, Any]:
    schema_path = profiles_dir / SCHEMA_FILENAME
    try:
        return yaml.safe_load(schema_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ProfileError(f"{schema_path} を読めません: {exc}") from exc


def _load_raw(profiles_dir: Path, name: str) -> dict[str, Any]:
    path = profiles_dir / f"{name}.yaml"
    if not path.is_file():
        known = ", ".join(available_profiles(profiles_dir)) or "(なし)"
        raise ProfileError(
            f"profile '{name}' が見つかりません（{path}）。使えるのは: {known}"
        )
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ProfileError(f"{path} の YAML が壊れています: {exc}") from exc
    if not isinstance(data, dict):
        raise ProfileError(f"{path} はマッピングである必要があります")
    if data.get("name") != name:
        raise ProfileError(
            f"{path} の name は '{data.get('name')}' ですが、"
            f"ファイル名からは '{name}' が期待されます。一致させてください。"
        )
    return data


def _validate_against_schema(data: dict[str, Any], schema: dict[str, Any], name: str) -> None:
    if jsonschema is None:  # pragma: no cover
        return
    try:
        jsonschema.validate(instance=data, schema=schema)
    except jsonschema.ValidationError as exc:
        location = "/".join(str(part) for part in exc.absolute_path) or "(ルート)"
        raise ProfileError(
            f"profile '{name}' がスキーマに違反しています。\n"
            f"  場所: {location}\n"
            f"  内容: {exc.message}\n"
            f"  ヒント: 書けるキーは profiles/{SCHEMA_FILENAME} を参照してください。"
        ) from exc


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """base に override を重ねる。配列は置換、_MERGEABLE_KEYS のみ浅くマージ。"""
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in _MERGEABLE_KEYS and isinstance(value, dict):
            merged = copy.deepcopy(result.get(key) or {})
            merged.update(value)
            result[key] = merged
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_profile(
    name: str,
    profiles_dir: Path | None = None,
    _seen: tuple[str, ...] = (),
) -> dict[str, Any]:
    """profile を読み、extends を解決し、既定値を埋めて返す。

    マージ順は DEFAULTS < 親 profile < 子 profile。
    """
    directory = profiles_dir or find_profiles_dir()

    if name in _seen:
        chain = " -> ".join([*_seen, name])
        raise ProfileError(f"profile の extends が循環しています: {chain}")

    raw = _load_raw(directory, name)
    _validate_against_schema(raw, _load_schema(directory), name)

    parent_name = raw.get("extends")
    if parent_name:
        base = load_profile(parent_name, directory, _seen=(*_seen, name))
        # extends 自体は解決済みなので結果には残さない
        base.pop("extends", None)
    else:
        base = copy.deepcopy(DEFAULTS)

    resolved = _merge(base, raw)
    resolved.pop("extends", None)

    # DEFAULTS に無いキーが親経由で欠けることは無いが、念のため埋める
    for key, value in DEFAULTS.items():
        resolved.setdefault(key, copy.deepcopy(value))

    return resolved


def meets_confidence(actual: str | None, minimum: str | None) -> bool:
    """actual の confidence が minimum 以上か。

    未知の値や None は「満たさない」とみなす。出典の強さは黙って通すより
    落とした方が安全なため。
    """
    if not minimum:
        return True
    if actual is None:
        return False
    try:
        return CONFIDENCE_ORDER[actual] >= CONFIDENCE_ORDER[minimum]
    except KeyError:
        return False


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.profile",
        description="profile の一覧表示と解決結果の確認",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="使える profile を一覧する")
    show = sub.add_parser("show", help="継承と既定値を解決した結果を表示する")
    show.add_argument("name")
    show.add_argument(
        "--json", action="store_true", help="YAML ではなく JSON で出力する"
    )

    args = parser.parse_args(argv)

    try:
        if args.command == "list":
            directory = find_profiles_dir()
            for name in available_profiles(directory):
                profile = load_profile(name, directory)
                print(f"{name:12s} {profile['display_name']}")
            return 0

        profile = load_profile(args.name)
        if args.json:
            print(json.dumps(profile, ensure_ascii=False, indent=2))
        else:
            print(yaml.safe_dump(profile, allow_unicode=True, sort_keys=False))
        return 0
    except ProfileError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(_cli())
