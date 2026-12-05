"""The ⑩ → ⑤ request ledger tracks suspicion independently of any verdict."""
import asyncio
import json
import shutil
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_implementation_contract import make_root, _write
from test_workflow import load_server

import upstream_review as review
import implementation_contract as impl


class UpstreamReviewTests(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)
        _write(self.root / "paper/main.tex", "The rule uses the target covariance.\n")
        self.finding = {"contract_id": "Q3-OT-MAP", "reason": "The target covariance input may not be forwarded.",
                        "evidence": {"file": "paper/main.tex", "quote": "uses the target covariance"}}

    def register(self, source="case-1"):
        self.assertEqual(review.register(self.root, source, [self.finding]), [])
        return review.current_requests(self.root, source)[0]["id"]

    def response(self, key, status, *, version=None, entry=None):
        path = self.root / impl.AUDIT_REL
        audit = json.loads(path.read_text(encoding="utf-8"))
        if entry:
            audit["entries"][self.finding["contract_id"]].update(entry)
        audit["upstream_review_dispositions"] = {key: {
            "status": status, "conclusion": "The independent covariance check addressed the reported input.",
            **(review.evidence_versions(self.root) if version is None else version),
        }}
        _write(path, json.dumps(audit, ensure_ascii=False))

    def test_register_deduplicates_and_rejects_unmatched_anchor(self):
        key = self.register()
        self.assertEqual(self.register(), key)
        self.assertEqual(len(review.current_requests(self.root, "case-1")), 1)
        invalid = dict(self.finding, evidence={"file": "paper/main.tex", "quote": "missing"})
        self.assertTrue(review.register(self.root, "case-1", [invalid]))
        self.assertEqual(len(review.current_requests(self.root, "case-1")), 1)
        self.assertEqual(review.current_requests(self.root, "different-problem"), [])

    def test_only_explicit_versioned_audit_can_close_a_pending_request(self):
        key = self.register()
        self.assertEqual(review.apply_audit(self.root, "case-1"), [])
        self.assertEqual(review.current_requests(self.root, "case-1")[0]["status"], "open")
        self.response(key, "acknowledged")
        self.assertEqual(review.apply_audit(self.root, "case-1"), [])
        self.assertEqual(review.current_requests(self.root, "case-1")[0]["status"], "acknowledged")
        self.response(key, "closed", version={})
        self.assertTrue(review.apply_audit(self.root, "case-1"))
        self.assertEqual(review.current_requests(self.root, "case-1")[0]["status"], "acknowledged")
        self.response(key, "closed", entry={"verdict": "UNVERIFIED", "target": "code"})
        self.assertTrue(review.apply_audit(self.root, "case-1"))
        self.assertEqual(review.current_requests(self.root, "case-1")[0]["status"], "acknowledged")
        self.response(key, "closed", entry={"verdict": "PASS", "target": "none"})
        self.assertEqual(review.apply_audit(self.root, "case-1"), [])
        row = review.current_requests(self.root, "case-1")[0]
        self.assertEqual(row["status"], "closed")
        self.assertEqual(row["review"]["versions"], review.evidence_versions(self.root))
        self.assertEqual(row["review"]["probe"], "_tmp/audit_q3.py")

    def test_code_and_contract_changes_make_close_unverified(self):
        key = self.register()
        self.response(key, "closed")
        self.assertEqual(review.apply_audit(self.root, "case-1"), [])
        for rel in ("code/q3.py", impl.CONTRACT_REL):
            p = self.root / rel
            before = p.read_bytes()
            p.write_bytes(before + b"\n")
            with self.subTest(rel=rel):
                row = review.current_requests(self.root, "case-1")[0]
                self.assertEqual(row["status"], "UNVERIFIED")
                self.assertEqual(row["review"]["verdict"], "PASS")
            p.write_bytes(before)

    def test_panel_and_verify_report_keep_request_separate_from_verdict_and_rollback(self):
        s = load_server(self.root)
        proof = s.STAGES[s.STAGE_IDX["mathproof"]]
        verify = s.STAGES[s.STAGE_IDX["verify"]]
        decision = {"stage": "mathproof", "status": "PASS", "reason": "structured", "issues": [],
                    "upstream_review_requests": [self.finding]}
        s._record_upstream_review(proof, decision)
        s = load_server(self.root)
        view = s.state2dict()
        self.assertEqual(view["upstream_reviews"][0]["status"], "open")
        self.assertEqual(decision["status"], "PASS")
        self.assertIsNone(view["pending"])
        self.assertFalse(s.HANDBACK.exists())
        path = self.root / "reports/VERIFY_REPORT.md"
        _write(path, "整题裁决：PASS\n")
        s._record_upstream_review(verify, {"status": "PASS"})
        text = path.read_text(encoding="utf-8")
        self.assertIn("上游复核待办", text)
        self.assertIn(view["upstream_reviews"][0]["id"], text)
        self.assertTrue(text.rstrip().endswith("整题裁决：PASS"))
        self.assertIn(review.REVIEW_REL, s._input_paths(verify))
        self.assertNotIn(review.REVIEW_REL, s._stage_rels("mathproof"))
        self.assertNotIn(review.REVIEW_REL, s._stage_rels("audit"))
        s._record_upstream_review(verify, {"status": "PASS"})
        self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_workflow_passes_proof_and_reports_open_request_under_autopilot(self):
        s = load_server(self.root)
        s.STAGES = [stage for stage in s.STAGES if stage["id"] in {"mathproof", "verify"}]
        s._prepare_workspace = lambda: None
        s._mechanical_floor = lambda stage: None
        s.state["autopilot"] = True
        calls = []

        async def stage_runner(stage, **kwargs):
            sid = stage["id"]
            calls.append(sid)
            path = s.REPORTS / stage["report"]
            _write(path, "整题裁决：PASS\n" + "验证依据 " * 25)
            verdict = {"stage": sid, "schema_version": 1, "input_digest": s._input_digest(stage),
                       "status": "PASS", "issues": []}
            if sid == "mathproof":
                verdict["upstream_review_requests"] = [self.finding]
            _write(path.with_suffix(".verdict.json"), json.dumps(verdict, ensure_ascii=False))
            return "ok"

        s.run_stage = stage_runner
        asyncio.run(s.run_all())
        self.assertEqual(calls, ["mathproof", "verify"])
        self.assertIsNone(s.state["pending"])
        self.assertTrue(s.state["run_completed"])
        self.assertEqual(s._current_upstream_reviews()[0]["status"], "open")
        report = (s.REPORTS / "VERIFY_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("上游复核待办", report)
