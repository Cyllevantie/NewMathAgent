# -*- coding: utf-8 -*-
"""Stage 4 preflight_code.py 哨兵测试：字节码守卫、注释风格与可选契约聚合。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
PREFLIGHT = PROJECT / "skills" / "4Coding-and-computation" / "scripts" / "preflight_code.py"
DETECT = PROJECT / "skills" / "4Coding-and-computation" / "scripts" / "detect_compute.py"
COMMENT_CHECK = PROJECT / "skills" / "4Coding-and-computation" / "scripts" / "check_comment_style.py"


def _run_preflight(root: Path) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(PREFLIGHT), "--root", str(root), "--json"],
        cwd=str(PROJECT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    payload = json.loads(proc.stdout)
    return proc.returncode, payload


class PreflightCodeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="preflight_code_"))
        (self.tmp / "code").mkdir()
        (self.tmp / "code" / "core.py").write_text(
            '"""Core helpers."""\n\nVALUE = 1\n',
            encoding="utf-8",
        )

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_clean_workspace_passes(self):
        (self.tmp / "code" / "run_all.py").write_text(
            '"""Entry point."""\nimport sys\nsys.dont_write_bytecode = True\n\nimport core\n\nprint(core.VALUE)\n',
            encoding="utf-8",
        )
        rc, payload = _run_preflight(self.tmp)
        self.assertEqual(rc, 0, payload)
        self.assertEqual(payload["status"], "PASS")
        by_name = {c["name"]: c for c in payload["checks"]}
        self.assertEqual(by_name["bytecode_guard"]["status"], "PASS")
        self.assertEqual(by_name["comment_style"]["status"], "PASS")
        self.assertEqual(by_name["result_contract"]["status"], "SKIP")

    def test_missing_bytecode_guard_fails(self):
        (self.tmp / "code" / "run_all.py").write_text(
            '"""Entry point."""\nimport core\n\nprint(core.VALUE)\n',
            encoding="utf-8",
        )
        rc, payload = _run_preflight(self.tmp)
        self.assertEqual(rc, 1, payload)
        by_name = {c["name"]: c for c in payload["checks"]}
        self.assertEqual(by_name["bytecode_guard"]["status"], "FAIL")

    def test_late_bytecode_guard_after_local_import_fails(self):
        (self.tmp / "code" / "innovation.py").write_text(
            '"""Innovation runner."""\nimport sys\nimport core\nsys.dont_write_bytecode = True\n\nprint(core.VALUE)\n',
            encoding="utf-8",
        )
        rc, payload = _run_preflight(self.tmp)
        self.assertEqual(rc, 1, payload)
        by_name = {c["name"]: c for c in payload["checks"]}
        self.assertEqual(by_name["bytecode_guard"]["status"], "FAIL")

    def test_decorative_comment_banner_fails(self):
        (self.tmp / "code" / "run_all.py").write_text(
            '"""Entry point."""\nimport sys\nsys.dont_write_bytecode = True\nimport core\n',
            encoding="utf-8",
        )
        (self.tmp / "code" / "q1.py").write_text(
            '"""Q1 solver."""\n# ==========================================\ndef solve():\n    return 1\n',
            encoding="utf-8",
        )
        rc, payload = _run_preflight(self.tmp)
        self.assertEqual(rc, 1, payload)
        by_name = {c["name"]: c for c in payload["checks"]}
        self.assertEqual(by_name["comment_style"]["status"], "FAIL")

    def test_stage4_scripts_pass_strict_comment_style(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(COMMENT_CHECK),
                "--root",
                str(PROJECT),
                "--strict",
                "--files",
                str(DETECT),
                str(PREFLIGHT),
            ],
            cwd=str(PROJECT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
