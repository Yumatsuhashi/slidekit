"""profile の読み込み・継承・検証のテスト。

ここで守りたいのは「ルールは profile が持ち、ツールにハードコードされていない」
という設計。同じスキーマでも profile が違えば結果が変わることを固定する。
"""

from __future__ import annotations

import pytest

from tools.profile import (
    DEFAULTS,
    ProfileError,
    available_profiles,
    load_profile,
    meets_confidence,
)


class TestAvailableProfiles:
    def test_同梱の3つが見える(self, real_profiles_dir):
        names = available_profiles(real_profiles_dir)
        assert names == ["consulting", "lt", "technical"]

    def test_スキーマファイルは候補に出ない(self, real_profiles_dir):
        assert "_schema" not in available_profiles(real_profiles_dir)


class TestTechnicalProfile:
    def test_前提の明示が必須(self, real_profiles_dir):
        profile = load_profile("technical", real_profiles_dir)
        assert "prerequisites" in profile["required_fields"]

    def test_地図の再掲が有効(self, real_profiles_dir):
        # 3枚目で渡した全体像を5枚目で見失わせないための肝
        profile = load_profile("technical", real_profiles_dir)
        assert profile["storyline_rules"]["map_recall"] is True

    def test_体言止めを許す(self, real_profiles_dir):
        # 「アーキテクチャ全体像」で十分な場面があるため
        profile = load_profile("technical", real_profiles_dir)
        assert profile["title_rules"]["assertive_required"] is False
        assert profile["title_rules"]["forbid_taigendome"] is False

    def test_出典は不要(self, real_profiles_dir):
        profile = load_profile("technical", real_profiles_dir)
        assert profile["evidence"]["required"] is False

    def test_コードブロックを許す(self, real_profiles_dir):
        profile = load_profile("technical", real_profiles_dir)
        assert profile["body_rules"]["code_block_allowed"] is True


class TestConsultingProfile:
    def test_出典が必須(self, real_profiles_dir):
        profile = load_profile("consulting", real_profiles_dir)
        assert profile["evidence"]["required"] is True

    def test_示唆型タイトルを強制し体言止めを禁じる(self, real_profiles_dir):
        profile = load_profile("consulting", real_profiles_dir)
        assert profile["title_rules"]["assertive_required"] is True
        assert profile["title_rules"]["forbid_taigendome"] is True

    def test_結論先出しを要求する(self, real_profiles_dir):
        profile = load_profile("consulting", real_profiles_dir)
        assert profile["storyline_rules"]["conclusion_first"] is True

    def test_コードブロックを許さない(self, real_profiles_dir):
        profile = load_profile("consulting", real_profiles_dir)
        assert profile["body_rules"]["code_block_allowed"] is False


class TestProfileMechanism:
    """profile を変えるとルールが変わる、という機構そのものの検証。"""

    def test_同じ観点でprofileごとに結論が変わる(self, real_profiles_dir):
        technical = load_profile("technical", real_profiles_dir)
        consulting = load_profile("consulting", real_profiles_dir)
        lt = load_profile("lt", real_profiles_dir)

        # 出典の要否は profile 依存であって slidekit の芯ではない
        assert [p["evidence"]["required"] for p in (technical, consulting, lt)] == [
            False,
            True,
            False,
        ]
        # 本文量の上限も profile 依存
        assert technical["body_rules"]["max_bullets"] == 5
        assert lt["body_rules"]["max_bullets"] == 3


class TestDefaults:
    def test_省略したキーは既定値で埋まる(self, profiles_factory):
        directory = profiles_factory(
            "minimal",
            {"name": "minimal", "display_name": "最小", "storyline": ["一段だけ"]},
        )
        profile = load_profile("minimal", directory)

        assert profile["required_fields"] == DEFAULTS["required_fields"]
        assert profile["evidence"]["required"] is False
        assert profile["title_rules"]["max_chars"] is None
        assert profile["figure_map"] == {}

    def test_既定は何も強制しない(self, profiles_factory):
        # 「指定しなければ縛らない」が原則
        directory = profiles_factory(
            "minimal",
            {"name": "minimal", "display_name": "最小", "storyline": ["x"]},
        )
        profile = load_profile("minimal", directory)

        assert profile["title_rules"]["assertive_required"] is False
        assert profile["body_rules"]["max_bullets"] is None
        assert profile["storyline_rules"]["map_recall"] is False


class TestInheritance:
    def test_extendsで親を継承する(self, profiles_factory):
        profiles_factory(
            "base",
            {
                "name": "base",
                "display_name": "土台",
                "storyline": ["A", "B"],
                "review_axes": ["軸1", "軸2"],
                "body_rules": {"max_bullets": 4, "code_block_allowed": False},
            },
        )
        directory = profiles_factory(
            "child",
            {
                "name": "child",
                "display_name": "派生",
                "extends": "base",
                "body_rules": {"max_bullets": 2},
            },
        )
        profile = load_profile("child", directory)

        assert profile["storyline"] == ["A", "B"]  # 親から継承
        assert profile["review_axes"] == ["軸1", "軸2"]
        assert profile["body_rules"]["max_bullets"] == 2  # 子が上書き
        assert profile["body_rules"]["code_block_allowed"] is False  # 親が残る

    def test_配列は置換されマージされない(self, profiles_factory):
        profiles_factory(
            "base",
            {"name": "base", "display_name": "土台", "storyline": ["A", "B", "C"]},
        )
        directory = profiles_factory(
            "child",
            {
                "name": "child",
                "display_name": "派生",
                "extends": "base",
                "storyline": ["X"],
            },
        )
        assert load_profile("child", directory)["storyline"] == ["X"]

    def test_extendsは解決後に残らない(self, profiles_factory):
        profiles_factory(
            "base", {"name": "base", "display_name": "土台", "storyline": ["A"]}
        )
        directory = profiles_factory(
            "child",
            {"name": "child", "display_name": "派生", "extends": "base"},
        )
        assert "extends" not in load_profile("child", directory)

    def test_循環参照は検出される(self, profiles_factory):
        profiles_factory(
            "a",
            {"name": "a", "display_name": "A", "extends": "b", "storyline": ["x"]},
        )
        directory = profiles_factory(
            "b",
            {"name": "b", "display_name": "B", "extends": "a", "storyline": ["x"]},
        )
        with pytest.raises(ProfileError, match="循環"):
            load_profile("a", directory)


class TestValidation:
    def test_未知のキーは拒否される(self, profiles_factory):
        directory = profiles_factory(
            "bad",
            {
                "name": "bad",
                "display_name": "だめ",
                "storyline": ["x"],
                "typo_key": "これは書けない",
            },
        )
        with pytest.raises(ProfileError, match="スキーマに違反"):
            load_profile("bad", directory)

    def test_必須キーの欠落は拒否される(self, profiles_factory):
        directory = profiles_factory("bad", {"name": "bad", "display_name": "だめ"})
        with pytest.raises(ProfileError, match="スキーマに違反"):
            load_profile("bad", directory)

    def test_ファイル名とnameの不一致は拒否される(self, profiles_factory):
        directory = profiles_factory(
            "filename",
            {"name": "ちがう名前", "display_name": "x", "storyline": ["x"]},
        )
        with pytest.raises(ProfileError, match="一致させてください"):
            load_profile("filename", directory)

    def test_存在しないprofileは候補を教えてくれる(self, real_profiles_dir):
        with pytest.raises(ProfileError, match="technical"):
            load_profile("nonexistent", real_profiles_dir)

    def test_confidenceの列挙値は縛られる(self, profiles_factory):
        directory = profiles_factory(
            "bad",
            {
                "name": "bad",
                "display_name": "だめ",
                "storyline": ["x"],
                "evidence": {"min_confidence": "とても高い"},
            },
        )
        with pytest.raises(ProfileError, match="スキーマに違反"):
            load_profile("bad", directory)


class TestMeetsConfidence:
    @pytest.mark.parametrize(
        ("actual", "minimum", "expected"),
        [
            ("high", "medium", True),
            ("medium", "medium", True),
            ("low", "medium", False),
            ("high", None, True),
            (None, "low", False),
            (None, None, True),
            ("でたらめ", "low", False),
        ],
    )
    def test_出典の強さを比較する(self, actual, minimum, expected):
        assert meets_confidence(actual, minimum) is expected
