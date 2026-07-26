"""テスト共通のフィクスチャ。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_DECK = Path(__file__).resolve().parent / "fixtures" / "decks" / "workshop-ok"


@pytest.fixture
def project_root() -> Path:
    """template/ 自体をプロジェクトルートとして使う（instructions/ がある）。"""
    return REPO_ROOT


@pytest.fixture
def deck(tmp_path: Path):
    """フィクスチャのデッキをコピーし、書き換えて検証できるようにする。

    instructions/ も一緒にコピーするので、設定を差し替えるテストも書ける。
    """
    root = tmp_path / "project"
    root.mkdir()
    shutil.copytree(REPO_ROOT / "instructions", root / "instructions")
    target = root / "decks" / "d"
    target.parent.mkdir()
    shutil.copytree(FIXTURE_DECK, target)
    slides_path = target / "output" / "02-slides.yaml"

    class Deck:
        path = target
        project_root = root

        def load(self) -> dict:
            return yaml.safe_load(slides_path.read_text(encoding="utf-8"))

        def save(self, data: dict) -> None:
            slides_path.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False),
                encoding="utf-8",
            )

        def mutate(self, fn) -> None:
            data = self.load()
            fn(data)
            self.save(data)

        def set_rule(self, key: str, value) -> None:
            """instructions/02-format.md の yaml ブロックの1行を書き換える。"""
            path = root / "instructions" / "02-format.md"
            path.write_text(
                _replace_yaml_scalar(path.read_text(encoding="utf-8"), key, value),
                encoding="utf-8",
            )

        def drop_yaml_block(self) -> None:
            """設定の yaml ブロックを丸ごと消す（既定値で動くことの確認用）。"""
            path = root / "instructions" / "02-format.md"
            text = path.read_text(encoding="utf-8")
            head, _, rest = text.partition("```yaml")
            _, _, tail = rest.partition("```")
            path.write_text(head + tail, encoding="utf-8")

    return Deck()


def _replace_yaml_scalar(text: str, key: str, value) -> str:
    """`  key: old` の行を差し替える。雛形の書式に依存した簡易置換。"""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip().startswith(f"{key}:"):
            indent = line[: len(line) - len(line.lstrip())]
            lines[index] = f"{indent}{key}: {value}"
            break
    else:
        raise AssertionError(f"{key} が見つかりません")
    return "\n".join(lines) + "\n"
