"""validate_slides の検証。

計画の合格条件「同じ slides.yaml で deck.profile を切り替えると結果が変わる」を
ここで固定する。個別のルールは profile 側にあり、ツールにハードコードされて
いないことを、意図的に壊す逆テストで確かめる。
"""

from __future__ import annotations

import copy
import shutil
from pathlib import Path

import pytest
import yaml

from tools.validate_slides import ERROR, WARNING, ValidationError, validate_deck

FIXTURE_DECK = Path(__file__).resolve().parent / "fixtures" / "decks" / "technical-ok"


@pytest.fixture
def deck(tmp_path: Path, real_profiles_dir: Path):
    """フィクスチャのデッキをコピーし、書き換えて検証できるようにする。"""
    target = tmp_path / "deck"
    shutil.copytree(FIXTURE_DECK, target)
    slides_path = target / "output" / "02-slides.yaml"

    class Deck:
        path = target

        def load(self) -> dict:
            return yaml.safe_load(slides_path.read_text(encoding="utf-8"))

        def save(self, data: dict) -> None:
            slides_path.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )

        def mutate(self, fn) -> None:
            data = self.load()
            fn(data)
            self.save(data)

        def write_evidence(self, entries: list[dict]) -> None:
            research = target / "research"
            research.mkdir(exist_ok=True)
            (research / "evidence.yaml").write_text(
                yaml.safe_dump(entries, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )

        def run(self):
            return validate_deck(target, real_profiles_dir)

    return Deck()


def codes(report, severity: str | None = None) -> list[str]:
    return [f.code for f in report.findings if severity is None or f.severity == severity]


class TestHappyPath:
    def test_フィクスチャは指摘ゼロで通る(self, deck):
        report = deck.run()
        assert report.findings == []
        assert report.ok() is True

    def test_スライド数を数えている(self, deck):
        assert deck.run().slide_count == 7


class TestProfileSwitching:
    """profile 機構が効いていることの証明。"""

    def test_profileを変えるだけで結果が変わる(self, deck):
        before = deck.run()
        assert before.ok() is True

        deck.mutate(lambda d: d["deck"].update(profile="consulting"))
        after = deck.run()

        assert after.ok() is False
        # consulting だけが要求するフィールドで落ちている
        assert "required_field" in codes(after, ERROR)
        messages = " ".join(f.message for f in after.errors)
        for required_only_in_consulting in ("subtitle", "facts", "logic", "source", "notes"):
            assert required_only_in_consulting in messages

    def test_技術資料の前提フィールドはコンサルでは未知扱いになる(self, deck):
        deck.mutate(lambda d: d["deck"].update(profile="consulting"))
        report = deck.run()
        unknown = [f for f in report.findings if f.code == "unknown_field"]
        assert any("prerequisites" in f.message for f in unknown)

    def test_stageがprofileに合わないことを検出する(self, deck):
        deck.mutate(lambda d: d["deck"].update(profile="consulting"))
        report = deck.run()
        assert "stage_profile_mismatch" in codes(report, WARNING)
        # stage は付いているのに「付いていない」と言わないこと
        assert "no_stage_tagged" not in codes(report)


class TestRequiredFields:
    def test_前提を消すと落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][1].pop("prerequisites"))
        report = deck.run()
        assert not report.ok()
        assert any(
            f.code == "required_field" and f.slide_no == 2 and "prerequisites" in f.message
            for f in report.errors
        )

    def test_空文字も欠落として扱う(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(key_message=""))
        assert "required_field" in codes(deck.run(), ERROR)


class TestBodyRules:
    def test_bulletを増やしすぎると落ちる(self, deck):
        # technical の上限は 5 本
        deck.mutate(lambda d: d["slides"][1].update(body=[f"項目{i}" for i in range(6)]))
        report = deck.run()
        assert "too_many_bullets" in codes(report, ERROR)

    def test_上限ちょうどは通る(self, deck):
        deck.mutate(lambda d: d["slides"][1].update(body=[f"項目{i}" for i in range(5)]))
        assert "too_many_bullets" not in codes(deck.run())

    def test_bulletが長すぎると落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][1].update(body=["あ" * 61]))
        assert "bullet_too_long" in codes(deck.run(), ERROR)

    def test_bulletの行数超過を検出する(self, deck):
        deck.mutate(lambda d: d["slides"][1].update(body=["1行目\n2行目\n3行目"]))
        assert "bullet_too_many_lines" in codes(deck.run(), ERROR)

    def test_コードを許さないprofileではコードが落ちる(self, deck):
        def mutate(data):
            data["deck"]["profile"] = "consulting"
            data["slides"][0]["code"] = {"lang": "python", "content": "print(1)"}

        deck.mutate(mutate)
        assert "code_not_allowed" in codes(deck.run(), ERROR)

    def test_コードを許すprofileでは通る(self, deck):
        deck.mutate(
            lambda d: d["slides"][0].update(code={"lang": "python", "content": "print(1)"})
        )
        assert "code_not_allowed" not in codes(deck.run())


class TestTitleRules:
    def test_長すぎるタイトルは落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(title="あ" * 41))
        assert "title_too_long" in codes(deck.run(), ERROR)

    def test_技術資料では体言止めを咎めない(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(title="アーキテクチャ全体像"))
        assert "title_not_assertive" not in codes(deck.run())

    def test_コンサルでは体言止めを警告する(self, deck):
        def mutate(data):
            data["deck"]["profile"] = "consulting"
            data["slides"][0]["title"] = "類似企業比較"

        deck.mutate(mutate)
        report = deck.run()
        assert "title_not_assertive" in codes(report, WARNING)
        # 推定なので ERROR にはしない
        assert "title_not_assertive" not in codes(report, ERROR)

    def test_言い切っていれば警告しない(self, deck):
        def mutate(data):
            data["deck"]["profile"] = "consulting"
            data["slides"][0]["title"] = "A社はB社対比で収益性が高い"

        deck.mutate(mutate)
        not_assertive = [f for f in deck.run().findings if f.code == "title_not_assertive"]
        assert not any(f.slide_no == 1 for f in not_assertive)


class TestMapRecall:
    """technical の肝。地図を渡した後は毎回どこの話か再掲させる。"""

    def test_地図の後で再掲を消すと落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][3].pop("map_recall"))
        report = deck.run()
        assert any(
            f.code == "map_recall_missing" and f.slide_no == 4 for f in report.errors
        )

    def test_地図より前のスライドには要求しない(self, deck):
        # 1枚目は「これは何か」で map_stage より前
        report = deck.run()
        assert "map_recall_missing" not in codes(report)

    def test_map_recallを要求しないprofileでは咎めない(self, deck):
        def mutate(data):
            data["deck"]["profile"] = "lt"
            for slide in data["slides"]:
                slide.pop("map_recall", None)

        deck.mutate(mutate)
        assert "map_recall_missing" not in codes(deck.run())


class TestConclusionFirst:
    def test_結論が無いコンサルデッキは落ちる(self, deck):
        deck.mutate(lambda d: d["deck"].update(profile="consulting"))
        assert "conclusion_missing" in codes(deck.run(), ERROR)

    def test_結論が後ろすぎると落ちる(self, deck):
        def mutate(data):
            data["deck"]["profile"] = "consulting"
            for slide in data["slides"]:
                slide["stage"] = "答えを支える柱"
            data["slides"][5]["stage"] = "エグゼクティブサマリー（結論を全部言う）"

        deck.mutate(mutate)
        report = deck.run()
        assert any(f.code == "conclusion_too_late" for f in report.errors)

    def test_結論が前方にあれば通る(self, deck):
        def mutate(data):
            data["deck"]["profile"] = "consulting"
            for slide in data["slides"]:
                slide["stage"] = "答えを支える柱"
            data["slides"][1]["stage"] = "エグゼクティブサマリー（結論を全部言う）"

        deck.mutate(mutate)
        assert "conclusion_too_late" not in codes(deck.run())


class TestEvidence:
    def _to_consulting_slide(self, data, evidence_ref: str | None):
        """1枚だけコンサルの必須を満たすスライドにする。"""
        fact = {"claim": "売上の約29%を占める", "value": "29%", "as_of": "2024年3月期"}
        if evidence_ref is not None:
            fact["evidence"] = evidence_ref
        data["deck"]["profile"] = "consulting"
        data["slides"] = [
            {
                "stage": "エグゼクティブサマリー（結論を全部言う）",
                "title": "A社はB社対比で収益性が高い",
                "subtitle": "セグメント別に見ると差が明確である",
                "key_message": "収益性の差は事業構成の差から来ている",
                "facts": [fact],
                "logic": {"what": "差がある", "why": "構成が違う", "how": "整理する"},
                "source": "有価証券報告書",
                "notes": "連結ベース",
            }
        ]

    def test_出典IDが無いと落ちる(self, deck):
        deck.mutate(lambda d: self._to_consulting_slide(d, None))
        assert "evidence_missing" in codes(deck.run(), ERROR)

    def test_出典IDが解決できないと落ちる(self, deck):
        deck.mutate(lambda d: self._to_consulting_slide(d, "ev-999"))
        deck.write_evidence([{"id": "ev-001", "claim": "別のこと", "confidence": "high"}])
        report = deck.run()
        assert "evidence_unresolved" in codes(report, ERROR)

    def test_出典IDが解決できれば通る(self, deck):
        deck.mutate(lambda d: self._to_consulting_slide(d, "ev-001"))
        deck.write_evidence(
            [{"id": "ev-001", "claim": "売上の約29%", "confidence": "high"}]
        )
        assert not codes(deck.run(), ERROR)

    def test_出典が弱いと警告する(self, deck):
        # consulting は min_confidence: medium
        deck.mutate(lambda d: self._to_consulting_slide(d, "ev-001"))
        deck.write_evidence([{"id": "ev-001", "claim": "推定値", "confidence": "low"}])
        assert "evidence_weak" in codes(deck.run(), WARNING)

    def test_出典を求めないprofileでは何も言わない(self, deck):
        # technical のまま facts を出典なしで足しても落ちない
        deck.mutate(
            lambda d: d["slides"][0].update(facts=[{"claim": "出典のない主張"}])
        )
        report = deck.run()
        assert "evidence_missing" not in codes(report)
        assert "evidence_unresolved" not in codes(report)


class TestStoryline:
    def test_storylineにない段は落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(stage="存在しない段"))
        assert "unknown_stage" in codes(deck.run(), ERROR)

    def test_段が抜けていると警告する(self, deck):
        deck.mutate(lambda d: d.__setitem__("slides", d["slides"][:2]))
        assert "storyline_gap" in codes(deck.run(), WARNING)

    def test_順序が前後すると警告する(self, deck):
        def mutate(data):
            slides = data["slides"]
            slides[1], slides[4] = copy.deepcopy(slides[4]), copy.deepcopy(slides[1])

        deck.mutate(mutate)
        assert "storyline_unordered" in codes(deck.run(), WARNING)


class TestStrictMode:
    def test_警告のみならstrictでなければ合格(self, deck):
        deck.mutate(lambda d: d.__setitem__("slides", d["slides"][:2]))
        report = deck.run()
        assert not report.errors
        assert report.ok() is True
        assert report.ok(strict=True) is False


class TestFailureModes:
    def test_ファイルが無ければ例外(self, tmp_path, real_profiles_dir):
        with pytest.raises(ValidationError, match="ありません"):
            validate_deck(tmp_path, real_profiles_dir)

    def test_profile未指定は例外(self, deck):
        deck.mutate(lambda d: d["deck"].pop("profile"))
        with pytest.raises(ValidationError):
            deck.run()

    def test_存在しないprofileは例外(self, deck):
        deck.mutate(lambda d: d["deck"].update(profile="ないやつ"))
        with pytest.raises(ValidationError, match="見つかりません"):
            deck.run()

    def test_スキーマ違反は個別チェックより先に報告される(self, deck):
        deck.mutate(lambda d: d["slides"][0].pop("title"))
        report = deck.run()
        assert "schema" in codes(report, ERROR)
