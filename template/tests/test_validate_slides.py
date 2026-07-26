"""validate_slides の検証。

## このテストの主眼

**「自分の頭の流れで書いたものが落ちないこと」を守る。**

以前は storyline という決められた話の型を持っていて、そこから外れると ERROR で
弾いていた。それをやめたので、ここでは「外れても落ちない」ことを確かめる。
逆に、人が `instructions/02-format.md` の `rules:` で明示的に弾くと決めた数値は
落ちることを確かめる。
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tools.validate_slides import ERROR, WARNING, ValidationError, validate_deck


def run(deck):
    return validate_deck(deck.path, deck.project_root)


def codes(report, severity: str | None = None) -> list[str]:
    return [f.code for f in report.findings if severity is None or f.severity == severity]


class TestHappyPath:
    def test_フィクスチャは指摘ゼロで通る(self, deck):
        report = run(deck)
        assert report.findings == []
        assert report.ok() is True

    def test_スライド数を数えている(self, deck):
        assert run(deck).slide_count == 6


class TestFlexibility:
    """★ここが今回の主眼。決められた型から外れても落ちないこと。"""

    def test_見出しを自由に書いても通る(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(stage="まったく独自の段の名前"))
        assert run(deck).ok() is True

    def test_stageが無くても通る(self, deck):
        deck.mutate(lambda d: [s.pop("stage", None) for s in d["slides"]])
        assert run(deck).ok() is True

    def test_同じstageが何度出てきても通る(self, deck):
        deck.mutate(lambda d: [s.update(stage="ぜんぶ同じ") for s in d["slides"]])
        assert run(deck).ok() is True

    def test_話の順番が行き来しても通る(self, deck):
        def mutate(data):
            slides = data["slides"]
            slides[0], slides[4] = slides[4], slides[0]

        deck.mutate(mutate)
        assert run(deck).ok() is True

    def test_地図の再掲が無くても通る(self, deck):
        deck.mutate(lambda d: [s.pop("map_recall", None) for s in d["slides"]])
        assert run(deck).ok() is True

    def test_出典が無くても通る(self, deck):
        deck.mutate(lambda d: [s.pop("source", None) for s in d["slides"]])
        assert run(deck).ok() is True

    def test_体言止めのタイトルでも通る(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(title="コンテナの仕組み"))
        assert run(deck).ok() is True

    def test_1枚だけのデッキでも通る(self, deck):
        deck.mutate(lambda d: d.__setitem__("slides", d["slides"][:1]))
        assert run(deck).ok() is True


class TestRulesFromInstructions:
    """人が rules: で弾くと決めた数値は落ちる。"""

    def test_必須フィールドが空だと落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].pop("key_message"))
        report = run(deck)
        assert not report.ok()
        assert any(
            f.code == "required_field" and f.slide_no == 1 and "key_message" in f.message
            for f in report.errors
        )

    def test_空文字も欠落として扱う(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(key_message=""))
        assert "required_field" in codes(run(deck), ERROR)

    def test_タイトルが長すぎると落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(title="あ" * 41))
        assert "title_too_long" in codes(run(deck), ERROR)

    def test_bulletが多すぎると落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(body=[f"項目{i}" for i in range(5)]))
        assert "too_many_bullets" in codes(run(deck), ERROR)

    def test_上限ちょうどは通る(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(body=[f"項目{i}" for i in range(4)]))
        assert "too_many_bullets" not in codes(run(deck))

    def test_bulletが長すぎると落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(body=["あ" * 51]))
        assert "bullet_too_long" in codes(run(deck), ERROR)


class TestRulesAreEditable:
    """★rules を書き換えると検証結果が変わる。設定が人の手にあることの証明。"""

    def test_上限を下げると通っていたものが落ちる(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(body=["あ", "い", "う"]))
        assert run(deck).ok() is True

        deck.set_rule("max_bullets", 2)
        assert "too_many_bullets" in codes(run(deck), ERROR)

    def test_タイトルの上限を下げると落ちる(self, deck):
        assert run(deck).ok() is True
        deck.set_rule("title_max_chars", 5)
        assert "title_too_long" in codes(run(deck), ERROR)

    def test_必須を増やすと落ちる(self, deck):
        deck.set_rule("required_fields", "[title, key_message, source]")
        report = run(deck)
        assert any("source" in f.message for f in report.errors)

    def test_yamlブロックが無くても既定値で動く(self, deck):
        deck.drop_yaml_block()
        report = run(deck)
        assert report.ok() is True
        # 黙って既定値を使わず、必ず人に伝える
        assert any("既定値" in note for note in report.notes)


class TestImages:
    """画像が無くても弾かない。まだ用意していないスライドがあるのは普通。"""

    def test_画像が無くても落ちない(self, deck):
        deck.mutate(
            lambda d: d["slides"][0].update(image={"path": "input/figures/none.png"})
        )
        report = run(deck)
        assert report.ok() is True
        assert "image_missing" in codes(report, WARNING)

    def test_実在する画像は何も言われない(self, deck):
        assert "image_missing" not in codes(run(deck))

    def test_パスはデッキ基準で解決される(self, deck):
        # build_pptx と同じ基準であること。ずれると「validate は通るのに
        # 画像が入らない」という分かりにくい事故になる
        image = deck.load()["slides"][1]["image"]
        assert (deck.path / image["path"]).is_file()


class TestUnknownFields:
    def test_知らないキーは警告する(self, deck):
        deck.mutate(lambda d: d["slides"][0].update(typo_key="x"))
        report = run(deck)
        assert "unknown_field" in codes(report, WARNING)
        # 警告なので通る
        assert report.ok() is True


class TestFailureModes:
    def test_ファイルが無ければ例外(self, tmp_path: Path):
        with pytest.raises(ValidationError, match="ありません"):
            validate_deck(tmp_path)

    def test_スキーマ違反は個別チェックより先に報告される(self, deck):
        deck.mutate(lambda d: d["slides"][0].pop("title"))
        assert "schema" in codes(run(deck), ERROR)

    def test_YAMLが壊れていれば例外(self, deck):
        (deck.path / "output" / "02-slides.yaml").write_text(
            "deck: [壊れた\n", encoding="utf-8"
        )
        with pytest.raises(ValidationError, match="壊れて"):
            run(deck)

    def test_廃止したprofileキーは弾く(self, deck):
        deck.mutate(lambda d: d.__setitem__("profile", "technical"))
        assert "schema" in codes(run(deck), ERROR)


class TestStrictMode:
    def test_警告のみならstrictでなければ合格(self, deck):
        deck.mutate(
            lambda d: d["slides"][0].update(image={"path": "input/figures/none.png"})
        )
        report = run(deck)
        assert not report.errors
        assert report.ok() is True
        assert report.ok(strict=True) is False


class TestFixtureIntent:
    """フィクスチャが「型から外れている」ことを固定する。

    ここが崩れると、柔軟化のテストが意味を失う。
    """

    def test_フィクスチャは意図的に型から外れている(self, deck):
        data = deck.load()
        stages = [s.get("stage") for s in data["slides"]]

        # 「ハマったところ」が仕組みの説明より前に来ている
        assert stages.index("ハマったところ") < stages.index("仕組み")
        # 地図の再掲を使っていない
        assert all("map_recall" not in s for s in data["slides"])
        # 出典を書いていない
        assert all("source" not in s for s in data["slides"])
        # それでも通る
        assert run(deck).ok() is True

    def test_資料本体が同梱されている(self, deck):
        notes = deck.path / "input" / "notes.md"
        assert notes.is_file()
        # 画像記法が入っていること（/deck-split が拾う対象）
        assert "![](figures/" in notes.read_text(encoding="utf-8")

    def test_YAMLの画像が資料の記法と対応している(self, deck):
        notes = (deck.path / "input" / "notes.md").read_text(encoding="utf-8")
        data = yaml.safe_load(
            (deck.path / "output" / "02-slides.yaml").read_text(encoding="utf-8")
        )
        used = {s["image"]["path"] for s in data["slides"] if s.get("image")}
        assert used
        for path in used:
            assert Path(path).name in notes
