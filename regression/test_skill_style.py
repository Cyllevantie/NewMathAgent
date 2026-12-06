# -*- coding: utf-8 -*-
"""Skill 文档文风哨兵：只拦确定的变更记录/事故叙述，不评判正文内容。"""
from __future__ import annotations

import re
import unittest
import warnings
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SKILLS = PROJECT / "skills"

HEADING_DATE = re.compile(r"^\s{0,3}#{1,6}\s.*(?:19|20)\d{2}\s*[-./年]\s*\d{1,2}")
HEADING_CHANGELOG = re.compile(r"^\s{0,3}#{1,6}\s.*(?:新增|已拆分|前移)")
INCIDENT = re.compile(r"真实事故|病根|白烧|旧口径|旧版|以前|曾经|实测曾")
COPIED_STATS = re.compile(r"776 个自写脚本|683 个（88%）")
DESCRIPTION_MAX = 260


def description_of(text: str) -> str | None:
    """Read quoted/unquoted/block-scalar frontmatter descriptions without a YAML dependency."""
    m = re.search(r"^description:\s*(.*)$", text, re.M)
    if not m:
        return None
    value = m.group(1).strip()
    if value in (">", ">-", "|", "|-"):
        lines = []
        for line in text[m.end():].splitlines():
            if line.startswith((" ", "\t")):
                lines.append(line.strip())
            elif not line.strip():
                lines.append("")
            else:
                break
        return " ".join(x for x in lines if x).strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def skill_docs() -> list[Path]:
    docs = sorted(SKILLS.rglob("SKILL.md"))
    docs += sorted((SKILLS / "_references").glob("*.md"))
    return sorted(set(docs))


def prose_lines(text: str):
    """Yield lines outside fenced code blocks; negative examples may contain bad style."""
    fenced = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield line


class SkillStyleTests(unittest.TestCase):
    def setUp(self):
        self.docs = skill_docs()
        self.assertGreaterEqual(len(self.docs), 25, "Skill 文档扫描面为空或缺少阶段")

    def test_headings_do_not_carry_change_log_dates(self):
        hits = []
        for path in self.docs:
            for line in prose_lines(path.read_text(encoding="utf-8")):
                if HEADING_DATE.search(line) or HEADING_CHANGELOG.search(line):
                    hits.append(f"{path.relative_to(PROJECT)}: {line.strip()[:120]}")
        self.assertEqual(hits, [], "标题里仍有变更日期/变更语：\n" + "\n".join(hits[:10]))

    def test_no_incident_narrative_outside_code(self):
        hits = []
        for path in self.docs:
            for line in prose_lines(path.read_text(encoding="utf-8")):
                if INCIDENT.search(line):
                    hits.append(f"{path.relative_to(PROJECT)}: {line.strip()[:120]}")
        self.assertEqual(hits, [], "正文仍有事故复盘词：\n" + "\n".join(hits[:10]))

    def test_no_copied_probe_statistics(self):
        hits = []
        for path in self.docs:
            if path.parent.name == "_references":
                continue
            text = path.read_text(encoding="utf-8")
            if any(COPIED_STATS.search(line) for line in prose_lines(text)):
                hits.append(str(path.relative_to(PROJECT)))
        self.assertEqual(hits, [], "阶段 SKILL 仍在复制探针统计段：" + "、".join(hits))

    def test_fenced_blocks_are_balanced(self):
        hits = []
        for path in self.docs:
            count = sum(1 for line in path.read_text(encoding="utf-8").splitlines()
                        if line.strip().startswith("```"))
            if count % 2:
                hits.append(f"{path.relative_to(PROJECT)}: {count} 个围栏")
        self.assertEqual(hits, [], "代码围栏未闭合：\n" + "\n".join(hits))

    def test_descriptions_are_reported_not_failed(self):
        """长度只提示：触发词比字数重要，不能为了过检删掉“何时用”。"""
        over = []
        for path in self.docs:
            desc = description_of(path.read_text(encoding="utf-8"))
            if desc and len(desc) > DESCRIPTION_MAX:
                over.append(f"{path.relative_to(PROJECT)}: {len(desc)} 字")
        if over:
            warnings.warn("frontmatter description 过长（只提示，不失败）：\n"
                          + "\n".join(over), stacklevel=2)


class ProgressiveDisclosureTests(unittest.TestCase):
    """渐进式技能守卫：核心主文件 ≤300 行，且引用的 references/*.md 全部存在、非空、围栏闭合且已同步。"""

    PROGRESSIVE_SKILLS = (
        "2Modeling-design",
        "3Modeling-review-gate",
        "4Coding-and-computation",
        "5Result-credibility-audit",
        "7Route-diagram",
        "8Figure-gate",
        "9Paper-writing",
        "14Layout-and-format",
        "15Verification",
    )

    def test_progressive_skills_stay_compact_and_references_exist(self):
        for name in self.PROGRESSIVE_SKILLS:
            sdir = SKILLS / name
            body = (sdir / "SKILL.md").read_text(encoding="utf-8")
            lines = body.splitlines()
            self.assertLessEqual(
                len(lines), 300,
                f"skills/{name}/SKILL.md 有 {len(lines)} 行，超过 300 行渐进式上限",
            )
            refs = re.findall(r"(?<![_/])references/[A-Za-z0-9_.-]+\.md", body)
            self.assertTrue(refs, f"skills/{name}/SKILL.md 未引用任何 references/*.md")
            for rel in refs:
                rp = sdir / rel
                self.assertTrue(rp.is_file(), f"缺少参考文档：skills/{name}/{rel}")
                ref_text = rp.read_text(encoding="utf-8")
                self.assertGreater(len(ref_text.strip()), 50,
                                   f"参考文档过空：skills/{name}/{rel}")
                fence_count = sum(
                    1 for ln in ref_text.splitlines() if ln.strip().startswith("```")
                )
                self.assertEqual(
                    fence_count % 2, 0,
                    f"参考文档代码围栏未闭合：skills/{name}/{rel} ({fence_count} 个围栏)",
                )

    def test_all_stage_skills_stay_under_300_lines(self):
        for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
            lines = skill_md.read_text(encoding="utf-8").splitlines()
            self.assertLessEqual(
                len(lines), 300,
                f"{skill_md.relative_to(PROJECT).as_posix()} 有 {len(lines)} 行，超过 300 行上限",
            )


if __name__ == "__main__":
    unittest.main()
