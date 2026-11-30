# -*- coding: utf-8 -*-
"""④ 代码注释风格检查器的回归（2026-10-29）。

用户口径：生成代码的注释保持简洁，不要 `# ----- 标题 -----` 这种装饰横幅。
这里只钉检查器本身，不扫仓库现有 `code/`（历史文件等 ④ 返修时顺手清理）。
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT / "skills/4Coding-and-computation/scripts/check_comment_style.py"


def load_mod():
    spec = importlib.util.spec_from_file_location("check_comment_style", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class CommentStyleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "code").mkdir()

    def test_flags_decorative_banners(self):
        (self.root / "code/bad.py").write_text(
            "# --------------------------------------------------------------------------- #\n"
            "# 数据质量\n"
            "# --------------------------------------------------------------------------- #\n"
            "# ===== 主流程 =====\n"
            "x = 1\n",
            encoding="utf-8")
        issues = load_mod().find_issues(self.root)
        self.assertEqual([i["line"] for i in issues], [1, 3, 4])

    def test_keeps_plain_comments(self):
        (self.root / "code/good.py").write_text(
            "# 缺失率按列统计：后续插补只对缺失列启用，避免把全空列当异常。\n"
            "# score = 0.95 的阈值来自题面\n"
            "x = 1  # 单位：kg/kg\n",
            encoding="utf-8")
        self.assertEqual(load_mod().find_issues(self.root), [])

    def test_strict_flags_incident_narratives(self):
        """默认只查横幅；--strict 才把“事故/日期/旧版”式复盘算问题。"""
        (self.root / "code/history.py").write_text(
            "# 2026-10-28 之前这里出过事故，所以……\n"
            "# 旧版实现会把全空列当异常。\n"
            "x = 1\n",
            encoding="utf-8")
        mod = load_mod()
        self.assertEqual(mod.find_issues(self.root), [])
        issues = mod.find_issues(self.root, strict=True)
        self.assertEqual([i["kind"] for i in issues], ["narrative", "narrative"])

    def test_files_filter_checks_only_touched_files(self):
        (self.root / "code/bad.py").write_text("# ----- 旧横幅 -----\n", encoding="utf-8")
        (self.root / "code/good.py").write_text("# 普通说明\n", encoding="utf-8")
        mod = load_mod()
        self.assertEqual(mod.find_issues(self.root, ["code/good.py"]), [])
        self.assertEqual([i["file"] for i in mod.find_issues(self.root, ["code/bad.py"])],
                         ["code/bad.py"])

    def test_include_skills_scans_skill_scripts_without_tripping_docstrings(self):
        (self.root / "skills" / "x").mkdir(parents=True)
        (self.root / "skills" / "x" / "bad.py").write_text(
            '"""\n# ----- 文档里的示例不是装饰横幅 -----\n"""\n'
            "# ----- 真横幅 -----\n"
            "x = 1\n", encoding="utf-8")
        mod = load_mod()
        self.assertEqual(mod.find_issues(self.root), [])
        issues = mod.find_issues(self.root, include_skills=True)
        self.assertEqual([i["line"] for i in issues], [4])

    def test_skips_outputs_and_pycache(self):
        for rel in ("code/outputs/bad.py", "code/__pycache__/bad.py"):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# ----- 旧横幅 -----\n", encoding="utf-8")
        self.assertEqual(load_mod().find_issues(self.root), [])

    def test_english_template_flags_chinese_comments_and_docstrings(self):
        (self.root / "runtime").mkdir()
        (self.root / "runtime/effective_profile.json").write_text(
            '{"schema_version": 1, "language": "en"}\n', encoding="utf-8")
        (self.root / "code/bad.py").write_text(
            "# 中文注释\n\n"
            "def f():\n"
            '    """中文说明"""\n'
            "    return 1\n", encoding="utf-8")
        issues = load_mod().find_issues(self.root)
        self.assertEqual([(i["line"], i["kind"]) for i in issues],
                         [(1, "language"), (4, "language")])

    def test_chinese_template_keeps_chinese_comments(self):
        (self.root / "runtime").mkdir()
        (self.root / "runtime/effective_profile.json").write_text(
            '{"schema_version": 1, "language": "zh"}\n', encoding="utf-8")
        (self.root / "code/good.py").write_text(
            "# 中文注释\n\ndef f():\n    \"\"\"中文说明\"\"\"\n    return 1\n",
            encoding="utf-8")
        self.assertEqual(load_mod().find_issues(self.root), [])


if __name__ == "__main__":
    unittest.main()
