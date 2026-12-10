"""The per-stage dashboard summary must preserve the kernel accounting distinctions."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from regression.test_workflow import load_server


class KernelAccountingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.server = load_server(self.root)
        self.server.state["run_id"] = "run-current"
        self.server.COST_LOG = self.root / "runtime" / "cost.jsonl"
        self.server.SESSION_MAP = self.root / "runtime" / "sessions.json"
        self.server._price_table = lambda: {
            "in": 2.0,
            "out": 4.0,
            "cache_r": 0.5,
            "cache_w": 1.0,
        }

    def _record(self, *, usage=None, tokens=None, sid="analysis",
                run_id="run-current"):
        sh = {
            "workflow_run_id": run_id,
            "last_usage": usage,
            "total_tokens": tokens,
            "context_window": 500000,
            "context_used": 12000,
            "session_id": "sess-test",
            "rc": 0,
            "tail": "answer",
        }
        self.server._record_kernel_accounting(sh, sid, SimpleNamespace(name="zcode"))

    def test_summary_tracks_price_estimates_and_missing_data(self):
        self._record(usage={
            "input_tokens": 1000,
            "output_tokens": 200,
            "cache_read_input_tokens": 50,
            "cache_creation_input_tokens": 25,
        }, tokens=1275)
        self._record(usage={"input_tokens": 10, "output_tokens": 5}, tokens=15)
        self._record()

        rows = [json.loads(line) for line in self.server.COST_LOG.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([row["cost_source"] for row in rows], ["price_table", "price_table", "unreported"])
        self.assertAlmostEqual(rows[0]["cost_usd"], 0.00285)
        self.assertAlmostEqual(rows[1]["cost_usd"], 0.00004)
        summary = self.server.state2dict()["cost_by_stage"]["analysis"]
        self.assertEqual(summary["calls"], 3)
        self.assertEqual(summary["cost_reported_calls"], 2)
        self.assertEqual(summary["tokens_reported_calls"], 2)
        self.assertEqual(summary["priced_cost_calls"], 2)
        self.assertAlmostEqual(summary["cost_usd_total"], 0.00289)
        self.assertEqual(summary["total_tokens"], 1290)
        self.assertEqual(summary["input_tokens"], 1010)
        self.assertEqual(summary["output_tokens"], 205)

    def test_late_accounting_from_a_replaced_run_is_not_added_to_the_current_run(self):
        self.server.state["cost_by_stage"] = {}
        self._record(tokens=100, run_id="run-old")
        self.assertEqual(self.server.state2dict()["cost_by_stage"], {})
        row = json.loads(self.server.COST_LOG.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["run_id"], "run-old")

    def test_invalid_numeric_usage_does_not_create_a_fake_cost(self):
        self._record(usage={"input_tokens": -2, "output_tokens": -2})
        row = json.loads(self.server.COST_LOG.read_text(encoding="utf-8").splitlines()[0])
        self.assertIsNone(row["cost_usd"])
        self.assertEqual(row["cost_source"], "unreported")
        summary = self.server.state2dict()["cost_by_stage"]["analysis"]
        self.assertEqual(summary["cost_reported_calls"], 0)
        self.assertEqual(summary["tokens_reported_calls"], 0)

    def test_cost_row_records_model_id_from_model_profile_when_env_model_is_empty(self):
        (self.root / "config").mkdir(parents=True, exist_ok=True)
        (self.root / "config" / "model_profile.json").write_text(json.dumps({
            "modelId": "DeepSeek-V4.1-Flash",
            "provider": {"providerId": "fma", "apiType": "anthropic-messages",
                         "baseUrl": "https://api.topzdc.click/v1", "apiKeyEnv": "ZCODE_API_KEY"},
        }), encoding="utf-8")
        self.server.MODEL = ""
        self._record(usage={"input_tokens": 100, "output_tokens": 20}, tokens=120)
        row = json.loads(self.server.COST_LOG.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(row["model"], "DeepSeek-V4.1-Flash")


if __name__ == "__main__":
    unittest.main()
