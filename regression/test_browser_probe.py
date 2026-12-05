"""Small reproducible browser cases, with no model or running service."""
import asyncio
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from lib.delivery import browser_probe, checks


class BrowserProbeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for folder in ("demo", "results"):
            (self.root / folder).mkdir()
        self.html = self.root / browser_probe.HTML_REL
        self.source = self.root / "results/numeric.json"
        self.source.write_text('{"series":[6,10]}', encoding="utf-8")

    def _page(self, listener, *, control='<input id="case" type="range" value="3">', event="input"):
        self.html.write_text("""<!doctype html><html lang="zh-CN"><head>
<meta charset="utf-8"><title>独立观察</title></head><body>"""
                             + control + '<output id="result">6</output><script>'
                             + listener + '</script></body></html>', encoding="utf-8")
        (self.root / browser_probe.SPEC_REL).write_text(json.dumps({
            "schema_version": 1,
            "case": {"control": "#case", "output": "#result", "event": event, "value": "5",
                     "expected": {"source": "results/numeric.json", "before": "/series/0",
                                  "after": "/series/1", "atol": 1e-8}},
        }), encoding="utf-8")

    @unittest.skipUnless(browser_probe.find_browser(), "headless browser not installed")
    def test_range_input_event_changes_visible_output(self):
        self._page("""const control = document.querySelector('#case');
control.addEventListener('input', (event) => {
    document.querySelector('#result').value = 2 * event.target.value;
});""")
        actual_html = self.html.read_bytes()
        result = browser_probe.record(self.root, require_spec=True)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(self.html.read_bytes(), actual_html)
        self.assertEqual(result["observed"]["before"], "6")
        self.assertEqual(result["observed"]["after"], "10")
        self.assertEqual(result["observed"]["control_before"], "3")
        self.assertEqual(result["observed"]["control_after"], "5")
        candidate = self.root / "candidate.html"
        candidate.write_bytes(actual_html)
        self.assertEqual(browser_probe.receipt_status(self.root, candidate)["status"], "PASS")
        candidate.write_bytes(actual_html.replace(b"2 *", b"4 *"))
        self.assertEqual(browser_probe.receipt_status(self.root, candidate)["reason"], "probe_inputs_changed")
        self.source.write_text('{"series":[6,12]}', encoding="utf-8")
        self.assertEqual(browser_probe.receipt_status(self.root, self.html)["reason"], "probe_inputs_changed")

    @unittest.skipUnless(browser_probe.find_browser(), "headless browser not installed")
    def test_select_change_event_waits_for_async_update(self):
        self._page("""document.querySelector('#case').addEventListener('change', (event) => {
    const value = 2 * event.target.value;
    setTimeout(() => { document.querySelector('#result').value = value; }, 280);
});""", control='<select id="case"><option value="3">3</option><option value="5">5</option></select>',
                   event="change")
        result = browser_probe.run(self.root)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["observed"]["after"], "10")

    @unittest.skipUnless(browser_probe.find_browser(), "headless browser not installed")
    def test_passing_selftest_cannot_hide_an_unchanged_output(self):
        self._page("window.runSelfTest = () => ({status: 'PASS', old: 6, result: 10});")
        result = browser_probe.run(self.root)
        self.assertEqual(result["status"], "FAIL", result)
        self.assertEqual(result["observed"]["reason"], "output_not_updated")
        self.assertEqual(result["observed"]["before"], result["observed"]["after"])
        self.assertEqual(result["observed"]["control_after"], "5")

    def test_missing_demo_is_optional_and_legacy_demo_is_unverified(self):
        self.assertEqual(browser_probe.run(self.root)["status"], "NOT_APPLICABLE")
        self.html.write_text("<html></html>", encoding="utf-8")
        result = browser_probe.run(self.root)
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertFalse(result["required"])
        self.assertTrue(browser_probe.run(self.root, require_spec=True)["required"])

    def test_missing_browser_does_not_claim_pass_or_block_without_plan(self):
        self._page("")
        with patch.object(browser_probe, "find_browser", return_value=None):
            result = browser_probe.record(self.root)
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["reason"], "browser_unavailable")
        self.assertEqual(browser_probe.receipt_status(self.root, self.html)["reason"], "browser_unavailable")

    def test_live_stage_rejects_replacing_the_frozen_expected_output(self):
        from regression.test_workflow import load_server

        s = load_server(self.root)
        s._prepare_workspace = lambda: None
        s.state["start_index"] = s.STAGE_IDX["demo"]

        async def runner(prompt, sid, cap=None):
            self.assertEqual(sid, "demo")
            path = self.root / "reports/DEMO_REPORT.md"
            path.parent.mkdir(exist_ok=True)
            path.write_text("demo 已生成 " * 25, encoding="utf-8")
            self._page("")
            self.source.write_text('{"series":[6,12]}', encoding="utf-8")
            return 0, "", False

        s._call = runner
        with patch.object(browser_probe, "_observe") as observe:
            asyncio.run(s.run_all())
        observe.assert_not_called()
        self.assertNotIn("demo", s._receipt_store().records)
        self.assertEqual(s.state["pending"]["stage"], "demo")
        result = json.loads((self.root / browser_probe.RECEIPT_REL).read_text(encoding="utf8"))
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["reason"], "frozen_probe_evidence_changed")

    def test_candidate_validation_rejects_declared_unverified_demo_only(self):
        self._page("")
        candidate = self.root / "package"
        candidate.mkdir()
        (candidate / "demo.html").write_bytes(self.html.read_bytes())
        items = [{"path": "demo.html", "source": browser_probe.HTML_REL, "desc": "example"}]
        issue = lambda: any("浏览器执行未验过" in text for text in checks.check(self.root, candidate, items))
        self.assertTrue(issue())
        (self.root / browser_probe.SPEC_REL).unlink()
        self.assertFalse(issue())
        details = checks.report(self.root, candidate, items)["browser_probe"]
        self.assertEqual(details["status"], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
