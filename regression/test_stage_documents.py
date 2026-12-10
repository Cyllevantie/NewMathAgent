"""Exercise document derivation without rewriting responsibility text or input docs."""
from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path

from lib.web.stage_documents import StageDocumentError, derive_documents, validate_reading_map


PROJECT = Path(__file__).resolve().parents[1]
#: 阶段读取表在 docs/READING_MAP.md，避免把账本混入工作区指令指纹。
#: DOCUMENTS 前三个是**生成型**文档，后两个只校验。
DOCUMENTS = ("README.md", "docs/STAGE_CHAIN.md", "skills/0Start-mathmodel/SKILL.md",
             "AGENTS.md", "docs/READING_MAP.md")
READING_MAP = "docs/READING_MAP.md"


def stages():
    tree = ast.parse((PROJECT / "lib/web/server.py").read_bytes().decode("utf-8"))
    node = next(node for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "STAGES" for target in node.targets))
    return ast.literal_eval(node.value)


class StageDocumentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.stages = stages()
        for relative in DOCUMENTS:
            target = self.root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((PROJECT / relative).read_bytes())

    def change(self, relative, transform):
        target = self.root / relative
        target.write_bytes(transform(target.read_bytes().decode("utf-8")).encode("utf-8"))

    def test_current_documents_are_identical_and_no_file_is_written(self):
        before = {relative: (self.root / relative).read_bytes() for relative in DOCUMENTS}
        got = derive_documents(self.root, self.stages)
        validate_reading_map(self.root, self.stages)
        self.assertEqual(set(got), set(DOCUMENTS[:3]))
        for relative, text in got.items():
            self.assertEqual(text.encode("utf-8"), before[relative], relative)
        self.assertEqual({relative: (self.root / relative).read_bytes() for relative in DOCUMENTS}, before)

    def test_crlf_is_retained_and_derivation_is_idempotent(self):
        for relative in DOCUMENTS:
            data = (self.root / relative).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            (self.root / relative).write_bytes(data)
        first = derive_documents(self.root, self.stages)
        for relative, text in first.items():
            self.assertNotIn("\n", text.replace("\r\n", ""))
            self.assertEqual(text.encode("utf-8"), (self.root / relative).read_bytes())
            (self.root / relative).write_bytes(text.encode("utf-8"))
        self.assertEqual(derive_documents(self.root, self.stages), first)

    def test_reordering_fixes_metadata_and_preserves_responsibilities(self):
        relative = "docs/STAGE_CHAIN.md"

        def reorder(text):
            lines = text.splitlines(keepends=True)
            positions = [i for i, line in enumerate(lines) if "| 3Modeling-review-gate |" in line or "| 4Coding-and-computation |" in line]
            a, b = positions
            lines[a] = lines[a].replace("| 3 |", "| 999 |")
            lines[b] = lines[b].replace("实现/计算/图/溯源", "保留职责与单位 cm / s")
            lines[a], lines[b] = lines[b], lines[a]
            return "".join(lines)

        self.change(relative, reorder)
        before = (self.root / relative).read_bytes()
        expected = derive_documents(self.root, self.stages)[relative]
        self.assertLess(expected.index("| 3Modeling-review-gate |"), expected.index("| 4Coding-and-computation |"))
        self.assertIn("| 3 | 3Modeling-review-gate |", expected)
        self.assertIn("保留职责与单位 cm / s", expected)
        self.assertEqual((self.root / relative).read_bytes(), before)

    def test_all_three_startup_views_follow_the_catalog(self):
        reversed_stages = self.stages[:1] + list(reversed(self.stages[1:]))
        got = derive_documents(self.root, reversed_stages)
        for relative in ("README.md", "docs/STAGE_CHAIN.md"):
            self.assertLess(got[relative].index("16Web-demo"), got[relative].index("1Literature-orientation"))
        text = got["skills/0Start-mathmodel/SKILL.md"]
        self.assertEqual(text.count("1. 交互式 Demo"), 2)
        for block in (text.split("workflow:", 1)[1].split("```", 1)[0],
                      text.split("# 待办事项", 1)[1].split("```", 1)[0],
                      text.split("| 阶段 | Skill | 作用 | 主要产物 |", 1)[1].split("## 阶段边界", 1)[0]):
            self.assertLess(block.index("16Web-demo"), block.index("1Literature-orientation"))

    def test_missing_new_stage_requires_a_responsibility_row(self):
        extra = dict(id="extra", name="Extra", skill="17Extra", report="EXTRA.md", gate=None)
        with self.assertRaisesRegex(StageDocumentError, "missing stage rows.*17Extra"):
            derive_documents(self.root, self.stages + [extra])

    def test_unknown_duplicate_and_missing_rows_are_rejected(self):
        relative = "README.md"
        original = (self.root / relative).read_bytes()
        for kind in ("unknown", "duplicate", "missing"):
            with self.subTest(kind=kind):
                (self.root / relative).write_bytes(original)

                def mutate(text):
                    lines = text.splitlines(keepends=True)
                    index = next(i for i, line in enumerate(lines) if "[`2Modeling-design`]" in line)
                    if kind == "unknown":
                        lines[index] = lines[index].replace("2Modeling-design", "unknown")
                    elif kind == "duplicate":
                        lines.insert(index, lines[index])
                    else:
                        del lines[index]
                    return "".join(lines)

                self.change(relative, mutate)
                with self.assertRaisesRegex(StageDocumentError, kind):
                    derive_documents(self.root, self.stages)

    def test_chain_entry_is_kept_after_intake(self):
        text = derive_documents(self.root, self.stages)["docs/STAGE_CHAIN.md"]
        rows = [line for line in text.splitlines() if line.startswith("| ") and "Skill" not in line]
        self.assertIn("0Intake-readproblem", rows[0])
        self.assertIn("0Start-mathmodel", rows[1])
        self.assertIn("1Literature-orientation", rows[2])

    def test_unknown_shape_is_rejected(self):
        self.change("skills/0Start-mathmodel/SKILL.md", lambda text: text.replace("workflow:", "workflow-missing:", 1))
        with self.assertRaisesRegex(StageDocumentError, "boundary.*workflow"):
            derive_documents(self.root, self.stages)

    def test_reading_map_is_unordered_and_retains_its_partial_scope(self):
        def reverse(text):
            lines = text.splitlines(keepends=True)
            positions = [i for i, line in enumerate(lines) if line.startswith("| ") and re_stage(line)]
            replacement = [lines[i] for i in reversed(positions)]
            for index, row in zip(positions, replacement):
                lines[index] = row
            return "".join(lines)

        self.change(READING_MAP, reverse)
        validate_reading_map(self.root, self.stages)

    def test_reading_map_rejects_bad_identity_unknown_and_duplicate(self):
        original = (self.root / READING_MAP).read_bytes()
        for before, after, error in (("① literature", "② literature", "identity"),
                                     ("write（9Paper-writing）", "write（8Figure-gate）", "identity"),
                                     ("① literature", "① unknown", "unknown"),
                                     ("② analysis", "① literature", "duplicate")):
            with self.subTest(after=after):
                (self.root / READING_MAP).write_bytes(original)
                self.change(READING_MAP, lambda text: text.replace(before, after, 1))
                with self.assertRaisesRegex(StageDocumentError, error):
                    validate_reading_map(self.root, self.stages)

    def test_reading_map_rejects_more_than_two_required_items(self):
        self.change(READING_MAP, lambda text: text.replace(
            "① literature | `skills/_references/math_modeling_norms.md`「模型大分类与选型速查」",
            "① literature | 第一份；第二份；第三份", 1))
        with self.assertRaisesRegex(StageDocumentError, "more than two required reading items"):
            validate_reading_map(self.root, self.stages)

    def test_agents_must_reference_the_stage_ledger(self):
        self.change("AGENTS.md", lambda text: text.replace("docs/STAGE_CHAIN.md", "docs/OTHER.md"))
        with self.assertRaisesRegex(StageDocumentError, "AGENTS.*reference"):
            validate_reading_map(self.root, self.stages)

    def test_agents_must_reference_the_reading_map(self):
        self.change("AGENTS.md", lambda text: text.replace(READING_MAP, "docs/OTHER.md"))
        with self.assertRaisesRegex(StageDocumentError, "AGENTS.*READING_MAP"):
            validate_reading_map(self.root, self.stages)


def re_stage(line):
    return line[2:3] in "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯"


if __name__ == "__main__":
    unittest.main()
