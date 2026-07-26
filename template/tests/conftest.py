"""テスト共通のフィクスチャ。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
REAL_PROFILES_DIR = REPO_ROOT / "profiles"


@pytest.fixture
def real_profiles_dir() -> Path:
    """同梱されている本物の profiles/ ディレクトリ。"""
    return REAL_PROFILES_DIR


@pytest.fixture
def profiles_factory(tmp_path: Path):
    """合成 profile を書いて、そのディレクトリを返すファクトリ。

    _schema.yaml は本物をコピーするので、スキーマ違反も本番と同じように落ちる。
    """
    directory = tmp_path / "profiles"
    directory.mkdir()
    shutil.copy(REAL_PROFILES_DIR / "_schema.yaml", directory / "_schema.yaml")

    def write(name: str, data: dict) -> Path:
        path = directory / f"{name}.yaml"
        path.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
        )
        return directory

    write.dir = directory  # type: ignore[attr-defined]
    return write
