"""Stage metadata comes from literal source without importing the driver."""
import ast
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "lib" / "web"))

import stage_catalog as catalog


def literal_stages():
    """Read the driver's literal directly as an independent expected value."""
    tree = ast.parse((PROJECT / "lib/web/server.py").read_text(encoding="utf-8-sig"))
    node = next(node for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "STAGES"
                        for target in node.targets))
    return ast.literal_eval(node.value)


class StageCatalogTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "server.py"
        self.stages = literal_stages()

    def source_text(self, text):
        self.source.write_text(text, encoding="utf-8")
        return self.source

    def source_stages(self, stages=None):
        return self.source_text("STAGES = " + repr(self.stages if stages is None else stages))

    def assert_source_error(self, text):
        with self.assertRaises(catalog.StageCatalogError) as caught:
            catalog.load_stages(self.source_text(text))
        self.assertTrue(str(caught.exception).strip())

    def test_source_metadata_and_order_match_the_driver(self):
        self.assertEqual(catalog.load_stages(), self.stages)
        self.assertEqual(catalog.stage_ids(), [
            "intake", "literature", "analysis", "review", "code", "audit", "robustness",
            "drawio", "figreview", "write", "mathproof", "cross", "rubric", "fix",
            "format", "verify", "demo"])
        self.assertEqual(catalog.stage_skills(), [stage["skill"] for stage in self.stages])
        self.assertEqual(catalog.gate_ids(), [stage["id"] for stage in self.stages if stage["gate"]])

    def test_reading_the_source_does_not_execute_it(self):
        marker = self.root / "executed.txt"
        text = ("from pathlib import Path\n"
                f"Path({str(marker)!r}).write_text('executed')\n"
                "raise RuntimeError('driver execution is forbidden')\n"
                "STAGES = " + repr(self.stages))
        self.assertEqual(catalog.load_stages(self.source_text(text)), self.stages)
        self.assertFalse(marker.exists())

    def test_missing_or_unreadable_source_has_an_explicit_error(self):
        for source in (self.root / "missing.py", self.root):
            with self.subTest(source=source):
                with self.assertRaises(catalog.StageCatalogError) as caught:
                    catalog.load_stages(source)
                self.assertTrue(str(caught.exception).strip())

    def test_unknown_source_structures_are_rejected(self):
        invalid = [
            "STAGES = [", "OTHER = []", "STAGES = []\nSTAGES = []",
            "STAGES = build_stages()", "STAGES = tuple()", "STAGES = ()",
            "STAGES = {}", "STAGES = []", "STAGES = [42]",
            "STAGES = [{'id': 'x', **other}]",
        ]
        for text in invalid:
            with self.subTest(text=text):
                self.assert_source_error(text)

    def test_duplicate_identity_and_unknown_fields_are_rejected(self):
        cases = []
        duplicate = copy.deepcopy(self.stages)
        duplicate[1]["id"] = duplicate[0]["id"]
        cases.append(duplicate)
        duplicate_skill = copy.deepcopy(self.stages)
        duplicate_skill[1]["skill"] = duplicate_skill[0]["skill"]
        cases.append(duplicate_skill)
        unknown = copy.deepcopy(self.stages)
        unknown[0]["ui_name"] = "读题"
        cases.append(unknown)
        for stages in cases:
            with self.subTest(first=stages[:2]):
                self.assert_source_error("STAGES = " + repr(stages))

    def test_each_required_field_is_checked(self):
        for field in ("id", "name", "skill", "report", "gate"):
            with self.subTest(field=field):
                stages = copy.deepcopy(self.stages)
                del stages[0][field]
                self.assert_source_error("STAGES = " + repr(stages))

    def test_duplicate_dictionary_keys_and_bad_field_values_are_rejected(self):
        duplicate = repr(self.stages).replace("'id': 'intake'", "'id': 'intake', 'id': 'other'", 1)
        self.assert_source_error("STAGES = " + duplicate)
        for field, value in (("gate", True), ("gate", 1), ("gate", []),
                             ("id", ""), ("name", ""), ("skill", None), ("report", 42)):
            with self.subTest(field=field, value=value):
                stages = copy.deepcopy(self.stages)
                stages[0][field] = value
                self.assert_source_error("STAGES = " + repr(stages))

    def test_ui_alias_is_only_presentation_metadata(self):
        before = copy.deepcopy(self.stages)
        labels = catalog.stage_labels(self.stages)
        self.assertEqual(labels["intake"], "⓪ 读题")
        self.assertEqual(labels["literature"], "① 文献定向")
        self.assertEqual(labels["demo"], "⑯ 交互Demo")
        self.assertEqual(self.stages, before)
        self.assertEqual(self.stages[0]["name"], "题目读取")
        self.assertTrue(all("ui_name" not in stage for stage in self.stages))

    def test_frontend_constants_keep_the_single_line_literal_format(self):
        import re
        text = catalog.frontend_block(self.stages)
        for name in ("STAGE_ORDER", "STAGE_NAME", "STAGE_GATE"):
            match = re.search(r"const " + name + r"=([^\n]+);", text)
            self.assertIsNotNone(match, name)
            value = json.loads(match.group(1))
            if name == "STAGE_ORDER":
                self.assertEqual(value, catalog.stage_ids(self.stages))
            elif name == "STAGE_NAME":
                self.assertEqual(value, catalog.stage_labels(self.stages))
            else:
                self.assertEqual(set(value), set(catalog.gate_ids(self.stages)))
                self.assertTrue(all(item == 1 for item in value.values()))


class StageGenerationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for rel in ("lib/web/server.py", "lib/web/static/index.html", "README.md",
                    "docs/STAGE_CHAIN.md", "skills/0Start-mathmodel/SKILL.md",
                    "docs/READING_MAP.md", "AGENTS.md"):
            target = self.root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(PROJECT / rel, target)
        catalog.sync(self.root, write=True)

    def snapshot(self):
        return {path.relative_to(self.root).as_posix(): path.read_bytes()
                for path in self.root.rglob("*") if path.is_file()}

    def test_check_is_read_only_and_write_repairs_the_reported_drift(self):
        target = self.root / "lib/web/static/index.html"
        target.write_bytes(target.read_bytes().replace('"intake":"⓪ 读题"'.encode(),
                                                      '"intake":"⓪ 错标"'.encode(), 1))
        before = self.snapshot()
        self.assertIn("lib/web/static/index.html", catalog.sync(self.root, write=False))
        self.assertEqual(self.snapshot(), before)
        self.assertIn("lib/web/static/index.html", catalog.sync(self.root, write=True))
        self.assertEqual(catalog.sync(self.root, write=False), [])
        self.assertIn("⓪ 读题", target.read_text(encoding="utf-8"))

    def test_a_second_write_preserves_bytes_and_modification_times(self):
        before = self.snapshot()
        times = {path: path.stat().st_mtime_ns for path in self.root.rglob("*") if path.is_file()}
        self.assertEqual(catalog.sync(self.root, write=True), [])
        self.assertEqual(self.snapshot(), before)
        self.assertEqual({path: path.stat().st_mtime_ns for path in times}, times)

    def test_protected_source_and_workspace_rules_are_not_rewritten(self):
        before = {rel: (self.root / rel).read_bytes()
                  for rel in ("lib/web/server.py", "AGENTS.md")}
        catalog.sync(self.root, write=True)
        for rel, data in before.items():
            self.assertEqual((self.root / rel).read_bytes(), data, rel)

    def test_module_cli_runs_from_the_project_root(self):
        before = self.snapshot()
        result = subprocess.run(
            [sys.executable, "-B", "-Xutf8", "-m", "lib.web.stage_catalog",
             "--root", str(self.root), "--check"], cwd=PROJECT,
            capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_cli_distinguishes_clean_drift_and_invalid_source(self):
        command = [sys.executable, "-B", "-Xutf8", str(PROJECT / "lib/web/stage_catalog.py"),
                   "--root", str(self.root), "--check"]
        clean = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(clean.returncode, 0, clean.stdout + clean.stderr)
        target = self.root / "lib/web/static/index.html"
        target.write_bytes(target.read_bytes().replace('"intake":"⓪ 读题"'.encode(),
                                                      '"intake":"⓪ 错标"'.encode(), 1))
        before = self.snapshot()
        drift = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(drift.returncode, 1, drift.stdout + drift.stderr)
        self.assertEqual(self.snapshot(), before)
        (self.root / "lib/web/server.py").write_text("STAGES = dynamic()", encoding="utf-8")
        invalid = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(invalid.returncode, 2, invalid.stdout + invalid.stderr)
        self.assertTrue((invalid.stdout + invalid.stderr).strip())


if __name__ == "__main__":
    unittest.main()
