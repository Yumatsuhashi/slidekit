"""設定（フォント・色・座標・数値の上限）の読み込み。

設定は `instructions/02-format.md` の yaml ブロック1つに集まっている。
別に設定ファイルを持たない。「どっちに書くんだっけ」が起きないようにするため。

デッキ固有の上書きは `decks/<名前>/instructions.md` の yaml ブロック。
そちらが共通より強い。

ブロックが無い・壊れている場合は既定値で動く。落とさない。ただし戻り値に
`notes` が入るので、呼び出し側は必ず人に伝えること。黙って既定値を使わない。
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

INSTRUCTIONS_DIRNAME = "instructions"
FORMAT_FILENAME = "02-format.md"
DECK_INSTRUCTIONS_FILENAME = "instructions.md"

#: ```yaml ... ``` を拾う。最初に見つかったものだけを使う。
_YAML_BLOCK = re.compile(r"^```ya?ml\s*\n(.*?)^```", re.MULTILINE | re.DOTALL)

#: 何も設定が無くても pptx が出るようにするための既定値。
#: y 座標は 16:9 も 4:3 も高さ 19.05cm で共通なのでそのまま使える。
#: 横方向は余白だけを持ち、幅はスライド幅から計算する。
DEFAULT_SETTINGS: dict[str, Any] = {
    "font": {
        # メイリオ UI は Windows のフォント。pptx にはフォント名を書き込むだけなので
        # 生成は問題なく、Windows の PowerPoint では正しく出る。macOS では代替表示。
        "family": "メイリオ UI",
        "title_pt": 30,
        "subtitle_pt": 18,
        "body_pt": 20,
        "note_pt": 12,
        "min_pt": 18,
    },
    "rules": {
        # 人が「弾く」と決めた数値だけをここに置く。
        # 良し悪しの判断は instructions/ の自然文を Claude が読んで行う。
        "required_fields": ["title", "key_message"],
        "max_bullets": 4,
        "max_chars_per_bullet": 50,
        "title_max_chars": 40,
    },
    "colors": {
        "text": "222222",
        "muted": "666666",
        "accent": "C00000",
        "secondary": "1F3864",
        "neutral": "7F7F7F",
        "table_highlight": "DEEBF7",
        "figure_frame": "9DC3E6",
        "figure_fill": "F2F7FC",
        "figure_text": "44546A",
    },
    "layout": {
        "margin_left": 2.0,
        "margin_right": 2.0,
        "section_label": {"y": 0.8, "h": 0.7},
        "title": {"y": 1.6, "h": 1.9},
        "subhead": {"y": 3.5, "h": 0.9},
        "content": {"y": 4.7, "h": 11.9},
        "footer": {"y": 16.9, "h": 1.3},
        "page_number": {"y": 17.9, "w": 2.0, "h": 0.7},
        # 本文と画像を並べるときの、本文が占める割合
        "body_ratio": 0.45,
        "gap": 0.6,
    },
}


@dataclass
class Settings:
    """解決済みの設定と、その過程で人に伝えるべきこと。"""

    values: dict[str, Any]
    notes: list[str] = field(default_factory=list)

    @property
    def font(self) -> dict[str, Any]:
        return self.values["font"]

    @property
    def rules(self) -> dict[str, Any]:
        return self.values["rules"]

    @property
    def colors(self) -> dict[str, Any]:
        return self.values["colors"]

    @property
    def layout(self) -> dict[str, Any]:
        return self.values["layout"]

    def clamp_pt(self, value: float) -> float:
        """min_pt を下回るフォントサイズを持ち上げる。

        「入らないから小さくする」ができないようにするための仕掛け。
        入らないときは本文を削るかスライドを分ける、という規約を機械で守る。
        """
        minimum = self.font.get("min_pt")
        if minimum is None:
            return float(value)
        return max(float(value), float(minimum))


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def find_project_root(start: Path) -> Path:
    """instructions/ を持つ親ディレクトリを探す。"""
    current = start.resolve()
    for candidate in [current, *current.parents]:
        if (candidate / INSTRUCTIONS_DIRNAME).is_dir():
            return candidate
    return current


def extract_yaml_block(text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Markdown から最初の yaml ブロックを取り出す。

    戻り値は (パース結果, エラーメッセージ)。ブロックが無ければ (None, None)。
    """
    match = _YAML_BLOCK.search(text)
    if match is None:
        return None, None
    try:
        parsed = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        return None, f"yaml ブロックが壊れています: {exc}"
    if parsed is None:
        return None, None
    if not isinstance(parsed, dict):
        return None, "yaml ブロックはマッピングである必要があります"
    return parsed, None


def _load_block(path: Path, label: str, notes: list[str]) -> dict[str, Any]:
    if not path.is_file():
        notes.append(f"{label} がありません。既定値を使います。")
        return {}
    parsed, error = extract_yaml_block(path.read_text(encoding="utf-8"))
    if error:
        notes.append(f"{label}: {error} 既定値を使います。")
        return {}
    if parsed is None:
        notes.append(f"{label} に yaml ブロックがありません。既定値を使います。")
        return {}
    return parsed


def load_settings(
    project_root: Path | None = None,
    deck_dir: Path | None = None,
) -> Settings:
    """既定値 → instructions/02-format.md → デッキ固有 の順に重ねる。"""
    notes: list[str] = []
    values = copy.deepcopy(DEFAULT_SETTINGS)

    if project_root is not None:
        common = _load_block(
            project_root / INSTRUCTIONS_DIRNAME / FORMAT_FILENAME,
            f"{INSTRUCTIONS_DIRNAME}/{FORMAT_FILENAME}",
            notes,
        )
        values = _deep_merge(values, common)

    if deck_dir is not None:
        deck_path = deck_dir / DECK_INSTRUCTIONS_FILENAME
        if deck_path.is_file():
            parsed, error = extract_yaml_block(deck_path.read_text(encoding="utf-8"))
            if error:
                notes.append(f"{deck_path.name}: {error} 共通の設定のみ使います。")
            elif parsed:
                values = _deep_merge(values, parsed)
                notes.append(f"{deck_path.name} の設定で上書きしました。")

    return Settings(values=values, notes=notes)
