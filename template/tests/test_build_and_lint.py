"""pptx の生成と、生成物の読み戻し検査。

守りたいのは2点。
  1. 全ページで部品が同じ座標に置かれること（design-checklist の「位置を統一」）
  2. 生成したものを lint にかけると素通しできること（往復が閉じていること）
そのうえで、意図的に崩したときに lint が気づくことを確かめる。
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml
from pptx import Presentation
from pptx.util import Cm, Pt

from tools.build_pptx import build_deck
from tools.lint_deck import PLACEHOLDER_MARK, lint_deck
from tools.validate_slides import ERROR, WARNING, ValidationError

FIXTURE_DECK = Path(__file__).resolve().parent / "fixtures" / "decks" / "technical-ok"


@pytest.fixture
def deck(tmp_path: Path, real_profiles_dir: Path):
    target = tmp_path / "deck"
    shutil.copytree(FIXTURE_DECK, target)
    slides_path = target / "output" / "02-slides.yaml"

    class Deck:
        path = target

        def mutate(self, fn) -> None:
            data = yaml.safe_load(slides_path.read_text(encoding="utf-8"))
            fn(data)
            slides_path.write_text(
                yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )

        def build(self) -> Path:
            return build_deck(target, profiles_dir=real_profiles_dir)

        def lint(self):
            return lint_deck(target, profiles_dir=real_profiles_dir)

    return Deck()


def codes(report, severity: str | None = None) -> list[str]:
    return [f.code for f in report.findings if severity is None or f.severity == severity]


def shapes_at(presentation, name_filter=None):
    """(slide_no, left_cm, top_cm, text) を全部返す。"""
    rows = []
    for slide_no, slide in enumerate(presentation.slides, start=1):
        for shape in slide.shapes:
            text = shape.text_frame.text if shape.has_text_frame else ""
            if name_filter and name_filter not in text:
                continue
            rows.append((slide_no, round(shape.left.cm, 2), round(shape.top.cm, 2), text))
    return rows


class TestBuild:
    def test_スライド枚数が一致する(self, deck):
        presentation = Presentation(str(deck.build()))
        assert len(presentation.slides) == 7

    def test_16対9の寸法になる(self, deck):
        presentation = Presentation(str(deck.build()))
        assert round(presentation.slide_width.cm, 1) == 33.9
        assert round(presentation.slide_height.cm, 1) == 19.1

    def test_4対3も選べる(self, deck):
        deck.mutate(lambda d: d["deck"].update(aspect="4:3"))
        presentation = Presentation(str(deck.build()))
        assert round(presentation.slide_width.cm, 1) == 25.4

    def test_未知のアスペクト比は弾く(self, deck):
        deck.mutate(lambda d: d["deck"].update(aspect="21:9"))
        with pytest.raises(ValidationError, match="aspect"):
            deck.build()

    def test_タイトルは全ページ同じ座標にある(self, deck):
        presentation = Presentation(str(deck.build()))
        titles = [
            (s, x, y)
            for s, x, y, text in shapes_at(presentation)
            if text and any(text.startswith(t) for t in ("slidekit ", "YAML ", "検証", "validate", "口頭", "図は", "論理"))
        ]
        positions = {(x, y) for _, x, y in titles}
        assert len(positions) == 1, f"タイトルの位置がばらけています: {positions}"

    def test_ページ番号が全ページ同じ座標にある(self, deck):
        presentation = Presentation(str(deck.build()))
        numbers = [
            (x, y)
            for _, x, y, text in shapes_at(presentation)
            if text.strip().isdigit()
        ]
        assert len(numbers) == 7
        assert len(set(numbers)) == 1

    def test_ページ番号は1から振られる(self, deck):
        presentation = Presentation(str(deck.build()))
        values = [
            int(text) for _, _, _, text in shapes_at(presentation) if text.strip().isdigit()
        ]
        assert values == [1, 2, 3, 4, 5, 6, 7]

    def test_日本語フォントがeaにも入る(self, deck):
        # a:latin だけだと PowerPoint が日本語に別フォントを当ててしまう
        presentation = Presentation(str(deck.build()))
        run = presentation.slides[0].shapes[0].text_frame.paragraphs[0].runs[0]
        xml = run._r.xml
        assert 'typeface="メイリオ UI"' in xml
        assert "<a:ea" in xml

    def test_タイトルはprofileの指定ptになる(self, deck):
        presentation = Presentation(str(deck.build()))
        # technical は title_pt: 28
        sizes = {
            run.font.size.pt
            for slide in presentation.slides
            for shape in slide.shapes
            if shape.has_text_frame and abs(shape.top.cm - 1.6) < 0.05
            for para in shape.text_frame.paragraphs
            for run in para.runs
        }
        assert sizes == {28.0}

    def test_min_ptを下回る文字を作らない(self, deck):
        presentation = Presentation(str(deck.build()))
        sizes = [
            run.font.size.pt
            for slide in presentation.slides
            for shape in slide.shapes
            if shape.has_text_frame
            for para in shape.text_frame.paragraphs
            for run in para.runs
            if run.font.size and run.font.name != "Consolas"
        ]
        assert sizes and min(sizes) >= 16  # technical の min_pt


class TestFigurePlaceholder:
    def test_図のあるスライドに枠と指示が入る(self, deck):
        presentation = Presentation(str(deck.build()))
        rows = shapes_at(presentation, PLACEHOLDER_MARK)
        # フィクスチャで図があるのは 2 枚目と 5 枚目
        assert sorted({r[0] for r in rows}) == [2, 5]

    def test_作図指示が枠の中に書かれている(self, deck):
        presentation = Presentation(str(deck.build()))
        text = next(r[3] for r in shapes_at(presentation, PLACEHOLDER_MARK))
        assert "狙い:" in text
        assert "要素:" in text
        assert "※" in text  # note_for_author

    def test_図が無ければ枠も作らない(self, deck):
        deck.mutate(lambda d: [s.pop("figure", None) for s in d["slides"]])
        presentation = Presentation(str(deck.build()))
        assert shapes_at(presentation, PLACEHOLDER_MARK) == []


class TestLintRoundTrip:
    def test_生成直後はERRORゼロ(self, deck):
        deck.build()
        report = deck.lint()
        assert report.errors == []

    def test_未差し替えの図を警告する(self, deck):
        deck.build()
        report = deck.lint()
        placeholder = [f for f in report.findings if f.code == "figure_placeholder"]
        assert sorted(f.slide_no for f in placeholder) == [2, 5]

    def test_pptxが無ければ例外(self, deck):
        with pytest.raises(ValidationError, match="deck-build"):
            deck.lint()


class TestLintDetectsDamage:
    """人が PowerPoint で触って崩したケースを検出できるか。"""

    def _edit(self, path: Path, fn):
        presentation = Presentation(str(path))
        fn(presentation)
        presentation.save(str(path))

    def test_位置をずらすと気づく(self, deck):
        path = deck.build()
        self._edit(path, lambda p: setattr(p.slides[0].shapes[1], "left", Cm(7.3)))
        report = deck.lint()
        assert "position_drift" in codes(report, WARNING)

    def test_フォントを変えると落ちる(self, deck):
        path = deck.build()

        def fn(p):
            run = p.slides[0].shapes[1].text_frame.paragraphs[0].runs[0]
            run.font.name = "Arial"

        self._edit(path, fn)
        report = deck.lint()
        assert "font_mismatch" in codes(report, ERROR)

    def test_文字を小さくしすぎると落ちる(self, deck):
        path = deck.build()

        def fn(p):
            run = p.slides[1].shapes[2].text_frame.paragraphs[0].runs[0]
            run.font.size = Pt(9)

        self._edit(path, fn)
        report = deck.lint()
        assert "font_too_small" in codes(report, ERROR)

    def test_タイトルを縮めると落ちる(self, deck):
        path = deck.build()

        def fn(p):
            run = p.slides[0].shapes[1].text_frame.paragraphs[0].runs[0]
            run.font.size = Pt(20)

        self._edit(path, fn)
        report = deck.lint()
        assert "title_too_small" in codes(report, ERROR)

    def test_コードブロックの等幅は咎めない(self, deck):
        deck.mutate(
            lambda d: d["slides"][0].update(
                code={"lang": "python", "content": "print('hello')"}
            )
        )
        deck.build()
        report = deck.lint()
        assert "font_mismatch" not in codes(report)
