# -*- coding: utf-8 -*-
"""APMCM appendix code listings: all Python sources, no outputs or caches."""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from lib import paper_structure as ps  # noqa: E402
from lib.paper_structure.code_listings import (  # noqa: E402
    LISTINGS_NAME,
    render_code_listings,
    source_files,
)


class ApmcmCodeListingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root / "paper"
        self.out.mkdir()

    def _write(self, rel: str, body: str = "x = 1\n") -> Path:
        path = self.root / "code" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return path

    def test_all_python_sources_are_listed_with_run_all_first(self):
        self._write("core.py")
        self._write("nested/solve.py")
        self._write("run_all.py")
        listed = render_code_listings(self.root, self.out)
        self.assertEqual(listed, ["run_all.py", "core.py", "nested/solve.py"])
        body = (self.out / LISTINGS_NAME).read_text(encoding="utf-8")
        self.assertIn("\\lstinputlisting[language=Python,", body)
        self.assertIn("caption={The Python source code of run\\_all.py}", body)
        self.assertIn("{../code/run_all.py}", body)
        self.assertIn("{../code/nested/solve.py}", body)
        self.assertLess(body.index("run_all.py"), body.index("core.py"))

    def test_outputs_caches_and_non_python_files_are_excluded(self):
        self._write("run_all.py")
        self._write("outputs/generated.py")
        self._write("__pycache__/cached.py")
        self._write("notes.txt")
        listed = source_files(self.root)
        self.assertEqual([p.relative_to(self.root / "code").as_posix() for p in listed],
                         ["run_all.py"])
        render_code_listings(self.root, self.out)
        body = (self.out / LISTINGS_NAME).read_text(encoding="utf-8")
        for marker in ("generated.py", "cached.py", "notes.txt"):
            self.assertNotIn(marker, body)

    def test_empty_tree_removes_a_stale_listing(self):
        stale = self.out / LISTINGS_NAME
        stale.write_text("old\n", encoding="utf-8")
        self.assertEqual(render_code_listings(self.root, self.out), [])
        self.assertFalse(stale.exists())

    def test_assemble_writes_the_apmcm_listing_file(self):
        tdir = self.root / "skills/9Paper-writing/templates/en/apmcm-latex"
        shutil.copytree(PROJECT / "skills/9Paper-writing/templates/en/apmcm-latex", tdir)
        shutil.copytree(PROJECT / "skills/9Paper-writing/templates/en/base",
                        tdir.parent / "base")
        shutil.copytree(tdir, self.root / "paper", dirs_exist_ok=True)
        reports = self.root / "reports"
        reports.mkdir()
        (reports / "INTAKE.json").write_text(
            '{"schema_version": 1, "problem": {"subquestions": ["Q1"], '
            '"confidence": "high", "uncertain": []}}\n', encoding="utf-8")
        self._write("run_all.py")
        self._write("core.py")
        ps.assemble(self.root, template="en/apmcm-latex", out_dir=self.root / "paper")
        self.assertTrue((self.root / "paper" / LISTINGS_NAME).is_file())
        self.assertIn("core.py", (self.root / "paper" / LISTINGS_NAME).read_text(
            encoding="utf-8"))
        result = ps.check(self.root, self.root / "paper")
        self.assertEqual(result["status"], "PASS", result["issues"])
        (self.root / "paper" / LISTINGS_NAME).unlink()
        result = ps.check(self.root, self.root / "paper")
        self.assertTrue(any("code-listings.tex" in issue for issue in result["issues"]))

    def test_generated_labels_are_unique_and_safe(self):
        self._write("q1.py")
        self._write("q1_extra.py")
        listed = render_code_listings(self.root, self.out)
        self.assertEqual(listed, ["q1.py", "q1_extra.py"])
        body = (self.out / LISTINGS_NAME).read_text(encoding="utf-8")
        self.assertIn("label={lst:q1-py-1}", body)
        self.assertIn("label={lst:q1-extra-py-2}", body)


if __name__ == "__main__":
    unittest.main()
