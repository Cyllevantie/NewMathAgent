# -*- coding: utf-8 -*-
"""四条新增判据的行为：正例、反例、跳过口、幂等。

每条都带反例：只证「合规文件不报」是恒真，必须同时证「违规文件真报」。
"""
from __future__ import annotations

import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from lib.gate.checks import asset_manifest, cjk_quotes, md_formula_wrap  # noqa: E402

TICK = chr(96)
BARE = chr(92) + "frac{a}{b}"
INLINE_MATH = "$" + BARE + "$"


def run_main(module, argv):
    """Call a checker's main() with argv and return (exit code, printed text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = module.main(list(argv))
    return code, buf.getvalue()


class FormulaWrapTests(unittest.TestCase):
    def test_bare_command_is_reported_with_line_number(self):
        text = "开头\n" + BARE + " 裸在这里。\n"
        hits = md_formula_wrap.bare_latex_lines(text)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][0], 2)

    def test_wrapped_and_fenced_and_inline_code_are_clean(self):
        text = ("行内 " + INLINE_MATH + " 合规。\n\n"
                + TICK * 3 + "\n" + BARE + " 在代码块里\n" + TICK * 3 + "\n\n"
                + TICK + BARE + TICK + " 在行内代码里\n")
        self.assertEqual(md_formula_wrap.bare_latex_lines(text), [])

    def test_no_files_is_skipped_not_passed(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        code, out = run_main(md_formula_wrap, ["--root", str(tmp)])
        self.assertEqual(code, 2)
        self.assertIn("跳过", out)

    def test_bad_file_exits_one(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "reports").mkdir()
        (tmp / "reports" / "a.md").write_text("x\n" + BARE + "\n", encoding="utf-8")
        code, out = run_main(md_formula_wrap, ["--root", str(tmp)])
        self.assertEqual(code, 1)
        self.assertIn("L2", out)

    def test_unreadable_markdown_is_not_a_pass(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fake = tmp / "broken.md"
        fake.mkdir()
        code, out = run_main(md_formula_wrap, [str(fake)])
        self.assertEqual(code, 2)
        self.assertIn("没查", out)


class CjkQuoteTests(unittest.TestCase):
    CJK_BAD = "他说" + chr(34) + "你好" + chr(34) + "，又说" + chr(34) + "再见" + chr(34) + "。\n"
    CJK_GOOD = "他说“你好”，又说“再见”。\n"

    def test_cjk_quotes_are_paired(self):
        got, count = cjk_quotes.normalize_document(self.CJK_BAD)
        self.assertEqual(count, 4)
        self.assertEqual(got, self.CJK_GOOD)

    def test_english_and_math_and_verb_are_untouched(self):
        q = chr(34)
        text = ("纯英文 " + q + "word" + q + " 不动；$" + q + "x" + q
                + "$ 不动；" + chr(92) + "verb|" + q + "a" + q + "| 不动。\n")
        got, count = cjk_quotes.normalize_document(text)
        self.assertEqual(count, 0)
        self.assertEqual(got, text)

    def test_idempotent(self):
        once, _ = cjk_quotes.normalize_document(self.CJK_BAD)
        twice, count = cjk_quotes.normalize_document(once)
        self.assertEqual(count, 0)
        self.assertEqual(twice, once)

    def test_dry_run_reports_and_does_not_write(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper" / "sections").mkdir(parents=True)
        target = tmp / "paper" / "sections" / "1_intro.tex"
        target.write_text(self.CJK_BAD, encoding="utf-8", newline="")
        code, out = run_main(cjk_quotes, ["--root", str(tmp), "--dry-run"])
        self.assertEqual(code, 1)
        self.assertIn("待改写", out)
        self.assertEqual(target.read_text(encoding="utf-8"), self.CJK_BAD)
        code, out = run_main(cjk_quotes, ["--root", str(tmp), "--write"])
        self.assertEqual(code, 0)
        self.assertEqual(target.read_text(encoding="utf-8"), self.CJK_GOOD)

    def test_write_and_dry_run_conflict(self):
        code, out = run_main(cjk_quotes, ["--root", ".", "--dry-run", "--write"])
        self.assertEqual(code, 2)
        self.assertIn("不能同时", out)

    def test_template_shell_is_not_scanned(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "paper" / "_base").mkdir(parents=True)
        (tmp / "paper" / "_base" / "preamble.tex").write_text(self.CJK_BAD, encoding="utf-8", newline="")
        (tmp / "paper" / "sections").mkdir()
        (tmp / "paper" / "sections" / "a.tex").write_text(self.CJK_GOOD, encoding="utf-8", newline="")
        code, out = run_main(cjk_quotes, ["--root", str(tmp), "--dry-run"])
        self.assertEqual(code, 0, out)

    def test_unreadable_tex_is_not_a_pass(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        fake = tmp / "broken.tex"
        fake.mkdir()
        code, out = run_main(cjk_quotes, [str(fake), "--dry-run"])
        self.assertEqual(code, 2)
        self.assertIn("没查", out)


class AssetManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "a.py").write_bytes(b"print(1)\n")
        (self.tmp / "b.bin").write_bytes(b"\x00\x01")

    def test_write_then_verify_passes(self):
        self.assertEqual(asset_manifest.write_manifest(self.tmp), 2)
        problems, _ = asset_manifest.verify(self.tmp / asset_manifest.MANIFEST)
        self.assertEqual(problems, [])

    def test_edit_is_detected(self):
        asset_manifest.write_manifest(self.tmp)
        (self.tmp / "a.py").write_bytes(b"print(2)\n")
        problems, _ = asset_manifest.verify(self.tmp / asset_manifest.MANIFEST)
        self.assertEqual(len(problems), 1)
        self.assertIn("被改过", problems[0])

    def test_missing_file_is_detected(self):
        asset_manifest.write_manifest(self.tmp)
        (self.tmp / "b.bin").unlink()
        problems, _ = asset_manifest.verify(self.tmp / asset_manifest.MANIFEST)
        self.assertEqual(len(problems), 1)
        self.assertIn("缺文件", problems[0])

    def test_crlf_and_lf_hash_the_same(self):
        (self.tmp / "c.py").write_bytes(b"a = 1\r\nb = 2\r\n")
        first = asset_manifest.digest(self.tmp / "c.py")
        (self.tmp / "c.py").write_bytes(b"a = 1\nb = 2\n")
        self.assertEqual(asset_manifest.digest(self.tmp / "c.py"), first)

    def test_no_manifest_is_skipped(self):
        empty = self.tmp / "empty"
        empty.mkdir()
        code, out = run_main(asset_manifest, ["--root", str(empty)])
        self.assertEqual(code, 2)
        self.assertIn("跳过", out)

    def test_generated_example_png_is_not_listed(self):
        (self.tmp / "example.png").write_bytes(b"generated")
        asset_manifest.write_manifest(self.tmp)
        table, _ = asset_manifest.parse_manifest(self.tmp / asset_manifest.MANIFEST)
        self.assertNotIn("example.png", table)


class PdfFontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import pymupdf                                   # noqa: F401
        except ImportError:
            raise unittest.SkipTest("需要 PyMuPDF 才能查字体嵌入")

    def test_non_embedded_font_is_reported(self):
        from lib.gate.checks import pdf_fonts
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "hello", fontsize=12)
        try:
            offenders, type3 = pdf_fonts.embedded_fonts(doc)
        finally:
            doc.close()
        self.assertTrue(offenders, "默认 Helvetica 未嵌入，必须报出来")
        self.assertEqual(type3, {})

    def test_no_pdf_is_skipped(self):
        from lib.gate.checks import pdf_fonts
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        code, out = run_main(pdf_fonts, ["--root", str(tmp)])
        self.assertEqual(code, 2)
        self.assertIn("跳过", out)



class AtlasManifestTests(unittest.TestCase):
    """atlas 的 142 个手写 figure.py 及其元数据用 sha256 钉住；example.png 是生成物，不入清单。"""

    MANIFEST = PROJECT / "skills" / "research-figures" / "atlas" / "figures" / "MANIFEST.sha256"

    def test_manifest_exists_and_covers_the_atlas(self):
        self.assertTrue(self.MANIFEST.is_file(), "缺 atlas 清单：跑 --write 生成")
        table, bad = asset_manifest.parse_manifest(self.MANIFEST)
        self.assertEqual(bad, [], "清单里有读不懂的行")
        self.assertGreaterEqual(len(table), 400, "清单条目太少，覆盖面不对")

    def test_every_entry_still_matches(self):
        problems, _ = asset_manifest.verify(self.MANIFEST)
        self.assertEqual(problems, [],
                         "atlas 资产被改过或缺失。确认改动是有意的之后，跑 "
                         "python -m lib.gate.checks.asset_manifest --root . "
                         "--write skills/research-figures/atlas/figures 刷新清单")


class ProtectionAndStrictTests(unittest.TestCase):
    """两处容易静默失效的边界：行内公式保护、清单的 --strict。"""

    def test_inline_math_quotes_are_protected(self):
        q = chr(34)
        text = "中文" + q + "甲" + q + "与 $a" + q + "b" + q + "$ 与 " + q + "乙" + q + "。\n"
        got, count = cjk_quotes.normalize_document(text)
        self.assertIn("$a" + q + "b" + q + "$", got, "行内公式里的引号必须原样保留")
        self.assertEqual(count, 4)

    def test_strict_treats_extra_files_as_problems(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "a.py").write_bytes(b"x = 1\n")
        asset_manifest.write_manifest(tmp)
        (tmp / "b.py").write_bytes(b"y = 2\n")
        problems, extras = asset_manifest.verify(tmp / asset_manifest.MANIFEST)
        self.assertEqual(problems, [])
        self.assertEqual(extras, ["b.py"])
        strict_problems, _ = asset_manifest.verify(tmp / asset_manifest.MANIFEST, strict=True)
        self.assertEqual(len(strict_problems), 1)
        self.assertIn("清单外的文件", strict_problems[0])

if __name__ == "__main__":
    unittest.main()
