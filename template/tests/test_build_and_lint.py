"""pptx の生成と、生成物の読み戻し検査。

守りたいのは3点。

1. **資料に書いた画像が、対応するスライドに実際に埋め込まれること**
2. 画像が無くても生成が止まらないこと（枠にフォールバック）
3. ページ部品が全ページで同じ座標にあり、生成物を lint に通せること
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pptx import Presentation
from pptx.util import Cm, Pt

from tools.build_pptx import MISSING_IMAGE_MARK, PLACEHOLDER_MARK, build_deck
from tools.lint_deck import PICTURE_SHAPE_TYPE, lint_deck
from tools.validate_slides import ERROR, WARNING, ValidationError


def build(deck):
    return build_deck(deck.path, project_root=deck.project_root)


def lint(deck):
    return lint_deck(deck.path, project_root=deck.project_root)


def codes(report, severity: str | None = None) -> list[str]:
    return [f.code for f in report.findings if severity is None or f.severity == severity]


def pictures(presentation):
    return [
        (slide_no, shape)
        for slide_no, slide in enumerate(presentation.slides, start=1)
        for shape in slide.shapes
        if shape.shape_type == PICTURE_SHAPE_TYPE
    ]


def texts(presentation, needle: str):
    return [
        (slide_no, shape.text_frame.text)
        for slide_no, slide in enumerate(presentation.slides, start=1)
        for shape in slide.shapes
        if shape.has_text_frame and needle in shape.text_frame.text
    ]


class TestBuild:
    def test_スライド枚数が一致する(self, deck):
        result = build(deck)
        assert result.slide_count == 6
        assert len(Presentation(str(result.path)).slides) == 6

    def test_16対9の寸法になる(self, deck):
        presentation = Presentation(str(build(deck).path))
        assert round(presentation.slide_width.cm, 1) == 33.9
        assert round(presentation.slide_height.cm, 1) == 19.1

    def test_4対3も選べる(self, deck):
        deck.mutate(lambda d: d["deck"].update(aspect="4:3"))
        presentation = Presentation(str(build(deck).path))
        assert round(presentation.slide_width.cm, 1) == 25.4

    def test_未知のアスペクト比は弾く(self, deck):
        deck.mutate(lambda d: d["deck"].update(aspect="21:9"))
        with pytest.raises(ValidationError, match="aspect"):
            build(deck)

    def test_ページ番号が1から振られ全ページ同じ座標にある(self, deck):
        presentation = Presentation(str(build(deck).path))
        found = [
            (int(shape.text_frame.text), round(shape.left.cm, 2), round(shape.top.cm, 2))
            for slide in presentation.slides
            for shape in slide.shapes
            if shape.has_text_frame and shape.text_frame.text.strip().isdigit()
        ]
        assert [n for n, _, _ in found] == [1, 2, 3, 4, 5, 6]
        assert len({(x, y) for _, x, y in found}) == 1

    def test_日本語フォントがeaにも入る(self, deck):
        # a:latin だけだと PowerPoint が日本語に別フォントを当ててしまう
        presentation = Presentation(str(build(deck).path))
        run = presentation.slides[0].shapes[0].text_frame.paragraphs[0].runs[0]
        xml = run._r.xml
        assert 'typeface="メイリオ UI"' in xml
        assert "<a:ea" in xml

    def test_min_ptを下回る文字を作らない(self, deck):
        presentation = Presentation(str(build(deck).path))
        sizes = [
            run.font.size.pt
            for slide in presentation.slides
            for shape in slide.shapes
            if shape.has_text_frame
            for para in shape.text_frame.paragraphs
            for run in para.runs
            if run.font.size and run.font.name != "Consolas"
        ]
        assert sizes and min(sizes) >= 18


class TestImageEmbedding:
    """★資料に書いた画像が実際に入ること。"""

    def test_画像が指定どおりのスライドに入る(self, deck):
        presentation = Presentation(str(build(deck).path))
        # フィクスチャは 2枚目と4枚目に画像がある
        assert sorted({no for no, _ in pictures(presentation)}) == [2, 4]

    def test_アスペクト比が保たれる(self, deck):
        presentation = Presentation(str(build(deck).path))
        by_slide = dict(pictures(presentation))
        # vm-vs-container.png は 640x360（16:9）
        wide = by_slide[2]
        assert abs(wide.width.cm / wide.height.cm - 640 / 360) < 0.05
        # layers.png は 400x500（縦長）
        tall = by_slide[4]
        assert abs(tall.width.cm / tall.height.cm - 400 / 500) < 0.05

    def test_説明文が画像の下に入る(self, deck):
        presentation = Presentation(str(build(deck).path))
        assert texts(presentation, "VM とコンテナの違い")

    def test_下配置も選べる(self, deck):
        deck.mutate(lambda d: d["slides"][1]["image"].update(position="below"))
        presentation = Presentation(str(build(deck).path))
        picture = dict(pictures(presentation))[2]
        body = next(
            shape
            for shape in presentation.slides[1].shapes
            if shape.has_text_frame and "ビルドする" in shape.text_frame.text
        )
        # 画像が本文より下にある
        assert picture.top.cm > body.top.cm

    def test_全面配置も選べる(self, deck):
        deck.mutate(lambda d: d["slides"][1]["image"].update(position="full"))
        assert dict(pictures(Presentation(str(build(deck).path))))[2] is not None


class TestMissingImage:
    """画像が無くても生成を止めない。"""

    def test_落ちずに枠が入る(self, deck):
        deck.mutate(
            lambda d: d["slides"][1]["image"].update(path="input/figures/none.png")
        )
        result = build(deck)
        presentation = Presentation(str(result.path))
        assert len(presentation.slides) == 6
        assert texts(presentation, MISSING_IMAGE_MARK)

    def test_人に伝えるためnotesに入る(self, deck):
        deck.mutate(
            lambda d: d["slides"][1]["image"].update(path="input/figures/none.png")
        )
        result = build(deck)
        assert any("見つかりません" in note for note in result.notes)

    def test_lintも警告する(self, deck):
        deck.mutate(
            lambda d: d["slides"][1]["image"].update(path="input/figures/none.png")
        )
        build(deck)
        report = lint(deck)
        assert "image_missing" in codes(report, WARNING)
        assert report.ok() is True


class TestFigurePlaceholder:
    """画像がまだ無いときの作図指示。"""

    def test_figureがあれば枠と指示が入る(self, deck):
        def mutate(data):
            slide = data["slides"][0]
            slide["figure"] = {
                "type": "構成図",
                "intent": "流れを見せる",
                "elements": ["A", "B"],
                "note_for_author": "逆流の矢印は描かない",
            }

        deck.mutate(mutate)
        presentation = Presentation(str(build(deck).path))
        found = texts(presentation, PLACEHOLDER_MARK)
        assert found
        text = found[0][1]
        assert "狙い:" in text
        assert "※" in text

    def test_画像があればfigureより画像を優先する(self, deck):
        deck.mutate(lambda d: d["slides"][1].update(figure={"type": "構成図"}))
        presentation = Presentation(str(build(deck).path))
        assert 2 in {no for no, _ in pictures(presentation)}
        assert not [no for no, _ in texts(presentation, PLACEHOLDER_MARK) if no == 2]


class TestLintRoundTrip:
    def test_生成直後はERRORゼロ(self, deck):
        build(deck)
        assert lint(deck).errors == []

    def test_埋め込んだ画像の枚数を報告する(self, deck):
        build(deck)
        assert any("画像: 2 枚" in note for note in lint(deck).notes)

    def test_pptxが無ければ例外(self, deck):
        with pytest.raises(ValidationError, match="deck-build"):
            lint(deck)


class TestLintDetectsDamage:
    """人が PowerPoint で触って崩したケースを検出できるか。"""

    def _edit(self, path: Path, fn):
        presentation = Presentation(str(path))
        fn(presentation)
        presentation.save(str(path))

    def test_ページ部品をずらすと気づく(self, deck):
        path = build(deck).path
        # タイトルを内容領域の外へ動かす
        self._edit(path, lambda p: setattr(p.slides[0].shapes[1], "top", Cm(0.2)))
        assert "position_drift" in codes(lint(deck), WARNING)

    def test_フォントを変えると落ちる(self, deck):
        path = build(deck).path

        def fn(p):
            p.slides[0].shapes[1].text_frame.paragraphs[0].runs[0].font.name = "Arial"

        self._edit(path, fn)
        assert "font_mismatch" in codes(lint(deck), ERROR)

    def test_文字を小さくしすぎると落ちる(self, deck):
        path = build(deck).path

        def fn(p):
            p.slides[0].shapes[2].text_frame.paragraphs[0].runs[0].font.size = Pt(9)

        self._edit(path, fn)
        assert "font_too_small" in codes(lint(deck), ERROR)

    def test_タイトルを縮めると落ちる(self, deck):
        path = build(deck).path

        def fn(p):
            p.slides[0].shapes[1].text_frame.paragraphs[0].runs[0].font.size = Pt(20)

        self._edit(path, fn)
        assert "title_too_small" in codes(lint(deck), ERROR)

    def test_画像を領域外へ動かすと気づく(self, deck):
        path = build(deck).path

        def fn(p):
            picture = next(
                sh for sh in p.slides[1].shapes if sh.shape_type == PICTURE_SHAPE_TYPE
            )
            picture.top = Cm(0.1)

        self._edit(path, fn)
        assert "image_outside_content" in codes(lint(deck), WARNING)

    def test_コードブロックの等幅は咎めない(self, deck):
        deck.mutate(
            lambda d: d["slides"][0].update(
                code={"lang": "python", "content": "print('hello')"}
            )
        )
        build(deck)
        assert "font_mismatch" not in codes(lint(deck))


class TestSettingsAffectOutput:
    """★instructions/02-format.md を変えると生成物が変わる。"""

    def test_フォントを変えると生成物が変わる(self, deck):
        deck.set_rule("family", "Yu Gothic UI")
        presentation = Presentation(str(build(deck).path))
        run = presentation.slides[0].shapes[1].text_frame.paragraphs[0].runs[0]
        assert run.font.name == "Yu Gothic UI"

    def test_タイトルのptを変えると生成物が変わる(self, deck):
        deck.set_rule("title_pt", 40)
        presentation = Presentation(str(build(deck).path))
        run = presentation.slides[0].shapes[1].text_frame.paragraphs[0].runs[0]
        assert run.font.size.pt == 40

    def test_yamlブロックが無くても生成できる(self, deck):
        deck.drop_yaml_block()
        result = build(deck)
        assert result.slide_count == 6
        assert any("既定値" in note for note in result.notes)
