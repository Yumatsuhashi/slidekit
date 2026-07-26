"""design token（フォント・色・座標）の解決。

優先順位は DEFAULT_TOKENS < profile の tokens < references/design-tokens.yaml。
座標は cm で持つ。全ページで同じ座標を使うことが目的なので、スライドごとに
ずらせる余地はわざと作っていない（docs/design-checklist.md の
「位置を全ページで統一」を機械的に守るため）。
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

TOKENS_RELPATH = Path("references") / "design-tokens.yaml"

#: 何も設定が無くても pptx が出るようにするための既定値。
#: y 座標は 16:9 も 4:3 も高さ 19.05cm で共通なのでそのまま使える。
#: 横方向は余白だけを持ち、幅はスライド幅から計算する。
DEFAULT_TOKENS: dict[str, Any] = {
    "font": {
        # メイリオ UI は Windows のフォント。pptx にはフォント名を書き込むだけなので
        # 生成は問題なく、Windows の PowerPoint では正しく出る。macOS では代替表示。
        "family": "メイリオ UI",
        "title_pt": 28,
        "subtitle_pt": 16,
        "body_pt": 18,
        "note_pt": 11,
        "min_pt": 14,
    },
    "colors": {
        "text": "222222",
        "muted": "666666",
        "accent": "C00000",
        "figure_frame": "9DC3E6",
        "figure_fill": "F2F7FC",
        "figure_text": "44546A",
    },
    "layout": {
        "margin_left": 2.0,
        "margin_right": 2.0,
        "section_label": {"y": 0.8, "h": 0.7},
        "title": {"y": 1.6, "h": 1.9},
        "map_recall": {"y": 3.5, "h": 0.9},
        "content": {"y": 4.7, "h": 11.9},
        "footer": {"y": 16.9, "h": 1.3},
        "page_number": {"y": 17.9, "w": 2.0, "h": 0.7},
        # 本文と図を並べるときの、本文が占める割合
        "body_ratio": 0.45,
        "gap": 0.6,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def find_project_root(start: Path) -> Path:
    """references/ か profiles/ を持つ親ディレクトリを探す。"""
    current = start.resolve()
    for candidate in [current, *current.parents]:
        if (candidate / "profiles").is_dir():
            return candidate
    return current


def resolve_tokens(
    profile: dict[str, Any],
    project_root: Path | None = None,
) -> dict[str, Any]:
    """既定値 → profile → references/design-tokens.yaml の順に重ねる。"""
    tokens = _deep_merge(DEFAULT_TOKENS, profile.get("tokens") or {})

    if project_root is not None:
        path = project_root / TOKENS_RELPATH
        if path.is_file():
            override = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            tokens = _deep_merge(tokens, override)

    return tokens


def clamp_pt(value: float, tokens: dict[str, Any]) -> float:
    """min_pt を下回るフォントサイズを持ち上げる。

    「14pt 以上で読める分量に」という規約を、生成時に破れないようにする。
    """
    minimum = tokens["font"].get("min_pt")
    if minimum is None:
        return value
    return max(float(value), float(minimum))
