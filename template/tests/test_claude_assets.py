"""`.claude/` に置いた資産が壊れていないことの検証。

skills / commands / agents は Markdown なのでテストが無いと壊れても気づけない。
frontmatter の書式ミス、参照ファイルの欠落、存在しない make ターゲットの呼び出しは
実行時まで分からず、しかも実行時には「なんとなく動かない」としか見えない。

`TestInstructions` と `TestProfileRemoved` は設計の番人。指示書が人の持ち物で
あること、廃止した profile 機構が復活していないことを守る。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
CLAUDE_DIR = ROOT / ".claude"
SKILLS_DIR = CLAUDE_DIR / "skills"
COMMANDS_DIR = CLAUDE_DIR / "commands"
AGENTS_DIR = CLAUDE_DIR / "agents"
INSTRUCTIONS_DIR = ROOT / "instructions"

EXPECTED_SKILLS = {
    # 中核（あなたの4項目に対応する）
    "deck-brief",
    "deck-check",
    "deck-split",
    "deck-write",
    "deck-build",
    # 任意（必要になったときだけ使う）
    "deck-logic",
    "deck-research",
    "deck-figure",
    "deck-design",
    "deck-review",
}
EXPECTED_COMMANDS = {
    # 中核
    "deck-new",
    "deck-brief",
    "deck-check",
    "deck-split",
    "deck-write",
    "deck-build",
    "deck-all",
    # 任意
    "deck-outline",
    "deck-research",
    "deck-figure",
    "deck-design",
    "deck-review",
    "deck-structure",
}
EXPECTED_AGENTS = {"research-agent", "logic-reviewer", "design-reviewer"}


def split_frontmatter(path: Path) -> tuple[dict, str]:
    """--- で囲まれた frontmatter を取り出す。無ければ例外。"""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise AssertionError(f"{path} が frontmatter で始まっていません")
    _, raw, body = text.split("---\n", 2)
    return yaml.safe_load(raw), body


def skill_files() -> list[Path]:
    return sorted(SKILLS_DIR.glob("*/SKILL.md"))


def command_files() -> list[Path]:
    return sorted(COMMANDS_DIR.glob("*.md"))


def agent_files() -> list[Path]:
    return sorted(AGENTS_DIR.glob("*.md"))


class TestInventory:
    def test_想定したスキルが揃っている(self):
        assert {p.parent.name for p in skill_files()} == EXPECTED_SKILLS

    def test_想定したコマンドが揃っている(self):
        assert {p.stem for p in command_files()} == EXPECTED_COMMANDS

    def test_想定したエージェントが揃っている(self):
        assert {p.stem for p in agent_files()} == EXPECTED_AGENTS


class TestSkills:
    @pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
    def test_frontmatterが読める(self, path):
        meta, body = split_frontmatter(path)
        assert isinstance(meta, dict)
        assert body.strip(), "本文が空です"

    @pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
    def test_nameがディレクトリ名と一致する(self, path):
        meta, _ = split_frontmatter(path)
        assert meta["name"] == path.parent.name

    @pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
    def test_descriptionに使いどころが書かれている(self, path):
        # 既存の作法: 「〜時に使用」で終える。いつロードすべきかが description に
        # 書かれていないと、Claude が読み込むべき場面を判断できない
        meta, _ = split_frontmatter(path)
        assert "使用" in meta["description"], meta["description"]

    @pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
    def test_allowed_toolsが宣言されている(self, path):
        meta, _ = split_frontmatter(path)
        assert meta.get("allowed-tools"), "allowed-tools が無い"

    @pytest.mark.parametrize("path", skill_files(), ids=lambda p: p.parent.name)
    def test_参照しているファイルが実在する(self, path):
        """`./guide.md` のように書いた参照先が本当にあるか。"""
        _, body = split_frontmatter(path)
        for name in ("guide.md", "template.md"):
            if f"./{name}" in body or f"`{name}`" in body:
                assert (path.parent / name).is_file(), f"{path.parent / name} が無い"


class TestCommands:
    @pytest.mark.parametrize("path", command_files(), ids=lambda p: p.stem)
    def test_frontmatterにdescriptionだけがある(self, path):
        # 既存の作法に合わせる。余計なキーを増やさない
        meta, body = split_frontmatter(path)
        assert set(meta) == {"description"}, f"想定外のキー: {set(meta) - {'description'}}"
        assert body.strip()

    @pytest.mark.parametrize("path", command_files(), ids=lambda p: p.stem)
    def test_完了条件がある(self, path):
        _, body = split_frontmatter(path)
        assert "## 完了条件" in body, "完了条件のセクションが無い"

    @pytest.mark.parametrize("path", command_files(), ids=lambda p: p.stem)
    def test_存在しないスキルを呼んでいない(self, path):
        import re

        _, body = split_frontmatter(path)
        for name in re.findall(r"Skill\('([^']+)'\)", body):
            assert name in EXPECTED_SKILLS, f"{path.stem} が未定義のスキル {name} を呼んでいる"

    @pytest.mark.parametrize("path", command_files(), ids=lambda p: p.stem)
    def test_makeターゲットが実在する(self, path):
        """コマンドが書いた make の呼び出しが Makefile に存在するか。"""
        import re

        makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
        targets = set(re.findall(r"^([a-z][a-z-]*):", makefile, flags=re.M))
        _, body = split_frontmatter(path)
        for target in re.findall(r"make ([a-z][a-z-]*)", body):
            assert target in targets, f"{path.stem}: make {target} は Makefile に無い"


class TestAgents:
    @pytest.mark.parametrize("path", agent_files(), ids=lambda p: p.stem)
    def test_frontmatterが揃っている(self, path):
        meta, body = split_frontmatter(path)
        assert meta["name"] == path.stem
        assert meta.get("description")
        assert meta.get("model")
        assert body.strip()

    @pytest.mark.parametrize(
        "path",
        [p for p in agent_files() if p.stem.endswith("reviewer")],
        ids=lambda p: p.stem,
    )
    def test_レビュー軸を指示書から取ると書いてある(self, path):
        # 軸をエージェントにハードコードすると、人が観点を変えられなくなる
        _, body = split_frontmatter(path)
        assert "instructions/" in body
        assert "ハードコード" in body or "自分で軸を決めない" in body

    @pytest.mark.parametrize(
        "path",
        [p for p in agent_files() if p.stem.endswith("reviewer")],
        ids=lambda p: p.stem,
    )
    def test_良い点を3つ以上求めている(self, path):
        _, body = split_frontmatter(path)
        assert "3つ" in body


class TestSettings:
    def test_JSONとして読める(self):
        json.loads((CLAUDE_DIR / "settings.json").read_text(encoding="utf-8"))

    def test_全スキルが許可されている(self):
        settings = json.loads((CLAUDE_DIR / "settings.json").read_text(encoding="utf-8"))
        allowed = set(settings["permissions"]["allow"])
        for name in EXPECTED_SKILLS:
            assert f"Skill({name})" in allowed, f"Skill({name}) が許可リストに無い"


class TestInstructions:
    """人が書く指示書。ここが制御面なので、雛形が揃っていることを守る。"""

    EXPECTED = {
        "README",
        "01-reference",
        "02-format",
        "03-output",
        "04-design-notes",
        "05-final-check",
    }

    def test_雛形が揃っている(self):
        assert {p.stem for p in INSTRUCTIONS_DIR.glob("*.md")} == self.EXPECTED

    def test_設定のyamlブロックがある(self):
        from tools.tokens import extract_yaml_block

        text = (INSTRUCTIONS_DIR / "02-format.md").read_text(encoding="utf-8")
        parsed, error = extract_yaml_block(text)
        assert error is None
        assert parsed is not None
        for key in ("font", "rules", "colors", "layout"):
            assert key in parsed, f"{key} が yaml ブロックに無い"

    def test_書き換えないと明記されている(self):
        # Claude が指示書を書き換えたら制御面が成立しない。
        # 実行時の振る舞いはテストできないので、明記されていることを守る。
        text = (INSTRUCTIONS_DIR / "README.md").read_text(encoding="utf-8")
        assert "書き換えません" in text or "書き換えない" in text

    def test_スキルにも書き換え禁止が書かれている(self):
        offenders = []
        for path in [*skill_files(), *command_files()]:
            text = path.read_text(encoding="utf-8")
            if "instructions/" not in text:
                continue
            if "書き換え" in text or "読むだけ" in text or "人のもの" in text:
                continue
            offenders.append(path.name)
        # 指示書に触れる全てが禁止を明記する必要はないが、
        # 書き込む側（design / build / write）は必ず明記していること
        for name in ("deck-design.md", "deck-build.md", "deck-write.md"):
            assert name not in offenders, f"{name} に書き換え禁止の記述が無い"


class TestProfileRemoved:
    """profile 機構は廃止した。復活させないための番人。"""

    def test_profilesディレクトリが無い(self):
        assert not (ROOT / "profiles").exists()

    def test_profileモジュールが無い(self):
        assert not (ROOT / "tools" / "profile.py").exists()

    def test_design_tokensが無い(self):
        assert not (ROOT / "references" / "design-tokens.yaml").exists()

    def test_スキーマがprofileキーを受け付けない(self):
        schema = json.loads(
            (ROOT / "tools" / "schema" / "slides.schema.json").read_text(encoding="utf-8")
        )
        assert "profile" not in schema["$defs"]["deck"]["properties"]


class TestCrossReferences:
    def test_注入先のCLAUDE_mdがある(self):
        assert (ROOT / "CLAUDE.md").is_file()

    def test_仕様書が揃っている(self):
        expected = {
            "workflow",
            "slide-logic-spec",
            "slide-format-spec",
            "deliverable-spec",
            "design-checklist",
            "reference-assets",
        }
        assert {p.stem for p in (ROOT / "docs").glob("*.md")} == expected

    def test_ドキュメントが実在するファイルを指している(self):
        """docs や skills が挙げたリポジトリ内のパスが実在するか。

        references/ は対象外。master.pptx やお手本は利用者が用意するもので、
        テンプレートには同梱しないのが正しい。
        """
        import re

        # `tools/schema/slides.schema.json` のようなバッククォート内のパス
        pattern = re.compile(r"`((?:tools|docs|instructions)/[\w./-]+)`")
        targets = [*(ROOT / "docs").glob("*.md"), *skill_files(), *command_files()]

        missing = []
        for path in targets:
            for ref in pattern.findall(path.read_text(encoding="utf-8")):
                if ref.endswith("/"):
                    continue
                if not (ROOT / ref).exists():
                    missing.append(f"{path.relative_to(ROOT)} -> {ref}")
        assert not missing, "存在しないパスを指しています: " + ", ".join(missing)
